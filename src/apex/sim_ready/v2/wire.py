"""Python 3.10-compatible stdlib wire validation; safe for the ROS process."""

import json
import math

STATES = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
SCHEMA = "apex.control/2"
MAX_MESSAGE = 2 * 1024 * 1024


class InterfaceError(ValueError):
    pass


def fields(value, required, optional=()):
    if (
        not isinstance(value, dict)
        or set(value) - set(required) - set(optional)
        or set(required) - set(value)
    ):
        raise InterfaceError("MESSAGE_FIELDS")
    return value


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise InterfaceError("FINITE_NUMBER_REQUIRED")
    return float(value)


def identity(value):
    if not isinstance(value, str) or not value or len(value) > 256:
        raise InterfaceError("IDENTITY_REQUIRED")
    return value


def feedback(value, *, clock, frame, track):
    fields(
        value,
        (
            "schema",
            "sample_id",
            "valid_time",
            "event_time",
            "arrival_time",
            "clock_id",
            "frame_id",
            "track_id",
            "state",
            "health",
        ),
        ("uncertainty",),
    )
    if value["schema"] != SCHEMA or type(value["sample_id"]) is not int or value["sample_id"] < 0:
        raise InterfaceError("FEEDBACK_SCHEMA_OR_ID")
    if (value["clock_id"], value["frame_id"], value["track_id"]) != (clock, frame, track):
        raise InterfaceError("FEEDBACK_IDENTITY_MISMATCH")
    fields(value["state"], STATES)
    state = tuple(number(value["state"][k]) for k in STATES)
    capture, event, arrival = (
        number(value[k]) for k in ("valid_time", "event_time", "arrival_time")
    )
    if capture < 0 or event != capture or arrival != event:
        raise InterfaceError("STALE_FUTURE_OR_INVALID_FEEDBACK")
    if (
        value["health"] != {"valid": True, "status": "healthy"}
        or type(value["health"].get("valid")) is not bool
    ):
        raise InterfaceError("FEEDBACK_HEALTH_NOT_ADMITTED")
    uncertainty = value.get("uncertainty")
    if uncertainty is not None:
        fields(uncertainty, ("state_stddev", "provenance"))
        fields(uncertainty["state_stddev"], STATES)
        if any(number(x) < 0 for x in uncertainty["state_stddev"].values()):
            raise InterfaceError("NEGATIVE_UNCERTAINTY")
        identity(uncertainty["provenance"])
    return state


def strict_loads(payload):
    if len(payload) > MAX_MESSAGE:
        raise InterfaceError("MESSAGE_SIZE_LIMIT")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise InterfaceError("DUPLICATE_JSON_KEY")
            result[key] = value
        return result

    def invalid(value):
        raise InterfaceError("NONFINITE_JSON:" + value)

    return json.loads(payload, object_pairs_hook=pairs, parse_constant=invalid)


def encode(value):
    data = json.dumps(value, allow_nan=False, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(data) > MAX_MESSAGE:
        raise InterfaceError("MESSAGE_SIZE_LIMIT")
    return data
