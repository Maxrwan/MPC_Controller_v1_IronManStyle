"""Actual application intervals are distinct from held-command physics samples."""

import numpy as np
import pytest

from experiments.sirl.config import Protocol
from experiments.sirl.metrics import applied_rate_activity, compare


def test_applied_rate_uses_actual_latch_times():
    raw = dict(
        plans=[dict(prepositioned_control=[0.0, 0.0])],
        controls=[
            dict(application_time=0.005, delta=0.005),
            dict(application_time=0.015, delta=0.015),
            dict(application_time=0.025, delta=0.015),
        ],
    )
    result = applied_rate_activity(raw, 0, 0.025)
    assert result["steering_rate_peak_radps"] == pytest.approx(1.0)
    assert result["steering_rate_rms_radps"] == pytest.approx(np.sqrt(0.6))
    assert result["steering_total_variation_rad"] == pytest.approx(0.015)
    raw["controls"][1]["application_time"] = 0.005
    with pytest.raises(ValueError):
        applied_rate_activity(raw, 0, 0.025)


def test_improved_command_tracking_cannot_substitute_for_target_improvement():
    baseline = dict(
        eligible=True,
        reasons=[],
        target_error=dict(rms=0.02, peak=0.04, p95=0.03),
        minimum_center_clearance_m=0.3,
        steering_rms_rad=0.1,
        steering_total_variation_rad=1,
        steering_rate_rms_radps=0.2,
        error_spatial_total_variation_m=0.1,
        near_saturation_s=0,
        preparation_time_s=dict(p95=0.04),
        tracker_time_s=dict(p95=0.001),
    )
    candidate = {
        **baseline,
        "reasons": [],
        "commanded_error": dict(rms=0.0001),
        "target_error": dict(rms=0.021, peak=0.04, p95=0.03),
    }
    decision = compare(baseline, candidate, Protocol())
    assert not decision["retain"]
    assert "insufficient_target_relative_improvement" in decision["reasons"]
