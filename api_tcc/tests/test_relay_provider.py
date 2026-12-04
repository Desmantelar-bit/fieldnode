from django.test import SimpleTestCase

from connectivity.providers.relay import RelayContractError, RelayProvider


class Store:
    def __init__(self):
        self.rows = {}

    def get(self, message_id):
        return self.rows.get(message_id)

    def persist(self, message, relay_id):
        self.rows[message["message_id"]] = {"message": message, "attempts": 0, "status": "custodia_confirmada"}

    def pending(self):
        return [dict(row, message_id=key) for key, row in self.rows.items() if row["status"] in {"custodia_confirmada", "falha_recuperavel"}]

    def mark_sending(self, message_id):
        self.rows[message_id]["status"] = "encaminhamento_iniciado"
        self.rows[message_id]["attempts"] += 1

    def retry(self, message_id, reason):
        self.rows[message_id]["status"] = "falha_recuperavel"
        self.rows[message_id]["last_error"] = reason

    def fail(self, message_id, reason):
        self.rows[message_id]["status"] = "falha_definitiva"
        self.rows[message_id]["last_error"] = reason

    def deliver(self, message_id, ack):
        self.rows[message_id]["status"] = "entregue"
        self.rows[message_id]["ack"] = ack


def message():
    return {
        "message_id": "m-1", "device_id": "machine-1", "origin_device_id": "machine-1",
        "destination_device_id": "gateway-1", "payload_hash": "a" * 64,
        "schema_version": "1.0", "payload": {"temperatura": 70}, "hop_count": 0, "via": [],
    }


class RelayProviderTests(SimpleTestCase):
    def test_ack_de_custodia_so_depois_da_persistencia_e_reenvio_idempotente(self):
        store = Store()
        provider = RelayProvider("relay-1", store, lambda payload: {
            "status": "acked", "message_id": payload["message_id"], "payload_hash": payload["payload_hash"]
        })
        self.assertEqual(provider.receive(message())["status"], "custodia_confirmada")
        self.assertTrue(provider.receive(message())["duplicate"])
        self.assertEqual(provider.forward_pending()[0]["status"], "entregue")

    def test_gateway_indisponivel_preserva_custodia(self):
        store = Store()
        provider = RelayProvider("relay-1", store, lambda _: (_ for _ in ()).throw(ConnectionError()))
        provider.receive(message())
        self.assertEqual(provider.forward_pending()[0]["status"], "falha_recuperavel")
        self.assertEqual(store.rows["m-1"]["status"], "falha_recuperavel")

    def test_limite_de_um_salto_e_proprio_relay(self):
        store = Store()
        provider = RelayProvider("relay-1", store, lambda _: {})
        for bad in ({**message(), "hop_count": 1, "via": [{"node": "outro"}]},
                    {**message(), "via": [{"node": "relay-1"}], "hop_count": 1}):
            with self.assertRaises(RelayContractError):
                provider.receive(bad)
