from connectivity.providers.sat import SatelliteProvider


class FakeTransport:
    def __init__(self, response="OK"):
        self.response = response
        self.calls = []

    def command(self, command, *, timeout):
        self.calls.append((command, timeout))
        return self.response


def message():
    return {"message_id": "m1", "device_id": "d1", "sequence_number": 4, "payload_hash": "h"}


def test_satellite_provider_is_explicitly_unavailable_without_modem():
    provider = SatelliteProvider(None, max_bytes=256, cost_per_message=None, daily_budget=None)
    assert provider.available() is False


def test_satellite_provider_preserves_message_identity_over_uart():
    transport = FakeTransport()
    provider = SatelliteProvider(transport, max_bytes=256, cost_per_message=None, daily_budget=None)
    ack = provider.send([message()])[0]
    assert ack["status"] == "acked"
    assert ack["message_id"] == "m1"
    assert transport.calls[0][0] == "AT+SEND=m1"


def test_satellite_provider_does_not_turn_failed_at_response_into_ack():
    provider = SatelliteProvider(FakeTransport("ERROR"), max_bytes=256, cost_per_message=None, daily_budget=None)
    assert provider.send([message()])[0]["status"] == "error"
