import pytest

from connectivity.custody import (
    CustodyState,
    InvalidCustodyTransition,
    custody_ack,
    final_ack,
    transition,
    validate_ack,
)


def message():
    return {"device_id": "node-1", "message_id": "msg-1", "sequence_number": 7,
            "schema_version": "1.2", "temperatura": 81.5}


def test_custody_does_not_skip_final_ack():
    state = transition(CustodyState.CREATED, CustodyState.PENDING_TRANSFER)
    state = transition(state, CustodyState.TRANSFERRING)
    state = transition(state, CustodyState.CUSTODY_ACCEPTED)
    assert state == CustodyState.CUSTODY_ACCEPTED
    with pytest.raises(InvalidCustodyTransition):
        transition(state, CustodyState.DELIVERED)


def test_ack_kinds_are_distinct_and_correspond_to_message():
    msg = message()
    custody = custody_ack(msg, "mule-1").as_dict()
    final = final_ack(msg).as_dict()
    assert custody["ack_kind"] == "custody"
    assert final["ack_kind"] == "final"
    assert validate_ack(custody, msg, kind="custody")
    assert validate_ack(final, msg, kind="final")
    assert not validate_ack({**final, "message_id": "other"}, msg, kind="final")


def test_ack_detects_payload_tampering():
    msg = message()
    ack = final_ack(msg).as_dict()
    altered = {**msg, "temperatura": 10}
    assert not validate_ack(ack, altered, kind="final")
