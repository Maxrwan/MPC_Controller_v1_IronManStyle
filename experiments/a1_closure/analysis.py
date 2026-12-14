"""Read-only metrics from the original closed-loop, authority and optimizer records."""

import json
from collections import Counter

import numpy as np
from physics_refinement_v2.evidence import inspect_journal

from apex.physics_v2.reference import reference_state
from apex.state import STATE_NAMES
from experiments.a1.runtime import inputs
from experiments.a1_ct.linear import wrapped_error
from experiments.a1_ext.authority import write
from experiments.a1_pi.benchmark import distribution

from .qualification import OUT, read
from .recovery import RECOVERY


def mapped(rows, keys):
    return np.asarray([[row[key] for key in keys] for row in rows], dtype=float)


def errors(values, weights=None):
    if not len(values):
        return None
    squares = np.square(values)
    return {
        "rms": np.sqrt(
            np.mean(squares, axis=0)
            if weights is None
            else np.average(squares, weights=weights, axis=0)
        ),
        "maximum_absolute": np.max(np.abs(values), axis=0),
    }


def record_groups(folder):
    journal = inspect_journal(folder)
    groups = {}
    for row in journal["records"]:
        groups.setdefault(row["kind"], []).append(row["payload"])
    return groups, journal["torn_final_record"]


def nominal_utilization(packets, model):
    if not packets:
        return None
    steps = model.rk4(0.1, 4).map(8)
    tires = model.tire_diagnostics.map(136)
    max_per_axle = np.zeros(2)
    for packet in packets:
        x = np.asarray(packet["states"]).T
        u = np.asarray(packet["controls"]).T
        k = np.asarray(packet["curvatures"])[:-1]
        _, stages = steps(x[:, :-1], u, k)
        matrix = np.asarray(stages).reshape(6, 8, 16)
        sample = np.concatenate((matrix, x[:, 1:, None]), axis=2).reshape(6, 136)
        _, ratios = tires(sample, np.repeat(u, 17, axis=1))
        max_per_axle = np.maximum(max_per_axle, np.max(np.asarray(ratios), axis=1))
    return max_per_axle


