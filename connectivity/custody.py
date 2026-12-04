"""Shared custody protocol for physical and mobile data mules.

The transport is deliberately outside this module. ESP-NOW, BLE and the
software mule use the same message identity, state transitions and ACK rules.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class CustodyState(StrEnum):
    CREATED = "CREATED"
    PENDING_TRANSFER = "PENDING_TRANSFER"
    TRANSFERRING = "TRANSFERRING"
    CUSTODY_ACCEPTED = "CUSTODY_ACCEPTED"
    IN_TRANSIT = "IN_TRANSIT"
    GATEWAY_RECEIVED = "GATEWAY_RECEIVED"
    GATEWAY_PERSISTED = "GATEWAY_PERSISTED"
    FINAL_ACK_PENDING = "FINAL_ACK_PENDING"
    FINAL_ACK_RETURNED = "FINAL_ACK_RETURNED"
    DELIVERED = "DELIVERED"
    RETRY_PENDING = "RETRY_PENDING"
    EXPIRED = "EXPIRED"
    FAILED = "FAILED"


_TRANSITIONS: dict[CustodyState, frozenset[CustodyState]] = {
    CustodyState.CREATED: frozenset({CustodyState.PENDING_TRANSFER, CustodyState.FAILED}),
    CustodyState.PENDING_TRANSFER: frozenset({CustodyState.TRANSFERRING, CustodyState.EXPIRED, CustodyState.FAILED}),
    CustodyState.TRANSFERRING: frozenset({CustodyState.CUSTODY_ACCEPTED, CustodyState.RETRY_PENDING, CustodyState.FAILED}),
    CustodyState.CUSTODY_ACCEPTED: frozenset({CustodyState.IN_TRANSIT, CustodyState.RETRY_PENDING, CustodyState.FAILED}),
    CustodyState.IN_TRANSIT: frozenset({CustodyState.GATEWAY_RECEIVED, CustodyState.RETRY_PENDING, CustodyState.FAILED}),
    CustodyState.GATEWAY_RECEIVED: frozenset({CustodyState.GATEWAY_PERSISTED, CustodyState.RETRY_PENDING, CustodyState.FAILED}),
    CustodyState.GATEWAY_PERSISTED: frozenset({CustodyState.FINAL_ACK_PENDING}),
    CustodyState.FINAL_ACK_PENDING: frozenset({CustodyState.FINAL_ACK_RETURNED, CustodyState.RETRY_PENDING}),
    CustodyState.FINAL_ACK_RETURNED: frozenset({CustodyState.DELIVERED}),
    CustodyState.RETRY_PENDING: frozenset({CustodyState.TRANSFERRING, CustodyState.IN_TRANSIT, CustodyState.FAILED, CustodyState.EXPIRED}),
    CustodyState.FINAL_ACK_RETURNED: frozenset({CustodyState.DELIVERED}),
    CustodyState.DELIVERED: frozenset(),
    CustodyState.EXPIRED: frozenset(),
    CustodyState.FAILED: frozenset({CustodyState.RETRY_PENDING}),
}


class InvalidCustodyTransition(ValueError):
    """Raised when a message tries to skip a custody guarantee."""


def transition(current: CustodyState | str, target: CustodyState | str) -> CustodyState:
    current_state = CustodyState(current)
    target_state = CustodyState(target)
    if target_state not in _TRANSITIONS[current_state]:
        raise InvalidCustodyTransition(f"transição proibida: {current_state} -> {target_state}")
    return target_state


def canonical_payload(payload: dict[str, Any]) -> str:
    """Canonical form shared with the existing Django ingestion service."""
    value = dict(payload)
    if value.get("message_id"):
        value.pop("id", None)
    value.pop("via", None)
    return json.dumps(value, sort_keys=True, default=str)


def payload_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_payload(payload).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CustodyAck:
    message_id: str
    device_id: str
    payload_hash: str
    sequence_number: int
    status: str
    kind: str
    mule_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "message_id": self.message_id,
            "device_id": self.device_id,
            "payload_hash": self.payload_hash,
            "sequence_number": self.sequence_number,
            "status": self.status,
            "ack_kind": self.kind,
            "mule_id": self.mule_id,
        }


def validate_ack(ack: dict[str, Any], message: dict[str, Any], *, kind: str) -> bool:
    """Validate correspondence; custody ACK never counts as final delivery."""
    expected = {
        "message_id": message.get("message_id"),
        "device_id": message.get("device_id"),
        "payload_hash": message.get("payload_hash") or payload_hash(message),
        "sequence_number": message.get("sequence_number"),
        "status": "acked",
        "ack_kind": kind,
    }
    return all(ack.get(field) == value for field, value in expected.items())


def custody_ack(message: dict[str, Any], mule_id: str) -> CustodyAck:
    return CustodyAck(
        message_id=str(message["message_id"]), device_id=str(message["device_id"]),
        payload_hash=str(message.get("payload_hash") or payload_hash(message)),
        sequence_number=int(message["sequence_number"]), status="acked",
        kind="custody", mule_id=mule_id,
    )


def final_ack(message: dict[str, Any]) -> CustodyAck:
    return CustodyAck(
        message_id=str(message["message_id"]), device_id=str(message["device_id"]),
        payload_hash=str(message.get("payload_hash") or payload_hash(message)),
        sequence_number=int(message["sequence_number"]), status="acked", kind="final",
    )
