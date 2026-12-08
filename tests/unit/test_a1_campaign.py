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
        SimpleNamespace(problem=SimpleNamespace(model=model), solution=None),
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
    assert compare("CE5", "B", {}, {})["disposition"] == "NOT_RUN_BASELINE_FAILED"
    # A successful run with insufficient second-lap population is inconclusive;
    # missing data never become physical infeasibility or an adoption pass.
    cases = {"CE5-A": dict(pass_gate=True, windows={}), "CE5-B": dict(pass_gate=True, windows={})}
    assert compare("CE5", "B", cases, {})["disposition"] == "INCONCLUSIVE"


def test_backend_observation_retains_failed_answer_bits_and_returns_same_object(tmp_path):
    from experiments.a1.analysis import unwire
    from experiments.a1.runtime import BackendObservation

    bits = np.array([0x7FF8000000000042, 0x8000000000000000], dtype=np.uint64)
    answer = dict(x=bits.view(np.float64), g=np.array([2.0]), f=np.array([3.0]))

    class Backend:
        def __call__(self, **kwargs):
            return answer

        def stats(self):
            return dict(success=False)

    evidence = Evidence(tmp_path, dict(kind="backend serialization protocol fixture"))
    wrapped = BackendObservation(Backend(), evidence, lambda: 7)
    assert wrapped(x0=np.array([1.0])) is answer
    assert wrapped.stats() == dict(success=False)
    row = inspect_journal(tmp_path)["records"][-1]["payload"]
    np.testing.assert_array_equal(unwire(row["answer"]["x"]).view(np.uint64), bits)
    assert row["plan_id"] == 7 and row["call"]["wall_s"] >= 0


def test_admitted_decision_is_copied_before_packet_work(model, straight_geometry, tmp_path):
    from experiments.a1.analysis import unwire

    states = np.arange(12, dtype=float).reshape(6, 2)
    controls = np.zeros((2, 1))
    slacks = np.zeros((2, 2))
    solution = (states, controls, slacks)

    def pack(*values):
        return np.concatenate([v.flatten(order="F") for v in values])

    controller = SimpleNamespace(problem=SimpleNamespace(model=model, pack=pack), solution=solution)
    evidence = Evidence(tmp_path, dict(kind="admission serialization protocol fixture"))
    planner = Planner(controller, straight_geometry, evidence, "A", 1e-5)
    planner.observe_optimizer(0, 0, dict(success=True))
    expected = pack(*solution).copy()
    states[:] = 0
    saved = inspect_journal(tmp_path)["records"][-1]["payload"]
    np.testing.assert_array_equal(unwire(saved["admitted_decision"]), expected)


def test_zero_clearance_is_a_hard_gate(straight_geometry, monkeypatch):
    from experiments.a1 import metrics

    monkeypatch.setattr(metrics, "assess_completion", lambda *a, **k: dict(complete=True))
    monkeypatch.setattr(metrics, "scientific_gate", lambda *a: True)
    monkeypatch.setattr(metrics, "chronology", lambda *a: [])
    width = straight_geometry.sample(0).left_width
    raw = dict(
        states=[
            dict(
                time=0,
                s_abs=0,
                e_y=width,
                boundary_violation=False,
                front_utilization=0,
                rear_utilization=0,
            )
        ],
        handoffs=[],
        plans=[dict(max_slack=0)],
        reserves=[dict(reserve=1)],
        failure=None,
        stop_reason="protocol_fixture",
    )
    summary = metrics.case_summary(
        raw,
        None,
        straight_geometry,
        dict(physical_ceiling_s=1, scientific_slack_m=1e-5),
        [2, 0, 0, 0, 0, width],
    )
    assert not summary["pass_gate"] and not summary["checks"]["positive_center_clearance"]


def test_partial_view_never_adds_terminal_truth():
    from experiments.a1.analysis import checkpoint_view

    initial = [2, 0, 0, 0, 0, 0]
    checkpoint = dict(
        physical_time=0.01,
        physical_state=[2, 0, 0, 0, 0.02, 0],
        active_plan_id=0,
        lap_times=[],
        records=dict(states=[dict(time=0.005, s_abs=0.01)], plans=[], packets=[]),
    )
    raw = checkpoint_view(
        dict(records=[dict(kind="checkpoint", payload=checkpoint)]),
        dict(initial=dict(state=initial)),
    )
    assert raw["end_time"] == 0.01 and raw["states"][-1]["time"] == 0.005
    assert raw["unavailable_in_flight_data"] and raw["derived_partial_view"]


def test_exhausted_analysis_budget_cannot_dispatch_and_timeout_is_point_specific():
    with pytest.raises(OSError):
        campaign.remaining(1200, 1200)
    assert campaign.remaining(1200, 1199) == 1
    assert campaign.continuation_allowed(dict(reason="supervisor_timeout", returncode=-15))
    assert campaign.continuation_allowed(dict(reason="worker_exit", returncode=2))
    assert not campaign.continuation_allowed(dict(reason="worker_exit", returncode=1))
    assert not campaign.continuation_allowed(
        dict(reason="free_disk_floor_exceeded", returncode=-15)
    )


def test_constraint_labels_cover_exact_accepted_NLP_without_solving(model):
    from apex.control.mpc.problem import MPCConfig, MPCProblem
    from experiments.a1.runtime import constraint_labels

    problem = MPCProblem(
        model.parameters,
        MPCConfig(horizon=8, dt=0.1, substeps=4, tire_physics=model.tire_physics),
        prediction_model=model,
    )
    labels = constraint_labels(problem)
    assert len(labels) == len(problem.lbg)
    assert "interval7.stage15.frenet_denominator" in labels and "node8.left_boundary" in labels


