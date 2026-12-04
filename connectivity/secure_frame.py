"""Authenticated radio frame for S14-T12.

The provisioning secret is intentionally external to this module. The current
DeviceCredential stores hashes of ingestion credentials, which cannot recover a
radio key.
"""
from __future__ import annotations

import hmac
import struct
import threading
from dataclasses import dataclass
from typing import Callable

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

VERSION = 1
MAC_SIZE = 8
HEADER = struct.Struct("!BBHQ12s")
MAX_PAYLOAD = 1024


class SecureFrameError(ValueError):
    pass


class InvalidFrame(SecureFrameError):
    pass


class ReplayRejected(SecureFrameError):
    pass


@dataclass(frozen=True)
class SecureFrame:
    device_idx: int
    sequence: int
    key_version: int
    payload: bytes


def _keys(secret: bytes, device_idx: int, key_version: int) -> tuple[bytes, bytes]:
    if not isinstance(secret, bytes) or len(secret) < 16:
        raise SecureFrameError("provisioned secret is missing or too short")
    info = f"fieldnode-radio-v{VERSION}/device-{device_idx}/key-{key_version}".encode()
    root = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=info).derive(secret)
    return root[:16], root[16:]


def _nonce(device_idx: int, sequence: int, key_version: int) -> bytes:
    if not 0 <= device_idx <= 0xFFFF or not 0 <= key_version <= 0xFF or not 1 <= sequence <= 0xFFFFFFFFFFFFFFFF:
        raise SecureFrameError("frame fields out of range")
    return struct.pack("!HQBB", device_idx, sequence, key_version, VERSION)


def _crypt(key: bytes, nonce: bytes, payload: bytes) -> bytes:
    return Cipher(algorithms.AES(key), modes.CTR(nonce + b"\0\0\0\0")).encryptor().update(payload)


def encode(*, secret: bytes, device_idx: int, sequence: int, payload: bytes, key_version: int = 1) -> bytes:
    if not isinstance(payload, bytes) or len(payload) > MAX_PAYLOAD:
        raise SecureFrameError("payload missing or over limit")
    enc_key, mac_key = _keys(secret, device_idx, key_version)
    nonce = _nonce(device_idx, sequence, key_version)
    header = HEADER.pack(VERSION, key_version, device_idx, sequence, nonce)
    ciphertext = _crypt(enc_key, nonce, payload)
    tag = hmac.digest(mac_key, header + ciphertext, "sha256")[:MAC_SIZE]
    return header + ciphertext + tag


def decode(frame: bytes, *, secret: bytes, last_sequence: int = 0, on_failure: Callable[[str, dict], None] | None = None) -> SecureFrame:
    try:
        if not isinstance(frame, bytes) or len(frame) < HEADER.size + MAC_SIZE:
            raise InvalidFrame("truncated frame")
        version, key_version, device_idx, sequence, nonce = HEADER.unpack(frame[:HEADER.size])
        if version != VERSION or nonce != _nonce(device_idx, sequence, key_version):
            raise InvalidFrame("invalid version or nonce")
        if sequence <= last_sequence:
            raise ReplayRejected("repeated or retrograde sequence")
        ciphertext, supplied = frame[HEADER.size:-MAC_SIZE], frame[-MAC_SIZE:]
        _, mac_key = _keys(secret, device_idx, key_version)
        expected = hmac.digest(mac_key, frame[:HEADER.size] + ciphertext, "sha256")[:MAC_SIZE]
        if not hmac.compare_digest(supplied, expected):
            raise InvalidFrame("invalid MAC")
        enc_key, _ = _keys(secret, device_idx, key_version)
        return SecureFrame(device_idx, sequence, key_version, _crypt(enc_key, nonce, ciphertext))
    except SecureFrameError as exc:
        if on_failure:
            on_failure("RADIO_AUTH", {"reason": type(exc).__name__})
        raise


class ReplayGuard:
    """Process-local adapter for tests; production needs atomic persistence."""

    def __init__(self):
        self._last: dict[tuple[int, int], int] = {}
        self._lock = threading.Lock()

    def accept(self, frame: bytes, *, secret: bytes, on_failure=None) -> SecureFrame:
        if len(frame) < HEADER.size:
            return decode(frame, secret=secret, on_failure=on_failure)
        _, key_version, device_idx, _, _ = HEADER.unpack(frame[:HEADER.size])
        key = (device_idx, key_version)
        with self._lock:
            decoded = decode(frame, secret=secret, last_sequence=self._last.get(key, 0), on_failure=on_failure)
            self._last[key] = decoded.sequence
            return decoded
