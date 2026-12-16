"""Explicit synthetic research restrictions, separate from physical vehicle parameters."""

import math
from dataclasses import asdict, dataclass, replace

from ..basis import PeriodicBasis
from ..config import LearningConfig, identity


@dataclass(frozen=True)
class VelocityConfig:
    knot_spacing_m: float = 0.5
    evaluation_spacing_m: float = 0.1
    eta: float = 0.01
    gain: float = 0.25
    increment_m2ps2: float = 0.25
    export_reserve_m2ps2: float = 2e-5
    minimum_speed_mps: float = 0.5
    certificate_spacing_m: float = 0.05
    export_speed_error_mps: float = 1e-6
    export_z_derivative_error_mps2: float = 1e-8
    export_acceleration_reserve_mps2: float = 1e-6
    export_min_knot_separation_m: float = 1e-7
    numerical_tolerance: float = 2e-8

    def __post_init__(self):
        if any(
            isinstance(v, bool) or not math.isfinite(v) or v <= 0 for v in asdict(self).values()
        ):
            raise ValueError("Finite positive velocity settings required")
        if self.gain > 0.25 or self.increment_m2ps2 > 0.25 or self.minimum_speed_mps < 0.5:
            raise ValueError("W2 conservative research limits exceeded")
        if self.increment_m2ps2 <= self.export_reserve_m2ps2:
            raise ValueError("Increment must exceed the declared serialization reserve")


@dataclass(frozen=True)
class Capability:
    """Prescribed positive magnitudes; combined is a planning surrogate, not axle proof."""

    acceleration_mps2: float
    braking_mps2: float
    lateral_mps2: float
    combined_mps2: float
    wheelbase_m: float
    steering_rad: float
    steering_rate_radps: float

    def __post_init__(self):
        if any(
            isinstance(v, bool) or not math.isfinite(v) or v <= 0 for v in asdict(self).values()
        ):
            raise ValueError("Capabilities require finite positive prescribed magnitudes")
        if self.combined_mps2 <= max(self.acceleration_mps2, self.braking_mps2):
            raise ValueError("No combined-grip planning reserve")


class VelocityBasis:
    """Reuse W1 splines, with distinct identity/units and no lateral increment method."""

    def __init__(self, length, config=VelocityConfig()):
        self.config = config
        self._basis = PeriodicBasis(
            length,
            replace(
                LearningConfig(),
                knot_spacing_m=config.knot_spacing_m,
                evaluation_spacing_m=config.evaluation_spacing_m,
            ),
        )
        self.length, self.h, self.count = length, self._basis.h, self._basis.count
        self.grid, self.phi = self._basis.grid, self._basis.phi
        self.spec = {
            **self._basis.spec,
            "coefficient_units": "m^2/s^2",
            "config": asdict(config),
            "channel": "squared_speed_reduction",
            "increment_policy": "nonnegative_coefficients_partition_of_unity",
        }
        self.id = identity(self.spec)

    def evaluate(self, stations, derivative=0):
        return self._basis.evaluate(stations, derivative)

    def weights(self, weights):
        return self._basis.weights(weights)

    def spline(self, weights):
        return self._basis.spline(weights)
