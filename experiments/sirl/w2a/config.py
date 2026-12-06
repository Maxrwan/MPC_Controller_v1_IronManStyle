"""Fixed prospective W2-A health, acceptance and resource contract (standard library only)."""

from dataclasses import dataclass

REVIEW = "4b5d057c9c791a1d617eaeeeef64c5b6311f4571"
SCHEMA = "apex-sirl-w2a-trial/1"
ALLOCATION = "PRIMARY-APEX-SIRL-W2-A-3600s-14-attempts"


@dataclass(frozen=True)
class W2Protocol:
    pilot_start_m: float = 8.0
    pilot_window_m: tuple = (18.0, 31.0)
    pilot_exit_m: float = 35.0
    pilot_duration_s: float = 18.0
    full_duration_s: float = 160.0
    measurement_floor_m: float = 0.0001
    repeatability_m: float = 0.0001
    utilization_repeatability: float = 0.03
    utilization_improvement_floor: float = 0.005
    seam_limit_m: float = 0.001
    maximum_slack_m: float = 1e-6
    peak_fraction: float = 0.05
    clearance_loss_m: float = 0.005
    activity_fraction: float = 0.10
    timing_fraction: float = 0.25
    lap_penalty_fraction: float = 0.05
    utilization_peak_increase: float = 0.01
    near_saturation_increase_s: float = 0.01
    matched_lap_fraction: float = 0.01
    numerical_wall_s: float = 3600.0
    maximum_trials: int = 14
    trial_wall_s: float = 900.0
    trial_cpu_s: int = 720
    rss_bytes: int = 768 * 2**20
    trial_output_bytes: int = 256 * 2**20
    total_output_bytes: int = 4 * 2**30
    assessment_mode: str = "controlled_offline_w1_b"


def capability():
    from ..velocity.config import Capability

    return Capability(0.65, 0.85, 1.90, 1.962, 0.30, 0.4, 1.0)
