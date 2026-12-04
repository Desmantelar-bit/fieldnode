import pytest

from energy import EnergySample, MeasurementOrigin, SampleQuality, aggregate_energy, detect_peak_risk, theoretical_autonomy_hours, weighted_average_current


def sample(current, duration=10):
    return EnergySample("ACTIVE", duration, 5, current, MeasurementOrigin.MEASURED)


def test_power_energy_and_weighted_current():
    items = [sample(1, 10), sample(3, 30)]
    assert items[0].power_w == 5
    assert items[0].energy_wh == pytest.approx(5 * 10 / 3600)
    assert weighted_average_current(items) == pytest.approx(2.5)


def test_aggregate_preserves_missing_as_invalid():
    item = EnergySample("ERROR", 5, quality=SampleQuality.SENSOR_DISCONNECTED)
    result = aggregate_energy([item])
    assert result["valid_count"] == 0
    assert result["energy_wh"] == 0


def test_autonomy_validates_efficiency_and_zero_power():
    assert theoretical_autonomy_hours(10, 12, 0.8, 12) == pytest.approx(8)
    with pytest.raises(ValueError):
        theoretical_autonomy_hours(10, 12, 1.2, 12)
    with pytest.raises(ValueError):
        theoretical_autonomy_hours(10, 12, 0.8, 0)


def test_peak_is_not_hidden_by_average():
    result = detect_peak_risk([sample(0.2), sample(2.0)], 1.0)
    assert result["risk"] is True
