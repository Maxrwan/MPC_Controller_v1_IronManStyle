"""Offline realized prediction/adoption metrics; no controller or reference solve."""

from math import isfinite, sqrt

from physics_refinement_v2.completion import number


def prediction_report(result, track_length):
    """Reuse Task007C interpolation and accepted-packet/startup policy at original step 4."""
    import numpy as np
    import pandas as pd
    from task007c_resume.physics import prediction_errors

    from apex.state import STATE_NAMES

    packets, states = result.get("packets", []), result.get("states", [])
    truth_valid = (
        bool(states)
        and all(
            number(row.get("time")) and all(number(row.get(name)) for name in STATE_NAMES)
            for row in states
        )
        and all(a["time"] < b["time"] for a, b in zip(states, states[1:]))
    )
    statuses = {
        h["plan_id"]: "accepted" if h["accepted"] else "rejected"
        for h in result.get("handoffs", [])
    }
    if result.get("startup_packet_accepted", False):
        statuses[0] = "accepted"
    excluded, eligible, usable = [], [], []
    accepted = [p for p in packets if statuses.get(p["plan_id"]) == "accepted"]
    for packet in packets:
        plan_id, stamp = packet["plan_id"], packet.get("timestamps", [])
        status = statuses.get(plan_id, "pending")
        reason = None
        if status != "accepted":
            reason = status + "_packet"
        elif (
            len(stamp) <= 4
            or not number(packet.get("intended_handoff_time"))
            or abs(stamp[0] - packet["intended_handoff_time"]) > 1e-9
            or abs(stamp[4] - stamp[0] - 0.4) > 1e-9
        ):
            reason = "original_fourth_step_identity_unavailable"
        elif not truth_valid:
            reason = (
                "no_recorded_physical_truth"
                if not states
                else "nonfinite_or_missing_recorded_truth"
            )
        elif stamp[4] < states[0]["time"]:
            reason = "target_before_recorded_truth"
        elif stamp[4] > states[-1]["time"]:
            reason = "post_termination_or_unrecorded_target"
        if reason is not None:
            excluded.append(
                dict(
                    plan_id=plan_id,
                    packet_status=status,
                    reason=reason,
                    target_time=None if len(stamp) <= 4 else stamp[4],
                )
            )
        else:
            usable.append(packet)
    if usable:
        frame = pd.DataFrame(states)
        errors = prediction_errors(frame, usable)
        fourth = errors[errors.step == 4]
        for row in fourth.to_dict(orient="records"):
            packet = next(p for p in usable if p["plan_id"] == row["plan_id"])
            row["nominal_origin_time"] = packet["timestamps"][0]
            row["actual_s_abs"] = float(np.interp(row["time"], frame.time, frame.s_abs))
            eligible.append(row)
    bins = [0] * 8  # Predeclared equal spatial bins; no favorable resampling.
    per_lap = {}
    for row in eligible:
        sector = min(7, int((row["actual_s_abs"] % track_length) / track_length * 8))
        bins[sector] += 1
        lap = str(int(row["actual_s_abs"] // track_length))
        per_lap.setdefault(lap, [0] * 8)[sector] += 1
    channels = {
        name: (sqrt(sum(row[name] ** 2 for row in eligible) / len(eligible)) if eligible else None)
        for name in STATE_NAMES
    }
    return dict(
        definition="Task007C accepted original fourth-step realized errors; startup included",
        accepted_packet_count=len(accepted),
        eligible_fourth_step_count=len(eligible),
        excluded_predictions=excluded,
        individual_six_channel_errors=eligible,
        rms_by_channel=channels,
        selected_prediction_rms_m=channels["e_y"],
        coverage=dict(
            equal_spatial_bins=8,
            eligible_counts_by_bin=bins,
            eligible_counts_by_lap_and_bin=per_lap,
            actual_progress_range_m=(
                [min(r["actual_s_abs"] for r in eligible), max(r["actual_s_abs"] for r in eligible)]
                if eligible
                else None
            ),
            observed_truth_time_range_s=(
                [states[0]["time"], states[-1]["time"]] if states else None
            ),
            all_bins_observed=all(bins),
        ),
        caveat="Realized closed-loop error includes subsequent replanning and tracking.",
    )


def relative_change(baseline, candidate):
    """Lower is better. Do not conceal a zero/unavailable denominator with epsilon."""
    if not all(number(v) and v >= 0 for v in (baseline, candidate)):
        return dict(
            available=False, improvement=None, improvement_qualifies=False, degradation_fails=False
        )
    if baseline == 0:
        return dict(
            available=True,
            improvement=0.0 if candidate == 0 else None,
            improvement_qualifies=False,
            degradation_fails=candidate > 0,
        )
    improvement = (baseline - candidate) / baseline
    return dict(
        available=True,
        improvement=improvement,
        improvement_qualifies=candidate <= 0.9 * baseline,
        degradation_fails=candidate > 1.1 * baseline,
    )


def adoption_decision(baseline, candidate, *, comparable_coverage=False):
    """Coverage is an explicit scientific assessment; missing channels are never dropped."""
    keys = ("lateral_rms", "prediction_rms", "iterations_mean")
    changes = {key: relative_change(baseline.get(key), candidate.get(key)) for key in keys}
    if not comparable_coverage or not all(c["available"] for c in changes.values()):
        status = "INCONCLUSIVE"
    elif any(c["degradation_fails"] for c in changes.values()):
        status = "DO_NOT_ADOPT"
    elif any(c["improvement_qualifies"] for c in changes.values()):
        status = "ADOPTION_METRICS_PASS_PENDING_SCIENTIFIC_GATES"
    else:
        status = "DO_NOT_ADOPT"
    return dict(status=status, relative_changes=changes)


def tracking_rms(rows, reference, end_time):
    if not rows or not number(end_time):
        return None
    total, squared = 0.0, [0.0] * 3
    for i, row in enumerate(rows):
        weight = (rows[i + 1]["time"] if i + 1 < len(rows) else end_time) - row["time"]
        goal = reference.sample(row["s_abs"])
        error = [
            row[name] - goal[field]
            for name, field in (
                ("e_y", "e_y_ref_m"),
                ("e_psi", "e_psi_ref_rad"),
                ("vx", "v_ref_mps"),
            )
        ]
        if weight < 0 or not isfinite(weight) or not all(map(isfinite, error)):
            return None
        total += weight
        squared = [a + weight * b * b for a, b in zip(squared, error)]
    return [sqrt(v / total) for v in squared] if total > 0 else None


def iteration_mean(plans):
    values = []
    for event in plans:
        if event.get("optimizer_stage_success", event.get("success")):
            statistics = event.get("original_solver_statistics", event)
            value = statistics.get("iterations")
            if not number(value) or value < 0:
                return None
            values.append(value)
    return sum(values) / len(values) if values else None