def test_population_summaries_keep_diagnostic_strata_and_invalid_forecast_hard_rejection():
    from experiments.a1.analysis import pair_populations

    row = dict(
        method="B",
        forecast_success=False,
        eligible=False,
        wall_s=1,
        cpu_s=1,
        release_phase="first",
        lap=1,
        spatial_bin=0,
        sector="hairpin",
        target_kind="interior",
        estimated_delay=0.017,
        release_time=1,
        reason="forecast_invalid",
    )
    out = pair_populations([row])["B"]
    assert out["all"]["forecast_failures"] == 1 and out["strata"]["sector"]["hairpin"]["count"] == 1
    cases = {n: dict(pass_gate=True, windows={}) for n in ("CE5-A", "CE5-B")}
    result = compare("CE5", "B", cases, {"CE5-A": [row]})
    assert result["disposition"] == "HARD_SCIENTIFIC_REJECTION"


@pytest.mark.parametrize("fail", [False, True])
def test_export_boundary_covers_return_and_failure_without_changing_runner(tmp_path, fail):
    from experiments.a1.runtime import ExportBoundary

    value = object()

    class Runner:
        def run(self, initial):
            assert initial is value
            if fail:
                raise RuntimeError("fixture stop")
            return value

    original = Runner()
    proxy = ExportBoundary(original, tmp_path)
    proxy.execution_observer = value
    assert original.execution_observer is value
    if fail:
        with pytest.raises(RuntimeError, match="fixture stop"):
            proxy.run(value)
    else:
        assert proxy.run(value) is value
    assert json.loads((tmp_path / "export_boundary.json").read_text())["monotonic_start_s"] > 0


def test_failed_terminal_attempt_is_included_in_whole_preparation_cost(straight_geometry):
    from experiments.a1.analysis import native

    raw = {
        k: []
        for k in (
            "states",
            "controls",
            "plans",
            "packets",
            "handoffs",
            "reserves",
            "releases",
            "triggers",
            "misses",
            "codriver_misses",
            "fallbacks",
        )
    }
    raw.update(end_time=0, startup_packet_accepted=False, lap_times=[])
    cost = dict(
        complete_wall_s=2,
        complete_cpu_s=1,
        predictor_wall_s=0,
        predictor_cpu_s=0,
        raw_instrumented_wall_s=2,
        raw_instrumented_cpu_s=1,
        evidence_wall_s=0,
        evidence_cpu_s=0,
        capture=dict(wall_s=0, cpu_s=0),
    )
    prep = dict(
        release_time=0,
        startup=True,
        event=dict(solver_attempted=False),
        error=dict(reason="fixture"),
        cost=cost,
    )
    summary = dict(
        completion=dict(reconciled_crossing_times_s=[]), pass_gate=False, failure="fixture"
    )
    result, _ = native(raw, [prep], None, straight_geometry, summary)
    assert result["windows"]["whole"]["complete"]["wall"]["count"] == 1
    assert result["windows"]["whole"]["failed_attempts_cost"]["wall"]["mean"] == 2


def test_deferred_urgency_uses_first_unconsumed_trigger():
    from experiments.a1.metrics import urgent_origins

    raw = dict(
        releases=[dict(time=0.1, plan_id=1, urgent=False), dict(time=0.16, plan_id=2, urgent=True)],
        triggers=[
            dict(time=0.12, kind="urgent_replan", busy=True),
            dict(time=0.16, kind="urgent_replan", busy=False),
        ],
    )
    assert urgent_origins(raw)[2]["busy"] is True


def test_shared_export_watchdog_stops_active_export_before_point_wall(tmp_path):
    import sys

    from experiments.a1.supervision import supervise

    folder = tmp_path / "worker"
    script = (
        "import json,time;from pathlib import Path;"
        "p=Path('worker');p.mkdir();"
        "(p/'export_boundary.json').write_text(json.dumps({'monotonic_start_s':time.monotonic()}));"
        "time.sleep(10)"
    )
    result = supervise(
        [sys.executable, "-c", script],
        folder=folder,
        timeout=5,
        cwd=tmp_path,
        output_root=tmp_path,
        aggregate_limit=3 * 2**30,
        export_allowance_s=0.3,
    )
    assert result["reason"] == "shared_analysis_export_timeout"
    assert result["forced_kill"] and result["export_phase_observed"]
    assert result["persisted_evidence"]["checkpoint_inspection_deferred_to_analysis"]
    assert not campaign.continuation_allowed(result)


def test_known_exhaustion_is_hard_failure_while_duration_censoring_is_not():
    from experiments.a1.metrics import scientific_failure_observed

    assert scientific_failure_observed(dict(stop_reason="exhausted_outside_baseline_domain"))
    assert scientific_failure_observed(dict(stop_reason="fallback_outside_validity_domain"))
    assert not scientific_failure_observed(dict(stop_reason="duration"))
    cases = {n: dict(pass_gate=True, windows={}) for n in ("CE5-A", "CE5-B")}
    cases["CE5-B"].update(pass_gate=False, known_scientific_failure=True)
    assert compare("CE5", "B", cases, {})["disposition"] == "HARD_SCIENTIFIC_REJECTION"
