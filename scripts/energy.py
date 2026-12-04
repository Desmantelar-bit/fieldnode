"""Energy model used by S14-T10.

This module is deliberately instrument-agnostic.  Missing measurements remain
missing; callers must not turn an unavailable sensor into zero consumption.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import isfinite
from statistics import median
from typing import Iterable


class MeasurementOrigin(str, Enum):
    MEASURED = "MEASURED"
    DATASHEET = "DATASHEET"
    CONFIGURED = "CONFIGURED"
    SIMULATED = "SIMULATED"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


class SampleQuality(str, Enum):
    VALID = "VALID"
    MISSING = "MISSING"
    INVALID = "INVALID"
    SENSOR_DISCONNECTED = "SENSOR_DISCONNECTED"
    OUT_OF_RANGE = "OUT_OF_RANGE"


def _finite_nonnegative(value: float, name: str) -> float:
    value = float(value)
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return value


@dataclass(frozen=True)
class EnergySample:
    state: str
    duration_s: float
    voltage_v: float | None = None
    current_a: float | None = None
    origin: MeasurementOrigin = MeasurementOrigin.UNKNOWN
    quality: SampleQuality = SampleQuality.VALID
    instrument: str | None = None
    timestamp: str | None = None
    uptime_ms: int | None = None

    def __post_init__(self) -> None:
        _finite_nonnegative(self.duration_s, "duration_s")
        if self.voltage_v is not None:
            _finite_nonnegative(self.voltage_v, "voltage_v")
        if self.current_a is not None:
            _finite_nonnegative(self.current_a, "current_a")
        if self.uptime_ms is not None and self.uptime_ms < 0:
            raise ValueError("uptime_ms must be non-negative")
        if self.quality == SampleQuality.VALID and (self.voltage_v is None or self.current_a is None):
            raise ValueError("a valid energy sample needs voltage and current")

    @property
    def power_w(self) -> float | None:
        if self.voltage_v is None or self.current_a is None or self.quality != SampleQuality.VALID:
            return None
        return self.voltage_v * self.current_a

    @property
    def energy_wh(self) -> float | None:
        power = self.power_w
        return None if power is None else power * self.duration_s / 3600

    def as_dict(self) -> dict[str, object]:
        return {
            "state": self.state, "duration_s": self.duration_s,
            "voltage_v": self.voltage_v, "current_a": self.current_a,
            "power_w": self.power_w, "energy_wh": self.energy_wh,
            "origin": self.origin.value, "quality": self.quality.value,
            "instrument": self.instrument, "timestamp": self.timestamp,
            "uptime_ms": self.uptime_ms,
        }


def weighted_average_current(samples: Iterable[EnergySample]) -> float | None:
    valid = [s for s in samples if s.quality == SampleQuality.VALID and s.current_a is not None and s.duration_s > 0]
    total_time = sum(s.duration_s for s in valid)
    return None if total_time == 0 else sum(s.current_a * s.duration_s for s in valid) / total_time


def aggregate_energy(samples: Iterable[EnergySample]) -> dict[str, object]:
    items = list(samples)
    valid = [s for s in items if s.energy_wh is not None]
    powers = [s.power_w for s in valid if s.power_w is not None]
    currents = [s.current_a for s in valid if s.current_a is not None]
    voltages = [s.voltage_v for s in valid if s.voltage_v is not None]
    return {
        "sample_count": len(items), "valid_count": len(valid),
        "invalid_count": len(items) - len(valid),
        "duration_s": sum(s.duration_s for s in items),
        "energy_wh": sum(s.energy_wh for s in valid),
        "current_avg_a": weighted_average_current(valid),
        "current_min_a": min(currents) if currents else None,
        "current_max_a": max(currents) if currents else None,
        "current_median_a": median(currents) if currents else None,
        "voltage_min_v": min(voltages) if voltages else None,
        "power_avg_w": (sum(powers) / len(powers)) if powers else None,
        "power_peak_w": max(powers) if powers else None,
        "origins": sorted({s.origin.value for s in items}),
    }


def theoretical_autonomy_hours(capacity_ah: float, nominal_voltage_v: float, efficiency: float,
                               average_power_w: float) -> float:
    capacity_ah = _finite_nonnegative(capacity_ah, "capacity_ah")
    nominal_voltage_v = _finite_nonnegative(nominal_voltage_v, "nominal_voltage_v")
    average_power_w = _finite_nonnegative(average_power_w, "average_power_w")
    efficiency = float(efficiency)
    if not isfinite(efficiency) or not 0 < efficiency <= 1:
        raise ValueError("efficiency must be greater than 0 and at most 1")
    if capacity_ah == 0 or nominal_voltage_v == 0 or average_power_w == 0:
        raise ValueError("capacity, voltage and average power must be non-zero")
    return capacity_ah * nominal_voltage_v * efficiency / average_power_w


def detect_peak_risk(samples: Iterable[EnergySample], supply_limit_a: float) -> dict[str, object]:
    limit = _finite_nonnegative(supply_limit_a, "supply_limit_a")
    currents = [s.current_a for s in samples if s.quality == SampleQuality.VALID and s.current_a is not None]
    peak = max(currents) if currents else None
    return {"supply_limit_a": limit, "peak_current_a": peak,
            "risk": peak is not None and peak > limit,
            "status": "NO_VALID_SAMPLES" if peak is None else "CHECKED"}
