"""Shared versioned vehicle profile. This module has no numerical or ROS dependencies."""

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "apex.vehicle.shared/1"
COMMAND_FIELDS = ("delta_rad", "a_cmd_mps2")


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class VehicleProfile:
    id: str
    sha256: str
    physical: dict
    nominal: dict
    backup: dict
    tire: dict
    sensor_geometry: dict
    startup: dict

    @property
    def steering_limit(self):
        return self.physical["maximum_steering_angle"]

    @property
    def steering_rate(self):
        return self.physical["maximum_steering_rate"]

    @property
    def accel_bounds(self):
        return (
            -self.physical["maximum_braking_deceleration"],
            self.physical["maximum_acceleration"],
        )

    def matches(self, profile_id, sha256):
        return (self.id, self.sha256) == (profile_id, sha256)

    def check_actuator_limits(self, steering, accel_lower, accel_upper):
        require(
            (steering, accel_lower, accel_upper) == (self.steering_limit, *self.accel_bounds),
            "actuator limits conflict with shared profile",
        )


def load_vehicle_profile(path, expected_sha256):
    data = Path(path).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    require(sha == expected_sha256, "vehicle profile digest mismatch")
    raw = json.loads(data)
    require(
        raw["schema"] == SCHEMA
        and raw["qualification"] == "synthetic_only"
        and tuple(raw["commands"]["fields"]) == COMMAND_FIELDS
        and bool(raw["profile_id"]),
        "unsupported profile or native command semantics",
    )
    p, n, b = (raw[key] for key in ("physical", "nominal", "backup"))
    require(
        all(
            positive(p[key])
            for key in (
                "mass",
                "yaw_inertia",
                "wheelbase",
                "lf",
                "lr",
                "maximum_steering_angle",
                "maximum_steering_rate",
                "maximum_acceleration",
                "maximum_braking_deceleration",
                "maximum_speed",
            )
        )
        and math.isclose(p["lf"] + p["lr"], p["wheelbase"], rel_tol=0, abs_tol=1e-12)
        and p["maximum_steering_angle"] < math.pi / 2,
        "invalid shared geometry or actuator limits",
    )
    require(
        all(
            positive(b[key])
            for key in (
                "max_reference_speed_mps",
                "max_drive_mps2",
                "max_brake_mps2",
                "proportional_gain_per_s",
                "curvature_accel_mps2",
                "max_scan_age_s",
                "max_speed_age_s",
                "max_proposal_hold_s",
            )
        )
        and b["max_reference_speed_mps"] <= p["maximum_speed"]
        and b["max_drive_mps2"] <= p["maximum_acceleration"]
        and b["max_brake_mps2"] <= p["maximum_braking_deceleration"]
        and b["proportional_gain_per_s"] * b["max_proposal_hold_s"] <= 1,
        "backup envelope conflicts with shared limits or forward-only hold assumption",
    )
    launch = raw["startup"]
    require(
        all(
            positive(launch[key])
            for key in (
                "reference_speed_mps",
                "max_duration_s",
                "max_travel_m",
                "grant_response_s",
                "max_actuator_status_age_s",
            )
        )
        and n["min_vx_mps"] < launch["reference_speed_mps"] <= b["max_reference_speed_mps"]
        and launch["grant_response_s"] < launch["max_duration_s"],
        "invalid synthetic startup envelope",
    )
    return VehicleProfile(
        raw["profile_id"], sha, p, n, b, raw["tire"], raw["sensor_geometry"], launch
    )


def verify_nominal_profile(profile, controller, tracker):
    """Bind an existing incumbent without setting any parameter or rebuilding its policy."""
    p, n, c = profile.physical, profile.nominal, controller.config
    require(
        all(getattr(controller.parameters, key) == value for key, value in p.items())
        and all(getattr(c.tire_physics, key) == value for key, value in profile.tire.items())
        and (c.minimum_speed, c.horizon, c.dt, c.substeps, tracker.config.dt)
        == (
            n["min_vx_mps"],
            n["horizon_steps"],
            n["prediction_dt_s"],
            n["prediction_substeps"],
            n["tracker_dt_s"],
        )
        and tracker.config.steering_rate == c.steering_rate == profile.steering_rate,
        "nominal physical, model validity or discretization profile conflicts",
    )
    profile.check_actuator_limits(tracker.upper[0], tracker.lower[1], tracker.upper[1])
    require(
        float(tracker.lower[0]) == -profile.steering_limit, "nominal lower steering limit conflicts"
    )
    reserve = getattr(controller.problem, "reserve", None)
    if reserve is not None:
        require(vars(reserve) == n["ASAP_R_reserves"], "nominal reserve profile conflicts")
    return profile.id
