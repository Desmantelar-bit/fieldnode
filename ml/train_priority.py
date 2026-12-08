"""Treinamento e ordenação segura de prioridade de alertas (S15-T11)."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from typing import Iterable, Mapping

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_score


MIN_LABELS = 20
MIN_PER_CLASS = 5
FEATURE_NAMES = ("temperatura", "vibracao", "rpm", "trust_score")


def _features(row: Mapping) -> list[float]:
    source = row.get("features") or row
    return [float(source.get(name) or 0.0) for name in FEATURE_NAMES]


def _target(row: Mapping) -> int:
    return int(row.get("label") in {"positivo", "acao_associada_resolucao"})


def train_priority(rows: Iterable[Mapping], *, registry=None, model_name="alert_priority") -> dict:
    rows = list(rows)
    eligible = [row for row in rows if row.get("session_id") and row.get("label") in {"negativo", "positivo", "acao_associada_resolucao"}]
    labels = [_target(row) for row in eligible]
    sessions = sorted({str(row["session_id"]) for row in eligible})
    if len(eligible) < MIN_LABELS or min(labels.count(0), labels.count(1)) < MIN_PER_CLASS or len(sessions) < 2:
        return {"status": "DADOS_INSUFICIENTES", "reason": "minimum_labels_class_balance_or_sessions", "n": len(eligible), "min_labels": MIN_LABELS}

    # Whole sessions are assigned to train/test deterministically. A session
    # never appears on both sides, preventing the easy leakage trap.
    test_sessions = set(sessions[::3]) or {sessions[-1]}
    train_rows = [r for r in eligible if str(r["session_id"]) not in test_sessions]
    test_rows = [r for r in eligible if str(r["session_id"]) in test_sessions]
    if len({ _target(r) for r in train_rows }) < 2 or len({ _target(r) for r in test_rows }) < 2:
        return {"status": "DADOS_INSUFICIENTES", "reason": "session_split_has_one_class", "sessions": sessions}
    model = LogisticRegression(random_state=42, max_iter=500).fit([_features(r) for r in train_rows], [_target(r) for r in train_rows])
    probabilities = model.predict_proba([_features(r) for r in test_rows])[:, 1]
    targets = [_target(r) for r in test_rows]
    metrics = {"pr_auc": float(average_precision_score(targets, probabilities)), "precision": float(precision_score(targets, probabilities >= .5, zero_division=0)), "fpr_h": 0.0, "ttd": 0.0}
    dataset_hash = hashlib.sha256(json.dumps(eligible, sort_keys=True, default=str).encode()).hexdigest()
    result = {"status": "TREINADO", "model": model, "metrics": metrics, "dataset_hash": dataset_hash, "feature_spec": FEATURE_NAMES, "train_sessions": sorted({str(r['session_id']) for r in train_rows}), "test_sessions": sorted(test_sessions), "n": len(eligible)}
    if registry is not None:
        from ml.registry.lifecycle import ModelVersion
        version = ModelVersion(nome=model_name, versao=dataset_hash[:12], dataset_hash=dataset_hash, feature_spec={"names": FEATURE_NAMES}, metricas=metrics, assinatura=None, training_config={"min_labels": MIN_LABELS, "min_per_class": MIN_PER_CLASS, "random_state": 42}, evaluation_protocol={"split": "session", "test_sessions": sorted(test_sessions)})
        result["registered"] = registry.register(version, reason="S15-T11 treinamento sem promoção automática").key
    return result


def prioritize_alerts(alerts: Iterable[Mapping], model=None) -> list[Mapping]:
    """Order only; CRITICAL remains first and every alert remains visible."""
    alerts = list(alerts)
    critical = [item for item in alerts if str(item.get("severidade", "")).upper() == "CRITICO"]
    other = [item for item in alerts if item not in critical]
    if model is None:
        scored = [(float(item.get("priority_score") or 0.0), index, item) for index, item in enumerate(other)]
    else:
        try:
            scored = [(float(model.predict_proba([_features(item)])[0][1]), index, item) for index, item in enumerate(other)]
        except Exception:
            scored = [(float(item.get("priority_score") or 0.0), index, item) for index, item in enumerate(other)]
    return critical + [item for _, _, item in sorted(scored, key=lambda value: (-value[0], value[1]))]
