from datetime import datetime, timezone

from soak_faults import build_fault_plan


def test_fault_plan_is_reproducible_and_does_not_fake_observation():
    plan = build_fault_plan(datetime(2026, 12, 4, tzinfo=timezone.utc), ["connection_loss", "delayed_ack"])
    assert [event["event_id"] for event in plan] == ["fault-001", "fault-002"]
    assert all(event["observed"] == "NOT_EXECUTED" for event in plan)
    assert plan[1]["started_at"] > plan[0]["started_at"]
