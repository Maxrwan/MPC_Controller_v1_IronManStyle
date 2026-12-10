"""Objective algebra and evidence guards; no optimizer invocation or plant step."""

import json

import casadi as ca
import numpy as np
import pytest
from task007d.forensics import packet_from_record

from apex.control.mpc.preview import make_preview
from experiments.a1_ext.continuity import (
    ContinuitySettings,
    augment,
    kernel,
    kernel_integral,
    targets,
)
from experiments.a1_pi.benchmark import BackendClock
from experiments.a1_pi.preparation import controller
from experiments.a1_pi.support import DOC


@pytest.fixture(scope="module")
def rig():
    c, track, _ = controller("G2G10")
    snapshot = json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"][-1]
    context = snapshot["release"]["context"]
    x = context["state"]
    u = context["prefix"]["applied_control"]
    preview = make_preview(
        track, c.parameters, c.speed_reference, x[4], 8, 0.1, racing_reference=c.racing_reference
    )
    p = c.problem.parameter_vector(x, u, preview, c.terminal.matrix(preview.values[3, -1]))
    z = c.problem.pack(*(np.asarray(v) for v in snapshot["warm_seed"]))
    return c, packet_from_record(context["packet"]), context, p, z


@pytest.fixture(autouse=True)
def no_scientific_execution(monkeypatch):
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.physics_v2.plant import DynamicBicycleV2

    def forbidden(*a, **k):
        pytest.fail("A1-EXT unit checks cannot optimize or evolve a plant")

    monkeypatch.setattr(IpoptSolver, "solve", forbidden)
    monkeypatch.setattr(DynamicBicycleV2, "step", forbidden)


def test_disabled_penalties_return_exact_C_problem(rig):
    c, *_ = rig
    assert augment(c.problem, ContinuitySettings()) is c.problem


@pytest.mark.parametrize("variant", ["E", "F", "G"])
def test_only_objective_and_parameters_change(rig, variant):
    c, packet, context, p, z = rig
    problem = augment(c.problem, ContinuitySettings.variant(variant))
    assert problem.nlp["x"].numel() == c.problem.nlp["x"].numel() == 88
    assert problem.nlp["g"].numel() == c.problem.nlp["g"].numel() == 386
    np.testing.assert_array_equal(problem.lbx, c.problem.lbx)
    np.testing.assert_array_equal(problem.ubg, c.problem.ubg)
    problem.bind(packet, context["prefix"]["release_time"], context["estimated_delay"])
    full = np.r_[p, problem.payload]
    np.testing.assert_array_equal(problem.evaluate(z, full)[1], c.problem.evaluate(z, p)[1])
    g = ca.Function("extended_g", [problem.nlp["x"], problem.nlp["p"]], [problem.nlp["g"]])
    np.testing.assert_array_equal(g(z, full), c.problem.evaluate(z, p)[1])
    f = ca.Function("extended_f", [problem.nlp["x"], problem.nlp["p"]], [problem.nlp["f"]])
    base = float(c.problem.evaluate_components(z, p)[-1])
    penalties = np.asarray(problem.evaluate_penalty(z, full)).ravel()
    assert float(f(z, full)) == pytest.approx(base + sum(penalties), abs=1e-10)
    assert np.min(penalties) >= 0
    if variant == "E":
        assert penalties[1] == 0
    if variant == "F":
        assert penalties[0] == 0


def test_zero_weight_startup_has_no_extra_cost(rig):
    c, _, context, p, z = rig
    problem = augment(c.problem, ContinuitySettings.variant("G"))
    info = problem.bind(None, context["prefix"]["release_time"], 0.06)
    assert not any(info["state_weights"]) and not any(info["input_weights"])
    np.testing.assert_array_equal(
        np.asarray(problem.evaluate_penalty(z, np.r_[p, problem.payload])).ravel(), [0.0, 0.0]
    )


def test_periodic_heading_and_unpenalized_progress(rig):
    c, packet, context, p, z = rig
    problem = augment(c.problem, ContinuitySettings.variant("G"))
    problem.bind(packet, context["prefix"]["release_time"], context["estimated_delay"])
    full = np.r_[p, problem.payload]
    a = np.asarray(problem.evaluate_penalty(z, full))
    # Only the state block is modified, not inputs/slacks.
    changed = z.copy()
    for k in range(9):
        changed[6 * k + 3] += 2 * np.pi
        changed[6 * k + 4] += 100
    np.testing.assert_allclose(problem.evaluate_penalty(changed, full), a, atol=1e-11, rtol=0)


def test_targets_are_old_samples_without_prediction_or_extrapolation(rig):
    _, packet, context, _, _ = rig
    t = context["prefix"]["release_time"]
    before = packet.as_dict()
    v, info = targets(packet, t, 0.06, 8, 0.1)
    assert v.shape == (87,) and not v.flags.writeable
    assert info["state_weights"][0] == 0
    assert not any(info["state_weights"][3:])
    for k, w in enumerate(info["state_weights"]):
        if w:
            np.testing.assert_array_equal(info["old_states"][k], packet.sample(t + k * 0.1)[0])
    assert packet.as_dict() == before
    _, end = targets(packet, packet.horizon_end_time - 0.001, 0.06, 8, 0.1)
    assert end["coverage_exclusions"] and not any(end["state_weights"])


