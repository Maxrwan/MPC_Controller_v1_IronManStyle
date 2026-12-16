"""Research settings are separate from the frozen controller configuration."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass

SOURCE = "48adbdf64d492592d15e23c917aca71fa58aa8a5"
TARGET = "configs/planning/task007b/gamma_1p000"
SCHEMA = "apex-sirl/1"


def identity(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


@dataclass(frozen=True)
class LearningConfig:
    knot_spacing_m: float = 0.5
    evaluation_spacing_m: float = 0.1
    gain: float = 0.25
    eta: float = 0.01
    correction_m: float = 0.05
    increment_m: float = 0.01
    coefficient_increment_m: float = 0.01
    slope: float = 0.05
    second_derivative_1pm: float = 0.10
    curvature_change_1pm: float = 0.10
    export_error_m: float = 1e-5

    def __post_init__(self):
        for value in asdict(self).values():
            if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
                raise ValueError("Finite positive learner settings required")
        if self.gain > 0.25:
            raise ValueError("W1 permits the initial gain or a smaller pilot-supported gain")
        caps = dict(
            correction_m=0.05,
            increment_m=0.01,
            coefficient_increment_m=0.01,
            slope=0.05,
            second_derivative_1pm=0.10,
            curvature_change_1pm=0.10,
        )
        if any(getattr(self, key) > cap for key, cap in caps.items()):
            raise ValueError("W1 correction restrictions cannot be enlarged")


@dataclass(frozen=True)
class Protocol:
    """Predeclared pilot gates; freeze a copy before formal comparison."""

    pilot_start_m: float = 8.0
    pilot_window_m: tuple = (18.0, 31.0)
    pilot_exit_m: float = 35.0
    pilot_duration_s: float = 18.0
    full_duration_s: float = 160.0
    mismatch_levels: tuple = (0.05, 0.10, 0.15)
    headroom_rms_m: float = 0.002
    mismatch_increase_m: float = 0.001
    measurement_floor_m: float = 0.0001
    seam_limit_m: float = 0.001
    maximum_slack_m: float = 1e-6
    improvement_fraction: float = 0.20
    peak_fraction: float = 0.05
    clearance_loss_m: float = 0.005
    activity_fraction: float = 0.10
    timing_fraction: float = 0.25
    numerical_wall_s: float = 7200.0
    trial_wall_s: float = 900.0
    trial_cpu_s: int = 720
    rss_bytes: int = 768 * 2**20
    trial_output_bytes: int = 256 * 2**20
    total_output_bytes: int = 4 * 2**30
    maximum_trials: int = 23
    maximum_updates: int = 6
    headroom_policy: str = "mismatch_increase"
    assessment_mode: str = "legacy"

    def __post_init__(self):
        values = asdict(self)
        if any(not math.isfinite(v) or v <= 0 for v in values.values() if isinstance(v, float)):
            raise ValueError("Invalid protocol")
        if not 0 < self.numerical_wall_s <= 7200 or self.maximum_updates > 6:
            raise ValueError("W1 budget cannot be increased")
        caps = dict(
            trial_wall_s=900,
            trial_cpu_s=720,
            rss_bytes=768 * 2**20,
            trial_output_bytes=256 * 2**20,
            total_output_bytes=4 * 2**30,
            maximum_trials=23,
        )
        if any(getattr(self, key) > cap for key, cap in caps.items()):
            raise ValueError("W1 resource ceilings cannot be increased")
        if not self.mismatch_levels or any(
            v not in (0.05, 0.10, 0.15) for v in self.mismatch_levels
        ):
            raise ValueError("Only the approved stiffness discrepancy is admitted")
        if self.headroom_policy not in ("mismatch_increase", "repeatable_target_error"):
            raise ValueError("Unknown scientific headroom policy")
        if self.headroom_policy == "repeatable_target_error" and tuple(self.mismatch_levels) != (
            0.15,
        ):
            raise ValueError("SIRL-W1-A permits only the selected 15% discrepancy")
        if self.assessment_mode not in ("legacy", "controlled_offline_w1_b"):
            raise ValueError("Unknown eligibility assessment mode")
        if self.assessment_mode == "controlled_offline_w1_b" and (
            self.headroom_policy != "repeatable_target_error"
            or tuple(self.mismatch_levels) != (0.15,)
        ):
            raise ValueError("W1-B is restricted to the selected controlled offline experiment")
