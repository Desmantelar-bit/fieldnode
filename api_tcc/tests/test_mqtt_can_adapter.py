from django.test import SimpleTestCase

from api_tcc.services.mqtt_can_adapter import (
    ExternalCanPayloadError,
    adapt_external_can_payload,
)


class ExternalCanPayloadAdapterTests(SimpleTestCase):
    def test_maps_explicit_external_fields_without_inventing_identity(self):
        payload = {
            "id": "can-001",
            "vibracao_g": 0.42,
            "motor": {"rpm": 1240.0},
            "temperaturas": {"liquido_c": 90.0},
        }

        adapted = adapt_external_can_payload(payload, "esp32-gateway-01")

        self.assertEqual(adapted["device_id"], "esp32-gateway-01")
        self.assertEqual(adapted["maquina_id"], "esp32-gateway-01")
        self.assertEqual(adapted["message_id"], "can-001")
        self.assertEqual(adapted["schema_version"], "1.2")
        self.assertEqual(adapted["temperatura"], 90.0)
        self.assertEqual(adapted["rpm"], 1240.0)
        self.assertEqual(adapted["vibracao"], 0.42)

    def test_rejects_external_payload_without_message_identity(self):
        payload = {
            "vibracao_g": 0.42,
            "motor": {"rpm": 1240.0},
            "temperaturas": {"liquido_c": 90.0},
        }

        with self.assertRaisesRegex(ExternalCanPayloadError, "message_id"):
            adapt_external_can_payload(payload, "esp32-gateway-01")

    def test_rejects_missing_vibration_instead_of_inference(self):
        payload = {
            "id": "can-001",
            "motor": {"rpm": 1240.0},
            "temperaturas": {"liquido_c": 90.0},
        }

        with self.assertRaisesRegex(ExternalCanPayloadError, "vibracao"):
            adapt_external_can_payload(payload, "esp32-gateway-01")

    def test_leaves_existing_contract_payload_unchanged(self):
        payload = {
            "maquina_id": "M-01",
            "device_id": "M-01",
            "message_id": "m-01",
            "temperatura": 80.0,
            "vibracao": 0.3,
        }

        self.assertIs(adapt_external_can_payload(payload, "M-01"), payload)
