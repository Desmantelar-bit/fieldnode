"""Diagnóstico assistido: ranking de hipóteses, nunca confirmação de defeito."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Mapping
import re
import yaml


@dataclass(frozen=True)
class Hypothesis:
    id: str
    nome: str
    score: float
    evidencias_favor: tuple[str, ...]
    evidencias_contra: tuple[str, ...]
    dados_faltantes: tuple[str, ...]
    verificacoes: tuple[str, ...]
    status: str = "hipótese - requer revisão profissional"


def carregar_regras(path: str | Path | None = None) -> list[dict[str, Any]]:
    file = Path(path or Path(__file__).resolve().parents[2] / "knowledge" / "falhas.yml")
    data = yaml.safe_load(file.read_text(encoding="utf-8")) or []
    if not isinstance(data, list):
        raise ValueError("falhas.yml deve conter uma lista")
    for rule in data:
        if not rule.get("id") or not rule.get("dados_necessarios"):
            raise ValueError("regra diagnóstica sem id ou dados_necessarios")
    return data


def _repeated(history: list[Mapping[str, Any]], field: str, minimum: int) -> bool:
    values = [row.get(field) for row in history if row.get(field) is not None]
    return len(values) >= minimum and len(set(map(str, values[-minimum:]))) == 1


def _matches(condition: str, reading: Mapping[str, Any], history: list[Mapping[str, Any]]) -> bool:
    repeated = re.fullmatch(r"valor_repetido\s*>=\s*(\d+)", condition)
    if repeated:
        return _repeated(history, "temperatura", int(repeated.group(1)))
    variation = re.fullmatch(r"variacao\s*>\s*([\d.]+)%", condition)
    if variation:
        values = [float(x.get("rpm")) for x in history if x.get("rpm") is not None]
        if len(values) < 2 or not values[-1]:
            return False
        return abs(values[-1] - values[-2]) / abs(values[-2]) * 100 > float(variation.group(1))
    match = re.fullmatch(r"([A-Za-z_][\w]*)\s*(==|>=|<=|>|<)\s*(-?[\d.]+)", condition)
    if not match or reading.get(match.group(1)) is None:
        return False
    value, target = float(reading[match.group(1)]), float(match.group(3))
    return {"==": value == target, ">=": value >= target, "<=": value <= target, ">": value > target, "<": value < target}[match.group(2)]


def diagnosticar(reading: Mapping[str, Any], *, history: list[Mapping[str, Any]] | None = None, dtcs: list[Mapping[str, Any]] | None = None, regime: str | None = None, rules: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    history = list(history or [])
    dtcs = list(dtcs or [])
    result: list[Hypothesis] = []
    for rule in rules or carregar_regras():
        compatible = not rule.get("regimes_compativeis") or (regime or reading.get("regime")) in rule["regimes_compativeis"]
        if not compatible:
            continue
        favorable, against = [], []
        for item in rule.get("sintomas", []) + rule.get("condicoes", []):
            if _matches(str(item.get("condicao", "")), reading, history):
                favorable.append(f"{item.get('campo')}: {item.get('condicao')}")
        for item in rule.get("contra", []) + rule.get("evidencias_contra", []):
            condition = item.get("condicao") if isinstance(item, dict) else ""
            if condition and _matches(str(condition), reading, history):
                against.append(f"{item.get('campo')}: {condition}")
        required = [str(x) for x in rule.get("dados_necessarios", [])]
        missing = [field for field in required if field not in reading and not (field == "historico" and history) and not (field == "dtc" and dtcs)]
        score = max(0.0, min(1.0, len(favorable) / max(1, len(rule.get("sintomas", [])) + len(rule.get("condicoes", []))) - 0.25 * len(against) - 0.1 * len(missing)))
        result.append(Hypothesis(str(rule["id"]), str(rule.get("nome", rule["id"])), round(score, 4), tuple(favorable), tuple(against), tuple(missing), tuple(rule.get("verificacoes", []))))
    return [asdict(item) for item in sorted(result, key=lambda item: (-item.score, item.id))]
