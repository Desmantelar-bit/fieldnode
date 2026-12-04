"""Validate and generate the firmware connectivity policy header."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contracts" / "connectivity.v1.json"
HEADER = ROOT / "firmware" / "include" / "connectivity_policy.h"
KNOWN = {"http", "mqtt", "lora", "relay", "ble", "sat", "sat_sim", "mule"}


def validate(policy: dict) -> None:
    if policy.get("schema_version") != "connectivity.v1":
        raise ValueError("schema_version de conectividade inválido")
    if not isinstance(policy.get("providers"), dict) or not isinstance(policy.get("classes"), dict):
        raise ValueError("providers/classes obrigatórios")
    if set(policy["classes"]) != {"A", "B", "C"}:
        raise ValueError("classes A, B e C são obrigatórias")
    for name, config in policy["providers"].items():
        if name not in KNOWN or not isinstance(config, dict):
            raise ValueError(f"provider inválido: {name}")
        limit = config.get("max_payload_bytes")
        if limit is not None and (not isinstance(limit, int) or limit <= 0):
            raise ValueError(f"limite de payload inválido: {name}")
    for cls, config in policy["classes"].items():
        order = config.get("order")
        if not isinstance(order, list) or not order or any(name not in KNOWN for name in order):
            raise ValueError(f"ordem inválida para classe {cls}")
        if len(order) != len(set(order)):
            raise ValueError(f"ordem duplicada para classe {cls}")
        budget = config.get("max_cost_day")
        if budget is not None and (not isinstance(budget, (int, float)) or budget < 0):
            raise ValueError(f"orçamento inválido para classe {cls}")
    retry = policy.get("retry", {})
    if retry.get("preserve_custody") is not True:
        raise ValueError("retry deve preservar custódia")


def render(policy: dict) -> str:
    lines = ["#pragma once", "", "// Gerado de contracts/connectivity.v1.json; não editar.",
             "namespace fieldnode::connectivity_policy {",
             f'constexpr const char* SCHEMA_VERSION = "{policy["schema_version"]}";',
             f'constexpr const char* POLICY_VERSION = "{policy["policy_version"]}";']
    for cls in ("A", "B", "C"):
        order = policy["classes"][cls]["order"]
        values = ", ".join(f'"{name}"' for name in order)
        lines.append(f"constexpr const char* {cls}_ORDER[] = {{{values}}};")
        lines.append(f"constexpr unsigned {cls}_ORDER_COUNT = {len(order)};")
        budget = policy["classes"][cls]["max_cost_day"]
        lines.append(f"constexpr float {cls}_MAX_COST_DAY = {float(budget):.6f}F;")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    policy = json.loads(CONTRACT.read_text(encoding="utf-8"))
    validate(policy)
    expected = render(policy)
    if args.check:
        return int(not HEADER.exists() or HEADER.read_text(encoding="utf-8") != expected)
    HEADER.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
