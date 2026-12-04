"""Immutable-target metrics and explicit numerical eligibility; no acceptance promotion."""

import numpy as np

from .alignment import align, native_samples


def distribution(values):
    values = np.asarray(values, dtype=float)
    if not len(values) or not np.isfinite(values).all():
        raise ValueError("Missing/nonfinite metric evidence")
    return dict(
        rms=float(np.sqrt(np.mean(values**2))),
        peak=float(max(abs(values))),
        p95=float(np.quantile(abs(values), 0.95)),
    )


def applied_rate_activity(raw, start, end):
    """Finite applied increments / actual latch intervals, not physics sample spacing."""
    initial = raw["plans"][0]["prepositioned_control"][0]
    applications = [(0.0, initial)] + [(v["application_time"], v["delta"]) for v in raw["controls"]]
    times, delta = np.array(applications).T
    dt = np.diff(times)
    if not np.isfinite(applications).all() or np.any(dt <= 0):
        raise ValueError("Invalid actual application history")
    change = np.diff(delta)
    overlap = np.maximum(0, np.minimum(times[1:], end) - np.maximum(times[:-1], start))
    valid = overlap > 0
    if not valid.any():
        raise ValueError("No applied-rate support")
    rate = change / dt
    return dict(
        steering_total_variation_rad=float(
            sum(abs(change[(times[1:] >= start) & (times[1:] < end)]))
        ),
        steering_rate_rms_radps=float(np.sqrt(overlap @ rate**2 / overlap.sum())),
        steering_rate_peak_radps=float(max(abs(rate[valid]))),
    )


def analyze(raw, segments, target, commanded, basis, protocol, full):
    from task007d.metrics import chronology

    reasons = []
    expected = "target_laps" if full else "duration"
    if raw.get("failure") or raw.get("stop_reason") != expected:
        reasons.append("runtime_failure_or_incomplete_trial")
    if raw.get("fallbacks"):
        reasons.append("fallback_activation")
    for key in ("misses", "codriver_misses"):
        if raw.get(key):
            reasons.append(key)
    plans, controls, states = raw.get("plans", []), raw.get("controls", []), raw.get("states", [])
    if not plans or any(not p.get("success", False) for p in plans):
        reasons.append("solver_or_preparation_failure")
    slacks = [p.get("max_slack") for p in plans]
    if not slacks or any(v is None or not np.isfinite(v) for v in slacks):
        reasons.append("missing_slack_evidence")
    elif max(slacks) > protocol.maximum_slack_m:
        reasons.append("corridor_slack_limit")
    if any(r.get("boundary_violation") for r in states):
        reasons.append("boundary_violation")
    if any(c.get("computational_deadline_exceeded") for c in controls):
        reasons.append("host_codriver_deadline_exceeded")
    if any(not h["accepted"] for h in raw.get("handoffs", [])):
        reasons.append("handoff_rejection")
    issues = chronology(raw) if states and controls else ["missing_chronology"]
    if issues:
        reasons.append("native_chronology")
    report = dict(
        eligible=False,
        reasons=reasons,
        stop_reason=raw.get("stop_reason"),
        failure=raw.get("failure"),
        solver_count=len(plans),
        solver_failures=sum(not p.get("success", False) for p in plans),
        host_codriver_deadline_exceedances=sum(
            bool(c.get("computational_deadline_exceeded")) for c in controls
        ),
        boundary_violations=sum(bool(r.get("boundary_violation")) for r in states),
        completed_lap=full and raw.get("stop_reason") == "target_laps",
        planner_misses=len(raw.get("misses", [])),
        codriver_misses=len(raw.get("codriver_misses", [])),
        fallback_count=len(raw.get("fallbacks", [])),
        maximum_slack_m=max(slacks) if slacks and all(v is not None for v in slacks) else None,
        chronology_issues=issues,
    )
    if not segments:
        return report, None
    t, x = native_samples(segments)
    final_s, final_y = x[-1, 4] % target.length, x[-1, 5]
    if not -target.track.right_width(final_s) <= final_y <= target.track.left_width(final_s):
        reasons.append("terminal_boundary_violation")
    report.update(progress_start_m=float(x[0, 4]), progress_end_m=float(x[-1, 4]))
    if not full and x[-1, 4] < protocol.pilot_exit_m:
        reasons.append("inadequate_pilot_exit")
    stations = (
        target.length + basis.grid
        if full
        else np.arange(*protocol.pilot_window_m, target.length / len(basis.grid))
    )
    try:
        spatial = align(segments, stations)
    except ValueError as error:
        reasons.append("spatial_coverage: " + str(error))
        return report, None
    s = spatial["stations_m"]
    original = target.splines["e_y_ref_m"](s % target.length)
    command = commanded.splines["e_y_ref_m"](s % target.length)
    error = spatial["actual_offset_m"] - original
    command_error = spatial["actual_offset_m"] - command
    spatial.update(
        target_offset_m=original,
        commanded_offset_m=command,
        target_error_m=error,
        commanded_error_m=command_error,
    )
    report.update(target_error=distribution(error), commanded_error=distribution(command_error))
    start_s, end_s = (target.length, 2 * target.length) if full else protocol.pilot_window_m
    ends = align(segments, np.array([start_s, end_s]))
    start, end = ends["time_s"]
    report["lap_time_s"] = float(end - start) if full else None
    if full:
        seam = ends["actual_offset_m"] - target.splines["e_y_ref_m"]([0, 0])
        report["seam_discrepancy_m"] = float(abs(seam[1] - seam[0]))
        if report["seam_discrepancy_m"] > protocol.seam_limit_m:
            reasons.append("nonperiodic_realized_seam")
    chosen = [v for v in segments if v["end"] > start and v["start"] < end]
    durations = np.array([min(v["end"], end) - max(v["start"], start) for v in chosen])
    commands = np.array([v["control"] for v in chosen])
    utilization = np.array([[v["front_utilization"], v["rear_utilization"]] for v in chosen])
    native = [r for r in states if start <= r["time"] < end]
    clearance = [
        min(
            target.track.left_width(r["s_abs"] % target.length) - r["e_y"],
            target.track.right_width(r["s_abs"] % target.length) + r["e_y"],
        )
        for r in native
    ]
    delta = commands[:, 0]
    report.update(
        minimum_center_clearance_m=float(min(clearance)),
        steering_rms_rad=float(np.sqrt(durations @ delta**2 / durations.sum())),
        error_spatial_total_variation_m=float(sum(abs(np.diff(error)))),
        front_utilization_peak=float(max(utilization[:, 0])),
        rear_utilization_peak=float(max(utilization[:, 1])),
        near_saturation_s=float(durations @ np.any(utilization >= 0.98, axis=1)),
        solve_time_s=distribution([p["solve_time"] for p in plans]),
        preparation_time_s=distribution([p["planner_total_time"] for p in plans]),
        gain_preparation_time_s=distribution([p["gain_time"] for p in plans]),
        tracker_time_s=distribution([v["total_time"] for v in controls]),
        simulated_seconds=float(t[-1]),
    )
    report.update(applied_rate_activity(raw, start, end))
    if report["steering_rate_peak_radps"] > 1.0 + 1e-9:
        reasons.append("actual_application_steering_rate_limit")
    # Representation is a diagnostic, never a claim that G=I.
    phi = basis.evaluate(s % target.length)
    fitted = np.linalg.lstsq(phi, error, rcond=1e-12)[0]
    report["basis_fit_residual_rms_m"] = distribution(error - phi @ fitted)["rms"]
    report["eligible"] = not reasons
    return report, spatial


