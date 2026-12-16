"""Lightweight selected synthetic state and command validation."""

from math import cos, isfinite

from apex.models.constants import STANDARD_GRAVITY
from apex.models.frenet import validated_denominator
from apex.models.vehicle.load_transfer import MIN_AXLE_LOAD

from . import profile


class Eligibility:
    def __init__(self, parameters, tire, track):
        self.parameters, self.tire, self.track = parameters, tire, track

    def state(self, x):
        if len(x) != 6 or not all(isfinite(v) for v in x) or x[4] < 0:
            raise ValueError("STATE_INVALID")
        if not (
            profile.MIN_SPEED - profile.SPEED_ROUNDOFF_MPS
            <= x[0]
            <= profile.MAX_SPEED + profile.SPEED_ROUNDOFF_MPS
        ):
            raise ValueError("STATE_SPEED_DOMAIN")
        g = self.track.sample(x[4] % self.track.length)
        validated_denominator(g.curvature, x[5], x[4])
        if not -g.right_width < x[5] < g.left_width:
            raise ValueError("STATE_CENTER_CORRIDOR")

    def command(self, u):
        if len(u) != 2 or not all(isfinite(v) and not isinstance(v, bool) for v in u):
            raise ValueError("COMMAND_INVALID")
        delta, a = u
        if not all(lo <= v <= hi for v, lo, hi in zip(u, profile.LOWER, profile.UPPER)):
            raise ValueError("COMMAND_BOUNDS")
        p = self.parameters
        g = STANDARD_GRAVITY
        front_static = p.mass * g * p.lr / p.wheelbase
        rear_static = p.mass * g * p.lf / p.wheelbase
        transfer = p.mass * a * p.cg_height / p.wheelbase
        if min(front_static, rear_static, front_static - transfer, rear_static + transfer) <= (
            MIN_AXLE_LOAD
        ):
            raise ValueError("COMMAND_AXLE_LOAD")
        demand = abs(a / (p.tire_road_friction_coefficient * g))
        if demand >= 1 or demand > (1 - self.tire.demand_margin) * cos(delta) + 1e-14:
            raise ValueError("COMMAND_FORCE_DOMAIN")
