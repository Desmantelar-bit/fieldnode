"""Estado temporal local exposto pelo gateway, sem prometer precisao fisica."""

from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timezone

from django.conf import settings


_BOOT_ID = str(uuid.uuid4())
_BOOT_MONOTONIC = time.monotonic()
_ALLOWED_SOURCES = {"rtc", "gateway", "ntp", "unsynced"}


def temporal_status() -> dict:
    source = os.environ.get("FIELDNODE_TIME_SOURCE", "unsynced").strip().lower()
    if source not in _ALLOWED_SOURCES:
        source = "unsynced"
    return {
        "contract_version": "time.v1",
        "node_id": getattr(settings, "NODE_ID", "") or "cloud",
        "boot_id": _BOOT_ID,
        "reference_time": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "time_source": source,
        "uptime_ms": int((time.monotonic() - _BOOT_MONOTONIC) * 1000),
        "clock_skew_ms": None,
        "quality": "unsynced" if source == "unsynced" else "configured_source",
        "limitations": [
            "software endpoint; RTC e sincronizacao NTP dependem do host",
            "clock_skew_ms so e informado quando uma comparacao confiavel existir",
        ],
    }
