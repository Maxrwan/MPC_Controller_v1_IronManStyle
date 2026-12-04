"""Case-specific coverage assessment from retained observations, never simulation."""

from math import isclose, isfinite

from apex.state import STATE_NAMES

TIME_TOLERANCE = 1e-8  # Serialization/interpolation reconciliation, not a latency pass bound.


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def assess_completion(result, case, track_length, *, expected_initial=None):
    """Reconcile reported crossings with observed brackets and a confirmed endpoint."""
    reasons, crossings = [], []
    coverage = case["completion"]
    rows = result.get("states") or []
    initial = result.get("initial_state") or []
    endpoint = result.get("terminal_state", {})
    end = result.get("end_time")
    trace = []
    if not number(track_length) or track_length <= 0:
        reasons.append("invalid_track_length")
    if len(initial) != 6 or not all(number(v) for v in initial) or initial[4] != 0:
        reasons.append("common_zero_progress_origin_missing")
    if expected_initial is not None and initial != list(expected_initial):
        reasons.append("physical_origin_disagrees_with_prepared_identity")
    if not rows:
        reasons.append("empty_physical_history")
    else:
        for row in rows:
            time, progress = row.get("time"), row.get("s_abs")
            if not number(time) or not all(number(row.get(name)) for name in STATE_NAMES):
                reasons.append("nonfinite_or_missing_physical_history")
                break
            trace.append((time, progress))
        if trace and (trace[0][0] != 0 or trace[0][1] != 0):
            reasons.append("physical_history_does_not_start_at_common_origin")
        if rows and [rows[0].get(name) for name in STATE_NAMES] != initial:
            reasons.append("physical_history_initial_state_mismatch")
    final = endpoint.get("state") or []
    if (
        not number(end)
        or end <= 0
        or endpoint.get("time") != end
        or len(final) != 6
        or not all(number(v) for v in final)
    ):
        reasons.append("confirmed_terminal_state_missing_or_zero_duration")
    elif trace:
        if end > trace[-1][0]:
            trace.append((end, final[4]))
        elif end != trace[-1][0] or final[4] != trace[-1][1]:
            reasons.append("terminal_history_mismatch")
    if len(trace) > 1:
        intervals = [b[0] - a[0] for a, b in zip(trace, trace[1:])]
        if min(intervals) <= 0 or max(intervals) > 0.005 + TIME_TOLERANCE:
            reasons.append("physical_history_gap_or_invalid_chronology")
        if number(track_length) and track_length > 0:
            seam = track_length
            for (t0, s0), (t1, s1) in zip(trace, trace[1:]):
                while s0 < seam <= s1:
                    crossings.append(t0 + (t1 - t0) * (seam - s0) / (s1 - s0))
                    seam += track_length
    reported = result.get("lap_times") or []
    if not all(number(v) and v > 0 for v in reported):
        reasons.append("invalid_reported_lap_times")
    else:
        cumulative, total = [], 0.0
        for duration in reported:
            total += duration
            cumulative.append(total)
        if len(cumulative) != len(crossings) or any(
            not isclose(a, b, rel_tol=0, abs_tol=TIME_TOLERANCE)
            for a, b in zip(cumulative, crossings)
        ):
            reasons.append("reported_laps_disagree_with_retained_physical_progress")
    if coverage["kind"] == "laps":
        if len(crossings) != coverage["required_crossings"]:
            reasons.append("required_lap_coverage_not_completed")
        if result.get("stop_reason") != "target_laps":
            reasons.append("required_lap_termination_not_observed")
    elif coverage["kind"] == "window":
        if not number(end) or not isclose(
            end, coverage["duration_s"], rel_tol=0, abs_tol=TIME_TOLERANCE
        ):
            reasons.append("required_diagnostic_window_not_completed")
        if result.get("stop_reason") != "duration":
            reasons.append("required_window_termination_not_observed")
    else:
        reasons.append("unknown_completion_contract")
    if number(end) and end > case["duration_limit_s"] + TIME_TOLERANCE:
        reasons.append("physical_duration_ceiling_exceeded")
    disturbance = case.get("disturbance_time_s")
    if disturbance is not None:
        observed = [
            r for r in result.get("triggers", []) if r.get("kind") == "approved_state_perturbation"
        ]
        if len(observed) != 1:
            reasons.append("specified_disturbance_not_observed_once")
        else:
            event = observed[0]
            before, after = event.get("before", []), event.get("after", [])
            applied = (
                number(event.get("time"))
                and isclose(event["time"], disturbance, rel_tol=0, abs_tol=1e-10)
                and event.get("delta_ey") == case["disturbance_ey_m"]
                and event.get("delta_heading") == case["disturbance_heading_rad"]
                and len(before) == len(after) == 6
                and all(number(v) for v in before + after)
            )
            if applied:
                heading_change = (after[3] - before[3] + 3.141592653589793) % (
                    2 * 3.141592653589793
                ) - 3.141592653589793
                applied = (
                    isclose(
                        after[5] - before[5], case["disturbance_ey_m"], rel_tol=0, abs_tol=1e-12
                    )
                    and isclose(
                        heading_change, case["disturbance_heading_rad"], rel_tol=0, abs_tol=1e-12
                    )
                    and all(before[i] == after[i] for i in (0, 1, 2, 4))
                )
                observed_state = next(
                    (r for r in rows if abs(r["time"] - disturbance) <= TIME_TOLERANCE), None
                )
                applied = (
                    applied
                    and observed_state is not None
                    and all(
                        number(observed_state.get(name))
                        and isclose(observed_state[name], after[i], rel_tol=0, abs_tol=1e-10)
                        for i, name in enumerate(STATE_NAMES)
                    )
                )
            if not applied:
                reasons.append("disturbance_details_disagree_with_contract")
            if not number(end) or end - disturbance < coverage["post_disturbance_s"] - (
                TIME_TOLERANCE
            ):
                reasons.append("post_disturbance_observation_censored")
    return dict(
        complete=not reasons,
        disposition="COMPLETE" if not reasons else "CENSORED_OR_INVALID_EVIDENCE",
        reasons=reasons,
        reconciled_crossing_times_s=crossings,
        reported_lap_times_s=reported,
        last_confirmed_physical_time=end,
    )


def scientific_gate(result, completion, metrics_available):
    """Timing/reserve/continuity rejections remain distinct from model invalidity."""
    return bool(
        completion["complete"]
        and metrics_available
        and not result.get("failure")
        and not result.get("fallbacks")
        and bool(result.get("plans"))
        and all(p.get("success") for p in result["plans"])
        and not any(h.get("rejection_kind") == "model_invalid" for h in result.get("handoffs", []))
    )
