"""Adapter for the external CAN-to-MQTT payload shape.

The adapter only maps fields that are explicitly present in the external
payload. It never invents vibration, identity, or message idempotency data.
"""


class ExternalCanPayloadError(ValueError):
    """Raised when the external payload cannot satisfy the telemetry contract."""


def adapt_external_can_payload(payload: dict, topic_device: str) -> dict:
    """Map the nested CAN gateway payload to the FieldNode telemetry contract.

    ``topic_device`` is trusted only after the MQTT listener has authenticated
    the scoped topic and active device credential. The adapter deliberately
    rejects payloads without an explicit message identity or vibration value.
    """
    if not isinstance(payload, dict):
        raise ExternalCanPayloadError("payload CAN deve ser um objeto JSON")

    has_external_shape = any(
        key in payload for key in ("motor", "temperaturas", "carga_acel", "hidraulico")
    )
    if not has_external_shape:
        return payload

    device_id = str(topic_device or "").strip()
    if not device_id:
        raise ExternalCanPayloadError("device_id do tópico não pode ser vazio")

    message_id = str(payload.get("message_id") or payload.get("id") or "").strip()
    if not message_id:
        raise ExternalCanPayloadError(
            "payload CAN precisa de message_id ou id para reenvio idempotente"
        )

    vibration = payload.get("vibracao")
    if vibration is None:
        vibration = payload.get("vibracao_g")
    if vibration is None:
        raise ExternalCanPayloadError(
            "payload CAN não informa vibracao; não é permitido inferir esse valor"
        )

    temperatures = payload.get("temperaturas") or {}
    motor = payload.get("motor") or {}
    normalized = dict(payload)
    normalized.update(
        {
            "schema_version": payload.get("schema_version") or "1.2",
            "device_id": payload.get("device_id") or device_id,
            "maquina_id": payload.get("maquina_id") or device_id,
            "message_id": message_id,
            "vibracao": vibration,
        }
    )
    if normalized.get("temperatura") is None:
        normalized["temperatura"] = temperatures.get("liquido_c")
    if normalized.get("rpm") is None:
        normalized["rpm"] = motor.get("rpm")
    if normalized.get("temperatura") is None:
        raise ExternalCanPayloadError(
            "payload CAN não informa temperatura.liquido_c nem temperatura"
        )
    return normalized
