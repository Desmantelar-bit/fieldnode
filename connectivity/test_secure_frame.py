import pytest

from connectivity.secure_frame import ReplayGuard, ReplayRejected, decode, encode

SECRET = b"test-only-radio-secret-32-bytes!!"


def test_round_trip_and_bit_tampering():
    frame = encode(secret=SECRET, device_idx=7, sequence=1, payload=b"telemetry")
    assert decode(frame, secret=SECRET).payload == b"telemetry"
    for position in (0, 20, -1):
        altered = bytearray(frame)
        altered[position] ^= 1
        with pytest.raises(ValueError):
            decode(bytes(altered), secret=SECRET)


def test_wrong_key_and_replay_are_rejected():
    frame = encode(secret=SECRET, device_idx=7, sequence=2, payload=b"x")
    with pytest.raises(ValueError):
        decode(frame, secret=b"another-secret-which-is-long-enough")
    guard = ReplayGuard()
    assert guard.accept(frame, secret=SECRET).payload == b"x"
    with pytest.raises(ReplayRejected):
        guard.accept(frame, secret=SECRET)


def test_failure_callback_has_no_secret():
    seen = []
    frame = encode(secret=SECRET, device_idx=7, sequence=3, payload=b"x")
    altered = frame[:-1] + bytes([frame[-1] ^ 1])
    with pytest.raises(ValueError):
        decode(altered, secret=SECRET, on_failure=lambda context, detail: seen.append((context, detail)))
    assert seen == [("RADIO_AUTH", {"reason": "InvalidFrame"})]
