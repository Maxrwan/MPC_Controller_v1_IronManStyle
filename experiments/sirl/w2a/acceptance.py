"""Prospective single-update paired acceptance, fixed baseline region and independent gates."""

from dataclasses import asdict

import numpy as np

from ..metrics import compare
from ..velocity.observations import validate_pair
from .config import W2Protocol

TIMING = {"preparation_time_s_review_required", "tracker_time_s_review_required"}


def nondegradation(baseline, candidate, protocol=W2Protocol()):
    legacy = compare(baseline, candidate, protocol)
    reasons = [
        r
        for r in legacy["reasons"]
        if r not in TIMING | {"insufficient_target_relative_improvement"}
    ]
    if baseline.get("lap_time_s") is not None and candidate.get("lap_time_s") is not None:
        if candidate["lap_time_s"] > baseline["lap_time_s"] * (1 + protocol.lap_penalty_fraction):
            reasons.append("lap_time_penalty")
        old = max(baseline["front_utilization_peak"], baseline["rear_utilization_peak"])
        new = max(candidate["front_utilization_peak"], candidate["rear_utilization_peak"])
        if new > old + protocol.utilization_peak_increase:
            reasons.append("peak_utilization_deterioration")
    return dict(
        eligible=not reasons,
        reasons=reasons,
        host_timing_review=[r for r in legacy["reasons"] if r in TIMING],
        real_time_qualified=False,
    )


def comparable_across_references(baseline, candidate):
    a, b = asdict(baseline.context), asdict(candidate.context)
    a.pop("reference_id")
    b.pop("reference_id")
    if a != b:
        raise ValueError(
            "Candidate controller/plant/timing/initial/geometry context differs from baseline"
        )


def paired(
    baseline_laps,
    candidate_laps,
    baseline_reports,
    candidate_reports,
    mask,
    basis,
    protocol=W2Protocol(),
):
    validate_pair(*baseline_laps, basis)
    validate_pair(*candidate_laps, basis)
    comparable_across_references(baseline_laps[0], candidate_laps[0])
    mask = np.asarray(mask, dtype=bool)
    if mask.shape != basis.grid.shape or not mask.any():
        raise ValueError("Nonempty frozen baseline evaluation region required")
    scatter = float(np.sqrt(np.mean((baseline_laps[0].error_m - baseline_laps[1].error_m) ** 2)))
    candidate_scatter = float(
        np.sqrt(np.mean((candidate_laps[0].error_m - candidate_laps[1].error_m) ** 2))
    )
    base_p95 = [float(np.quantile(lap.utilization[mask], 0.95)) for lap in baseline_laps]
    candidate_p95 = [float(np.quantile(lap.utilization[mask], 0.95)) for lap in candidate_laps]
    baseline_rms = min(r["target_error"]["rms"] for r in baseline_reports)
    candidate_rms = max(r["target_error"]["rms"] for r in candidate_reports)
    rms_improvement = baseline_rms - candidate_rms
    utilization_improvement = min(base_p95) - max(candidate_p95)
    reasons = []
    if scatter > protocol.repeatability_m:
        reasons.append("baseline_error_repeatability")
    if candidate_scatter > protocol.repeatability_m:
        reasons.append("candidate_error_repeatability")
    if (
        np.max(abs(candidate_laps[0].utilization[mask] - candidate_laps[1].utilization[mask]))
        > protocol.utilization_repeatability
    ):
        reasons.append("candidate_utilization_repeatability")
    if rms_improvement <= max(protocol.measurement_floor_m, 2 * scatter):
        reasons.append("insufficient_RMS_single_update_response")
    if utilization_improvement <= max(
        protocol.utilization_improvement_floor, 2 * abs(base_p95[0] - base_p95[1])
    ):
        reasons.append("insufficient_utilization_single_update_response")
    nondeg = []
    for baseline in baseline_reports:
        for candidate in candidate_reports:
            decision = nondegradation(baseline, candidate, protocol)
            nondeg.append(decision)
            reasons.extend(decision["reasons"])
    baseline_count = int(mask.sum())
    candidate_count = max(
        int(np.sum(mask & (abs(lap.error_m) > max(0.002, 5 * scatter)) & (lap.utilization > 0.8)))
        for lap in candidate_laps
    )
    return dict(
        retain=not reasons,
        reasons=sorted(set(reasons)),
        disposition="FAVORABLE_SINGLE_UPDATE_RESPONSE" if not reasons else "REJECTED",
        RMS_improvement_m=rms_improvement,
        RMS_fraction=rms_improvement / baseline_rms,
        baseline_error_scatter_m=scatter,
        candidate_error_scatter_m=candidate_scatter,
        baseline_region_p95=base_p95,
        candidate_region_p95=candidate_p95,
        utilization_improvement=utilization_improvement,
        baseline_trigger_stations=baseline_count,
        candidate_trigger_stations_in_fixed_region=candidate_count,
        baseline_region_fixed=True,
        nondegradation=nondeg,
        stronger_descriptive_targets=dict(
            RMS_10_percent=rms_improvement / baseline_rms >= 0.10,
            utilization_10_percent=utilization_improvement / min(base_p95) >= 0.10,
            trigger_count_25_percent=1 - candidate_count / baseline_count >= 0.25,
        ),
        cumulative_velocity_learning_viability_established=False,
        real_time_qualified=False,
    )
