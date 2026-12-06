"""Explicit exact native-latch adapter; target-speed endpoints fail closed."""

from .wire import SCHEMA, InterfaceError


class NativeLatchAdapter:
    qualification = "EXACT_NATIVE_ENDPOINT"

    def __init__(self, endpoint):
        if endpoint.capabilities != {
            "input": "front_angle_force_per_mass",
            "exact_latch_observation": True,
        }:
            raise InterfaceError(
                "ACTUATOR_ENDPOINT_INCOMPATIBLE: exact native latch required; "
                "target-speed/PID mapping unqualified"
            )
        self.endpoint = endpoint

    def apply(self, output, *, prelaunch_wall_seconds=None):
        if output is None or output.get("command") is None:
            raise InterfaceError("NO_ELIGIBLE_COMMAND")
        native = output["command"]
        observed = self.endpoint.latch(dict(native), prelaunch=prelaunch_wall_seconds is not None)
        if observed.get("native_latched") != native:
            raise InterfaceError("REQUESTED_LATCH_MISMATCH")
        report = {
            "schema": SCHEMA,
            "session": output["session"],
            "endpoint_id": output["endpoint_id"],
            "application_id": output["application_id"],
            "proposal_id": output["proposal_id"],
            "application_time": output["time"],
            "disposition": "exact_native_latch",
            **observed,
        }
        if prelaunch_wall_seconds is not None:
            report["prelaunch_wall_seconds"] = prelaunch_wall_seconds
        return report


# Explicit selection only; no endpoint-name inference or automatic mapping.
from .gym_adapter import GymProfile, UpstreamGymAdapter  # noqa: E402,F401
