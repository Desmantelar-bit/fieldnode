from soak_report import analyze


def test_pending_is_not_loss_and_duplicate_is_counted():
    result = analyze({"soak_id": "synthetic", "physical_run": False}, [
        {"record_type": "message", "message_id": "m1", "sequence_number": 1, "status": "DELIVERED", "latency_ms": 20},
        {"record_type": "message", "message_id": "m1", "sequence_number": 1, "status": "PENDING"},
        {"record_type": "message", "message_id": "m2", "sequence_number": 3, "status": "UNRESOLVED"},
    ])
    assert result["confirmed_loss"] == 0
    assert result["unresolved"] == 1
    assert result["duplicate_count"] == 1
    assert result["sequence_gaps"] == [2]
    assert result["physical_14d_validated"] is False