def case_metrics(folder, reference, model, parameters):
    status = read(folder / "summary.json") if (folder / "summary.json").is_file() else {}
    groups, torn = record_groups(folder)
    metrics = {
        "status": status,
        "raw_torn": torn,
        "diagnostics": groups.get("diagnostic", []),
    }
    backend = groups.get("original_backend", [])
    optimized = groups.get("optimizer_output", [])
    completed = [
        row
        for row in optimized
        if row["diagnostics"].get("optimizer_stage_success", row["diagnostics"].get("success"))
    ]
    metrics.update(
        solve_attempts=len(backend),
        optimizer_outcomes=dict(Counter(row["diagnostics"]["status"] for row in optimized)),
        admitted=len(completed),
        maximum_slack=max(
            (
                row["diagnostics"]["max_slack"]
                for row in completed
                if row["diagnostics"].get("max_slack") is not None
            ),
            default=None,
        ),
        mean_iterations=float(np.mean([row["diagnostics"]["iterations"] for row in optimized]))
        if optimized
        else None,
        backend=distribution([row["invocation"]["wall_s"] for row in backend]),
    )
    path = folder / "raw.json"
    if not path.is_file():
        return metrics, None
    raw = read(path)
    states = raw["states"]
    if not states:
        return metrics, None
    times = np.array([row["time"] for row in states])
    x = mapped(states, STATE_NAMES)
    target = np.array([reference_state(reference, parameters, row[4])[0] for row in x])
    tracking = wrapped_error(x, target)
    end = raw["lap_times"][0] if raw["lap_times"] else raw["end_time"]
    weights = np.maximum(0, np.diff(np.r_[times, end]))
    controls = raw["controls"]
    active = mapped(controls, ["error_" + name for name in STATE_NAMES])
    applied = mapped(controls, ("delta", "a_cmd"))
    nominal = mapped(controls, ("nominal_delta", "nominal_a_cmd"))
    feedback = mapped(controls, ("delta_correction", "acceleration_correction"))
    requested = mapped(controls, ("requested_delta", "requested_a_cmd"))
    desired = nominal + feedback if controls else nominal
    cfg = read(folder / "configuration.json")
    lo = cfg["actual_control_lower"]
    hi = cfg["actual_control_upper"]
    bounded = np.clip(desired, lo, hi) if controls else nominal
    plans = raw["plans"]
    accepted = [event for event in raw["handoffs"] if event["accepted"]]
    costs = [row for row in plans if not row.get("startup")]
    transitions = groups.get("handoff_transition", accepted)
    handoff_fields = (
        "state_jump",
        "nominal_input_jump",
        "desired_command_jump",
        "gain_jump",
    )
    latch_gaps = []
    began = {}
    for i, control in enumerate(controls):
        began.setdefault(control["plan_id"], i)
    for handoff in accepted:
        i = began.get(handoff["plan_id"])
        if i is not None and i > 0:
            latch_gaps.append((applied[i] - applied[i - 1]).tolist())
    span = times[-1] - times[0]
    n_release = len(groups.get("asap_release", raw["releases"]))
    packets = groups.get("original_candidate", raw.get("packets", []))
    reserve = cfg["nominal_reserve"]
    uses = nominal_utilization(packets, model)
    metrics.update(
        lap_times_s=raw["lap_times"],
        duration_s=end,
        last_progress_m=x[-1, 4],
        terminal_state=raw["terminal_state"],
        stop_reason=raw["stop_reason"],
        mean_speed_mps=float(np.average(np.hypot(x[:, 0], x[:, 1]), weights=weights))
        if weights.sum() > 0
        else None,
        max_speed_mps=float(np.hypot(x[:, 0], x[:, 1]).max()),
        planning_tracking=errors(tracking, weights if weights.sum() > 0 else None),
        active_tracking=errors(active),
        feedback=errors(feedback),
        command_min=applied.min(axis=0) if controls else None,
        command_max=applied.max(axis=0) if controls else None,
        command_variation_sum=np.abs(np.diff(applied, axis=0)).sum(axis=0) if controls else None,
        saturation_count=(np.abs(bounded - desired) > 1e-8).sum(axis=0) if controls else None,
        tracker_rate_clamp_count=int((np.abs(requested[:, 0] - bounded[:, 0]) > 1e-8).sum())
        if controls
        else None,
        apply_rate_clamp_count=int((np.abs(requested[:, 0] - applied[:, 0]) > 1e-8).sum())
        if controls
        else None,
        max_actual_axle_utilization=mapped(states, ("front_utilization", "rear_utilization")).max(
            axis=0
        ),
        max_nominal_axle_utilization=uses,
        nominal_reserve_utilization_violation=None
        if reserve is None or uses is None
        else bool(np.any(uses > reserve["utilization"] + 1e-7)),
        authority={
            "accepted": len(accepted),
            "rejected": len(raw["handoffs"]) - len(accepted),
            "missed": len(raw.get("misses", [])),
            "missed_tracker": len(raw.get("codriver_misses", [])),
            "fallback": len(raw.get("fallbacks", [])),
            "pending_at_end": raw["pending_at_end"],
            "stop_evidence": raw["failure"],
            "optimization_hz": len(backend) / span if span > 0 else None,
            "release_hz": n_release / span if span > 0 else None,
            "activation_hz": len(accepted) / span if span > 0 else None,
            "reserved_min_s": min((row["reserve"] for row in controls), default=None),
        },
        handoffs={
            k: errors(np.asarray([row[k] for row in transitions if k in row]))
            for k in handoff_fields
        },
        applied_handoff_jumps=errors(np.asarray(latch_gaps)),
        clocks={
            key: distribution([row[key] for row in costs if row.get(key) is not None])
            for key in (
                "solution_ready_wall_s",
                "prediction_time",
                "gain_time",
                "stitch_wall_s",
            )
        },
        tracker=distribution([row["total_time"] for row in controls]),
        max_application_delay_error_s=max(
            (abs(row["application_time"] - row["time"] - 0.005) for row in controls),
            default=None,
        ),
        reference_coverage={
            "s_min": x[0, 4],
            "s_max": x[-1, 4],
            "state_observations": len(x),
        },
    )
    return metrics, {"time": times, "x": x, "error": tracking, "raw": raw}


def compare(base, target):
    if not base or not target:
        return None
    lo = max(base["x"][0, 4], target["x"][0, 4])
    hi = min(base["x"][-1, 4], target["x"][-1, 4])
    if hi <= lo:
        return None
    check_grid = np.linspace(lo, hi, int((hi - lo) / 0.05) + 2)
    valid = []
    for sample in (base, target):
        s = sample["x"][:, 4]
        if np.any(np.diff(s) <= 0):
            return {
                "disposition": "inconclusive; nonmonotone recorded progress",
                "progress_m": [lo, hi],
            }
        valid.append(
            errors(np.column_stack([np.interp(check_grid, s, ch) for ch in sample["error"].T]))
        )
    return {"progress_m": [lo, hi], "reference_error": valid}


