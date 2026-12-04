"""Reduced Magic Formula plus force-demand circle: an uncalibrated hybrid."""

from dataclasses import dataclass
from math import atan, cos, hypot, isfinite, sin, sqrt

from apex.models.errors import VehicleModelValidityError
from apex.models.tire.grip import CombinedTireResult


@dataclass(frozen=True)
class TirePhysicsV2:
    model: str = "reduced_pacejka_circle_v2"
    longitudinal_allocation: str = "normal_load_proportional_body_x"
    front_shape: float = 1.3
    rear_shape: float = 1.3
    demand_margin: float = 1e-4

    def __post_init__(self):
        if self.model != "reduced_pacejka_circle_v2":
            raise ValueError("Unsupported V2 tire identity")
        if self.longitudinal_allocation != "normal_load_proportional_body_x":
            raise ValueError("V2 requires explicit body-longitudinal allocation")
        for shape in (self.front_shape, self.rear_shape):
            if isinstance(shape, bool) or not isfinite(shape) or not 1 <= shape <= 1.6:
                raise ValueError("Synthetic shape must be in the studied interval [1, 1.6]")
        if not isfinite(self.demand_margin) or not 1e-4 <= self.demand_margin <= 0.1:
            raise ValueError("Projected longitudinal demand reserve must be in [1e-4, 0.1]")


class ReducedPacejkaCircle:
    """BCD=C_eff in pure slip; D=mu*Fz, C_eff=C0*Fz/Fz0.

    Combined-force attenuation multiplies the *pure* normalized curve by
    sqrt(D²-Fx²). Thus combined small-slip stiffness decreases with |Fx|.
    This is not an identified combined-slip Magic Formula.
    """

    def __init__(self, mu, shape):
        if mu is None or not isfinite(mu) or mu <= 0:
            raise ValueError("V2 requires explicit mu > 0")
        if not isfinite(shape) or not 1 <= shape <= 1.6:
            raise ValueError("Unsupported synthetic shape")
        self.mu, self.shape = mu, shape

    def normalized(self, alpha, stiffness, load, static):
        if not all(isfinite(v) for v in (alpha, stiffness, load, static)):
            raise VehicleModelValidityError("Nonfinite tire argument")
        if min(stiffness, load, static) <= 0:
            raise VehicleModelValidityError("Positive stiffness and loads required")
        effective = stiffness * load / static
        amplitude = self.mu * load
        b = effective / (self.shape * amplitude)
        return sin(self.shape * atan(b * alpha)), effective

    def evaluate_combined(self, alpha, stiffness, load, static, fx):
        h, effective = self.normalized(alpha, stiffness, load, static)
        amplitude = self.mu * load
        if not isfinite(fx) or abs(fx) >= amplitude:
            raise VehicleModelValidityError("V2 wheel longitudinal force outside open circle")
        capacity = sqrt((amplitude - fx) * (amplitude + fx))
        fy = capacity * h
        return CombinedTireResult(fy, effective, fx, amplitude, capacity, hypot(fx, fy) / amplitude)

    def front_for_body_demand(self, alpha, stiffness, load, static, body_x, delta, margin):
        """Analytic inverse of Fx*cos(delta)-Fy*sin(delta)=body_x.

        The positive lateral-capacity branch is unique on the admitted domain
        |body_x/(mu Fz)| <= (1-margin)*cos(delta), |delta|<pi/2.
        Evaluate capacity analytically to avoid subtractive cancellation at |Fx|≈D.
        """
        h, effective = self.normalized(alpha, stiffness, load, static)
        amplitude = self.mu * load
        c, s, t = cos(delta), sin(delta), body_x / amplitude
        if c <= 0 or abs(t) > (1 - margin) * c + 1e-14:
            raise VehicleModelValidityError("V2 projected front force demand outside domain")
        hs = h * s
        denominator = c * c + hs * hs
        root = sqrt(denominator - t * t)
        fx = amplitude * (t * c + hs * root) / denominator
        capacity = amplitude * (c * root - t * hs) / denominator
        fy = h * capacity
        if capacity <= 0 or not all(isfinite(v) for v in (fx, fy, capacity)):
            raise VehicleModelValidityError("Invalid V2 force closure")
        return CombinedTireResult(fy, effective, fx, amplitude, capacity, hypot(fx, fy) / amplitude)
