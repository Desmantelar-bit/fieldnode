"""Ciclo de vida local de modelos.

O registro é deliberadamente pequeno e file-backed: artefatos existentes no
FieldNode já são locais e o módulo não inventa um servidor de modelos. A
transição é atômica, auditável e não altera o registry legado de inferência.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
import hashlib
import json
from pathlib import Path
import tempfile
from typing import Any, Callable, Iterable, Mapping
import time


class ModelState(StrEnum):
    TREINADO = "treinado"
    SOMBRA = "sombra"
    CAMPEAO = "campeao"
    APOSENTADO = "aposentado"


class PromotionStatus(StrEnum):
    APROVADO = "APROVADO"
    REJEITADO = "REJEITADO"
    DEFER = "DEFER"


@dataclass(frozen=True)
class ModelVersion:
    nome: str
    versao: str
    dataset_hash: str
    feature_spec: Mapping[str, Any] | str
    metricas: Mapping[str, Any]
    assinatura: str | None
    estado: ModelState = ModelState.TREINADO
    artifact_uri: str | None = None
    artifact_hash: str | None = None
    training_config: Mapping[str, Any] = field(default_factory=dict)
    evaluation_protocol: Mapping[str, Any] = field(default_factory=dict)
    calibration_version: str | None = None
    parent_model_version: str | None = None
    created_by: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    registered_at: str | None = None
    promoted_at: str | None = None
    retired_at: str | None = None

    @property
    def key(self) -> str:
        return f"{self.nome}:{self.versao}"

    def with_state(self, estado: ModelState, **changes: Any) -> "ModelVersion":
        values = asdict(self)
        values.update(changes)
        values["estado"] = estado
        return ModelVersion(**values)


@dataclass(frozen=True)
class GateResult:
    status: PromotionStatus
    motivos: tuple[str, ...] = ()
    challenger: Mapping[str, Any] = field(default_factory=dict)
    champion: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ShadowResult:
    model_key: str
    champion_key: str
    input_id: str
    champion_output: Any
    shadow_output: Any
    divergiu: bool
    latencia_ms: float | None = None
    erro: str | None = None


def _metric(metrics: Mapping[str, Any], *names: str) -> float | None:
    for name in names:
        value = metrics.get(name)
        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None
    return None


def pode_promover(challenger: ModelVersion | Mapping[str, Any], champion: ModelVersion | Mapping[str, Any], dados_teste: Any = None) -> GateResult:
    """Aplica D-39 ao mesmo conjunto de avaliação.

    ``dados_teste`` é obrigatório como evidência, mas a avaliação pode ser
    fornecida em ``metricas`` por um runner anterior. Sem dados ou métricas
    comparáveis, o resultado é DEFER, nunca aprovação por ausência.
    """
    cm = challenger.metricas if isinstance(challenger, ModelVersion) else challenger.get("metricas", challenger)
    am = champion.metricas if isinstance(champion, ModelVersion) else champion.get("metricas", champion)
    reasons: list[str] = []
    if dados_teste is None:
        reasons.append("EVALUATION_DATA_REQUIRED")
    protocol_c = (challenger.evaluation_protocol if isinstance(challenger, ModelVersion) else challenger.get("evaluation_protocol", {}))
    protocol_a = (champion.evaluation_protocol if isinstance(champion, ModelVersion) else champion.get("evaluation_protocol", {}))
    if protocol_c and protocol_a and protocol_c != protocol_a:
        reasons.append("EVALUATION_PROTOCOL_MISMATCH")
    p_c, p_a = _metric(cm, "pr_auc", "prauc"), _metric(am, "pr_auc", "prauc")
    f_c, f_a = _metric(cm, "fpr_h", "false_alarm_rate_per_hour"), _metric(am, "fpr_h", "false_alarm_rate_per_hour")
    t_c, t_a = _metric(cm, "ttd", "time_to_detection"), _metric(am, "ttd", "time_to_detection")
    if None in (p_c, p_a, f_c, f_a, t_c, t_a):
        reasons.append("COMPARABLE_METRICS_REQUIRED")
    if reasons:
        return GateResult(PromotionStatus.DEFER, tuple(reasons), dict(cm), dict(am))
    if p_c < p_a:
        reasons.append("PR_AUC_BELOW_CHAMPION")
    if f_c > f_a:
        reasons.append("FALSE_ALARM_RATE_ABOVE_CHAMPION")
    if t_c > t_a * 1.10:
        reasons.append("TTD_ABOVE_10_PERCENT_TOLERANCE")
    return GateResult(PromotionStatus.REJEITADO if reasons else PromotionStatus.APROVADO, tuple(reasons), dict(cm), dict(am))


class LifecycleRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"models": {}, "audit": [], "shadow": [], "gateway": {}}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(dir=self.path.parent, prefix="registry-", suffix=".json")
        Path(temporary).write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        import os
        os.close(fd)
        os.replace(temporary, self.path)

    def register(self, model: ModelVersion, *, reason: str = "registro") -> ModelVersion:
        data = self._read()
        if model.key in data["models"]:
            raise ValueError(f"versão já registrada: {model.key}")
        registered = model.with_state(model.estado, registered_at=datetime.now(timezone.utc).isoformat())
        data["models"][registered.key] = asdict(registered)
        data["audit"].append(self._audit("registro", None, registered.key, reason))
        self._write(data)
        return registered

    def get(self, key: str) -> ModelVersion:
        try:
            return ModelVersion(**self._read()["models"][key])
        except KeyError as exc:
            raise KeyError(f"modelo não registrado: {key}") from exc

    def champion(self, nome: str) -> ModelVersion | None:
        for item in self._read()["models"].values():
            if item["nome"] == nome and item["estado"] == ModelState.CAMPEAO:
                return ModelVersion(**item)
        return None

    def set_shadow(self, key: str, *, reason: str = "início de sombra") -> ModelVersion:
        return self._transition(key, ModelState.SOMBRA, reason=reason)

    def promote(self, key: str, *, dados_teste: Any, gateway: Any = None, reason: str = "gate D-39") -> GateResult:
        candidate = self.get(key)
        current = self.champion(candidate.nome)
        if candidate.artifact_uri and candidate.artifact_hash:
            try:
                if sha256_artifact(candidate.artifact_uri) != candidate.artifact_hash:
                    result = GateResult(PromotionStatus.REJEITADO, ("ARTIFACT_HASH_MISMATCH",))
                else:
                    result = None
            except OSError:
                result = GateResult(PromotionStatus.REJEITADO, ("ARTIFACT_UNAVAILABLE",))
        else:
            result = None
        if result is not None:
            pass
        elif current is None:
            result = GateResult(PromotionStatus.DEFER, ("CHAMPION_REQUIRED",))
        else:
            result = pode_promover(candidate, current, dados_teste)
        if result.status != PromotionStatus.APROVADO:
            data = self._read()
            data["audit"].append(self._audit("gate", current.key if current else None, key, ";".join(result.motivos)))
            self._write(data)
            return result
        data = self._read()
        now = datetime.now(timezone.utc).isoformat()
        data["models"][key] = asdict(candidate.with_state(ModelState.CAMPEAO, promoted_at=now))
        if current:
            data["models"][current.key] = asdict(current.with_state(ModelState.APOSENTADO, retired_at=now))
        data["audit"].append(self._audit("promover", current.key if current else None, key, reason))
        data["gateway"] = self._gateway_state(candidate, gateway)
        self._write(data)
        return result

    def rollback(self, nome: str, *, motivo: str, gateway: Any = None) -> ModelVersion:
        current = self.champion(nome)
        if current is None:
            raise ValueError(f"nenhum campeão para {nome}")
        candidates = [ModelVersion(**v) for v in self._read()["models"].values()]
        previous = next((m for m in reversed(candidates) if m.nome == nome and m.estado == ModelState.APOSENTADO), None)
        if previous is None:
            raise ValueError(f"nenhuma versão anterior disponível para {nome}")
        data = self._read(); now = datetime.now(timezone.utc).isoformat()
        data["models"][current.key] = asdict(current.with_state(ModelState.APOSENTADO, retired_at=now))
        data["models"][previous.key] = asdict(previous.with_state(ModelState.CAMPEAO, promoted_at=now, retired_at=None))
        data["audit"].append(self._audit("rollback", current.key, previous.key, motivo))
        data["gateway"] = self._gateway_state(previous, gateway)
        self._write(data)
        return ModelVersion(**data["models"][previous.key])

    def record_shadow(self, result: ShadowResult) -> None:
        data = self._read(); data["shadow"].append(asdict(result)); self._write(data)

    def _transition(self, key: str, state: ModelState, *, reason: str) -> ModelVersion:
        model = self.get(key); data = self._read()
        updated = model.with_state(state)
        data["models"][key] = asdict(updated); data["audit"].append(self._audit("transição", model.estado.value, state.value, reason, key))
        self._write(data); return updated

    @staticmethod
    def _audit(action: str, source: str | None, target: str, reason: str, key: str | None = None) -> dict[str, Any]:
        return {"at": datetime.now(timezone.utc).isoformat(), "action": action, "source": source, "target": key or target, "reason": reason}

    @staticmethod
    def _gateway_state(model: ModelVersion, gateway: Any) -> dict[str, Any]:
        if gateway is None:
            return {"status": "SINCRONIZACAO_PENDENTE", "model_key": model.key, "artifact_hash": model.artifact_hash}
        try:
            sync = getattr(gateway, "sync", None) or getattr(gateway, "sync_model")
            result = sync(model)
            return {"status": "ATIVO" if result else "SINCRONIZACAO_PENDENTE", "model_key": model.key, "artifact_hash": model.artifact_hash}
        except Exception as exc:
            return {"status": "FALHA_SINCRONIZACAO", "model_key": model.key, "error": type(exc).__name__}


def sha256_artifact(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def execute_shadow(*, champion: ModelVersion, challenger: ModelVersion, rows: Iterable[Any], predict: Callable[[ModelVersion, Any], Any], registry: LifecycleRegistry | None = None) -> list[ShadowResult]:
    """Executa o challenger sem tocar na saída oficial do campeão."""
    results = []
    for index, row in enumerate(rows):
        input_id = str(row.get("id", index)) if isinstance(row, Mapping) else str(index)
        started = time.perf_counter()
        try:
            official = predict(champion, row)
            shadow = predict(challenger, row)
            item = ShadowResult(challenger.key, champion.key, input_id, official, shadow, official != shadow, (time.perf_counter() - started) * 1000)
        except Exception as exc:
            item = ShadowResult(challenger.key, champion.key, input_id, None, None, True, (time.perf_counter() - started) * 1000, type(exc).__name__)
        results.append(item)
        if registry:
            registry.record_shadow(item)
    return results
