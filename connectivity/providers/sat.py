"""Provider satelital real via UART/AT.

Este adaptador conhece o contrato elétrico do modem, mas não contém credenciais,
preços ou comandos específicos de um fabricante. O driver concreto é injetado
para que a bancada possa testar o módulo escolhido sem contaminar o domínio.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Any, Protocol


class SatTransport(Protocol):
    def command(self, command: str, *, timeout: float) -> str: ...


class SatelliteProvider:
    name = "sat"
    budget_managed = True

    def __init__(self, transport: SatTransport | None, *, max_bytes: int,
                 cost_per_message: float | None, daily_budget: float | None,
                 command: str = "AT+SEND", timeout: float = 30.0, clock=None) -> None:
        if max_bytes <= 0:
            raise ValueError("max_bytes deve ser positivo")
        if cost_per_message is not None and cost_per_message < 0:
            raise ValueError("custo por mensagem não pode ser negativo")
        if daily_budget is not None and daily_budget < 0:
            raise ValueError("orçamento diário não pode ser negativo")
        self.transport = transport
        self._max_bytes = max_bytes
        self._cost = cost_per_message
        self._daily_budget = daily_budget
        self.command = command
        self.timeout = timeout
        self._clock = clock or date.today
        self._spent: dict[date, float] = {}

    def available(self) -> bool:
        return self.transport is not None

    def max_payload_bytes(self) -> int:
        return self._max_bytes

    def cost_per_msg(self) -> float | None:
        return self._cost

    def send(self, batch: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
        if self.transport is None:
            raise RuntimeError("modem satelital não configurado")
        acks = []
        today = self._clock()
        spent = self._spent.get(today, 0.0)
        for item in batch:
            if self._daily_budget is not None and self._cost is not None and spent + self._cost > self._daily_budget:
                acks.append({**{key: item.get(key) for key in (
                    "message_id", "device_id", "sequence_number", "payload_hash")},
                    "status": "budget_exceeded", "attempted": False, "charged": False})
                continue
            # O transporte específico deve serializar o quadro compacto. O
            # provider não inventa framing nem assume um fabricante.
            response = self.transport.command(
                f"{self.command}={item['message_id']}", timeout=self.timeout
            )
            ok = response.strip().upper().startswith(("OK", "+SEND:OK"))
            acks.append({**{key: item.get(key) for key in (
                "message_id", "device_id", "sequence_number", "payload_hash")},
                "status": "acked" if ok else "error", "attempted": True,
                "charged": ok, "error": None if ok else response[:160]})
            if ok and self._cost is not None:
                spent += self._cost
        self._spent[today] = spent
        return acks

