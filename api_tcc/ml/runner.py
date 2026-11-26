"""Runner local: modelo assinado quando possÃ­vel, baseline estatÃ­stico quando nÃ£o."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from api_tcc.ia.model_registry import ModelInvalid, ModelMissing, registry

STATES = ("modelo_ok", "modelo_ausente", "modelo_invalido", "dados_insuficientes")
FEATURES = ("temperatura", "vibracao", "rpm")


@dataclass(frozen=True)
class InferenceResult:
    score: float
    is_anomaly: bool
    state: str
    method: str
    seal: str
    model_id: str | None = None
    model_version: str | None = None
    reason: str | None = None


def _vectors(window: list[dict[str, Any]]) -> np.ndarray:
    return np.asarray([[float(item[name]) for name in FEATURES] for item in window], dtype=float)


def _fallback(window: list[dict[str, Any]], state: str, reason: str) -> InferenceResult:
    if len(window) < 2:
        return InferenceResult(0.0, False, state, "baseline_estatistico", "Baseline estat\u00edstico", reason=reason)
    values = _vectors(window)
    baseline = values[:-1]
    current = values[-1]
    mean = baseline.mean(axis=0)
    std = np.where(baseline.std(axis=0) > 1e-9, baseline.std(axis=0), 1.0)
    z = float(np.max(np.abs((current - mean) / std)))
    score = min(max((z - 2.5) / 1.5, 0.0), 1.0)
    return InferenceResult(score, score >= 0.70, state, "EWMA_CUSUM_RULES", "Baseline estat\u00edstico", reason=reason)


def infer(window: list[dict[str, Any]], *, public_key: str | None = None) -> InferenceResult:
    """Executa somente localmente; nenhuma rota de rede Ã© chamada."""
    try:
        model, meta = registry.active(public_key=public_key)
    except ModelMissing as exc:
        return _fallback(window, "modelo_ausente", str(exc))
    except ModelInvalid as exc:
        return _fallback(window, "modelo_invalido", str(exc))
    minimum = int(meta.get("min_window", 1))
    if len(window) < minimum:
        return _fallback(window, "dados_insuficientes", f"janela {len(window)} < mÃ­nimo {minimum}")
    values = _vectors(window)
    mean = np.asarray(meta.get("scale_mean", values.mean(axis=0)), dtype=float)
    std = np.asarray(meta.get("scale_std", np.where(values.std(axis=0) > 1e-9, values.std(axis=0), 1.0)), dtype=float)
    try:
        raw = float(model.decision_function([(values[-1] - mean) / std])[0])
        prediction = int(model.predict([(values[-1] - mean) / std])[0])
    except Exception as exc:
        return _fallback(window, "modelo_invalido", f"falha de inferÃªncia: {type(exc).__name__}")
    score = max(0.0, min(1.0, (0.5 - raw)))
    if prediction == -1:
        score = max(score, 0.70)
    return InferenceResult(score, prediction == -1, "modelo_ok", "ISOLATION_FOREST", "IA local ativa", meta.get("model_id"), meta.get("model_version"))
