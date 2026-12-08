import json
from pathlib import Path

import pytest

from ml.campaign import CampaignValidationError, promote_dataset, sha256_file, validate_manifest, verify_hashes
from ml.rig import compare_baseline, scenario_names, simulate


def _session(tmp_path: Path, **changes):
    raw = tmp_path / "session.csv"
    raw.write_text("event_time,vibration\n2026-01-01T00:00:00+00:00,1\n2026-01-01T00:00:01+00:00,2\n", encoding="utf-8")
    session = {"session_id": "S-1", "machine_id": "M-1", "source_type": "SIMULATED", "dataset_type": "SIMULATED", "start_at": "2026-01-01T00:00:00+00:00", "end_at": "2026-01-01T00:00:01+00:00", "timezone": "UTC", "sensors": ["synthetic"], "sampling_rates": {"vibration": 1}, "regimes": [], "labels": [], "environment": {}, "reviewers": [], "collection_notes": "fixture", "firmware_version": None, "feature_spec_version": "v1", "raw_data_path": "session.csv", "processed_data_path": None, "hash_algorithm": "SHA-256", "hash_data": sha256_file(raw), "collection_status": "fixture", "validation_status": "pending"}
    session.update(changes)
    return {"schema_version": "campaign.v1", "sessions": [session]}


def test_empty_campaign_is_valid_and_explicitly_has_no_sessions():
    manifest = json.loads(Path("data/campaign/manifest.json").read_text(encoding="utf-8"))
    assert validate_manifest(manifest) == []
    assert manifest["sessions"] == []


def test_manifest_hash_matches_and_detects_change(tmp_path):
    manifest = _session(tmp_path)
    assert validate_manifest(manifest, tmp_path) == []
    assert verify_hashes(manifest, tmp_path)["ok"]
    (tmp_path / "session.csv").write_text("tampered", encoding="utf-8")
    assert verify_hashes(manifest, tmp_path)["results"][0]["status"] == "MISMATCH"


def test_invalid_overlap_and_source_mixing_are_rejected(tmp_path):
    manifest = _session(tmp_path, source_type="REAL_ENGINE", dataset_type="SIMULATED", labels=[{"t0": "2026-01-01T00:00:00+00:00", "t1": "2026-01-01T00:00:01+00:00", "tipo": "normal", "origem": "unknown"}, {"t0": "2026-01-01T00:00:00.500000+00:00", "t1": "2026-01-01T00:00:01+00:00", "tipo": "normal", "origem": "unknown"}])
    errors = validate_manifest(manifest, tmp_path)
    assert any("coincidir" in error for error in errors)
    assert any("sobrepostos" in error for error in errors)


def test_rig_is_deterministic_and_never_physical():
    assert len(scenario_names()) == 4
    first = simulate(scenario_names()[0], seed=7)
    second = simulate(scenario_names()[0], seed=7)
    assert first.rows == second.rows
    assert all(row["dataset_type"] == "SIMULATED" for row in first.rows)
    assert compare_baseline(first)["limitations"]


def test_rig_rejects_unknown_scenario():
    with pytest.raises(ValueError):
        simulate("REAL_ENGINE")


def test_simulated_dataset_cannot_be_promoted_automatically():
    with pytest.raises(CampaignValidationError):
        promote_dataset("SIMULATED", "REAL_ENGINE")
    assert promote_dataset("SIMULATED", "SIMULATED") == "SIMULATED"
