import numpy as np
import pytest

from ml.eval.compare import FixedThresholdDetector, Session, evaluate, temporal_split
from ml.models.autoencoder import ConvAutoencoder1D, torch


def _sessions(n=6):
    result = []
    for index in range(n):
        times = np.datetime64("2026-01-01T00:00:00", "s") + np.arange(30, dtype="timedelta64[s]") + np.timedelta64(index, "D")
        x = np.column_stack([np.full(30, 70.0), np.full(30, 1.0), np.full(30, 1700.0)])
        y = np.zeros(30, dtype=int)
        if index >= n - 2:
            x[20:, 0] = 100.0
            y[20:] = 1
        result.append(Session(f"S-{index}", times[0], x, y, times))
    return result


def test_temporal_split_has_disjoint_session_ids():
    split = temporal_split(_sessions())
    assert not (set(s.session_id for s in split["A"]) & set(s.session_id for s in split["B"]))
    assert not (set(s.session_id for s in split["B"]) & set(s.session_id for s in split["C"]))
    assert not (set(s.session_id for s in split["A"]) & set(s.session_id for s in split["C"]))


def test_temporal_split_rejects_too_few_sessions():
    with pytest.raises(ValueError, match="três sessões"):
        temporal_split(_sessions(2))


def test_evaluation_is_reproducible_and_keeps_fixed_baseline():
    first = evaluate(_sessions(), detectors=[FixedThresholdDetector()], seed=11)
    second = evaluate(_sessions(), detectors=[FixedThresholdDetector()], seed=11)
    assert first == second
    assert first["results"]["limiar_fixo"]["status"] == "EXECUTADO"


def test_detector_training_receives_only_normal_rows_from_a():
    seen = []

    class Spy(FixedThresholdDetector):
        name = "spy"

        def fit(self, X, metadata=None):
            seen.append(len(X))
            assert np.all(X[:, 0] < 85)
            return super().fit(X, metadata)

    evaluate(_sessions(), detectors=[Spy()])
    assert seen == [90]


def test_autoencoder_dependency_gate_is_explicit():
    if torch is None:
        with pytest.raises(ImportError, match="torch"):
            ConvAutoencoder1D()
