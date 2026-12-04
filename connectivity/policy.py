from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from scripts.generate_connectivity_policy import validate

POLICY_PATH = Path(__file__).resolve().parents[1] / "contracts" / "connectivity.v1.json"


def load_policy(value: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a copy so a test/configuration cannot mutate the global policy."""
    if value is None:
        try:
            selected = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("contrato de conectividade ausente ou inválido") from exc
    else:
        selected = value
    validate(selected)
    return deepcopy(selected)
