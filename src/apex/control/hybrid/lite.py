"""APEX Lite tracking on the admitted M1 Planning reference (SI units)."""

from dataclasses import dataclass
from math import atan, cos, isfinite, pi, sin

import numpy as np

from apex.coordinates.angles import wrap_angle
from apex.coordinates.frenet import frenet_to_global
from apex.models.errors import FrenetGeometryError
from apex.models.frenet import validated_denominator
from apex.planning_reference.reference import PlanningReference


@dataclass(frozen=True)
class LiteConfig:
    """Geometry and explicitly qualified Lite limits for the selected profile."""

    wheelbase_m: float
    cg_to_rear_m: float
    lookahead_m: float
    kp_per_s: float
    min_speed_mps: float
    max_speed_mps: float
    max_target_speed_mps: float
    max_abs_lateral_error_m: float
    max_abs_heading_error_rad: float
    max_abs_curvature_1pm: float
    max_lateral_demand_mps2: float

    def __post_init__(self):
        if not all(isfinite(value) for value in vars(self).values()):
            raise ValueError("Lite config must be finite")
        if not (
            0 < self.cg_to_rear_m < self.wheelbase_m
            and self.lookahead_m > 0
            and self.kp_per_s > 0
            and 0 <= self.min_speed_mps < self.max_speed_mps
            and self.min_speed_mps <= self.max_target_speed_mps <= self.max_speed_mps
            and self.max_target_speed_mps > 0
            and self.max_abs_lateral_error_m > 0
            and 0 < self.max_abs_heading_error_rad <= pi
            and self.max_abs_curvature_1pm > 0
            and self.max_lateral_demand_mps2 > 0
        ):
            raise ValueError("Invalid Lite geometry, tuning or operating envelope")


@dataclass(frozen=True)
class LiteEvaluation:
    """Eligible native request and unwrapped station of the forward target."""

    command: np.ndarray
    lookahead_progress_m: float
    target_speed_mps: float


class LiteTracker:
    """Rear-axle pure pursuit and native proportional longitudinal effort."""

    def __init__(self, reference: PlanningReference, config: LiteConfig):
        self.reference = reference
        self.config = config
        self._stations = np.asarray(reference.s, dtype=float).copy()
        self._rear_path = np.asarray([self._reference_rear(s) for s in self._stations])
        segments = np.linalg.norm(np.diff(self._rear_path, axis=0), axis=1)
        if not np.isfinite(segments).all() or np.any(segments <= 1e-9):
            raise ValueError("Lite rear-axle reference has a degenerate segment")
        self._distance = np.r_[0.0, np.cumsum(segments)]
        if config.lookahead_m >= self._distance[-1] / 2:
            raise ValueError("Lite lookahead must be below half the rear-axle reference length")

    def _reference_rear(self, station):
        sample = self.reference.sample(station)
        pose = frenet_to_global(
            self.reference.track, station, sample["e_y_ref_m"], sample["e_psi_ref_rad"]
        )
        return (
            pose.x - self.config.cg_to_rear_m * cos(pose.psi),
            pose.y - self.config.cg_to_rear_m * sin(pose.psi),
        )

    def _lookahead(self, progress):
        wrapped = progress % self.reference.length
        distance = np.interp(wrapped, self._stations, self._distance) + self.config.lookahead_m
        lap, distance = divmod(distance, self._distance[-1])
        station = np.interp(distance, self._distance, self._stations)
        target_progress = progress - wrapped + lap * self.reference.length + station
        target_x = np.interp(distance, self._distance, self._rear_path[:, 0])
        target_y = np.interp(distance, self._distance, self._rear_path[:, 1])
        return target_progress, target_x, target_y

    def evaluate(self, state, *, speed_limit_mps=None) -> LiteEvaluation | None:
        """Return the unbounded request for a valid current estimate, or no candidate.

        The owner checks external freshness and coverage, then enforces shared
        command bounds and slew against confirmed application history.
        """
        config = self.config
        if speed_limit_mps is not None and (not isfinite(speed_limit_mps) or speed_limit_mps < 0):
            return None
        state = np.asarray(state, dtype=float)
        if state.shape != (6,) or not np.isfinite(state).all():
            return None
        vx, vy, yaw_rate, heading_error, progress, lateral_error = state
        if progress < 0 or not config.min_speed_mps <= vx <= config.max_speed_mps:
            return None
        line = self.reference.sample(progress)
        geometry = self.reference.track.sample(progress)
        try:
            validated_denominator(geometry.curvature, lateral_error, progress)
        except FrenetGeometryError:
            return None
        if (
            not -geometry.right_width < lateral_error < geometry.left_width
            or abs(lateral_error - line["e_y_ref_m"]) > config.max_abs_lateral_error_m
            or abs(wrap_angle(heading_error - line["e_psi_ref_rad"]))
            > config.max_abs_heading_error_rad
        ):
            return None

        target_progress, target_x, target_y = self._lookahead(progress)
        pose = frenet_to_global(self.reference.track, progress, lateral_error, heading_error)
        c, s = cos(pose.psi), sin(pose.psi)
        dx = target_x - pose.x + config.cg_to_rear_m * c
        dy = target_y - pose.y + config.cg_to_rear_m * s
        distance_sq = dx * dx + dy * dy
        if distance_sq <= 1e-12 or c * dx + s * dy <= 0:
            return None
        pursuit_curvature = 2 * (-s * dx + c * dy) / distance_sq
        target_line = self.reference.sample(target_progress)
        curvature = max(
            abs(line["kappa_ref_1pm"]), abs(target_line["kappa_ref_1pm"]), abs(pursuit_curvature)
        )
        target_speed = min(line["v_ref_mps"], config.max_target_speed_mps)
        if speed_limit_mps is not None:
            target_speed = min(target_speed, speed_limit_mps)
        if (
            curvature > config.max_abs_curvature_1pm
            or max(vx, target_speed) ** 2 * curvature > config.max_lateral_demand_mps2
        ):
            return None
        steering = atan(config.wheelbase_m * pursuit_curvature)
        effort = config.kp_per_s * (target_speed - vx) - yaw_rate * vy
        command = np.array([steering, effort])
        if not np.isfinite(command).all():
            return None
        return LiteEvaluation(command, float(target_progress), float(target_speed))
