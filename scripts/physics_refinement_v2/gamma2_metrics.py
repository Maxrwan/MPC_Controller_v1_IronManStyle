"""Predeclared gamma-2 assessment; native truth, whole-run primary and separate laps."""

from math import sqrt

from task007d.metrics import chronology

from apex.coordinates.angles import wrap_angle
from physics_refinement_v2.completion import assess_completion, scientific_gate
from physics_refinement_v2.metrics import iteration_mean, prediction_report, tracking_rms


def window_tracking(raw, reference, start, end):
    total, squares = 0.0, [0.0, 0.0, 0.0]
    for i, row in enumerate(raw["states"]):
        right = raw["states"][i + 1]["time"] if i + 1 < len(raw["states"]) else raw["end_time"]
        weight = max(0.0, min(right, end) - max(row["time"], start))
        if not weight:
            continue
        goal = reference.sample(row["s_abs"])
        error = [
            row["e_y"] - goal["e_y_ref_m"],
            wrap_angle(row["e_psi"] - goal["e_psi_ref_rad"]),
            row["vx"] - goal["v_ref_mps"],
        ]
        total += weight
        squares = [a + weight * b * b for a, b in zip(squares, error)]
    return [sqrt(v / total) for v in squares] if total > 0 else None


def assess(raw, journal, reference, source, track, case, initial, forecast_matches, threads):
    completion = assess_completion(raw, case, track.length, expected_initial=initial)
    tracking = tracking_rms(raw["states"], reference, raw["end_time"])
    prediction = prediction_report(raw, track.length)
    iterations = iteration_mean(journal)
    issues = chronology(raw)
    for a, b in zip(raw["plans"], raw["plans"][1:]):
        if a["completion_time"] > b["release_time"] + 1e-8:
            issues.append(dict(kind="overlapping_preparations", plan_id=b["plan_id"]))
    reserves = [r["reserve"] for r in raw["reserves"]]
    criteria = dict(
        scientific_gate=scientific_gate(
            raw, completion, tracking is not None and iterations is not None
        ),
        strict_slack=bool(journal)
        and all(p.get("max_slack") is not None and p["max_slack"] <= 1e-6 for p in journal),
        no_handoff_rejection=all(h["accepted"] for h in raw["handoffs"]),
        no_chronology_or_authority_issues=not issues,
        positive_trajectory_reserve=bool(reserves) and min(reserves) > 0,
        captured_legacy_A_forecasts_reproduce=bool(forecast_matches) and all(forecast_matches),
        observed_SINGLE=sorted(set(threads)) == [1],
        no_boundary_violation=bool(raw["states"])
        and not any(r["boundary_violation"] for r in raw["states"]),
        utilization=bool(raw["states"])
        and max(max(r["front_utilization"], r["rear_utilization"]) for r in raw["states"])
        <= 1 + 1e-9,
    )
    laps = []
    start = 0.0
    for i, end in enumerate(completion["reconciled_crossing_times_s"]):
        rows = [e for e in prediction["individual_six_channel_errors"] if start <= e["time"] < end]
        plans = [p for p in journal if start <= p["release_time"] < end]
        laps.append(
            dict(
                lap=i + 1,
                start_time=start,
                end_time=end,
                duration=end - start,
                tracking_rms=window_tracking(raw, reference, start, end),
                common_geometric_heading_rms=window_tracking(raw, source, start, end)[1],
                prediction_eligible_count=len(rows),
                prediction_ey_rms=(
                    sqrt(sum(r["e_y"] ** 2 for r in rows) / len(rows)) if rows else None
                ),
                optimizer_iterations_mean=iteration_mean(plans),
            )
        )
        start = end
    return dict(
        pass_gate=all(criteria.values()),
        criteria=criteria,
        completion=completion,
        primary_population=(
            "whole confirmed two-lap run; startup and available optimizer work included"
        ),
        rms_ey_epsi_vx=tracking,
        common_geometric_rms_ey_epsi_vx=tracking_rms(raw["states"], source, raw["end_time"]),
        iterations_mean=iterations,
        prediction=prediction,
        laps=laps,
        chronology_issues=issues,
        forecast_matches=forecast_matches,
        min_reserve_s=min(reserves) if reserves else None,
        heading_reference_caveat=(
            "Selected body-heading references differ for enrichment; "
            "common-geometric heading is a separate diagnostic."
        ),
    )
