"""Coverage/metric contracts on retained-history fixtures; no racing execution."""

from copy import deepcopy

import pytest
from physics_refinement_v2.completion import assess_completion, scientific_gate
from physics_refinement_v2.execution_plan import load_plan
from physics_refinement_v2.metrics import (
    adoption_decision,
    iteration_mean,
    prediction_report,
    relative_change,
    tracking_rms,
)

from apex.state import STATE_NAMES


def history(end=0.2, laps=(0.2,), stop="target_laps"):
    # Serialized protocol fixture; this is not a vehicle-dynamics qualification.
    states = [
        dict(time=i * 0.005, **dict(zip(STATE_NAMES, [2, 0, 0, 0, 2 * i * 0.005, 0])))
        for i in range(round(end / 0.005))
    ]
    return dict(
        states=states,
        initial_state=[2, 0, 0, 0, 0, 0],
        terminal_state=dict(time=end, state=[2, 0, 0, 0, 2 * end, 0]),
        lap_times=list(laps),
        end_time=end,
        stop_reason=stop,
        failure=None,
        plans=[dict(success=True, iterations=2)],
        fallbacks=[],
        triggers=[],
        handoffs=[],
    )


def contract(kind="laps", count=1, duration=6.0):
    return dict(
        completion=(
            dict(kind="laps", required_crossings=count)
            if kind == "laps"
            else dict(kind="window", duration_s=duration)
        ),
        duration_limit_s=90 if kind == "laps" else duration,
        disturbance_time_s=None,
    )


@pytest.mark.parametrize("case_id", ["G5", "E5", "G10"])
def test_actual_prepared_laps_require_physical_completion(case_id):
    case = next(c for c in load_plan()["cases"] if c["id"] == case_id)
    result = history(end=0.1, laps=(), stop="duration")
    completed = assess_completion(result, case, 0.4)
    assert not completed["complete"] and not scientific_gate(result, completed, True)
    result = history()
    complete = assess_completion(result, case, 0.4)
    assert complete["complete"] and scientific_gate(result, complete, True)


@pytest.mark.parametrize("count", [1, 2])
def test_crossings_reconcile_against_progress_and_original_timestamps(count):
    result = history(end=count * 0.2, laps=[0.2] * count)
    assert assess_completion(result, contract(count=count), 0.4)["complete"]
    broken = deepcopy(result)
    broken["lap_times"][-1] += 0.01
    checked = assess_completion(broken, contract(count=count), 0.4)
    assert not checked["complete"]
    assert "reported_laps_disagree_with_retained_physical_progress" in checked["reasons"]
    result["terminal_state"]["state"][4] -= 0.02
    assert not assess_completion(result, contract(count=count), 0.4)["complete"]


def test_future_gamma2_requires_two_crossings_not_one():
    future = load_plan()["future_gamma2_completion"]
    assert future["completion"] == dict(kind="laps", required_crossings=2)
    assert not assess_completion(history(), contract(count=2), 0.4)["complete"]


@pytest.mark.parametrize("mutation", ["empty", "zero_duration", "missing_endpoint", "gap"])
def test_missing_or_partial_physical_evidence_cannot_pass(mutation):
    result = history()
    if mutation == "empty":
        result["states"] = []
    elif mutation == "zero_duration":
        result["end_time"] = 0
    elif mutation == "missing_endpoint":
        result.pop("terminal_state")
    else:
        del result["states"][2:8]
    checked = assess_completion(result, contract(), 0.4)
    assert not checked["complete"] and not scientific_gate(result, checked, True)


def disturbed_history():
    result = history(end=6.0, laps=(), stop="duration")
    before = [2, 0, 0, 0, 2, 0]
    after = [2, 0, 0, -0.02, 2, 0.04]
    result["triggers"] = [
        dict(
            kind="approved_state_perturbation",
            time=1.0,
            delta_ey=0.04,
            delta_heading=-0.02,
            before=before,
            after=after,
        )
    ]
    for row in result["states"]:
        if row["time"] >= 1:
            row.update(e_psi=-0.02, e_y=0.04)
    result["terminal_state"]["state"][3] = -0.02
    result["terminal_state"]["state"][5] = 0.04
    return result