def test_kernel_stage_average_is_bounded_and_localized():
    assert kernel(0.06, 0.06, 0.2) == 1 and kernel(0.27, 0.06, 0.2) == 0
    w = [
        (kernel_integral((i + 1) * 0.1, 0.06, 0.2) - kernel_integral(i * 0.1, 0.06, 0.2)) / 0.1
        for i in range(8)
    ]
    assert all(0 <= x <= 1 for x in w) and not any(w[3:])


@pytest.mark.parametrize("bad", [-1, float("nan"), float("inf"), True])
def test_invalid_coefficient_is_rejected(bad):
    with pytest.raises(ValueError):
        ContinuitySettings(bad, 0)


def test_raising_backend_stops_clocks_preserves_request_and_rethrows_identity(monkeypatch):
    from experiments.a1_pi import benchmark

    request = np.array([np.nan, -0.0, 1.0])
    before = request.astype("<f8").tobytes()
    failure = RuntimeError("retained raising fixture")

    def raises(**kwargs):
        raise failure

    clock = BackendClock(raises)
    original_wire = benchmark.wire
    seen = []

    def wire(value):
        assert "wall_s" in clock.last and "cpu_s" in clock.last
        seen.append(True)
        return original_wire(value)

    monkeypatch.setattr(benchmark, "wire", wire)
    with pytest.raises(RuntimeError) as caught:
        clock(x0=request)
    assert caught.value is failure and seen
    assert clock.last["answer"] is None and clock.last["exception_type"] == "RuntimeError"
    assert clock.last["request"]["x0"]["float64_le_hex"] == before.hex()
    assert request.astype("<f8").tobytes() == before


def test_extended_evaluator_preserves_initial_equality_and_changes_only_soft_cost(rig):
    c, packet, context, p, z = rig
    problem = augment(c.problem, ContinuitySettings.variant("G"))
    problem.bind(packet, context["prefix"]["release_time"], 0.06)
    full = np.r_[p, problem.payload]
    # This fixture is a warm seed, not claimed to be a feasible decision.
    _, g = problem.evaluate(z, full)
    np.testing.assert_allclose(np.asarray(g).ravel()[:6], z[:6] - p[:6], atol=0, rtol=0)
    _, changed = problem.evaluate(z, full + np.r_[np.zeros(len(p)), np.ones(87)])
    np.testing.assert_array_equal(g, changed)


def test_pipeline_disabled_regularization_uses_C_authority_and_zero_extra_parameters(
    rig, tmp_path, monkeypatch
):
    from experiments.a1_ext import pipeline as m
    from experiments.a1_pi.handoff import AuthoritativeState, CurrentState

    c, _, _, _, _ = rig
    original = c.problem
    monkeypatch.setattr(m, "controller", lambda point: (c, c.track, np.ones(6)))
    evidence = m.Evidence(tmp_path, {"test": "disabled"})
    path = m.Pipeline(
        "G",
        "G2G10",
        AuthoritativeState([2, 0, 0, 0, 0, 0]),
        evidence,
        solver=False,
        continuity_settings=ContinuitySettings(),
    )
    assert path.controller.problem is original
    assert isinstance(path.inner.predictor, CurrentState)
    assert original.nlp["p"].numel() == 123


def test_handoff_diagnostics_decompose_feedback_and_preserve_native_authority(
    rig, tmp_path, monkeypatch
):
    from dataclasses import replace

    from experiments.a1_ext import pipeline as m
    from experiments.a1_pi.handoff import AuthoritativeState

    c, old, context, _, _ = rig
    monkeypatch.setattr(m, "controller", lambda point: (c, c.track, np.ones(6)))
    evidence = m.Evidence(tmp_path, {"test": "decomposition"})
    path = m.Pipeline(
        "C",
        "G2G10",
        AuthoritativeState(context["state"], context["prefix"]["release_time"]),
        evidence,
        solver=False,
    )
    t = context["prefix"]["release_time"]
    x = old.states.copy()
    x[:, 5] += 0.005
    u = old.controls.copy()
    u[:, 0] += 0.001
    new = replace(
        old,
        plan_id=old.plan_id + 1,
        states=x,
        controls=u,
        gains=old.gains * 1.01,
        actual_completion_time=t,
    )
    buffer = m.DiagnosticBuffer()
    buffer.active = old
    assert buffer.insert(new, t)[0]
    path.packets[new.plan_id] = new
    path.release_packets[new.plan_id] = old
    previous = path.tracker.previous.copy()
    active = buffer.active.as_dict()
    path.handoff(
        dict(
            plan_id=new.plan_id,
            time=t,
            accepted=True,
            physical_state=context["state"],
            applied_control=[0, 0],
        ),
        buffer,
    )
    row = path.handoff_diagnostics[-1]
    assert "unavailable" not in row
    np.testing.assert_allclose(
        row["desired_command_jump"],
        np.array(row["nominal_input_jump"])
        + row["state_reference_effect"]
        + np.array(row["gain_effect"]),
        atol=1e-12,
        rtol=0,
    )
    np.testing.assert_array_equal(path.tracker.previous, previous)
    assert buffer.active.as_dict() == active


