"""Explicit upstream candidate. It cannot acknowledge the exact-native Control history."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .gym_conversion import (
    constrained_steering,
    inverse_forward_pid,
    native_effect_of_scalar,
    pid_request,
    scalar_acceleration_for_native,
)
from .wire import InterfaceError, fields, identity, number

UPSTREAM = "4fdb9c7e6fb7c701290f4dc18377d07c1681724f"
PARAMETERS = (
    "mu",
    "C_Sf",
    "C_Sr",
    "lf",
    "lr",
    "h",
    "m",
    "I",
    "s_min",
    "s_max",
    "sv_min",
    "sv_max",
    "v_switch",
    "a_max",
    "v_min",
    "v_max",
    "width",
    "length",
)
KNOWN_HASHES = {
    "LICENSE": "da1f6b460422b28683c1e3896fc7969c21f0a1cbf0f2f121d3ecc0cdd58ef34f",
    "gym/f110_gym/envs/dynamic_models.py": (
        "e9bebc447179163c11d536228c29a5cc155b6d9916f06e5ad2358259d03af6f6"
    ),
    "gym/f110_gym/envs/base_classes.py": (
        "8f198397851c5eebfa27562b8d56222e4cc4731eac92344a5128695ffd3b53f6"
    ),
    "gym/f110_gym/envs/f110_env.py": (
        "81d0e7c5ab310ec2fadc376bf2b629dec8c33597c78cd211f11791bedb626436"
    ),
}


@dataclass(frozen=True)
class GymProfile:
    profile_id: str
    parameter_items: tuple
    physics_dt: float
    integrator: str
    speed_cap: float | None
    parameter_origin: str

    def __post_init__(self):
        identity(self.profile_id)
        identity(self.parameter_origin)
        if type(self.parameter_items) is not tuple or any(
            type(item) is not tuple or len(item) != 2 for item in self.parameter_items
        ):
            raise InterfaceError("IMMUTABLE_GYM_PARAMETER_ITEMS_REQUIRED")
        p = dict(self.parameter_items)
        fields(p, PARAMETERS)
        p = {key: number(value) for key, value in p.items()}
        positive = (
            "mu",
            "C_Sf",
            "C_Sr",
            "lf",
            "lr",
            "m",
            "I",
            "v_switch",
            "a_max",
            "v_max",
            "width",
            "length",
        )
        if (
            len(self.parameter_items) != len(PARAMETERS)
            or any(p[k] <= 0 for k in positive)
            or p["h"] < 0
            or p["v_min"] >= 0
            or not p["s_min"] < 0 < p["s_max"]
            or not p["sv_min"] < 0 < p["sv_max"]
        ):
            raise InterfaceError("GYM_PARAMETER_DOMAIN")
        if number(self.physics_dt) <= 0 or self.integrator not in ("Euler", "RK4"):
            raise InterfaceError("GYM_INTEGRATION_OR_CAP_DOMAIN")
        if self.speed_cap is not None and number(self.speed_cap) < 0.5:
            raise InterfaceError("GYM_INTEGRATION_OR_CAP_DOMAIN")
        object.__setattr__(self, "parameter_items", tuple(sorted(p.items())))

    @classmethod
    def from_message(cls, message):
        fields(
            message,
            (
                "schema",
                "profile_id",
                "upstream_revision",
                "file_hashes",
                "qualification",
                "target_implementation_confirmed",
                "origin_semantics",
                "state_semantics",
                "parameters",
                "physics_timestep_seconds",
                "integrator",
                "steering_buffer_entries",
                "external_speed_cap_mps",
                "parameter_origin",
            ),
        )
        if (
            message["schema"] != "apex.gym.profile/1"
            or message["upstream_revision"] != UPSTREAM
            or message["file_hashes"] != KNOWN_HASHES
            or message["qualification"] != "UPSTREAM_CANDIDATE_CONVERSION"
            or message["target_implementation_confirmed"] is not False
            or message["origin_semantics"] != "upstream_high_speed_cg"
            or message["state_semantics"] != "signed_scalar_speed_and_sideslip"
            or type(message["steering_buffer_entries"]) is not int
            or message["steering_buffer_entries"] != 2
        ):
            raise InterfaceError("GYM_VERSION_OR_CONVENTION_NOT_ADMITTED")
        fields(message["parameters"], PARAMETERS)
        p = {key: number(message["parameters"][key]) for key in PARAMETERS}
        positive = (
            "mu",
            "C_Sf",
            "C_Sr",
            "lf",
            "lr",
            "m",
            "I",
            "v_switch",
            "a_max",
            "v_max",
            "width",
            "length",
        )
        if (
            any(p[key] <= 0 for key in positive)
            or p["h"] < 0
            or not p["v_min"] < 0
            or not p["s_min"] < 0 < p["s_max"]
            or not p["sv_min"] < 0 < p["sv_max"]
        ):
            raise InterfaceError("GYM_PARAMETER_DOMAIN")
        dt = number(message["physics_timestep_seconds"])
        cap = message["external_speed_cap_mps"]
        if cap is not None:
            cap = number(cap)
        if (
            dt <= 0
            or message["integrator"] not in ("Euler", "RK4")
            or cap is not None
            and cap < 0.5
        ):
            raise InterfaceError("GYM_INTEGRATION_OR_CAP_DOMAIN")
        identity(message["parameter_origin"])
        return cls(
            identity(message["profile_id"]),
            tuple(sorted(p.items())),
            dt,
            message["integrator"],
            cap,
            message["parameter_origin"],
        )

    @property
    def parameters(self):
        return dict(self.parameter_items)

    @property
    def sha256(self):
        return hashlib.sha256(
            json.dumps(
                {
                    "profile_id": self.profile_id,
                    "parameters": self.parameter_items,
                    "dt": self.physics_dt,
                    "integrator": self.integrator,
                    "cap": self.speed_cap,
                    "upstream": UPSTREAM,
                    "parameter_origin": self.parameter_origin,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()


def verify_upstream_source(folder):
    folder = Path(folder).resolve()
    for name, digest in KNOWN_HASHES.items():
        path = folder / name
        if (
            path.is_symlink()
            or not path.resolve().is_relative_to(folder)
            or hashlib.sha256(path.read_bytes()).hexdigest() != digest
        ):
            raise InterfaceError("UPSTREAM_SOURCE_HASH_MISMATCH:" + name)
    return {
        "revision": UPSTREAM,
        "files": dict(KNOWN_HASHES),
        "scope": "UPSTREAM_SOURCE_ONLY_NOT_TARGET",
    }


class UpstreamGymAdapter:
    qualification = "UPSTREAM_CANDIDATE_CONVERSION"
    application_status = "INCOMPATIBLE_TRANSLATED_INPUT_HISTORY"

    def __init__(self, profile, *, source_root=None, characterization=None):
        if not isinstance(profile, GymProfile):
            raise InterfaceError("EXPLICIT_GYM_PROFILE_REQUIRED")
        self.profile = profile
        self.source_identity = None if source_root is None else verify_upstream_source(source_root)
        if characterization is not None:
            expected = hashlib.sha256(
                Path(__file__).with_name("gym_conversion.py").read_bytes()
            ).hexdigest()
            if (
                self.source_identity is None
                or characterization.get("status") != "PASS_UPSTREAM_FUNCTION_CHARACTERIZATION"
                or characterization.get("upstream_revision") != UPSTREAM
                or characterization.get("conversion_source_sha256") != expected
                or characterization.get("adapter_source_sha256")
                != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
                or characterization.get("source_files") != KNOWN_HASHES
                or characterization.get("plant_stepped") is not False
                or characterization.get("all_checks_passed") is not True
                or characterization.get("profile_sha256") != profile.sha256
            ):
                raise InterfaceError("UPSTREAM_CHARACTERIZATION_IDENTITY_MISMATCH")
            self.qualification = "UPSTREAM_SOURCE_VERIFIED_CONVERSION"

    def preview(self, native, observation):
        fields(native, ("delta", "a_cmd"))
        delta, acceleration = number(native["delta"]), number(native["a_cmd"])
        if not -0.4 <= delta <= 0.4 or not -3 <= acceleration <= 2:
            raise InterfaceError("APEX_NATIVE_COMMAND_BOUNDS")
        fields(
            observation,
            (
                "schema",
                "time",
                "event_time",
                "scalar_speed_mps",
                "beta_rad",
                "yaw_rate_radps",
                "physical_steering_rad",
                "provenance",
                "role",
                "clock_id",
                "sample_id",
                "frame_id",
                "origin",
            ),
            ("post_buffer_steering_target_rad",),
        )
        if (
            observation["schema"] != "apex.gym.actuator-observation/1"
            or observation["role"] != "actuator_conversion_only"
            or number(observation["time"]) != number(observation["event_time"])
            or observation["time"] < 0
            or observation["frame_id"] != "cg_body"
            or observation["origin"] != "upstream_high_speed_cg"
            or type(observation["sample_id"]) is not int
            or observation["sample_id"] < 0
        ):
            raise InterfaceError("GYM_ACTUATOR_OBSERVATION_SEMANTICS")
        identity(observation["provenance"])
        identity(observation["clock_id"])
        speed, beta, yaw, angle = (
            number(observation[k])
            for k in ("scalar_speed_mps", "beta_rad", "yaw_rate_radps", "physical_steering_rad")
        )
        p = self.profile.parameters
        if speed > p["v_max"]:
            raise InterfaceError("GYM_SPEED_OUTSIDE_CONFIGURED_DOMAIN")
        scalar, body = scalar_acceleration_for_native(acceleration, speed, beta, yaw, angle, p)
        target, longitudinal = inverse_forward_pid(
            speed, scalar, p, external_speed_cap=self.profile.speed_cap
        )
        steering_target = max(p["s_min"], min(p["s_max"], delta))
        delayed = observation.get("post_buffer_steering_target_rad")
        raw_rate, constrained_rate = None, None
        if delayed is not None:
            _, raw_rate = pid_request(target, number(delayed), speed, angle, p)
            constrained_rate = constrained_steering(angle, raw_rate, p)
        effect = native_effect_of_scalar(
            longitudinal["expected_constrained_acceleration"], speed, beta, yaw, angle, p
        )
        return {
            "schema": "apex.gym.conversion/1",
            "qualification": self.qualification,
            "application_status": self.application_status,
            "profile_sha256": self.profile.sha256,
            "parameter_origin": self.profile.parameter_origin,
            "upstream_revision": UPSTREAM,
            "actual_target_verified": False,
            "time": observation["time"],
            "observation_identity": {
                k: observation[k] for k in ("clock_id", "sample_id", "frame_id", "origin")
            },
            "requested_native": dict(native),
            "gym_action": [steering_target, target],
            "scalar_mapping": body,
            "longitudinal_prediction": longitudinal,
            "instantaneous_predicted_native_equivalent_mps2": effect,
            "instantaneous_native_discrepancy_mps2": effect - acceleration,
            "steering_target_saturated": steering_target != delta,
            "post_buffer_target": delayed,
            "predicted_raw_steering_rate_radps": raw_rate,
            "predicted_constrained_steering_rate_radps": constrained_rate,
            "physical_steering_observed_rad": angle,
            "observation_provenance": observation["provenance"],
            "observation_role": "actuator_conversion_only_never_estimator_substitution",
            "meaning": "instantaneous_prestate_prediction; not measured or held physical force",
        }

    def apply(self, output, observation=None, *, prelaunch_wall_seconds=None, endpoint=None):
        # No endpoint call: authority/input-history policy is not yet authorized for this mode.
        candidate = None
        if observation is not None and output is not None and output.get("command") is not None:
            candidate = self.preview(output["command"], observation)
        return {
            "schema": "apex.gym.adapter-result/1",
            "status": self.application_status,
            "qualification": self.qualification,
            "command": None,
            "candidate": candidate,
            "reasons": [
                "Delayed steering/scalar-speed target cannot establish exact native latch. "
                "Primary input-history decision required."
            ],
        }


def interval_native_equivalent(samples, *, provenance):
    """Retrospective trapezoidal reconstruction only; never an instantaneous latch ACK."""
    identity(provenance)
    if not isinstance(samples, list) or len(samples) < 2 or len(samples) > 10000:
        raise InterfaceError("GYM_INTERVAL_OBSERVATIONS_REQUIRED")
    values = []
    for row in samples:
        fields(row, ("time", "vx", "vy", "r"))
        values.append(tuple(number(row[k]) for k in ("time", "vx", "vy", "r")))
    if values[0][0] < 0 or any(b[0] <= a[0] for a, b in zip(values, values[1:])):
        raise InterfaceError("GYM_INTERVAL_CHRONOLOGY")
    integral = sum(
        (b[0] - a[0]) * (a[2] * a[3] + b[2] * b[3]) / 2 for a, b in zip(values, values[1:])
    )
    duration = values[-1][0] - values[0][0]
    return {
        "schema": "apex.gym.interval-reconstruction/1",
        "status": "RETROSPECTIVE_DIAGNOSTIC_NOT_ACK",
        "interval_start": values[0][0],
        "interval_end": values[-1][0],
        "interval_duration": duration,
        "a_equiv_mps2": (values[-1][1] - values[0][1] - integral) / duration,
        "integral_r_vy_mps": integral,
        "method": "trapezoidal_recorded_observations",
        "provenance": provenance,
        "measured_tire_force": False,
        "native_latched": None,
    }


def translated_application_record(
    output, conversion, accepted_action, *, provenance, observations=None
):
    """Caller-reported target acceptance, explicitly insufficient for native input history."""
    identity(provenance)
    if (
        not isinstance(output, dict)
        or output.get("status") != "VALID_NOMINAL"
        or output.get("stage") not in ("application_checked", "startup_preposition_checked")
        or conversion.get("schema") != "apex.gym.conversion/1"
        or conversion.get("requested_native") != output.get("command")
        or conversion.get("time") != output.get("time")
    ):
        raise InterfaceError("GYM_PROPOSAL_OR_CONVERSION_IDENTITY")
    if not isinstance(accepted_action, (list, tuple)) or len(accepted_action) != 2:
        raise InterfaceError("GYM_ACTION_SHAPE")
    accepted = [number(x) for x in accepted_action]
    return {
        "schema": "apex.gym.application/1",
        "session": output["session"],
        "endpoint_id": output["endpoint_id"],
        "proposal_id": output["proposal_id"],
        "application_id": output["application_id"],
        "application_time": output["time"],
        "requested_native": dict(output["command"]),
        "translated_action": list(conversion["gym_action"]),
        "accepted_action": accepted,
        "disposition": "TARGET_ACCEPTANCE_ONLY_NOT_NATIVE_ACK",
        "target_modified": accepted != conversion["gym_action"],
        "observations": observations,
        "provenance": provenance,
        "source_status": "UNCONFIRMED_TARGET",
        "input_history_eligible": False,
    }