def test_diagnostic_windows_disturbance_and_post_interval_are_observed():
    cases = {c["id"]: c for c in load_plan()["cases"]}
    result = disturbed_history()
    assert assess_completion(result, cases["D5"], 100)["complete"]
    assert assess_completion(history(end=6, laps=(), stop="duration"), cases["M5"], 100)["complete"]
    missing = deepcopy(result)
    missing["triggers"] = []
    assert not assess_completion(missing, cases["D5"], 100)["complete"]
    unobserved = deepcopy(result)
    unobserved["states"][200]["e_y"] = 0
    assert not assess_completion(unobserved, cases["D5"], 100)["complete"]
    partial = history(end=2, laps=(), stop="duration")
    partial["triggers"] = result["triggers"]
    checked = assess_completion(partial, cases["D5"], 100)
    assert not checked["complete"]
    assert "post_disturbance_observation_censored" in checked["reasons"]


def test_disturbance_timestamp_respects_existing_scheduler_event_tolerance():
    case = next(c for c in load_plan()["cases"] if c["id"] == "D5")
    result = disturbed_history()
    result["triggers"][0]["time"] -= 5e-11
    result["states"][200]["time"] -= 5e-11
    assert assess_completion(result, case, 100)["complete"]
    result["triggers"][0]["time"] -= 1e-5
    assert not assess_completion(result, case, 100)["complete"]


def packet(plan_id, origin=0.0):
    times = [origin + i * 0.1 for i in range(9)]
    return dict(
        plan_id=plan_id,
        timestamps=times,
        intended_handoff_time=origin,
        states=[[2, 0.1, 0.2, 0.03, 2 * t, 0.01] for t in times],
    )


def test_prediction_metric_keeps_original_step_origin_all_channels_and_censoring():
    result = history(end=0.7, laps=(), stop="duration")
    result.update(
        packets=[packet(0), packet(1, 0.1), packet(2, 0.4), packet(3)],
        startup_packet_accepted=True,
        handoffs=[
            dict(plan_id=1, accepted=True, time=0.17),
            dict(plan_id=2, accepted=True, time=0.45),
        ],
    )
    report = prediction_report(result, 0.4)
    assert report["accepted_packet_count"] == 3
    assert report["eligible_fourth_step_count"] == 2
    assert report["selected_prediction_rms_m"] == pytest.approx(0.01)
    assert set(report["rms_by_channel"]) == set(STATE_NAMES)
    rows = report["individual_six_channel_errors"]
    assert [r["time"] for r in rows] == [0.4, 0.5]
    assert [r["horizon_offset"] for r in rows] == [0.4, 0.4]
    assert [r["nominal_origin_time"] for r in rows] == [0, 0.1]
    assert rows[0]["vy"] == -0.1 and rows[0]["s_abs"] == pytest.approx(0)
    assert {r["reason"] for r in report["excluded_predictions"]} == {
        "post_termination_or_unrecorded_target",
        "pending_packet",
    }
    # The confirmed endpoint at .7 is not substituted for missing recorded truth there.
    result["packets"] = [packet(0, 0.3)]
    assert prediction_report(result, 0.4)["eligible_fourth_step_count"] == 0
    result["packets"] = [packet(0)]
    result["packets"][0]["timestamps"] = result["packets"][0]["timestamps"][1:]
    result["packets"][0]["states"] = result["packets"][0]["states"][1:]
    assert prediction_report(result, 0.4)["eligible_fourth_step_count"] == 0


def test_missing_metrics_and_zero_denominators_are_not_fabricated():
    assert tracking_rms([], None, 0) is None
    assert iteration_mean([]) is None
    assert iteration_mean([dict(success=True)]) is None
    assert iteration_mean([dict(success=True, iterations=0)]) == 0
    assert relative_change(0, 0)["improvement"] == 0
    assert relative_change(0, 1)["degradation_fails"]
    baseline = dict(lateral_rms=1, prediction_rms=1, iterations_mean=10)
    candidate = dict(lateral_rms=0.9, prediction_rms=1.1, iterations_mean=10)
    assert adoption_decision(baseline, candidate)["status"] == "INCONCLUSIVE"
    assert adoption_decision(baseline, candidate, comparable_coverage=True)["status"].startswith(
        "ADOPTION_METRICS_PASS"
    )
    candidate["prediction_rms"] = None
    assert (
        adoption_decision(baseline, candidate, comparable_coverage=True)["status"] == "INCONCLUSIVE"
    )
    report = prediction_report(
        dict(states=[], packets=[packet(0)], startup_packet_accepted=True), 1
    )
    assert report["accepted_packet_count"] == 1 and report["eligible_fourth_step_count"] == 0
    assert all(v is None for v in report["rms_by_channel"].values())
    assert not scientific_gate(history(), dict(complete=True), False)
