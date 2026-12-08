"""Implementação Python de referência do contrato ``fieldnode.features.v1``."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

SPEC_PATH = Path(__file__).with_name("spec_v1.json")


class FeatureExtractionError(ValueError):
    pass


def load_spec(path: Path = SPEC_PATH) -> dict[str, Any]:
    spec = json.loads(path.read_text(encoding="utf-8"))
    if spec.get("spec_version") != "fieldnode.features.v1":
        raise FeatureExtractionError("spec_version incompatível")
    return spec


def extract(window: np.ndarray | list[float], fs: float, spec: dict[str, Any] | None = None) -> dict[str, Any]:
    contract = spec or load_spec()
    values = np.asarray(window, dtype=np.float64).reshape(-1)
    expected_size = int(contract["input"]["window_size"])
    if values.size != expected_size:
        raise FeatureExtractionError(f"janela deve conter {expected_size} amostras")
    if not math.isfinite(float(fs)) or fs <= 0:
        raise FeatureExtractionError("fs deve ser finito e positivo")
    if not np.isfinite(values).all():
        raise FeatureExtractionError("janela contém valor não finito")
    mean = float(values.mean())
    centered = values - mean
    variance = float(np.mean(centered ** 2))
    rms = math.sqrt(variance)
    peak = float(np.max(np.abs(centered)))
    derivative = float(np.mean(np.abs(np.diff(values) * fs)))
    result: dict[str, Any] = {"spec_version": contract["spec_version"], "valid": True, "mean": mean, "std": math.sqrt(variance), "minimum": float(values.min()), "maximum": float(values.max()), "derivative_abs_mean": derivative, "rms": rms, "peak": peak, "crest": None, "kurtosis_pearson": None}
    if variance > 1e-12:
        result["crest"] = peak / rms
        result["kurtosis_pearson"] = float(np.mean(centered ** 4) / (variance ** 2))
    hann = np.hanning(values.size)
    power = np.abs(np.fft.rfft(centered * hann)) ** 2
    frequencies = np.fft.rfftfreq(values.size, 1.0 / fs)
    for lower, upper in contract["fft"]["bands_hz"]:
        key = f"E_{lower:g}_{upper:g}"
        result[key] = float(power[(frequencies >= lower) & (frequencies < upper)].sum())
    return result
