"""Provider de relay de um salto com custódia explícita.

O provider recebe uma mensagem autenticada pela origem, persiste a cópia antes
do ACK de custódia e só remove a pendência após ACK válido do gateway.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from typing import Any


MAX_HOPS = 1
RETRYABLE_STATUSES = {"aguardando_gateway", "falha_recuperavel"}


class RelayContractError(ValueError):
    pass


def validate_relay_message(message: Mapping[str, Any], relay_id: str) -> None:
    required = ("message_id", "device_id", "origin_device_id", "payload_hash", "schema_version")
    missing = [field for field in required if not message.get(field)]
    if missing:
        raise RelayContractError(f"campos obrigatórios ausentes: {', '.join(missing)}")
    if message.get("device_id") != message.get("origin_device_id"):
        raise RelayContractError("device_id deve preservar origin_device_id")
    hop_count = int(message.get("hop_count", 0))
    via = message.get("via", [])
    if not isinstance(via, list) or hop_count != len(via):
        raise RelayContractError("hop_count e via incompatíveis")
    if hop_count >= MAX_HOPS or relay_id in {str(item.get("node")) for item in via if isinstance(item, dict)}:
        raise RelayContractError("mensagem excede o limite de um salto ou já passou por este relay")


@dataclass(frozen=True)
class CustodyRecord:
    message_id: str
    origin_device_id: str
    relay_id: str
    destination_device_id: str
    hop_count: int
    status: str
    attempts: int = 0
    last_error: str | None = None


class RelayProvider:
    name = "relay"

    def __init__(self, relay_id: str, store: Any, sender: Callable[[dict[str, Any]], Mapping[str, Any]], *, max_attempts: int = 5) -> None:
        if not relay_id:
            raise ValueError("relay_id obrigatório")
        if max_attempts < 1:
            raise ValueError("max_attempts deve ser positivo")
        self.relay_id, self.store, self.sender, self.max_attempts = relay_id, store, sender, max_attempts

    def available(self) -> bool:
        return True

    def max_payload_bytes(self) -> int:
        return 512 * 1024

    def cost_per_msg(self) -> float:
        return 0.0

    def receive(self, message: Mapping[str, Any]) -> dict[str, Any]:
        validate_relay_message(message, self.relay_id)
        existing = self.store.get(message["message_id"])
        if existing is not None:
            return {"status": "custodia_confirmada", "duplicate": True, "message_id": message["message_id"]}
        # A via é metadado de transporte. A cópia custodiada permanece igual à
        # mensagem original para que o payload_hash continue verificável.
        self.store.persist(dict(message), self.relay_id)
        return {"status": "custodia_confirmada", "message_id": message["message_id"]}

    def forward_pending(self) -> list[dict[str, Any]]:
        results = []
        for record in self.store.pending():
            if int(record.get("attempts", 0)) >= self.max_attempts:
                self.store.fail(record["message_id"], "MAX_ATTEMPTS atingido")
                results.append({"message_id": record["message_id"], "status": "falha_definitiva"})
                continue
            self.store.mark_sending(record["message_id"])
            try:
                outbound = dict(record["message"])
                outbound["hop_count"] = 1
                outbound["via"] = [
                    *list(outbound.get("via", [])),
                    {"node": self.relay_id, "t": datetime.now(timezone.utc).isoformat()},
                ]
                ack = dict(self.sender(outbound))
            except Exception as exc:  # transporte indisponível não destrói a custódia
                self.store.retry(record["message_id"], type(exc).__name__)
                results.append({"message_id": record["message_id"], "status": "falha_recuperavel"})
                continue
            if (ack.get("message_id") == record["message_id"] and
                    ack.get("payload_hash") == record["message"]["payload_hash"] and
                    ack.get("status") in {"acked", "duplicate"}):
                self.store.deliver(record["message_id"], ack)
                results.append({"message_id": record["message_id"], "status": "entregue"})
            else:
                self.store.retry(record["message_id"], "ACK ausente ou incompatível")
                results.append({"message_id": record["message_id"], "status": "falha_recuperavel"})
        return results


class MuleBufferStore:
    """Adapter fino para reutilizar o SQLite do Data Mule existente."""

    def __init__(self, mule_buffer: Any) -> None:
        self.buffer = mule_buffer

    def get(self, message_id: str) -> Any:
        return self.buffer.connection.execute(
            "SELECT * FROM mule_buffer WHERE message_id = ?", (message_id,)
        ).fetchone()

    def persist(self, message: dict[str, Any], relay_id: str) -> None:
        payload = json.dumps(message, sort_keys=True)
        row = {
            "device_id": message["origin_device_id"],
            "message_id": message["message_id"],
            "sequence_number": int(message.get("sequence_number", 0)),
            "payload": payload,
            "payload_hash": message["payload_hash"],
            "priority_class": message.get("priority_class", "C"),
        }
        self.buffer.collect([row])

    def pending(self) -> list[dict[str, Any]]:
        return [
            {"message_id": row["message_id"], "message": json.loads(row["payload"]),
             "attempts": row["attempts"]}
            for row in self.buffer.pending()
        ]

    def mark_sending(self, message_id: str) -> None:
        row = self.get(message_id)
        if row is not None:
            self.buffer.mark_sending(int(row["id"]))

    def retry(self, message_id: str, reason: str) -> None:
        row = self.get(message_id)
        if row is not None:
            self.buffer.mark_retryable(int(row["id"]), reason)

    def fail(self, message_id: str, reason: str) -> None:
        row = self.get(message_id)
        if row is not None:
            self.buffer.mark_error(int(row["id"]), reason)

    def deliver(self, message_id: str, ack: Mapping[str, Any]) -> None:
        row = self.get(message_id)
        if row is not None:
            self.buffer.mark_synced(row)
