"""Cenarios de adiamento: estimativas explicitamente recusaveis."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Iterable, Sequence

R2_MIN = 0.80
N_MIN = 4
DISCLAIMER = "estimativa por extrapolação de tendência; não é garantia"


@dataclass(frozen=True)
class TrendFit:
    current: float
    slope: float
    r2: float
    residuals: tuple[float, ...]
    slope_samples: tuple[float, ...]


def _fit_basic(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    mean_x, mean_y = (len(values) - 1) / 2, sum(values) / len(values)
    denominator = sum((index - mean_x) ** 2 for index in range(len(values)))
    return sum((index - mean_x) * (value - mean_y) for index, value in enumerate(values)) / denominator if denominator else None


def ajuste_linear(serie: Iterable[float | tuple[float, float]]) -> TrendFit | None:
    values = [float(item[1] if isinstance(item, (tuple, list)) else item) for item in serie]
    if len(values) < N_MIN or not all(math.isfinite(value) for value in values):
        return None
    x = list(range(len(values)))
    mean_x, mean_y = sum(x) / len(x), sum(values) / len(values)
    ss_x = sum((item - mean_x) ** 2 for item in x)
    slope = sum((item - mean_x) * (value - mean_y) for item, value in zip(x, values)) / ss_x
    intercept = mean_y - slope * mean_x
    residuals = [value - (intercept + slope * item) for item, value in zip(x, values)]
    ss_tot = sum((value - mean_y) ** 2 for value in values)
    if ss_tot <= 0:
        return None
    r2 = max(0.0, min(1.0, 1 - sum(item * item for item in residuals) / ss_tot))
    bootstrap = []
    bootstrap_rng = random.Random(0)
    for _ in range(min(256, max(32, len(values) * 16))):
        sample = [intercept + slope * index + bootstrap_rng.choice(residuals) for index in x]
        candidate = _fit_basic(sample)
        if candidate is not None and math.isfinite(candidate):
            bootstrap.append(candidate)
    return TrendFit(values[-1], slope, r2, tuple(residuals), tuple(bootstrap or [slope]))


def p_cruzar(serie, limite: float, horizonte_h: float, n: int = 2000, rng=None):
    """Retorna P(cruzar) ou None quando a tendencia nao e confiavel."""
    fit = ajuste_linear(serie)
    if fit is None or fit.r2 < R2_MIN:
        return None
    rng = rng or random.Random(0)
    crossed = 0
    for _ in range(n):
        slope = fit.slope + rng.choice(fit.slope_samples) - fit.slope
        if slope > 0 and (float(limite) - fit.current) / slope <= horizonte_h:
            crossed += 1
    return crossed / n


def cenarios(serie, limite: float, consequence: dict | None = None, *, rng=None):
    values = list(serie)
    fit = ajuste_linear(values)
    if fit is None or fit.r2 < R2_MIN:
        return {"status": "sem_estimativa_confiavel", "motivo": "tendencia local insuficiente (R2 ou quantidade de pontos)", "disclaimer": DISCLAIMER, "cenarios": []}
    rng = rng or random.Random(0)
    scenarios = []
    for horizon in (0, 4, 24):
        times = []
        for _ in range(2000):
            slope = fit.slope + rng.choice(fit.slope_samples) - fit.slope
            times.append((float(limite) - fit.current) / slope if slope > 0 else math.inf)
        finite = sorted(value for value in times if math.isfinite(value) and value >= 0)
        interval = None if not finite else {"p10_h": finite[int(len(finite) * .10)], "p50_h": finite[int(len(finite) * .50)], "p90_h": finite[min(len(finite) - 1, int(len(finite) * .90))]}
        scenarios.append({"nome": "agora" if horizon == 0 else f"+{horizon} h", "horizonte_h": horizon, "probabilidade_cruzar": sum(value <= horizon for value in times) / len(times), "tempo_ate_limite_h": interval, "consequencia_grafo": (consequence or {}).get("afetados", [])})
    return {"status": "estimativa_confiavel", "disclaimer": DISCLAIMER, "tendencia": {"r2": fit.r2, "inclinacao_por_amostra": fit.slope, "pontos": len(values)}, "cenarios": scenarios}
