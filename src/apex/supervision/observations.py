"""Project existing runtime and offline observations into the common diagnostic envelope."""

from apex.preintegration.records import freeze
from apex.state import CONTROL_UNITS, STATE_UNITS

from .diagnostics import Observation, Quantity


def _fields(row, entries):
    return tuple(
        Quantity(key, row[key], units, meaning) for key, units, meaning in entries if key in row
    )


def preparation(row, *, source, session, clock, stamp, unit):
    quantities = _fields(
        row,
        (
            ("success", "bool", "reported"),
            ("optimizer_stage_success", "bool", "reported"),
            ("status", "enum", "reported"),
            ("iterations", "count", "reported"),
            ("objective", "native_objective", "model-derived"),
            ("primal_infeasibility", "native_constraint_residual", "model-derived"),
            ("max_slack", "native_slack", "model-derived"),
            ("solve_time", "s", "host_wall"),
            ("solution_ready_wall_s", "s", "host_wall"),
            ("gain_time", "s", "host_wall"),
            ("prediction_time", "s", "host_wall"),
            ("preparation", "enum", "reported"),
            ("active_plan_id", "identity", "reported"),
            ("pending_plan_id", "identity", "reported"),
            ("completion_time", "source_clock_s", "reported"),
            ("intended_stitch_time", "source_clock_s", "reported"),
        ),
    )
    for key, units in (
        ("objective_components", "native_objective"),
        ("optimizer_output_admission", "native_constraint_diagnostics"),
    ):
        if key in row:
            quantities += (Quantity(key, freeze(row[key]), units, "model-derived"),)
    return Observation(
        "preparation", source, session, clock, stamp, unit, row.get("plan_id"), quantities
    )


def tracking(
    tracker,
    *,
    source,
    session,
    clock,
    stamp,
    unit,
    plan_id,
    state=None,
    state_meaning="estimated",
    limited=None,
    saturation=None,
):
    # Supplied vectors are existing runtime observations. The projection performs no resampling.
    quantities = [
        Quantity(key, tuple(tracker[key]), units, meaning)
        for key, units, meaning in (
            ("reference", STATE_UNITS, "nominal"),
            ("nominal", CONTROL_UNITS, "nominal"),
            ("error", STATE_UNITS, "tracking_error"),
            ("correction", CONTROL_UNITS, "computed"),
            ("desired", CONTROL_UNITS, "desired"),
        )
        if key in tracker
    ]
    if state is not None:
        quantities.append(Quantity("state", tuple(state), STATE_UNITS, state_meaning))
    if limited is not None:
        quantities.append(Quantity("command", tuple(limited), CONTROL_UNITS, "limited"))
    if saturation is not None:
        for name, active in saturation:
            quantities.append(Quantity(name, active, "bool", "reported"))
    quantities.extend(_fields(tracker, (("total_time", "s", "host_wall"),)))
    return Observation("tracking", source, session, clock, stamp, unit, plan_id, tuple(quantities))


def physical(row, *, source, session, clock, stamp, unit, plan_id):
    quantities = _fields(
        row,
        (
            ("front_utilization", "ratio", "model-derived"),
            ("rear_utilization", "ratio", "model-derived"),
            ("front_combined_utilization", "ratio", "model-derived"),
            ("rear_combined_utilization", "ratio", "model-derived"),
            ("fyf", "N", "model-derived"),
            ("fyr", "N", "model-derived"),
            ("fx_front", "N", "model-derived"),
            ("fx_rear", "N", "model-derived"),
            ("alpha_f", "rad", "model-derived"),
            ("alpha_r", "rad", "model-derived"),
            ("yaw_moment", "N m", "model-derived"),
        ),
    )
    return Observation("physical_model", source, session, clock, stamp, unit, plan_id, quantities)


def external_actuation(
    stage, *, source, session, clock, stamp_ns, channels, selection_stamp_ns=None
):
    """An engineering-only record. Native-latch admission has its own explicit interface."""
    if stage not in ("embedded_translated", "observed_actuator"):
        raise ValueError("unsupported external observation stage")
    observed = tuple(Quantity(name, value, units, stage) for name, value, units in channels)
    if selection_stamp_ns is not None:
        observed += (Quantity("selection_stamp", selection_stamp_ns, "ns", "reported"),)
    return Observation(stage, source, session, clock, stamp_ns, "ns", None, observed)


def steering_saturation(desired_delta, limited_delta, lower, upper):
    """Interpret the native tracker output after amplitude clipping and rate limiting."""
    amplitude = min(max(desired_delta, lower), upper)
    return (
        ("steering_amplitude_saturated", amplitude != desired_delta),
        ("steering_rate_saturated", limited_delta != amplitude),
    )
