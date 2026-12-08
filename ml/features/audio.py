"""Features acústicas numéricas; áudio bruto nunca sai desta camada."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from .features import FeatureExtractionError


def extract_audio_features(window: np.ndarray | list[float], fs: float, *, bands: list[tuple[float, float]] | None = None) -> dict[str, Any]:
    values = np.asarray(window, dtype=np.float64).reshape(-1)
    if values.size < 8:
        raise FeatureExtractionError("janela acústica curta demais")
    if not math.isfinite(float(fs)) or fs <= 0:
        raise FeatureExtractionError("fs deve ser finito e positivo")
    if not np.isfinite(values).all():
        raise FeatureExtractionError("janela acústica contém valor não finito")
    centered = values - values.mean()
    variance = float(np.mean(centered ** 2))
    rms = math.sqrt(variance)
    peak = float(np.max(np.abs(centered)))
    result: dict[str, Any] = {"spec_version": "fieldnode.audio.v1", "algorithm_version": "audio-features-1", "valid": True, "sample_rate_hz": float(fs), "sample_count": int(values.size), "rms": rms, "peak": peak, "crest": peak / rms if rms > 1e-12 else None, "envelope_mean": float(np.mean(np.abs(centered))), "envelope_std": float(np.std(np.abs(centered)))}
    spectrum = np.abs(np.fft.rfft(centered * np.hanning(values.size))) ** 2
    frequencies = np.fft.rfftfreq(values.size, 1.0 / fs)
    result["spectral_centroid_hz"] = float(np.sum(frequencies * spectrum) / np.sum(spectrum)) if spectrum.sum() > 1e-12 else None
    result["dominant_frequency_hz"] = float(frequencies[int(np.argmax(spectrum))]) if spectrum.size else None
    chosen = bands or [(0.0, fs / 8), (fs / 8, fs / 4), (fs / 4, fs / 2)]
    result["energy_bands"] = {f"{low:g}-{high:g}Hz": float(spectrum[(frequencies >= low) & (frequencies < high)].sum()) for low, high in chosen if 0 <= low < high <= fs / 2}
    return result
