"""Offline adapter for existing architecture-closure raw.json. No controller is started."""

from apex.state import CONTROL_UNITS, STATE_NAMES, STATE_UNITS

from .diagnostics import Observation, Quantity
from .observations import physical, preparation, tracking


def observations(raw, source, session):
    # This is the original logical time, in seconds. Host execution costs remain SI durations.
    clock = "synthetic-logical"
    common = {"source": source, "session": session, "clock": clock}
    for row in raw["plans"]:
        yield preparation(row, stamp=row["release_time"], unit="s", **common)
    for row in raw["states"]:
        yield Observation(
            "synthetic_state",
            source,
            session,
            clock,
            row["time"],
            "s",
            row.get("plan_id"),
            (
                Quantity(
                    "state", tuple(row[key] for key in STATE_NAMES), STATE_UNITS, "synthetic_truth"
                ),
            ),
        )
        yield physical(row, stamp=row["time"], unit="s", plan_id=row.get("plan_id"), **common)
    for row in raw["controls"]:
        tracker = {
            key: tuple(row[f"{key}_{name}"] for name in STATE_NAMES)
            for key in ("reference", "error")
        }
        tracker.update(
            nominal=(row["nominal_delta"], row["nominal_a_cmd"]),
            correction=(row["delta_correction"], row["acceleration_correction"]),
            total_time=row["total_time"],
        )
        yield tracking(tracker, stamp=row["time"], unit="s", plan_id=row.get("plan_id"), **common)
        yield Observation(
            "requested_command",
            source,
            session,
            clock,
            row["time"],
            "s",
            row.get("plan_id"),
            (
                Quantity(
                    "native_input",
                    (row["requested_delta"], row["requested_a_cmd"]),
                    CONTROL_UNITS,
                    "requested",
                ),
            ),
        )
        if all(key in row for key in ("application_time", "delta", "a_cmd")):
            quantities = [
                Quantity(
                    "native_input",
                    (row["delta"], row["a_cmd"]),
                    CONTROL_UNITS,
                    "simulator_application",
                ),
            ]
            if "application_rate_clamped" in row:
                quantities.append(
                    Quantity(
                        "application_rate_clamped",
                        row["application_rate_clamped"],
                        "bool",
                        "reported",
                    )
                )
            yield Observation(
                "simulator_application",
                source,
                session,
                clock,
                row["application_time"],
                "s",
                row.get("plan_id"),
                tuple(quantities),
            )
    for row in raw["handoffs"]:
        quantities = [Quantity("accepted", row["accepted"], "bool", "reported")]
        for key, units in (
            ("reserve", "s"),
            ("old_plan_id", "identity"),
            ("active_plan_id", "identity"),
            ("reason", "code"),
            ("rejection_kind", "code"),
        ):
            if key in row:
                quantities.append(Quantity(key, row[key], units, "reported"))
        yield Observation(
            "handoff", source, session, clock, row["time"], "s", row["plan_id"], tuple(quantities)
        )

    failure = raw.get("failure")
    if failure is not None:
        seen = failure.get("observed", {})
        if not isinstance(seen, dict):
            seen = {}
        time = seen.get("time_s", failure.get("simulated_time_s", raw["end_time"]))
        detail = [
            Quantity("reason", failure["id"], "code", "reported"),
            Quantity("active_plan_id", failure.get("active_plan_id"), "identity", "reported"),
            Quantity("active_reserve_s", failure.get("active_reserve_s"), "s", "reported"),
        ]
        if "error" in seen:
            detail.append(
                Quantity("physical_error", tuple(seen["error"]), STATE_UNITS, "tracking_error")
            )
        yield Observation(
            "failure",
            source,
            session,
            clock,
            time,
            "s",
            seen.get("plan_id", failure.get("plan_id")),
            tuple(detail),
        )


def optimizer_observations(journal, source, session):
    for entry in journal:
        if entry["kind"] == "optimizer_output":
            row = entry["payload"]
            event = preparation(
                {**row["diagnostics"], "plan_id": row["plan_id"]},
                source=source,
                session=session,
                clock="synthetic-logical",
                stamp=row["time"],
                unit="s",
            )
            yield Observation(
                "optimizer_output",
                event.source,
                event.session,
                event.clock,
                event.stamp,
                event.time_unit,
                event.plan_id,
                event.quantities
                + (
                    Quantity(
                        "admitted_decision_available",
                        row["admitted"] is not None,
                        "bool",
                        "reported",
                    ),
                ),
            )
