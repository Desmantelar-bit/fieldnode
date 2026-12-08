"""Comparação por sessão dos detectores S15-T5.

O módulo não conhece banco nem Django: recebe uma lista de sessões já
versionadas. Isso torna o protocolo reutilizável para dados da campanha e
impede que a avaliação esconda uma divisão aleatória de janelas.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score
from sklearn.linear_model import HuberRegressor

FEATURES = ("temperatura", "vibracao", "rpm")
FPR_TARGET = 0.05


@dataclass(frozen=True)
class Session:
    session_id: str
    start_at: Any
    X: np.ndarray
    y: np.ndarray
    times: np.ndarray
    regimes: tuple[str, ...] = ()

    def __post_init__(self):
        if len(self.X) != len(self.y) or len(self.X) != len(self.times):
            raise ValueError("X, y e times devem ter o mesmo comprimento")
        if len(self.X) == 0 or not np.isfinite(self.X).all():
            raise ValueError("sessão vazia ou com features não finitas")
        if not np.asarray(self.times).tolist() == sorted(np.asarray(self.times).tolist()):
            raise ValueError(f"timestamps fora de ordem na sessão {self.session_id}")


def temporal_split(sessions: Iterable[Session]) -> dict[str, tuple[Session, ...]]:
    ordered = sorted(tuple(sessions), key=lambda s: s.start_at)
    if len(ordered) < 3:
        raise ValueError("são necessárias ao menos três sessões para A/B/C")
    n_a = max(1, len(ordered) // 2)
    n_b = max(1, (len(ordered) - n_a) // 2)
    if n_a + n_b >= len(ordered):
        n_a, n_b = len(ordered) - 2, 1
    split = {"A": tuple(ordered[:n_a]), "B": tuple(ordered[n_a:n_a + n_b]), "C": tuple(ordered[n_a + n_b:])}
    ids = [s.session_id for group in split.values() for s in group]
    if len(ids) != len(set(ids)) or not split["C"]:
        raise AssertionError("vazamento ou conjunto C vazio")
    return split


class Detector:
    name = "detector"
    version = "s15-v1"
    requires_fit = True

    def fit(self, X: np.ndarray, metadata: dict[str, Any] | None = None):
        return self

    def score(self, X: np.ndarray, metadata: dict[str, Any] | None = None) -> np.ndarray:
        raise NotImplementedError


class FixedThresholdDetector(Detector):
    name = "limiar_fixo"
    version = "severity.v1"

    def __init__(self, temperature=85.0, vibration=8.0):
        self.temperature, self.vibration = float(temperature), float(vibration)

    def fit(self, X, metadata=None):
        return self

    def score(self, X, metadata=None):
        values = np.asarray(X, dtype=float)
        return np.maximum((values[:, 0] - self.temperature) / max(self.temperature, 1.0),
                          (values[:, 1] - self.vibration) / max(self.vibration, 1.0))


class EwmaCusumDetector(Detector):
    name = "ewma_cusum"

    def __init__(self, alpha=0.2, k=0.5):
        self.alpha, self.k = alpha, k

    def fit(self, X, metadata=None):
        self.mean_ = np.mean(X, axis=0)
        self.std_ = np.where(np.std(X, axis=0) > 1e-9, np.std(X, axis=0), 1.0)
        return self

    def score(self, X, metadata=None):
        state = np.zeros(X.shape[1], dtype=float)
        output = []
        for row in np.asarray(X, dtype=float):
            z = (row - self.mean_) / self.std_
            state = np.maximum(0.0, (1 - self.alpha) * state + self.alpha * np.maximum(z - self.k, 0))
            output.append(float(np.max(state)))
        return np.asarray(output)


class IsolationForestRegimeDetector(Detector):
    name = "isolation_forest_regime"

    def fit(self, X, metadata=None):
        self.mean_ = X.mean(axis=0)
        self.std_ = np.where(X.std(axis=0) > 1e-9, X.std(axis=0), 1.0)
        self.model_ = IsolationForest(n_estimators=100, random_state=metadata.get("seed", 42) if metadata else 42, contamination="auto")
        self.model_.fit((X - self.mean_) / self.std_)
        return self

    def score(self, X, metadata=None):
        return -self.model_.decision_function((X - self.mean_) / self.std_)


class ResidualDetector(Detector):
    name = "residuo_contextual"

    def fit(self, X, metadata=None):
        X = np.asarray(X, dtype=float)
        self.model_ = HuberRegressor().fit(X[:, [1, 2]], X[:, 0])
        residuals = np.abs(X[:, 0] - self.model_.predict(X[:, [1, 2]]))
        self.scale_ = max(float(np.quantile(residuals, 0.95)), 1e-6)
        return self

    def score(self, X, metadata=None):
        return np.abs(X[:, 0] - self.model_.predict(X[:, [1, 2]])) / self.scale_


class UnavailableAutoencoder(Detector):
    name = "autoencoder_1d_conv"
    requires_fit = False

    def fit(self, X, metadata=None):
        raise RuntimeError("PyTorch não está instalado; challenger não executado")


def _threshold(scores, labels, fpr=FPR_TARGET):
    normal = np.asarray(scores)[np.asarray(labels) == 0]
    if not len(normal):
        return None
    return float(np.quantile(normal, 1.0 - fpr, method="higher"))


def metrics(scores, labels, times, threshold, session_ids):
    scores, labels = np.asarray(scores, float), np.asarray(labels, int)
    if isinstance(times, np.ndarray) and times.ndim == 1:
        times = [times]
    pred = scores >= threshold if threshold is not None else np.zeros(len(scores), dtype=bool)
    precision_recall = None if len(np.unique(labels)) < 2 else float(average_precision_score(labels, scores))
    normal_seconds = sum(max(float((t[-1] - t[0]) / np.timedelta64(1, "s")), 1.0) for t in times)
    session_results = []
    offset = 0
    for sid, session_times, session_labels in zip(session_ids, times, _group(labels, session_ids)):
        n = len(session_labels)
        session_scores = scores[offset:offset + n]
        session_pred = session_scores >= threshold if threshold is not None else np.zeros(n, dtype=bool)
        anomalies = np.flatnonzero(session_labels)
        detected = np.flatnonzero(session_pred & (session_labels == 1))
        ttd = None if not len(anomalies) or not len(detected) else float((session_times[detected[0]] - session_times[anomalies[0]]) / np.timedelta64(1, "s"))
        session_results.append((sid, ttd, bool(len(detected))))
        offset += n
    fp = int(np.sum(pred & (labels == 0)))
    return {"pr_auc": precision_recall, "recall_at_fpr": None if not np.any(labels) else float(np.sum(pred & (labels == 1)) / np.sum(labels)), "false_alarm_per_hour": fp / (normal_seconds / 3600.0), "ttd_seconds": _mean([x[1] for x in session_results]), "session_detection_rate": _mean([float(x[2]) for x in session_results if x[1] is not None]), "threshold": threshold, "n_sessions": len(session_results)}


def _group(values, groups):
    groups = np.asarray(groups)
    return [np.asarray(values)[groups == group] for group in dict.fromkeys(groups)]


def _mean(values):
    values = [v for v in values if v is not None]
    return None if not values else float(np.mean(values))


def bootstrap_ci(session_metrics, seed=42, n_bootstrap=1000):
    """IC percentile por sessão; não reamostra janelas individualmente."""
    if not session_metrics:
        return {"status": "N/A", "reason": "nenhuma sessão"}
    rng = np.random.default_rng(seed)
    result = {"n_sessions": len(session_metrics), "seed": seed, "resamples": n_bootstrap, "warning": "IC largo: menos de 10 sessões" if len(session_metrics) < 10 else None}
    for key in ("pr_auc", "recall_at_fpr", "false_alarm_per_hour", "ttd_seconds", "session_detection_rate"):
        values = [m[key] for m in session_metrics if m.get(key) is not None]
        if not values:
            result[key] = None
            continue
        samples = rng.choice(values, size=(n_bootstrap, len(values)), replace=True).mean(axis=1)
        result[key] = {"mean": float(np.mean(values)), "low": float(np.quantile(samples, .025)), "high": float(np.quantile(samples, .975))}
    return result


def evaluate(sessions, detectors=None, seed=42):
    split = temporal_split(sessions)
    train = np.vstack([s.X[s.y == 0] for s in split["A"]])
    validation = np.vstack([s.X[s.y == 0] for s in split["B"]])
    test = np.vstack([s.X for s in split["C"]])
    y_test = np.concatenate([s.y for s in split["C"]])
    ids = np.concatenate([[s.session_id] * len(s.X) for s in split["C"]])
    times = [s.times for s in split["C"]]
    detectors = detectors or (FixedThresholdDetector(), EwmaCusumDetector(), IsolationForestRegimeDetector(), ResidualDetector(), UnavailableAutoencoder())
    results = {}
    for detector in detectors:
        try:
            detector.fit(train, {"seed": seed})
            validation_scores = detector.score(validation)
            threshold = _threshold(validation_scores, np.zeros(len(validation), dtype=int)) if detector.name != "limiar_fixo" else 0.0
            scores = detector.score(test)
            per_session = []
            for session in split["C"]:
                session_scores = detector.score(session.X)
                t = 0.0 if detector.name == "limiar_fixo" else _threshold(detector.score(validation), np.zeros(len(validation), dtype=int))
                per_session.append(metrics(session_scores, session.y, session.times, t, [session.session_id] * len(session.X)))
            results[detector.name] = {"status": "EXECUTADO", "metrics": metrics(scores, y_test, times, threshold, ids), "bootstrap": bootstrap_ci(per_session, seed=seed)}
        except (RuntimeError, ValueError, ImportError) as exc:
            results[detector.name] = {"status": "BLOQUEADO", "reason": str(exc)}
    return {"protocol": "s15-t5-temporal-session-v1", "split": {k: [s.session_id for s in v] for k, v in split.items()}, "results": results}
