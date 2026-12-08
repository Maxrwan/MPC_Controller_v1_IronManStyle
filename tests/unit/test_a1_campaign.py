"""Non-driving execution-contract tests; interpolation fixtures are not vehicle dynamics."""

import json
from dataclasses import asdict
from types import SimpleNamespace

import numpy as np
import pytest
import test_a1_prediction as baseline
from physics_refinement_v2.evidence import inspect_journal

from apex.control.trajectory.planner import TrajectoryPlanner
from apex.simulation import asynchronous
from experiments.a1 import campaign
from experiments.a1.analysis import compare, decode, paired
from experiments.a1.metrics import Truth, criterion, distribution, summarize_pairs
from experiments.a1.runtime import Evidence, Planner, capture_meter

model = baseline.model
forbid_driving = baseline.forbid_driving
frame = baseline.frame


@pytest.mark.parametrize(
    "a,b,kwargs,status",
    [
        (0, 0, {}, "PASS"),
        (0, 1, {}, "FAIL"),
        (0, 0, {"improvement": 0.25}, "FAIL"),
        (1, 0.75, {"improvement": 0.25}, "PASS"),
        (1, 0.750001, {"improvement": 0.25}, "FAIL"),
        (1, 1.1, {"degradation": 0.1}, "PASS"),
        (1, 1.100001, {"degradation": 0.1}, "FAIL"),
        (None, 1, {}, "INCONCLUSIVE"),
        (float("nan"), 1, {}, "INCONCLUSIVE"),
        (1, 0.9, {"margin": True}, "PASS"),
        (1, 0.899, {"margin": True}, "FAIL"),
    ],
)
def test_prospective_boundaries_and_zero_policy(a, b, kwargs, status):
    assert criterion(a, b, **kwargs)["status"] == status


def test_required_p95_needs20_and_generators_are_complete():
    assert distribution(range(19))["p95"] is None
    assert distribution(range(20))["p95"] is not None
    rows = (
        dict(forecast_success=False, eligible=False, wall_s=1, cpu_s=1, reason="forecast_invalid")
        for _ in range(2)
    )
    result = summarize_pairs(rows)
    assert result["count"] == result["forecast_failures"] == 2
    assert result["eligible_fraction"] == 0
    assert result["wall"]["mean"] == 1


def truth_fixture():
    # Pure timestamp/angle/input protocol observations, not a simulated trajectory.
    return dict(
        states=[
            dict(time=t, vx=2, vy=0, r=0, e_psi=h, s_abs=1, e_y=0)
            for t, h in [(0, 3.13), (0.005, -3.13)]
        ],
        controls=[
            dict(
                time=0,
                application_time=0.002,
                requested_delta=0.1,
                requested_a_cmd=0.2,
                delta=0.002,
                a_cmd=0.2,
            ),
            dict(
                time=0.005,
                application_time=0.005,
                requested_delta=0.2,
                requested_a_cmd=0.3,
                delta=0.005,
                a_cmd=0.3,
            ),
        ],
        handoffs=[],
    )


def test_truth_interpolates_wrapped_heading_never_extrapolates_and_keeps_target_phase(model):
    context = frame(model, duration=0.005).context
    truth = Truth(truth_fixture())
    sample = truth.at(0.0025, context)
    assert sample["eligible"] and sample["kind"] == "recorded_interpolation"
    assert abs(sample["state"][3]) == pytest.approx(np.pi)
    np.testing.assert_array_equal(truth.at(0.005, context)["control"], [0.002, 0.2])
    assert not truth.at(0.005000001, context)["eligible"]
    assert not truth.at(-0.000001, context)["eligible"]


def test_known_due_at_release_precedes_return_but_unknown_phase_is_unavailable(model):
    context = frame(model, duration=0, pending=[0.2, 0.3], due=0).context
    raw = truth_fixture()
    raw["controls"] = [
        dict(
            time=0, application_time=0, requested_delta=0.2, requested_a_cmd=0.3, delta=0, a_cmd=0.3
        )
    ]
    np.testing.assert_array_equal(Truth(raw).at(0, context)["control"], [0, 0.3])
    del raw["controls"][0]["application_time"]
    assert Truth(raw).at(0, context)["reason"] == "unknown_input_application_phase"


