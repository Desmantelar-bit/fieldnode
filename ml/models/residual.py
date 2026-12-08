"""Resíduo térmico contextual, sem confundir desvio com diagnóstico mecânico."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from ml.calibration import conformal_threshold

NUMERIC_FEATURES = ("rpm", "carga", "velocidade_kmh", "temperatura_ambiente", "temperatura_anterior")
DEFAULT_REGIMES = ("desligada", "marcha_lenta", "trabalhando", "deslocamento", "desconhecido")


class ResidualModelError(ValueError):
    pass


def _value(row: dict[str, Any], name: str) -> float:
    value = row.get(name)
    if value is None or not np.isfinite(float(value)):
        raise ResidualModelError(f"feature ausente ou inválida: {name}")
    return float(value)


def design_matrix(rows: Iterable[dict[str, Any]], regimes: tuple[str, ...] = DEFAULT_REGIMES) -> np.ndarray:
    matrix = []
    for row in rows:
        values = [_value(row, name) for name in NUMERIC_FEATURES]
        regime = row.get("regime", "desconhecido")
        if regime not in regimes:
            raise ResidualModelError(f"regime não suportado: {regime}")
        values.extend(float(regime == known) for known in regimes)
        matrix.append(values)
    if not matrix:
        raise ResidualModelError("nenhuma linha elegível")
    return np.asarray(matrix, dtype=np.float64)


@dataclass
class ResidualModel:
    component: str
    q50: HistGradientBoostingRegressor
    q95: HistGradientBoostingRegressor
    regimes: tuple[str, ...]
    feature_spec_version: str
    numeric_ranges: dict[str, tuple[float, float]]
    training_sessions: tuple[str, ...]
    calibration_margin: float = 0.0

    @classmethod
    def fit(cls, rows: list[dict[str, Any]], *, component: str, feature_spec_version: str = "fieldnode.features.v1", train_sessions: set[str] | None = None) -> "ResidualModel":
        eligible = [row for row in rows if row.get("component") == component and row.get("label", "normal") == "normal" and (train_sessions is None or row.get("session_id") in train_sessions)]
        if len(eligible) < 8:
            raise ResidualModelError("mínimo de 8 observações normais elegíveis para o modelo experimental")
        x = design_matrix(eligible)
        y = np.asarray([_value(row, "temperatura") for row in eligible], dtype=np.float64)
        q50 = HistGradientBoostingRegressor(loss="quantile", quantile=0.5, random_state=42, max_iter=100).fit(x, y)
        q95 = HistGradientBoostingRegressor(loss="quantile", quantile=0.95, random_state=42, max_iter=100).fit(x, y)
        ranges = {name: (min(_value(row, name) for row in eligible), max(_value(row, name) for row in eligible)) for name in NUMERIC_FEATURES}
        return cls(component, q50, q95, DEFAULT_REGIMES, feature_spec_version, ranges, tuple(sorted({str(row.get("session_id", "unknown")) for row in eligible})))

    def _ood_reason(self, row: dict[str, Any]) -> str | None:
        if row.get("regime", "desconhecido") not in self.regimes:
            return "regime desconhecido"
        for name, (lower, upper) in self.numeric_ranges.items():
            value = _value(row, name)
            margin = max((upper - lower) * 0.05, 1e-9)
            if value < lower - margin or value > upper + margin:
                return f"{name} fora da faixa de treino"
        return None

    def score(self, row: dict[str, Any], observed_temperature: float) -> dict[str, Any]:
        if not np.isfinite(float(observed_temperature)):
            raise ResidualModelError("temperatura observada inválida")
        reason = self._ood_reason(row)
        x = design_matrix([row], self.regimes)
        expected = float(self.q50.predict(x)[0])
        upper = float(self.q95.predict(x)[0] + self.calibration_margin)
        residual = float(observed_temperature) - expected
        normalized = residual / max(upper - expected, 1e-6)
        if reason:
            state, message = "FORA_DA_DISTRIBUICAO", f"Contexto não visto: {reason}; não classificar como anomalia."
        elif observed_temperature > upper:
            state, message = "ALERTA_RESIDUO", f"{residual:+.1f} °C em relação ao esperado para esta carga"
        else:
            state, message = "NORMAL", f"{residual:+.1f} °C em relação ao esperado para esta carga"
        return {"component": self.component, "temperatura_observada": float(observed_temperature), "temperatura_esperada": expected, "limite_p95": upper, "residuo_c": residual, "residuo_normalizado": normalized, "regime": row.get("regime", "desconhecido"), "estado": state, "motivo": message, "feature_spec_version": self.feature_spec_version}

    def calibrate(self, rows: list[dict[str, Any]]) -> dict[str, float | int]:
        errors = []
        for row in rows:
            if row.get("component") != self.component or row.get("label", "normal") != "normal":
                continue
            score = self.score(row, _value(row, "temperatura"))
            errors.append(_value(row, "temperatura") - score["temperatura_esperada"])
        if not errors:
            raise ResidualModelError("conjunto de calibração vazio")
        # Margem não-negativa que transforma p95 em limite empiricamente calibrável.
        self.calibration_margin = conformal_threshold(np.asarray(errors), alpha=0.05)
        return {"n": len(errors), "margin_c": self.calibration_margin, "coverage_target": 0.95, "method": "conformal_split_abs_residual"}

    def metadata(self) -> dict[str, Any]:
        payload = {"model_type": "contextual_temperature_residual", "component": self.component, "feature_spec_version": self.feature_spec_version, "training_sessions": self.training_sessions, "numeric_features": NUMERIC_FEATURES, "regimes": self.regimes, "calibration_margin_c": self.calibration_margin}
        payload["metadata_hash"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        return payload
