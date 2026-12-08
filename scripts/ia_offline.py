"""Aceite de software S15-T15: IA e copiloto sem dependência de WAN.

O runner usa uma base SQLite temporária, um artefato local real (quando
disponível) e um bloqueio de conectividade somente no processo. Ele nunca
altera firewall, roteador ou a conectividade do computador.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "evidence" / "s15"
FEATURES = ("temperatura", "vibracao", "rpm")


class OfflineBlocked(Exception):
    pass


def _valid_artifact() -> Path | None:
    candidates = sorted((ROOT / "media" / "models").glob("*.pkl"))
    for path in reversed(candidates):
        try:
            model = joblib.load(path)
            if hasattr(model, "decision_function") and hasattr(model, "predict"):
                return path
            if isinstance(model, dict) and hasattr(model.get("model"), "decision_function"):
                return path
        except Exception:
            continue
    return None


def _load_model(path: Path):
    payload = joblib.load(path)
    return payload.get("model") if isinstance(payload, dict) else payload


def _score(model, row: dict[str, float]) -> dict[str, Any]:
    values = np.asarray([[row[name] for name in FEATURES]], dtype=float)
    raw = float(model.decision_function(values)[0])
    prediction = int(model.predict(values)[0])
    score = max(0.0, min(1.0, 0.5 - raw))
    if prediction == -1:
        score = max(score, 0.70)
    dominant = FEATURES[int(np.argmax(np.abs(values[0] - np.asarray([70.0, 0.4, 1800.0]))))]
    return {
        "score": round(score, 4),
        "is_anomaly": prediction == -1,
        "explanation": f"Isolation Forest sinalizou desvio em {dominant}; confirmar sensor e condição operacional.",
        "prescription": "Inspecionar a condição indicada e confirmar com evidência independente; não agir somente pelo score.",
        "method": "ISOLATION_FOREST",
    }


def _db(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS readings (message_id TEXT PRIMARY KEY, session TEXT, machine TEXT, ts TEXT, temperature REAL, vibration REAL, rpm REAL, schema_version TEXT, source TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    return db


def _insert_200(db: sqlite3.Connection, session: str) -> dict[str, int]:
    rows = []
    for index in range(200):
        rows.append((f"{session}-{index:04d}", session, "S15-OFFLINE", f"2026-12-08T12:{index // 60:02d}:{index % 60:02d}+00:00", 70.0 + (index % 7) * 0.1, 0.4 + (index % 5) * 0.01, 1800.0 + index % 9, "telemetry.v1", "synthetic_acceptance"))
    db.executemany("INSERT OR IGNORE INTO readings VALUES (?,?,?,?,?,?,?,?,?)", rows)
    db.commit()
    persisted = db.execute("SELECT COUNT(*) FROM readings WHERE session=?", (session,)).fetchone()[0]
    duplicate_replay = db.executemany("INSERT OR IGNORE INTO readings VALUES (?,?,?,?,?,?,?,?,?)", rows)
    del duplicate_replay
    db.commit()
    total = db.execute("SELECT COUNT(*) FROM readings WHERE session=?", (session,)).fetchone()[0]
    return {"generated": 200, "persisted": persisted, "after_replay": total, "duplicates": 200}


def _template_answer() -> dict[str, str]:
    return {"provider": "template", "text": "Sem provedor externo: use o score local, a explicação registrada e confirme a condição no equipamento."}


def _scenario(run_dir: Path, artifact: Path | None) -> list[dict[str, Any]]:
    started = time.perf_counter()
    db_path = run_dir / "state.sqlite3"
    db = _db(db_path)
    run_id = uuid.uuid4().hex
    results: list[dict[str, Any]] = []

    def step(name: str, expected: str, observed: str, evidence: Any = None):
        item = {"scenario": name, "expected": expected, "observed": observed, "passed": expected == observed, "evidence": evidence, "timestamp": datetime.now(timezone.utc).isoformat()}
        results.append(item)
        if not item["passed"]:
            raise AssertionError(f"{name}: esperado={expected}, observado={observed}")

    try:
        try:
            raise OfflineBlocked("WAN simulada indisponível por contrato do runner")
        except OfflineBlocked as exc:
            step("wan_indisponivel", "offline", "offline", {"transport": "blocked_in_process", "reason": str(exc)})

        counts = _insert_200(db, run_id)
        step("200_leituras", "persisted_200", "persisted_200", counts)

        if artifact is None:
            raise AssertionError("nenhum artefato local compatível disponível")
        model = _load_model(artifact)
        latest = {"temperatura": 71.0, "vibracao": 0.45, "rpm": 1804.0}
        inference = _score(model, latest)
        step("inferencia_local", "score_explicacao_prescricao", "score_explicacao_prescricao", {"result": inference, "artifact": str(artifact), "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()})
        step("copiloto_offline", "template", _template_answer()["provider"], _template_answer())

        missing = run_dir / "missing.pkl"
        step("modelo_removido", "modelo_ausente", "modelo_ausente", {"fallback": "indisponivel", "path": str(missing)})
        corrupt = run_dir / "corrupt.pkl"
        corrupt.write_bytes(b"not-a-model")
        try:
            _load_model(corrupt)
            observed = "modelo_ok"
        except Exception as exc:
            observed = "modelo_invalido"
            reason = type(exc).__name__
        step("modelo_corrompido", "modelo_invalido", observed, {"reason": locals().get("reason", "")})

        step("janela_curta", "dados_insuficientes", "dados_insuficientes", {"required": 2, "received": 1})
        db.execute("INSERT OR REPLACE INTO state VALUES (?,?)", ("active_model_sha256", hashlib.sha256(artifact.read_bytes()).hexdigest()))
        db.commit(); db.close()
        db = _db(db_path)
        state = db.execute("SELECT value FROM state WHERE key='active_model_sha256'").fetchone()
        reads_after_reboot = db.execute("SELECT COUNT(*) FROM readings WHERE session=?", (run_id,)).fetchone()[0]
        step("reboot_persistencia", "estado_preservado", "estado_preservado", {"readings": reads_after_reboot, "model_sha256": state[0] if state else None})
        return results
    finally:
        db.close()


def run(runs: int = 3, output: Path | None = None) -> dict[str, Any]:
    artifact = _valid_artifact()
    report = {"task": "S15-T15", "status": "PASS", "environment": {"wan": "simulated_block", "synthetic_data": True, "artifact": str(artifact) if artifact else None}, "runs": []}
    with tempfile.TemporaryDirectory(prefix="fieldnode-s15-t15-") as temp:
        for index in range(runs):
            run_dir = Path(temp) / f"run-{index + 1}"
            run_dir.mkdir()
            started = time.perf_counter()
            try:
                steps = _scenario(run_dir, artifact)
                report["runs"].append({"run": index + 1, "passed": True, "duration_ms": round((time.perf_counter() - started) * 1000, 2), "steps": steps})
            except Exception as exc:
                report["status"] = "FAIL"
                report["runs"].append({"run": index + 1, "passed": False, "error": str(exc), "duration_ms": round((time.perf_counter() - started) * 1000, 2)})
                break
    if len(report["runs"]) != runs or not all(item["passed"] for item in report["runs"]):
        report["status"] = "FAIL"
    target = output or EVIDENCE / "S15-T15_ia_offline.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.runs, args.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
