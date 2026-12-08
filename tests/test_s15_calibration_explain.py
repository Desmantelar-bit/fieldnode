import numpy as np
import pytest
from types import SimpleNamespace

from ml.calibration import conformal_threshold, empirical_coverage, reliability_points, write_reliability_svg
from ml.explain import ExplanationUnavailable, clear_cache, explain_tree


def test_conformal_threshold_uses_absolute_residuals_and_higher_quantile():
    residuals = np.asarray([-1.0, 2.0, -3.0, 4.0])
    assert conformal_threshold(residuals, alpha=0.25) == 4.0


def test_conformal_calibration_reports_empirical_coverage_and_plot(tmp_path):
    residuals = np.linspace(-1.0, 1.0, 101)
    threshold = conformal_threshold(residuals, alpha=0.05)
    assert empirical_coverage(residuals, threshold) >= 0.95
    points = reliability_points(residuals)
    output = write_reliability_svg(points, tmp_path / "reliability.svg")
    assert output.exists()
    assert "Conformal reliability" in output.read_text(encoding="utf-8")


def test_shap_gateway_has_explicit_dependency_boundary():
    import sys

    clear_cache()
    fake_explanation = SimpleNamespace(values=np.asarray([[0.2, -0.1]]), base_values=np.asarray([0.5]))
    calls = []

    class FakeExplainer:
        def __init__(self, model):
            calls.append(model)

        def __call__(self, values):
            assert values.shape == (1, 2)
            return fake_explanation

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setitem(sys.modules, "shap", SimpleNamespace(TreeExplainer=FakeExplainer))
    try:
        first = explain_tree(object(), {"vibracao": 2.0, "temperatura": 80.0}, event_id="event-1")
        second = explain_tree(object(), {"vibracao": 999.0, "temperatura": 999.0}, event_id="event-1")
        assert first == second
        assert len(calls) == 1
        assert first["contribuicoes"][0]["feature"] == "vibracao"
    finally:
        monkeypatch.undo()
