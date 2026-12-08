"""Biblioteca canônica de playbooks e regras de governança.

O módulo não transforma texto em procedimento. Só aceita procedimento que já
exista no YAML e bloqueia versões sem revisão verificável.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

import yaml


STATUSES = {"rascunho", "em_revisao", "revisado", "vigente", "reavaliacao", "aposentado"}
TRANSITIONS = {
    "rascunho": {"em_revisao"},
    "em_revisao": {"revisado", "rascunho"},
    "revisado": {"vigente", "rascunho"},
    "vigente": {"reavaliacao", "aposentado", "rascunho"},
    "reavaliacao": {"em_revisao", "aposentado"},
    "aposentado": set(),
}
DEFAULT_ROOT = Path(__file__).resolve().parents[2] / "playbooks"


@dataclass(frozen=True)
class ValidationResult:
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    content_hash: str | None = None

    @property
    def valid(self) -> bool:
        return not self.errors


def _canonical_payload(playbook: dict[str, Any]) -> bytes:
    payload = {k: v for k, v in playbook.items() if k not in {"hash_conteudo", "_source"}}
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def hash_playbook(playbook: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_payload(playbook)).hexdigest()


def _date(value: Any, field_name: str, errors: list[str]) -> date | None:
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        errors.append(f"{field_name} invalida")
        return None


def validar_playbook(playbook: dict[str, Any], *, hoje: date | None = None, ferramentas: Iterable[str] | None = None, pecas: Iterable[str] | None = None) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    hoje = hoje or date.today()
    if not isinstance(playbook, dict):
        return ValidationResult(("playbook precisa ser um objeto",), ())
    required = {"id", "versao", "status", "regra_ids", "hipoteses_compativeis", "descricao", "governanca", "seguranca", "passos", "verificacao"}
    errors.extend(f"campo obrigatorio ausente: {name}" for name in sorted(required - playbook.keys()))
    status = playbook.get("status")
    if status not in STATUSES:
        errors.append("status invalido")
    if not isinstance(playbook.get("regra_ids"), list) or not playbook.get("regra_ids"):
        errors.append("regra_ids precisa conter ao menos uma regra")
    governance = playbook.get("governanca") if isinstance(playbook.get("governanca"), dict) else {}
    reviewer = governance.get("revisado_por")
    reviewed_at = _date(governance.get("data_revisao"), "governanca.data_revisao", errors)
    valid_until = _date(governance.get("validade_ate"), "governanca.validade_ate", errors)
    if status in {"revisado", "vigente"} and not reviewer:
        errors.append("estado aprovado exige revisor identificavel")
    if status in {"revisado", "vigente"} and not governance.get("historico_revisao"):
        errors.append("estado aprovado exige historico de revisao")
    if status in {"revisado", "vigente"} and valid_until is None:
        errors.append("estado aprovado exige validade explicita")
    if status == "vigente":
        if reviewed_at is None:
            errors.append("vigente exige data de revisao")
        if valid_until is not None and valid_until < hoje:
            errors.append("playbook vigente expirado")
        if not playbook.get("passos"):
            errors.append("vigente exige ao menos um passo operacional")
    if valid_until is not None and reviewed_at is not None and valid_until < reviewed_at:
        errors.append("validade anterior a data de revisao")
    steps = playbook.get("passos")
    if not isinstance(steps, list):
        errors.append("passos precisa ser uma lista")
        steps = []
    ids = [step.get("id") for step in steps if isinstance(step, dict)]
    orders = [step.get("ordem") for step in steps if isinstance(step, dict)]
    if len(ids) != len(set(ids)):
        errors.append("passos possuem ids duplicados")
    if any(not isinstance(order, int) or isinstance(order, bool) for order in orders) or orders != sorted(orders) or orders != list(range(1, len(orders) + 1)):
        errors.append("passos devem possuir ordem inteira consecutiva")
    for index, step in enumerate(steps):
        if not isinstance(step, dict) or not step.get("evidencias_exigidas"):
            errors.append(f"passos[{index}] exige evidencias_exigidas")
    known_tools = set(ferramentas or ())
    known_parts = set(pecas or ())
    if ferramentas is not None:
        refs = set(playbook.get("ferramentas") or ()) | {x for s in steps if isinstance(s, dict) for x in s.get("ferramentas", [])}
        errors.extend(f"ferramenta nao cadastrada: {x}" for x in sorted(refs - known_tools))
    if pecas is not None:
        refs = set(playbook.get("pecas") or ()) | {x for s in steps if isinstance(s, dict) for x in s.get("pecas", [])}
        errors.extend(f"peca nao cadastrada: {x}" for x in sorted(refs - known_parts))
    if not (playbook.get("verificacao") or {}).get("criterios_verificacao"):
        errors.append("criterios_verificacao obrigatorios")
    content_hash = hash_playbook(playbook)
    if playbook.get("hash_conteudo") and playbook["hash_conteudo"] != content_hash:
        errors.append("hash_conteudo diferente do conteudo")
    if not playbook.get("hash_conteudo"):
        warnings.append("hash_conteudo ausente; gere-o antes de publicar a versao")
    if status == "rascunho":
        warnings.append("rascunho bloqueado para uso operacional")
    if status in {"em_revisao", "reavaliacao", "aposentado"}:
        warnings.append(f"estado {status} bloqueado para uso operacional")
    return ValidationResult(tuple(errors), tuple(warnings), content_hash)


def carregar_playbooks(root: str | Path | None = None) -> list[dict[str, Any]]:
    path = Path(root or DEFAULT_ROOT)
    result = []
    if not path.exists():
        return result
    for file in sorted(path.rglob("*.yml")) + sorted(path.rglob("*.yaml")):
        data = yaml.safe_load(file.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            result.append({**data, "_source": str(file)})
    return result


def transicionar_status(playbook: dict[str, Any], novo_status: str) -> dict[str, Any]:
    atual = playbook.get("status")
    if novo_status not in TRANSITIONS.get(atual, set()):
        raise ValueError(f"transicao invalida de {atual} para {novo_status}")
    result = dict(playbook)
    result["status"] = novo_status
    return result


def marcar_reavaliacao_se_vencido(playbook: dict[str, Any], *, hoje: date | None = None) -> dict[str, Any]:
    """Aplica o selo de reavaliação sem apagar o histórico do YAML.

    A função é deliberadamente pura: a persistência continua sendo feita pelo
    mecanismo que versiona os arquivos de playbook. Um procedimento vencido
    nunca permanece selecionável por acidente.
    """
    hoje = hoje or date.today()
    result = dict(playbook)
    governance = dict(result.get("governanca") or {})
    validade = _date(governance.get("validade_ate"), "governanca.validade_ate", [])
    if result.get("status") == "vigente" and validade is not None and validade < hoje:
        result["status"] = "reavaliacao"
        governance["selo"] = "VENCIDO_REQUER_REAVALIACAO"
        result["governanca"] = governance
    return result


def resumo_governanca(playbooks: Iterable[dict[str, Any]], *, hoje: date | None = None) -> dict[str, int]:
    """Conta estados reais sem tratar YAML rascunho como revisão profissional."""
    hoje = hoje or date.today()
    items = [marcar_reavaliacao_se_vencido(item, hoje=hoje) for item in playbooks]
    return {
        "total_arquivos": len(items),
        "rascunho": sum(item.get("status") == "rascunho" for item in items),
        "em_revisao": sum(item.get("status") == "em_revisao" for item in items),
        "revisado": sum(item.get("status") == "revisado" for item in items),
        "vigente": sum(item.get("status") == "vigente" for item in items),
        "reavaliacao": sum(item.get("status") == "reavaliacao" for item in items),
        "aposentado": sum(item.get("status") == "aposentado" for item in items),
        "com_revisao_registrada": sum(bool((item.get("governanca") or {}).get("historico_revisao")) for item in items),
    }


def selecionar_playbook(*, regra_id: str, hipoteses: Iterable[str] = (), root: str | Path | None = None, hoje: date | None = None) -> dict[str, Any] | None:
    candidates = []
    wanted = set(hipoteses)
    for playbook in carregar_playbooks(root):
        validation = validar_playbook(playbook, hoje=hoje)
        if playbook.get("status") != "vigente" or not validation.valid:
            continue
        if regra_id not in playbook.get("regra_ids", []):
            continue
        compatible = set(playbook.get("hipoteses_compativeis", []))
        if compatible and wanted and not compatible.intersection(wanted):
            continue
        candidates.append((str(playbook.get("versao", "0.0")), playbook))
    return sorted(candidates, key=lambda item: item[0], reverse=True)[0][1] if candidates else None
