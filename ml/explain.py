"""Explicação SHAP sob demanda para modelos de árvore."""
from __future__ import annotations

from threading import RLock
from typing import Any

import numpy as np

_CACHE: dict[str, dict[str, Any]] = {}
_LOCK = RLock()


class ExplanationUnavailable(RuntimeError):
    pass


def explain_tree(model: Any, values: dict[str, float], *, event_id: str, feature_names: tuple[str, ...] | None = None) -> dict[str, Any]:
    """Calcula top-3 SHAP, preservando cache por evento."""
    key = str(event_id)
    with _LOCK:
        if key in _CACHE:
            return _CACHE[key]
    try:
        import shap
    except ImportError as exc:
        raise ExplanationUnavailable("SHAP não está instalado no gateway") from exc
    names = tuple(feature_names or tuple(values))
    vector = np.asarray([[float(values[name]) for name in names]], dtype=float)
    explanation = shap.TreeExplainer(model)(vector)
    shap_values = np.asarray(explanation.values)
    if shap_values.ndim == 3:
        shap_values = shap_values[0, :, 0]
    else:
        shap_values = shap_values[0]
    base = np.asarray(explanation.base_values).reshape(-1)
    result = {
        "metodo": "SHAP.TreeExplainer",
        "feature_names": list(names),
        "valor_base": float(base[0]),
        "contribuicoes": [{"feature": names[i], "valor": float(vector[0, i]), "shap": float(shap_values[i]), "direcao": "aumenta" if shap_values[i] >= 0 else "reduz"} for i in np.argsort(np.abs(shap_values))[::-1][:3]],
    }
    with _LOCK:
        _CACHE[key] = result
    return result


def clear_cache() -> None:
    with _LOCK:
        _CACHE.clear()
