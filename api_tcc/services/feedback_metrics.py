"""Métricas auditáveis de feedback operacional.

O módulo aceita linhas já autorizadas pelo chamador. Ele não transforma
ausência de feedback em falso alarme e preserva a origem do rótulo.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Iterable, Mapping


VALID_LABELS = frozenset({"negativo", "positivo", "acao_associada_resolucao"})
ACTIONABLE_LABELS = frozenset({"positivo", "acao_associada_resolucao"})
SOURCE_RANK = {"telemetria": 1, "ambos": 2, "humano": 3}


@dataclass(frozen=True)
class FeedbackMetric:
    round_id: str
    period_start: str
    period_end: str
    false_alarm_per_hour: float | None
    actionable_percent: float | None
    valid_feedback: int
    observed_hours: float
    sufficient: bool
    label_source: dict[str, int]


def _value(row, key, default=None):
    if isinstance(row, Mapping):
        return row.get(key, default)
    return getattr(row, key, default)


def _as_dt(value):
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _dedupe(rows: Iterable[object]) -> list[object]:
    """Keep one label per alert, preferring the most reliable source.

    Conflicting labels are not silently averaged: the row is excluded and
    reported as a conflict. This function returns only eligible rows; callers
    can inspect ``conflicts`` through :func:`prepare_feedback`.
    """
    grouped: dict[str, list[object]] = defaultdict(list)
    for row in rows:
        label = _value(row, "label")
        if label in VALID_LABELS:
            grouped[str(_value(row, "alert_id", _value(row, "id")))].append(row)
    result = []
    for items in grouped.values():
        labels = {str(_value(item, "label")) for item in items}
        if len(labels) > 1:
            continue
        result.append(max(items, key=lambda item: SOURCE_RANK.get(str(_value(item, "source", "")), 0)))
    return result


def prepare_feedback(rows: Iterable[object]) -> dict[str, object]:
    raw = list(rows)
    deduped = _dedupe(raw)
    ids = {str(_value(row, "alert_id", _value(row, "id"))) for row in deduped}
    conflicts = len({str(_value(row, "alert_id", _value(row, "id"))) for row in raw}) - len(ids)
    return {"rows": deduped, "conflicts": max(0, conflicts), "raw_count": len(raw)}


def calculate_feedback_metric(rows: Iterable[object], *, round_id: str = "all", observed_hours: float = 0.0,
                              period_start: datetime | None = None, period_end: datetime | None = None,
                              min_feedback: int = 4) -> FeedbackMetric:
    prepared = prepare_feedback(rows)
    eligible = prepared["rows"]
    valid = len(eligible)
    false_alarms = sum(_value(row, "label") == "negativo" for row in eligible)
    actionable = sum(_value(row, "label") in ACTIONABLE_LABELS for row in eligible)
    hours = max(0.0, float(observed_hours))
    start = period_start or datetime.min
    end = period_end or start
    return FeedbackMetric(
        round_id=str(round_id), period_start=start.isoformat(), period_end=end.isoformat(),
        false_alarm_per_hour=(false_alarms / hours if hours > 0 else None),
        actionable_percent=(actionable / valid * 100 if valid else None),
        valid_feedback=valid, observed_hours=hours, sufficient=valid >= min_feedback,
        label_source={source: sum(_value(row, "source", "") == source for row in eligible)
                      for source in SOURCE_RANK},
    )


def build_feedback_curve(rows: Iterable[object], *, min_feedback: int = 4) -> list[dict]:
    """Return deterministic rounds, without filling missing rounds."""
    buckets: dict[str, list[object]] = defaultdict(list)
    for row in _dedupe(rows):
        when = _value(row, "timestamp", _value(row, "created_at"))
        if when is None:
            continue
        dt = _as_dt(when)
        round_id = str(_value(row, "round_id", dt.date().isoformat()))
        buckets[round_id].append(row)
    result = []
    for round_id in sorted(buckets):
        items = buckets[round_id]
        timestamps = [_as_dt(_value(item, "timestamp", _value(item, "created_at"))) for item in items]
        hours = max(0.0, float(_value(items[0], "observed_hours", 0.0)))
        if not hours and len(timestamps) > 1:
            hours = (max(timestamps) - min(timestamps)).total_seconds() / 3600
        metric = calculate_feedback_metric(items, round_id=round_id, observed_hours=hours,
                                           period_start=min(timestamps), period_end=max(timestamps),
                                           min_feedback=min_feedback)
        result.append(asdict(metric))
    return result


def queryset_rows(queryset) -> list[dict]:
    """Adapt authorized ``LabeledWindow`` rows to the pure metric contract."""
    return [{
        "id": str(item.id), "alert_id": str(item.decision_id), "label": item.label,
        "source": item.fonte_rotulo, "timestamp": item.janela_inicio,
        "observed_hours": max(0.0, (item.janela_fim - item.janela_inicio).total_seconds() / 3600),
        "session_id": str(item.decision_id), "features": item.features or {},
    } for item in queryset]
