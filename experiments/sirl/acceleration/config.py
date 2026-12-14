"""Reviewed B0 research settings and a distinct acceleration coefficient identity."""

import math
from dataclasses import asdict, dataclass, replace

import numpy as np

from ..basis import PeriodicBasis
from ..config import LearningConfig, identity

# Existing external channel tag; "total" denotes net body-longitudinal force.
SEMANTICS = "total_longitudinal_force_over_mass"


@dataclass(frozen=True)
class AccelerationConfig:
    gain: float = 0.25
    eta: float = 0.01
    upstream_m: float = 1.0
    increment_mps2: float = 0.10
    correction_mps2: float = 0.25
    slope_per_s2: float = 0.10
    second_per_ms2: float = 0.20
    knot_spacing_m: float = 0.5
    evaluation_spacing_m: float = 0.1
    tolerance: float = 2e-8
    error_floor_m: float = 0.002
    speed_floor_mps: float = 0.005
    repeatability_m: float = 0.0001
    utilization_trigger: float = 0.8
    utilization_repeatability: float = 0.03

    def __post_init__(self):
        if any(
            isinstance(v, bool) or not math.isfinite(v) or v <= 0 for v in asdict(self).values()
        ):
            raise ValueError("Finite positive acceleration research settings required")
        if self.gain > 0.25 or self.increment_mps2 > 0.10 or self.correction_mps2 > 0.25:
            raise ValueError("B1 research correction ceiling exceeded")
        if self.utilization_trigger >= 1:
            raise ValueError("Utilization trigger must be below one")


class AccelerationBasis:
    def __init__(self, length, config=AccelerationConfig()):
        self.config = config
        self._basis = PeriodicBasis(
            length,
            replace(
                LearningConfig(),
                knot_spacing_m=config.knot_spacing_m,
                evaluation_spacing_m=config.evaluation_spacing_m,
            ),
        )
        self.length, self.count, self.h = length, self._basis.count, self._basis.h
        self.grid, self.phi = self._basis.grid.copy(), self._basis.phi.copy()
        self.spec = {
            **self._basis.spec,
            "channel": "advisory_acceleration",
            "coefficient_units": "m/s^2",
            "config": asdict(config),
        }
        self.id = identity(self.spec)

    def evaluate(self, s, derivative=0):
        return self._basis.evaluate(s, derivative)

    def weights(self, w):
        return self._basis.weights(w).copy()

    def spline(self, w):
        return self._basis.spline(w)

    def zeros(self):
        return np.zeros(self.count)
