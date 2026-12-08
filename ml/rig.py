"""Harness sintético e seguro para os quatro cenários de S15-T2."""
from __future__ import annotations

import hashlib
import json
import argparse
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np


@dataclass(frozen=True)
class Experiment:
    experiment_id: str
    session_id: str
    scenario_id: str
    scenario_version: str
    seed: int
    sampling_rate_hz: float
    baseline_seconds: float
    rows: list[dict[str, Any]]
    markers: list[dict[str, Any]]
    configuration_hash: str


def _features(values: np.ndarray) -> dict[str, float]:
    values = np.asarray(values, dtype=float)
    if values.size < 2 or not np.isfinite(values).all():
        raise ValueError("janela inválida")
    centered = values - values.mean()
    variance = float(np.mean(centered ** 2))
    if variance <= 1e-12:
        raise ValueError("janela sem variância")
    return {"rms": math.sqrt(variance), "peak": float(np.max(np.abs(centered))), "kurtosis_pearson": float(np.mean(centered ** 4) / variance ** 2)}


def scenario_names() -> tuple[str, ...]:
    return ("desbalanceamento_simulado", "variacao_termica_simulada", "sensor_degradado_simulado", "degradacao_progressiva_simulada")


def simulate(scenario_id: str, *, seed: int = 42, duration_seconds: int = 120, sampling_rate_hz: float = 10.0, baseline_seconds: int = 30) -> Experiment:
    if scenario_id not in scenario_names():
        raise ValueError(f"cenário desconhecido: {scenario_id}")
    if duration_seconds <= baseline_seconds or sampling_rate_hz <= 0:
        raise ValueError("duração precisa exceder o baseline e sampling_rate_hz deve ser positivo")
    rng = np.random.default_rng(seed)
    count = int(duration_seconds * sampling_rate_hz)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = []
    for index in range(count):
        elapsed = index / sampling_rate_hz
        progress = max(0.0, (elapsed - baseline_seconds) / (duration_seconds - baseline_seconds))
        vibration = 0.8 + rng.normal(0, 0.04)
        temperature = 65.0 + rng.normal(0, 0.25)
        status = "ok"
        label = "normal" if elapsed < baseline_seconds else "cenario_simulado"
        if scenario_id == "desbalanceamento_simulado":
            vibration += 1.4 * progress
        elif scenario_id == "variacao_termica_simulada":
            temperature += 25.0 * progress
        elif scenario_id == "sensor_degradado_simulado":
            if elapsed >= baseline_seconds:
                status = "frozen" if int(elapsed) % 2 else "missing"
                vibration = 0.8 if status == "frozen" else float("nan")
        elif scenario_id == "degradacao_progressiva_simulada":
            vibration += 0.7 * progress
            temperature += 8.0 * progress
        rows.append({"event_time": (start + timedelta(seconds=elapsed)).isoformat(), "elapsed_seconds": elapsed, "vibration_g": vibration, "temperature_c": temperature, "sensor_status": status, "label": label, "dataset_type": "SIMULATED"})
    markers = [{"name": "session_start", "elapsed_seconds": 0.0, "origin": "harness_clock"}, {"name": "baseline_start", "elapsed_seconds": 0.0, "origin": "harness_clock"}, {"name": "baseline_end", "elapsed_seconds": float(baseline_seconds), "origin": "harness_clock"}, {"name": "scenario_start", "elapsed_seconds": float(baseline_seconds), "origin": "harness_clock"}, {"name": "session_end", "elapsed_seconds": float(duration_seconds), "origin": "harness_clock"}]
    config = {"scenario_id": scenario_id, "scenario_version": "v1", "seed": seed, "sampling_rate_hz": sampling_rate_hz, "duration_seconds": duration_seconds, "baseline_seconds": baseline_seconds}
    config_hash = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    return Experiment(f"EXP-{scenario_id}-{seed}", f"SIM-{scenario_id}-{seed}", scenario_id, "v1", seed, sampling_rate_hz, baseline_seconds, rows, markers, config_hash)


def compare_baseline(experiment: Experiment) -> dict[str, Any]:
    baseline = [row["vibration_g"] for row in experiment.rows if row["elapsed_seconds"] < experiment.baseline_seconds and math.isfinite(row["vibration_g"])]
    scenario = [row["vibration_g"] for row in experiment.rows if row["elapsed_seconds"] >= experiment.baseline_seconds and math.isfinite(row["vibration_g"])]
    baseline_features = _features(np.asarray(baseline))
    try:
        scenario_features = _features(np.asarray(scenario))
        delta_rms = scenario_features["rms"] - baseline_features["rms"]
        feature_status = "OK"
    except ValueError as exc:
        scenario_features = None
        delta_rms = None
        feature_status = f"INCONCLUSIVE: {exc}"
    return {"experiment_id": experiment.experiment_id, "dataset_type": "SIMULATED", "baseline": baseline_features, "scenario": scenario_features, "feature_status": feature_status, "delta_rms": delta_rms, "limitations": ["resultado sintético; não é validação física", "tempo até limite experimental não é vida útil restante"]}


def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=__import__("pathlib").Path)
    args = parser.parse_args()
    report = {"schema_version": "rig-report.v1", "dataset_type": "SIMULATED", "experiments": [compare_baseline(simulate(name, seed=args.seed)) for name in scenario_names()]}
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    _main()