def compare(previous, candidate, protocol, repeatability=0.0):
    reasons = list(candidate["reasons"])
    if not previous["eligible"] or not candidate["eligible"]:
        reasons.append("ineligible_comparison")
        return dict(retain=False, reasons=reasons)
    a, b = previous, candidate
    improvement = a["target_error"]["rms"] - b["target_error"]["rms"]
    if improvement <= max(protocol.measurement_floor_m, 2 * repeatability):
        reasons.append("insufficient_target_relative_improvement")
    for metric in ("peak", "p95"):
        if b["target_error"][metric] > a["target_error"][metric] * (1 + protocol.peak_fraction):
            reasons.append("tracking_" + metric + "_deterioration")
    if (
        b["minimum_center_clearance_m"]
        < a["minimum_center_clearance_m"] - protocol.clearance_loss_m
    ):
        reasons.append("clearance_deterioration")
    for metric in (
        "steering_rms_rad",
        "steering_total_variation_rad",
        "steering_rate_rms_radps",
        "error_spatial_total_variation_m",
    ):
        if b[metric] > max(a[metric] * (1 + protocol.activity_fraction), 1e-12):
            reasons.append(metric + "_deterioration")
    if b["near_saturation_s"] > a["near_saturation_s"] + 0.01:
        reasons.append("near_saturation_deterioration")
    for metric in ("preparation_time_s", "tracker_time_s"):
        if b[metric]["p95"] > a[metric]["p95"] * (1 + protocol.timing_fraction):
            reasons.append(metric + "_review_required")
    return dict(
        retain=not reasons,
        reasons=reasons,
        improvement_m=improvement,
        improvement_fraction=improvement / a["target_error"]["rms"],
    )
