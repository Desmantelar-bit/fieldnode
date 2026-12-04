"""Deterministic software fault scenarios for S14-T9.

These events exercise observers and reconciliation logic. They do not claim to
reproduce a physical radio, power source, sensor or gateway.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from typing import Iterable


@dataclass(frozen=True)
class FaultEvent:
    event_id: str
    scenario: str
    started_at: str
    duration_s: int
    component: str
    expected: str
    observed: str
    recovered: bool
    custody_impact: str


def build_fault_plan(start: datetime, scenarios: Iterable[str] | None = None) -> list[dict[str, object]]:
    names = list(scenarios or ("connection_loss", "broker_timeout", "delayed_ack", "duplicate_message", "storage_near_limit", "provider_switch"))
    result = []
    for index, name in enumerate(names, 1):
        at = start + timedelta(minutes=index * 10)
        result.append(asdict(FaultEvent(
            event_id=f"fault-{index:03d}", scenario=name, started_at=at.isoformat(),
            duration_s=30, component="software-simulator", expected="outbox preserved",
            observed="NOT_EXECUTED", recovered=False, custody_impact="NOT_OBSERVED",
        )))
    return result


if __name__ == "__main__":
    import json
    print(json.dumps(build_fault_plan(datetime.now(timezone.utc)), indent=2))
