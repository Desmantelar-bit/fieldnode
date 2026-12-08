"""Medição de deriva de features; drift não é prova de piora do modelo."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Mapping
import numpy as np
from scipy.stats import ks_2samp


@dataclass(frozen=True)
class DriftFeature:
    feature: str
    psi: float
    ks_statistic: float | None
    ks_pvalue: float | None
    reference_n: int
    current_n: int
    state: str


@dataclass(frozen=True)
class DriftReport:
    state: str
    features: tuple[DriftFeature, ...]
    sample_size_ok: bool
    note: str = "drift estatístico não comprova piora da qualidade do modelo"


def psi(reference: Iterable[float], current: Iterable[float], bins: int = 10) -> float:
    ref, cur = np.asarray(list(reference), dtype=float), np.asarray(list(current), dtype=float)
    if ref.size == 0 or cur.size == 0:
        return float("nan")
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return 0.0 if np.allclose(ref, cur[:1]) else float("inf")
    edges[0], edges[-1] = -np.inf, np.inf
    rp = np.histogram(ref, edges)[0] / ref.size
    cp = np.histogram(cur, edges)[0] / cur.size
    eps = 1e-6
    rp, cp = np.maximum(rp, eps), np.maximum(cp, eps)
    return float(np.sum((cp - rp) * np.log(cp / rp)))


def report_drift(reference: Mapping[str, Iterable[float]], current: Mapping[str, Iterable[float]], *, bins: int = 10, min_samples: int = 30) -> DriftReport:
    rows = []
    for name in sorted(set(reference) | set(current)):
        ref, cur = list(reference.get(name, ())), list(current.get(name, ()))
        if len(ref) < min_samples or len(cur) < min_samples:
            rows.append(DriftFeature(name, float("nan"), None, None, len(ref), len(cur), "DADOS_INSUFICIENTES")); continue
        value = psi(ref, cur, bins=bins); ks = ks_2samp(ref, cur)
        state = "DRIFT_DETECTADO" if value > 0.25 else ("SUSPEITO" if value > 0.10 else "NORMAL")
        rows.append(DriftFeature(name, value, float(ks.statistic), float(ks.pvalue), len(ref), len(cur), state))
    states = {r.state for r in rows}
    overall = "DADOS_INSUFICIENTES" if rows and states == {"DADOS_INSUFICIENTES"} else ("DRIFT_DETECTADO" if "DRIFT_DETECTADO" in states else ("SUSPEITO" if "SUSPEITO" in states else "NORMAL"))
    return DriftReport(overall, tuple(rows), overall != "DADOS_INSUFICIENTES")
