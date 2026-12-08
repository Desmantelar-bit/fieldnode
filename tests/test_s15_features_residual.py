import math
import json
from pathlib import Path

import numpy as np
import pytest

from ml.features.features import FeatureExtractionError, extract
from ml.models.residual import ResidualModel, ResidualModelError


def test_feature_contract_is_deterministic_and_has_contextual_features():
    values = np.asarray([0, 1, 0, -1, 0, 1, 0, -1], dtype=float)
    first = extract(values, 8.0)
    second = extract(values, 8.0)
    assert first == second
    assert math.isclose(first["rms"], 1 / math.sqrt(2), rel_tol=1e-9)
    assert math.isclose(first["peak"], 1.0, rel_tol=1e-9)
    assert math.isclose(first["crest"], math.sqrt(2), rel_tol=1e-9)
    assert set(key for key in first if key.startswith("E_")) == {"E_0_1", "E_1_2", "E_2_4"}


def test_shared_golden_vectors_match_python_reference():
    path = Path("ml/features/golden/vectors_v1.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    for vector in payload["vectors"]:
        actual = extract(vector["input"], vector["fs"])
        for name, expected in vector["expected"].items():
            assert math.isclose(actual[name], expected, rel_tol=payload["tolerance"]["rtol"], abs_tol=payload["tolerance"]["atol"]), vector["id"] + ":" + name


def test_feature_contract_rejects_invalid_window():
    with pytest.raises(FeatureExtractionError):
        extract([1, 2], 8.0)
    with pytest.raises(FeatureExtractionError):
        extract([1, 2, 3, 4, 5, 6, 7, float("nan")], 8.0)


def _rows():
    rows = []
    for session in ("S1", "S2"):
        for index in range(10):
            rpm = 900 + index * 5
            rows.append({"session_id": session, "component": "bomba", "rpm": rpm, "carga": 0.2, "velocidade_kmh": 0.0, "temperatura_ambiente": 25.0, "temperatura_anterior": 60.0 + index * 0.1, "regime": "marcha_lenta", "temperatura": 60.0 + rpm * 0.005, "label": "normal"})
    return rows


def test_residual_model_scores_normal_and_contextual_excess():
    model = ResidualModel.fit(_rows(), component="bomba", train_sessions={"S1"})
    row = _rows()[0]
    normal = model.score(row, row["temperatura"])
    excess = model.score(row, row["temperatura"] + 20)
    assert normal["estado"] in {"NORMAL", "ALERTA_RESIDUO"}
    assert excess["estado"] == "ALERTA_RESIDUO"
    assert "carga" in excess["motivo"]


def test_residual_model_marks_unseen_context_as_ood_not_anomaly():
    model = ResidualModel.fit(_rows(), component="bomba", train_sessions={"S1"})
    row = dict(_rows()[0], rpm=5000, temperatura=150)
    result = model.score(row, 150)
    assert result["estado"] == "FORA_DA_DISTRIBUICAO"


def test_residual_requires_normal_training_data():
    with pytest.raises(ResidualModelError):
        ResidualModel.fit([], component="bomba")
