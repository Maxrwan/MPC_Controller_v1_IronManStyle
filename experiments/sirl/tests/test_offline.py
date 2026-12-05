"""Controlled offline evidence and real-time compliance are separate assessments."""

import copy
import json
from types import SimpleNamespace

import pytest

from experiments.sirl.config import SOURCE, LearningConfig, Protocol
from experiments.sirl.execution import ROOT
from experiments.sirl.offline import (
    MODE,
    assess,
    compare_scientific,
    reuse_baselines,
    verify_prior_campaigns,
)


@pytest.fixture
def records():
    initial, middle, final = [2, 0, 0, 0, 1, 0], [2, 0, 0, 0, 1.01, 0], [2, 0, 0, 0, 1.02, 0]
    raw = dict(
        misses=[],
        codriver_misses=[],
        plans=[dict(startup=True, prepositioned_control=[0.0, 0.0], planner_total_time=0.02)],
        controls=[
            dict(
                time=0.0,
                application_time=0.005,
                physical_latency=0.005,
                reserve=0.8,
                mode="trajectory",
                requested_delta=0.001,
                requested_a_cmd=0.0,
                delta=0.001,
                a_cmd=0.0,
                total_time=0.02,
                cpu_time=0.002,
                kernel_time=0.0002,
                command_validation_time=0.019,
                computational_deadline_exceeded=True,
            )
        ],
    )
    segments = [
        dict(start=0.0, end=0.005, state_before=initial, state_after=middle, control=[0, 0]),
        dict(start=0.005, end=0.01, state_before=middle, state_after=final, control=[0.001, 0]),
    ]
    composition = dict(
        source=SOURCE,
        simulation=dict(
            latency_mode="injected", tracker_dt=0.01, planner_dt=0.1, codriver_delay=0.005
        ),
        timing=dict(mode="replay", planner=[0.035, 0.055, 0.045, 0.025], codriver=[0.005]),
        controller_configuration=dict(steering_rate=1.0),
        nominal_parameters=dict(
            maximum_steering_angle=0.4, maximum_acceleration=2, maximum_braking_deceleration=3
        ),
    )
    report = dict(
        eligible=False,
        reasons=["host_codriver_deadline_exceeded"],
        host_codriver_deadline_exceedances=1,
    )
    return report, raw, segments, composition


def test_host_exceedance_visible_offline_eligible_realtime_failed(records):
    report, raw, segments, composition = records
    original = copy.deepcopy(records)
    result = assess(*records)
    assert result["eligible"] and result["offline_scientific_eligibility"]["eligible"]
    assert not result["historical_combined_eligibility"]["eligible"]
    assert result["host_codriver_deadline_exceedances"] == 1
    event = result["host_computational_observations"]["deadline_exceedances"][0]
    assert event["total_time"] == 0.02 and event["computational_deadline_exceeded"]
    assert result["real_time_assessment"]["qualification"] == "FAILED_OBSERVED_DEADLINE"
    assert not result["real_time_assessment"]["observed_deadline_compliance"]
    assert (report, raw, segments, composition) == original


@pytest.mark.parametrize("failure", ["modeled_miss", "boundary", "hold", "freshness", "planner"])
def test_host_timing_cannot_hide_scientific_failures(records, failure):
    report, raw, segments, _ = records
    if failure == "modeled_miss":
        report["reasons"].append("codriver_misses")
        raw["codriver_misses"].append(dict(time=0.01))
    elif failure == "boundary":
        report["reasons"].append("boundary_violation")
    elif failure == "hold":
        segments[1]["control"] = [0.002, 0]
    elif failure == "freshness":
        raw["controls"][0]["reserve"] = 0.001
    else:
        raw["plans"].append(
            dict(
                startup=False, plan_id=1, release_time=0, completion_time=0.07, physical_delay=0.07
            )
        )
    result = assess(*records)
    assert not result["eligible"]
    assert result["host_computational_observations"]["exceedance_count"] == 1


@pytest.mark.parametrize("mode", ["measured", "physical", "zero"])
def test_controlled_exception_does_not_transfer_to_other_modes(records, mode):
    records[3]["simulation"]["latency_mode"] = mode
    result = assess(*records)
    assert not result["eligible"]
    assert "host_codriver_deadline_exceeded" in result["reasons"]
    assert not result["real_time_assessment"]["physical_deployment_authorized"]


def test_no_exceedance_still_does_not_authorize_physical_deployment(records):
    report, raw, _, _ = records
    report.update(eligible=True, reasons=[], host_codriver_deadline_exceedances=0)
    raw["controls"][0].update(total_time=0.001, computational_deadline_exceeded=False)
    result = assess(*records)
    assert result["eligible"]
    assert result["real_time_assessment"]["observed_deadline_compliance"]
    assert result["real_time_assessment"]["qualification"] == "NOT_QUALIFIED_OBSERVATIONS_ONLY"
    assert not result["real_time_assessment"]["physical_deployment_authorized"]


def test_timing_deterioration_is_a_separate_computational_disposition():
    before = dict(
        eligible=True,
        reasons=[],
        assessment_scope=MODE,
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
    after = {
        **before,
        "target_error": dict(rms=0.014, peak=0.04, p95=0.03),
        "preparation_time_s": dict(p95=0.1),
    }
    decision = compare_scientific(before, after, Protocol())
    assert decision["retain"]
    assert not decision["computational_comparison"]["promotion_eligible"]
    assert "preparation_time_s_review_required" in decision["legacy_combined_comparison"]["reasons"]
    after["preparation_time_s"] = before["preparation_time_s"]
    after["real_time_assessment"] = dict(observed_deadline_compliance=False)
    decision = compare_scientific(before, after, Protocol())
    assert decision["retain"] and not decision["computational_comparison"]["promotion_eligible"]
    after["target_error"]["peak"] = 0.05
    assert not compare_scientific(before, after, Protocol())["retain"]


def test_legacy_comparison_cannot_gain_controlled_offline_scope():
    assert not compare_scientific(
        dict(eligible=False, reasons=[]), dict(eligible=False, reasons=[]), Protocol()
    )["retain"]


def test_both_retained_baselines_are_reused_without_repetition():
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track
    from experiments.sirl.basis import PeriodicBasis

    runtime = ROOT / "results/sirl_w1_b/runtime"
    folder = runtime / "configs/planning/task007b/gamma_1p000"
    track, _, track_id = load_track(folder / "track_source.json")
    target = PlanningReference(folder, track, track_id)
    basis = PeriodicBasis(track.length)
    budget = ROOT / "results/sirl_w1_execution_budget.json"
    prior_bytes = budget.read_bytes()
    execution = SimpleNamespace(
        learning=LearningConfig(),
        runtime=runtime,
        protocol=Protocol(
            mismatch_levels=(0.15,), headroom_policy="repeatable_target_error", assessment_mode=MODE
        ),
        ledger=lambda: json.loads(budget.read_text()),
    )
    _, first, _, second, scatter, preservation, record = reuse_baselines(execution, target, basis)
    assert first["eligible"] and second["eligible"] and scatter == 0
    assert not second["historical_combined_eligibility"]["eligible"]
    assert not second["real_time_assessment"]["observed_deadline_compliance"]
    assert record["additional_baseline_repetitions"] == 0
    verify_prior_campaigns(preservation)
    assert budget.read_bytes() == prior_bytes