def test_recorder_evidence_failure_cannot_mask_original_backend_exception(monkeypatch):
    from experiments.a1_pi import benchmark

    failure = RuntimeError("original")

    def raises(**kwargs):
        raise failure

    clock = BackendClock(raises)

    def record_failure(value):
        raise OSError("serialization fixture")

    monkeypatch.setattr(benchmark, "wire", record_failure)
    with pytest.raises(RuntimeError) as caught:
        clock(x0=np.array([1.0]))
    assert caught.value is failure
    assert "serialization fixture" in clock.last["request_serialization_error"]


def test_selection_has_no_epsilon_floor_or_missing_metric_improvement():
    from experiments.a1.metrics import criterion
    from experiments.a1_ext.analysis import assess

    assert criterion(0.0, 0.0, improvement=0.2)["status"] == "FAIL"
    assert criterion(0.0, 1e-30, degradation=0.1)["status"] == "FAIL"
    assert criterion(None, 0.0, improvement=0.2)["status"] == "INCONCLUSIVE"
    assert not assess([], [])["viable"]


def test_continuity_preparation_keeps_latest_state_and_applied_input(rig):
    from experiments.a1_ext.benchmark import continuity_preparation
    from experiments.a1_pi.preparation import Strategies

    c, _, _, _, _ = rig
    snapshot = json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"][-1]
    original, solution = c.problem, c.solution
    try:
        c.problem = augment(original, ContinuitySettings.variant("G"))
        row = continuity_preparation(c, Strategies(c.problem.model, c.track), snapshot, "G")
        assert row["solver_invocations"] == 0
        np.testing.assert_array_equal(
            row["request_parameters"][:6], snapshot["release"]["context"]["state"]
        )
        np.testing.assert_array_equal(
            row["request_parameters"][6:8], snapshot["release"]["tracker_previous"]
        )
        assert row["preparation"]["wall_s"] >= row["continuity_preparation"]["wall_s"]
    finally:
        c.problem, c.solution = original, solution


def test_complete_benchmark_keeps_joint_samples_and_failed_attempts(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from experiments.a1_ext import benchmark

    snapshot = json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"][-1]
    packet = packet_from_record(snapshot["gain_solution"])
    calls = []

    class FakePipeline:
        def __init__(self, variant, point, authority, evidence):
            self.variant = variant
            self.controller = SimpleNamespace(solution=None)
            self.inner = SimpleNamespace()
            self.preparations = []
            self.backend_calls = 0

        def observe(self, *args):
            pass

        def prepare(self, pid, *args):
            self.backend_calls += 1
            calls.append(self.variant)
            row = dict(
                plan_id=pid,
                solution_ready_controller=dict(wall_s=0.1),
                continuity_preparation=dict(wall_s=0.001),
            )
            self.preparations.append(row)
            if self.variant == "E":
                raise ValueError("preserved failure")
            return SimpleNamespace(original=lambda: packet), {}

    monkeypatch.setattr(benchmark, "Pipeline", FakePipeline)
    result = benchmark.complete(
        [snapshot], tmp_path, ["C", "E"], 1, "exact-source", {"model": "test"}
    )
    assert result["attempts"] == 2 and result["failures"] == 1 and calls == ["C", "E"]
    trace = json.loads((tmp_path / "complete_latency_traces.json").read_text())
    assert trace[0]["records"][0]["complete_latency_s"] == 0.1
    assert trace[1]["records"][0]["success"] is False
    assert not trace[0]["replay_eligible"]


def test_analysis_uses_one_unchanged_reference_for_all_case_populations(tmp_path, monkeypatch):
    from experiments.a1_ext import analysis

    reference = object()
    parameters = object()
    calls = []
    seen = []

    def inputs(point):
        calls.append(point)
        return parameters, None, None, None, reference, None

    def summarize(folder, context):
        seen.append(context)
        return dict(
            disposition=dict(pass_gate=False), metrics={}, diagnostic_coverage_complete=False
        )

    for segment in ("G2G10_straight", "G2G10_braking"):
        for variant in "ABCEFG":
            (tmp_path / (segment + "-" + variant)).mkdir()
    monkeypatch.setattr(analysis, "inputs", inputs)
    monkeypatch.setattr(analysis, "summarize", summarize)
    result = analysis.analyze(tmp_path)
    assert calls == ["G2G10"] and seen == [(parameters, reference)] * 12
    assert result["pi_configurations"] == ["A", "B", "C"]


def test_future_pi_dispatch_requires_the_authorized_mode(monkeypatch):
    from types import SimpleNamespace

    from experiments.a1_ext.target import launch

    with pytest.raises(PermissionError, match="single target mode"):
        launch(
            SimpleNamespace(mode="all"), {"proposed_future_resource_limits": {}}, dict(mode="solve")
        )