def disturbance(base, perturbed):
    triggers = [
        row for row in perturbed["raw"]["triggers"] if row["kind"] == "approved_state_perturbation"
    ]
    if not triggers:
        return {"status": "injection unavailable"}
    t0 = triggers[0]["time"]
    time = perturbed["time"]
    x = perturbed["x"]
    s = base["x"][:, 4]
    mask = (
        (time >= t0 - 1e-10) & (time <= t0 + 2.0 + 1e-10) & (x[:, 4] >= s[0]) & (x[:, 4] <= s[-1])
    )
    t = time[mask] - t0
    if not len(t) or np.any(np.diff(s) <= 0):
        return {"status": "insufficient reference coverage"}
    y = wrapped_error(
        x[mask],
        np.column_stack([np.interp(x[mask, 4], s, channel) for channel in base["x"].T]),
    )
    good = (np.abs(y[:, 5]) <= 0.010) & (np.abs(y[:, 3]) <= 0.02)
    recovered = None
    for i, start in enumerate(t):
        j = int(np.searchsorted(t, start + 0.30 - 1e-10))
        if j < len(t) and good[i : j + 1].all():
            recovered = float(start)
            break
    control = [r for r in perturbed["raw"]["controls"] if t0 <= r["time"] <= t0 + 2.0]
    return {
        "status": (
            "recovered"
            if recovered is not None
            else "window censored"
            if t[-1] < 1.99
            else "did not recover"
        ),
        "injection": triggers[0],
        "recorded_window_s": t[-1],
        "recovery_s": recovered,
        "excess": errors(y),
        "lateral_integral_m_s": np.trapezoid(np.abs(y[:, 5]), t),
        "feedback": errors(mapped(control, ("delta_correction", "acceleration_correction"))),
        "peak_actual_axle_utilization": mapped(
            [r for r in perturbed["raw"]["states"] if t0 <= r["time"] <= t0 + 2.0],
            ("front_utilization", "rear_utilization"),
        ).max(axis=0),
        "accepted_handoffs_in_window": sum(
            r["accepted"] and t0 <= r["time"] <= t0 + 2.0 for r in perturbed["raw"]["handoffs"]
        ),
        "t": t,
        "excess_ey": y[:, 5],
        "excess_epsi": y[:, 3],
    }


def main():
    from time import monotonic

    started = monotonic()
    from apex.physics_v2.symbolic import SymbolicBicycleV2

    parameters, tire, _, reference, *_ = inputs("G2G10")
    model = SymbolicBicycleV2(parameters, tire)
    ledger = read(OUT / "study-ledger.json")
    stats, traces = {}, {}
    for attempt in ledger["attempts"]:
        name = attempt["id"]
        stats[name], data = case_metrics(OUT / name, reference, model, parameters)
        if data:
            traces[name] = data
    comparisons = {}
    for candidate in ("ASAP-JIT", "ASAP-R-JIT"):
        pair = compare(traces.get("A-JIT"), traces.get(candidate))
        complete = all(
            stats.get(v, {}).get("status", {}).get("outcome") == "lap_completed"
            for v in ("A-JIT", candidate)
        )
        screen = None
        if complete:
            a = stats["A-JIT"]
            b = stats[candidate]
            ar = a["planning_tracking"]["rms"][[5, 3, 0]]
            br = b["planning_tracking"]["rms"][[5, 3, 0]]
            screen = {
                "tracking_passing": bool(
                    (br - ar <= np.maximum(ar * 0.1, [0.005, 0.01, 0.05])).all()
                ),
                "lap_increase_s": b["lap_times_s"][0] - a["lap_times_s"][0],
                "lap_time_allowance_s": None
                if candidate == "ASAP-R-JIT"
                else max(a["lap_times_s"][0] * 0.02, 0.10),
                "lap_time_assessed_as_performance_cost": candidate == "ASAP-R-JIT",
                "normalized_miss_increase_per_s": b["authority"]["missed"] / b["duration_s"]
                - a["authority"]["missed"] / a["duration_s"],
            }
        if screen is not None:
            screen["passing"] = (
                screen["tracking_passing"]
                and screen["normalized_miss_increase_per_s"] <= 0.05
                and (
                    screen["lap_time_allowance_s"] is None
                    or screen["lap_increase_s"] <= screen["lap_time_allowance_s"]
                )
            )
        comparisons[candidate] = {
            "common": pair,
            "complete_laps_available": complete,
            "screen": screen,
        }
    disturbed = {
        name: disturbance(traces[name[:-2]], trace)
        for name, trace in traces.items()
        if name.endswith("-D") and name[:-2] in traces
    }
    eligible = [
        name
        for name, case in stats.items()
        if not name.endswith("-D")
        and case["status"].get("outcome") == "lap_completed"
        and case.get("nominal_reserve_utilization_violation") is not True
    ]
    for name in eligible:
        trace = traces[name]
        indices = (
            np.searchsorted(
                trace["time"],
                np.arange(0.0, min(12.0, trace["time"][-1]), 0.01),
                side="right",
            )
            - 1
        )
        authority_fixture = {
            "schema": "apex.architecture-closure.target-state-replay/1",
            "source_revision": ledger["source"]["revision"],
            "case": name,
            "sampling_s": 0.01,
            "times_s": trace["time"][indices],
            "states": trace["x"][indices],
            "authority": (
                "retained state at or before each replay instant, independent of replayed commands"
            ),
        }
        write(OUT / f"{name}.target_states.json", authority_fixture)
    result = {
        "source": ledger["source"],
        "reserve_installation": read(RECOVERY / "ledger.json")["status"],
        "per_case": stats,
        "comparisons": comparisons,
        "disturbances": disturbed,
        "eligible_for_prepared_target": eligible,
        "omissions": ledger["omissions"],
        "semantics": "matched synthetic trace, not physical qualification",
        "elapsed_s": monotonic() - started,
    }
    write(OUT / "analysis.json", result)
    print(
        json.dumps(
            {
                "cases": {k: v["status"].get("outcome") for k, v in stats.items()},
                "eligible": eligible,
                "elapsed_s": result["elapsed_s"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
