"""Scientific retention calculation; reference admission alone never grants retention."""

import numpy as np

from ..w2a.acceptance import paired
from .config import AccelerationConfig


def evaluate_candidate(baseline, candidate, baseline_reports, candidate_reports, mask, basis):
    result = paired(baseline, candidate, baseline_reports, candidate_reports, mask, basis)
    mask = np.asarray(mask, bool)
    if len({lap.provenance.record_id for lap in [*baseline, *candidate]}) != 4:
        raise ValueError("Independent baseline and candidate recordings required")

    def positive(lap):
        return np.maximum(lap.realized_vx_mps[mask] - lap.requested_speed_mps[mask], 0)

    base = [float(np.sqrt(np.mean(positive(lap) ** 2))) for lap in baseline]
    tested = [float(np.sqrt(np.mean(positive(lap) ** 2))) for lap in candidate]
    scatter = float(
        np.sqrt(np.mean((baseline[0].realized_vx_mps - baseline[1].realized_vx_mps) ** 2))
    )
    improvement = min(base) - max(tested)
    if improvement <= max(AccelerationConfig().speed_floor_mps, 2 * scatter):
        result["reasons"].append("insufficient_positive_speed_excess_improvement")
    result.update(
        retain=not result["reasons"],
        positive_speed_excess_improvement_mps=improvement,
        baseline_speed_excess_rms_mps=base,
        candidate_speed_excess_rms_mps=tested,
    )
    return result
