"""Reproducible S14-T9 report generator for structured soak exports.

Input files are JSONL or CSV.  The report keeps pending and unresolved
messages distinct from confirmed loss, and never claims a physical 14-day run.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from energy import EnergySample, MeasurementOrigin, SampleQuality, aggregate_energy


def _read_file(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        rows = []
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                rows.append({"record_type": "invalid", "_error": f"line {line_number}: {exc}"})
                continue
            rows.append(item if isinstance(item, dict) else {"record_type": "invalid", "_error": f"line {line_number}: not an object"})
        return rows
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def load_campaign(directory: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    metadata: dict[str, Any] = {}
    metadata_path = directory / "campaign.json"
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    for path in sorted(directory.iterdir()):
        if path.name == "campaign.json" or path.suffix.lower() not in {".csv", ".jsonl"}:
            continue
        rows.extend(_read_file(path))
    return metadata, rows


def _number(row: dict[str, Any], key: str) -> float | None:
    value = row.get(key)
    if value in (None, "", "null", "None"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    return statistics.quantiles(values, n=100, method="inclusive")[int(percentile) - 1] if len(values) > 1 else values[0]


def analyze(metadata: dict[str, Any], rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = list(rows)
    invalid = [r for r in rows if r.get("record_type") == "invalid"]
    messages = [r for r in rows if r.get("record_type", r.get("type")) in {"message", "telemetry"} or r.get("message_id")]
    latency = [v for r in rows if (v := _number(r, "latency_ms")) is not None and v >= 0]
    statuses = Counter(str(r.get("status", "UNKNOWN")).upper() for r in messages)
    ids = [str(r["message_id"]) for r in messages if r.get("message_id")]
    duplicate_ids = sum(count - 1 for count in Counter(ids).values() if count > 1)
    sequences = [int(r["sequence_number"]) for r in rows if str(r.get("sequence_number", "")).isdigit()]
    gaps = sorted(set(range(min(sequences), max(sequences) + 1)) - set(sequences)) if sequences else []
    energy_samples = []
    for r in rows:
        if r.get("record_type", r.get("type")) != "energy":
            continue
        try:
            energy_samples.append(EnergySample(
                state=str(r.get("state", "UNKNOWN")), duration_s=float(r.get("duration_s", 0)),
                voltage_v=_number(r, "voltage_v"), current_a=_number(r, "current_a"),
                origin=MeasurementOrigin(str(r.get("origin", "UNKNOWN")).upper()),
                quality=SampleQuality(str(r.get("quality", "VALID")).upper()), instrument=r.get("instrument"),
            ))
        except (ValueError, TypeError):
            invalid.append({"record_type": "invalid", "_error": "invalid energy record"})
    confirmed_lost = statuses.get("LOST", 0) + statuses.get("CONFIRMED_LOSS", 0)
    unresolved = statuses.get("UNRESOLVED", 0) + statuses.get("UNKNOWN", 0)
    return {
        "campaign": metadata,
        "record_count": len(rows), "invalid_record_count": len(invalid),
        "message_count": len(messages), "message_status": dict(statuses),
        "duplicate_count": duplicate_ids, "sequence_gaps": gaps,
        "latency_sample_count": len(latency), "latency_p50_ms": _percentile(latency, 50),
        "latency_p95_ms": _percentile(latency, 95), "latency_max_ms": max(latency) if latency else None,
        "confirmed_loss": confirmed_lost, "unresolved": unresolved,
        "energy": aggregate_energy(energy_samples),
        "physical_14d_validated": False,
        "classification": "VALIDADO EM SOFTWARE" if not metadata.get("physical_run") else "NÃO PROMOVIDO SEM EVIDÊNCIA ÍNTEGRA",
    }


def write_report(output: Path, analysis: dict[str, Any]) -> None:
    campaign = analysis["campaign"]
    lines = ["# Relatório de Soak 14D", "", "## Classificação", "",
             f"- Estado: **{analysis['classification']}**",
             "- Soak físico de 14 dias: **NÃO VALIDADO** (o script não cria evidência física).", "",
             "## Campanha", "", f"- soak_id: `{campaign.get('soak_id', 'UNSPECIFIED')}`",
             f"- período declarado: `{campaign.get('start_time', 'UNSPECIFIED')}` a `{campaign.get('end_time', 'UNSPECIFIED')}`",
             f"- registros lidos: {analysis['record_count']}", f"- registros inválidos: {analysis['invalid_record_count']}", "",
             "## Mensagens", "", f"- total: {analysis['message_count']}", f"- estados: `{json.dumps(analysis['message_status'], ensure_ascii=False, sort_keys=True)}`",
             f"- duplicatas lógicas observadas: {analysis['duplicate_count']}", f"- perdas confirmadas: {analysis['confirmed_loss']}",
             f"- não reconciliadas ou desconhecidas: {analysis['unresolved']}", f"- lacunas de sequência: `{analysis['sequence_gaps']}`", "",
             "## Latência", "", f"- amostras: {analysis['latency_sample_count']}", f"- p50 ms: {analysis['latency_p50_ms']}",
             f"- p95 ms: {analysis['latency_p95_ms']}", f"- máxima ms: {analysis['latency_max_ms']}",
             "- SLA: não inferido; sem meta efetiva do enlace, o critério permanece `UNVERIFIABLE_SLA`.", "",
             "## Energia", "", f"```json\n{json.dumps(analysis['energy'], ensure_ascii=False, indent=2)}\n```", "",
             "## Limitações", "", "Dados pendentes não foram classificados como perda. Valores ausentes não foram convertidos em zero. Outliers não foram removidos."]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_exports(directory: Path, rows: list[dict[str, Any]]) -> None:
    """Write derived CSVs only; input files are never rewritten."""
    groups = {
        "consolidated.csv": rows,
        "messages.csv": [r for r in rows if r.get("record_type", r.get("type")) in {"message", "telemetry"} or r.get("message_id")],
        "links.csv": [r for r in rows if r.get("record_type", r.get("type")) in {"link", "connectivity"}],
        "energy.csv": [r for r in rows if r.get("record_type", r.get("type")) == "energy"],
        "reboots.csv": [r for r in rows if r.get("record_type", r.get("type")) in {"reboot", "boot"}],
        "alarms.csv": [r for r in rows if r.get("record_type", r.get("type")) in {"alarm", "alert"}],
    }
    for filename, group in groups.items():
        path = directory / filename
        keys = sorted({key for row in group for key in row})
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=keys or ["record_type"])
            writer.writeheader()
            writer.writerows(group)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    metadata, rows = load_campaign(args.input)
    result = analyze(metadata, rows)
    output = args.output or args.input / "RELATORIO_SOAK_14D.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    write_exports(output.parent, rows)
    write_report(output, result)
    (output.parent / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