def test_both_capture_layers_preserve_actual_values_and_restore_aliases(
    model, straight_geometry, tmp_path, monkeypatch
):
    release = frame(model, pending=[0.03, 0.1], due=0.005, previous=(0.03, 0.1))
    buffer, tracker = release.context.forecast_inputs()
    tracker.previous[:] = release.tracker_previous
    original = (asynchronous.CommittedControlPrefix, asynchronous.PredictionRelease)
    evidence = Evidence(tmp_path, dict(kind="software-only chronology"))
    planner = Planner(
        SimpleNamespace(problem=SimpleNamespace(model=model)),
        straight_geometry,
        evidence,
        "A",
        1e-5,
    )
    with capture_meter() as first:
        prefix = asynchronous.CommittedControlPrefix(**asdict(release.context.prefix))
        c = asynchronous.PredictionRelease.capture(
            1, release.context.state, 0.017, prefix, buffer, tracker
        )
        planner.observe(c, tracker.previous, first)
        assert c.prefix == release.context.prefix
        assert planner.capture["wall_s"] >= first["wall_s"]
        np.testing.assert_array_equal(
            planner.adapter.release.tracker_previous, release.tracker_previous
        )
    assert (asynchronous.CommittedControlPrefix, asynchronous.PredictionRelease) == original
    saved = next(
        r["payload"] for r in inspect_journal(tmp_path)["records"] if r["kind"] == "release_context"
    )
    reconstructed = decode(saved)
    np.testing.assert_array_equal(reconstructed.packet.states, c.packet.states)
    assert reconstructed.prefix == c.prefix

    def fail(self, *args, **kwargs):
        self.optimizer_observer(1, 0, dict(success=False, original_decision=[1, 2]))
        return None, dict(success=False, max_slack=None, status="fixture preparation failure")

    monkeypatch.setattr(TrajectoryPlanner, "prepare", fail)
    with pytest.raises(ValueError, match="scientific stop"):
        planner.prepare(1, c.state, 0, 0.017, buffer, tracker)
    records = inspect_journal(tmp_path)["records"]
    assert [r["kind"] for r in records][-3:] == [
        "preparation_started",
        "optimizer_output",
        "a1_preparation",
    ]
    last = records[-1]["payload"]
    assert last["error"] and last["cost"]["complete_cpu_s"] >= last["cost"]["capture"]["cpu_s"]


def test_capture_aliases_restore_after_failure():
    originals = (asynchronous.CommittedControlPrefix, asynchronous.PredictionRelease)
    with pytest.raises(RuntimeError), capture_meter():
        raise RuntimeError("protocol fixture")
    assert (asynchronous.CommittedControlPrefix, asynchronous.PredictionRelease) == originals


def test_closed_readiness_and_worker_ownership_cannot_dispatch(tmp_path, monkeypatch):
    monkeypatch.setattr(campaign, "DOC", tmp_path)
    monkeypatch.setattr(campaign, "plan", lambda: {})
    with pytest.raises(FileNotFoundError):
        campaign.readiness()
    monkeypatch.setattr(campaign, "readiness", lambda: ({}, {}))
    monkeypatch.setattr(campaign, "ROOT", tmp_path)
    monkeypatch.delenv("APEX_A1_OWNER", raising=False)
    with pytest.raises(PermissionError):
        campaign.require_worker("CE5-A")


def test_complete_one_pass_reconstructs_A_exactly_and_scores_all_methods(
    model, straight_geometry, tmp_path
):
    from apex.control.trajectory.prediction import ActuationPredictor

    release = frame(model, duration=0.017, nominal=(0, 0))
    buffer, tracker = release.context.forecast_inputs()
    x, u = ActuationPredictor(model, straight_geometry).predict(
        release.context.state, 0, 0.017, buffer, tracker
    )
    raw = truth_fixture()
    raw["states"] = [
        dict(time=t, vx=2, vy=0, r=0, e_psi=0, s_abs=1, e_y=0) for t in np.arange(5) * 0.005
    ]
    raw["controls"] = []
    record = dict(context=asdict(release.context), tracker_previous=list(release.tracker_previous))
    preps = {
        1: dict(
            method="A",
            event=dict(predicted_state=x.tolist(), predicted_previous_control=u.tolist()),
        )
    }
    with (tmp_path / "paired.jsonl").open("x") as stream:
        rows = paired(
            raw,
            [json.loads(json.dumps(record, default=lambda x: x.tolist()))],
            preps,
            model,
            straight_geometry,
            stream,
            [0],
        )
    assert len(rows) == 3 and all(r["forecast_success"] and r["eligible"] for r in rows)
    assert rows[0]["A_exact_identity"] is True
    assert all(
        all(k in r for k in ("vx", "vy", "r", "e_psi", "s_abs", "e_y", "delta", "a_cmd"))
        for r in rows
    )


def test_scientific_failure_is_distinct_from_relative_criterion_failure():
    assert compare("CE5", "B", {}, {})["disposition"] == "HARD_SCIENTIFIC_REJECTION_OR_NOT_RUN"
    # A successful run with insufficient second-lap population is inconclusive;
    # missing data never become physical infeasibility or an adoption pass.
    cases = {"CE5-A": dict(pass_gate=True, windows={}), "CE5-B": dict(pass_gate=True, windows={})}
    assert compare("CE5", "B", cases, {})["disposition"] == "INCONCLUSIVE"
