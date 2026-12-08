"""Contratos e validações para campanhas de dados experimentais.

O módulo é deliberadamente independente do Django. Ele valida metadados, origem,
intervalos e integridade sem promover dados simulados a dados físicos.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

SOURCE_TYPES = {"SYNTHETIC", "PUBLIC", "SIMULATED", "BENCH", "REAL_ENGINE", "REAL_MACHINE"}
DATASET_TYPES = SOURCE_TYPES
REGIMES = {"marcha_lenta", "carga_baixa", "carga_media", "carga_alta", "partida", "desligamento", "transicao", "desconhecido"}
LABEL_TYPES = {"normal", "anomalia_observada", "anomalia_provocada", "sensor_desconectado", "sensor_travado", "condicao_desconhecida", "nao_rotulado"}
REQUIRED_SESSION_FIELDS = {"session_id", "machine_id", "source_type", "dataset_type", "start_at", "end_at", "timezone", "sensors", "sampling_rates", "regimes", "labels", "environment", "reviewers", "collection_notes", "hash_algorithm", "hash_data", "collection_status", "validation_status"}


class CampaignValidationError(ValueError):
    """Erro agregado de contrato da campanha."""


def promote_dataset(source_type: str, target_type: str) -> str:
    """Impede que a classificação de origem seja alterada por atalho."""
    if source_type not in SOURCE_TYPES or target_type not in SOURCE_TYPES:
        raise CampaignValidationError("origem fora do vocabulário")
    if source_type != target_type:
        raise CampaignValidationError("promoção de origem exige nova evidência e atualização manual auditada")
    return target_type


def parse_timestamp(value: Any) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise CampaignValidationError("timestamp obrigatório")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CampaignValidationError(f"timestamp inválido: {value!r}") from exc
    if parsed.tzinfo is None:
        raise CampaignValidationError(f"timestamp sem timezone: {value!r}")
    return parsed


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _intervals(items: list[dict[str, Any]], kind: str) -> list[tuple[datetime, datetime, dict[str, Any]]]:
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise CampaignValidationError(f"{kind}: intervalo precisa ser objeto")
        start = parse_timestamp(item.get("start_at", item.get("t0")))
        end = parse_timestamp(item.get("end_at", item.get("t1")))
        if end <= start:
            raise CampaignValidationError(f"{kind}: intervalo invertido ou vazio")
        result.append((start, end, item))
    return sorted(result, key=lambda value: value[0])


def _validate_non_overlapping(items: list[dict[str, Any]], kind: str) -> None:
    intervals = _intervals(items, kind)
    for previous, current in zip(intervals, intervals[1:]):
        if current[0] < previous[1]:
            raise CampaignValidationError(f"{kind}: intervalos sobrepostos")


def validate_manifest(manifest: dict[str, Any], root: Path | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        raise CampaignValidationError("manifesto precisa ser um objeto JSON")
    if manifest.get("schema_version") != "campaign.v1":
        errors.append("schema_version deve ser campaign.v1")
    sessions = manifest.get("sessions")
    if not isinstance(sessions, list):
        errors.append("sessions deve ser uma lista")
        return errors
    seen: set[str] = set()
    for index, session in enumerate(sessions):
        prefix = f"sessions[{index}]"
        if not isinstance(session, dict):
            errors.append(f"{prefix}: precisa ser objeto")
            continue
        missing = REQUIRED_SESSION_FIELDS - session.keys()
        errors.extend(f"{prefix}: campo ausente: {field}" for field in sorted(missing))
        session_id = session.get("session_id")
        if session_id in seen:
            errors.append(f"{prefix}: session_id duplicado: {session_id}")
        seen.add(session_id)
        if session.get("source_type") not in SOURCE_TYPES or session.get("dataset_type") not in DATASET_TYPES:
            errors.append(f"{prefix}: origem/dataset_type fora do vocabulário")
        elif session["source_type"] != session["dataset_type"]:
            errors.append(f"{prefix}: source_type e dataset_type precisam coincidir")
        try:
            start, end = parse_timestamp(session.get("start_at")), parse_timestamp(session.get("end_at"))
            if end <= start:
                errors.append(f"{prefix}: end_at deve ser posterior a start_at")
        except CampaignValidationError as exc:
            errors.append(f"{prefix}: {exc}")
        for field in ("sensors", "regimes", "labels", "reviewers"):
            if not isinstance(session.get(field), list):
                errors.append(f"{prefix}: {field} deve ser lista")
        if not isinstance(session.get("sampling_rates"), (dict, list)):
            errors.append(f"{prefix}: sampling_rates deve ser objeto ou lista")
        try:
            regimes = _intervals(session.get("regimes", []), f"{prefix}.regimes")
            _validate_non_overlapping(session.get("regimes", []), f"{prefix}.regimes")
            if any(item.get("regime") not in REGIMES for _, _, item in regimes):
                errors.append(f"{prefix}.regimes: regime fora do vocabulário")
            labels = _intervals(session.get("labels", []), f"{prefix}.labels")
            _validate_non_overlapping(session.get("labels", []), f"{prefix}.labels")
            if any(item.get("type", item.get("tipo")) not in LABEL_TYPES for _, _, item in labels):
                errors.append(f"{prefix}.labels: tipo fora do vocabulário")
            for _, _, label in labels:
                if not label.get("origin") and not label.get("origem"):
                    errors.append(f"{prefix}.labels: rótulo sem origem")
            if regimes and (regimes[0][0] < start or regimes[-1][1] > end):
                errors.append(f"{prefix}.regimes: intervalo fora da sessão")
            if labels and (labels[0][0] < start or labels[-1][1] > end):
                errors.append(f"{prefix}.labels: intervalo fora da sessão")
        except (CampaignValidationError, UnboundLocalError) as exc:
            errors.append(f"{prefix}: {exc}")
        if session.get("hash_algorithm") not in ("SHA-256", "sha256"):
            errors.append(f"{prefix}: hash_algorithm deve ser SHA-256")
        if session.get("hash_data") and (not isinstance(session["hash_data"], str) or len(session["hash_data"].replace("sha256:", "")) != 64):
            errors.append(f"{prefix}: hash_data deve conter SHA-256 hexadecimal")
        if root and session.get("raw_data_path"):
            raw = root / session["raw_data_path"]
            if not raw.is_file():
                errors.append(f"{prefix}: arquivo bruto ausente: {session['raw_data_path']}")
    return errors


def verify_hashes(manifest: dict[str, Any], root: Path) -> dict[str, Any]:
    results = []
    for session in manifest.get("sessions", []):
        path_value = session.get("raw_data_path")
        if not path_value:
            results.append({"session_id": session.get("session_id"), "status": "NOT_APPLICABLE", "reason": "raw_data_path ausente"})
            continue
        path = root / path_value
        expected = str(session.get("hash_data", "")).removeprefix("sha256:")
        if not path.is_file():
            results.append({"session_id": session.get("session_id"), "status": "MISSING", "path": str(path)})
            continue
        observed = sha256_file(path)
        results.append({"session_id": session.get("session_id"), "status": "MATCH" if expected == observed else "MISMATCH", "expected": expected, "observed": observed, "path": str(path)})
    return {"algorithm": "SHA-256", "results": results, "ok": all(item["status"] in {"MATCH", "NOT_APPLICABLE"} for item in results)}


def _read_rows(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".parquet":
        try:
            import pandas as pd
            return pd.read_parquet(path).to_dict("records")
        except ImportError as exc:
            raise CampaignValidationError("Parquet exige pandas e um engine instalado, como pyarrow") from exc
    with path.open(newline="", encoding="utf-8") as handle:
        if path.suffix.lower() == ".jsonl":
            return [json.loads(line) for line in handle if line.strip()]
        return list(csv.DictReader(handle))


def quality_report(manifest: dict[str, Any], root: Path) -> dict[str, Any]:
    reports = []
    for session in manifest.get("sessions", []):
        path_value = session.get("raw_data_path")
        if not path_value or not (root / path_value).is_file():
            reports.append({"session_id": session.get("session_id"), "status": "NOT_VERIFIED", "samples": 0})
            continue
        rows = _read_rows(root / path_value)
        timestamps = []
        invalid = duplicates = 0
        for row in rows:
            value = row.get("event_time") or row.get("timestamp")
            try:
                timestamps.append(parse_timestamp(value))
            except CampaignValidationError:
                invalid += 1
        seen = set()
        for stamp in timestamps:
            duplicates += stamp in seen
            seen.add(stamp)
        timestamps.sort()
        gaps = [(b - a).total_seconds() for a, b in zip(timestamps, timestamps[1:]) if (b - a).total_seconds() > 0]
        duration = (timestamps[-1] - timestamps[0]).total_seconds() if len(timestamps) > 1 else 0.0
        observed_hz = (len(timestamps) - 1) / duration if duration > 0 else 0.0
        reports.append({"session_id": session.get("session_id"), "status": "CHECKED", "samples": len(rows), "duration_seconds": duration, "observed_frequency_hz": observed_hz, "invalid_timestamps": invalid, "duplicate_timestamps": duplicates, "max_gap_seconds": max(gaps, default=0.0), "labeled_intervals": len(session.get("labels", [])), "unlabeled_intervals": sum(1 for label in session.get("labels", []) if label.get("type", label.get("tipo")) == "nao_rotulado")})
    return {"schema_version": "campaign-quality.v1", "sessions": reports, "source_class_counts": {source: sum(1 for item in manifest.get("sessions", []) if item.get("dataset_type") == source) for source in sorted(SOURCE_TYPES)}}


def _main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--hash-check", action="store_true")
    parser.add_argument("--quality", action="store_true")
    args = parser.parse_args()
    root = args.root or args.manifest.parent
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    errors = validate_manifest(manifest, root)
    output: dict[str, Any] = {"valid": not errors, "errors": errors}
    if args.hash_check:
        output["hashes"] = verify_hashes(manifest, root)
    if args.quality:
        output["quality"] = quality_report(manifest, root)
    print(json.dumps(output, indent=2, ensure_ascii=False, default=str))
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    _main()
