"""Retained-packet algebra and real preparation boundary; no optimizer or plant evolution."""

import json
from dataclasses import fields, replace

import numpy as np
import pytest
from task007d.forensics import packet_from_record

from apex.control.trajectory.packet import TrajectoryBuffer
from experiments.a1.analysis import decode
from experiments.a1.predictors import Candidate, Release
from experiments.a1_pi.benchmark import BackendClock, distribution
from experiments.a1_pi.handoff import (
    AuthoritativeState,
    CurrentState,
    EligiblePacket,
    PredictionFreePlanner,
    align_progress,
)
from experiments.a1_pi.preparation import Strategies, controller, measure_preparation
from experiments.a1_pi.support import DOC, safe
from experiments.a1_pi.synthetic import measured_timing


@pytest.fixture(scope="module")
def snapshots():
    return json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"]


@pytest.fixture(scope="module")
def rig():
    return controller("G2G10")


@pytest.fixture(autouse=True)
def forbid_solver_and_plant(monkeypatch, request):
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.physics_v2 import reference
    from apex.physics_v2.plant import DynamicBicycleV2

    def forbidden(*a, **k):
        pytest.fail("A1-Pi unit checks must not solve, regenerate reference or evolve a plant")

    monkeypatch.setattr(IpoptSolver, "solve", forbidden)
    if request.node.originalname != "test_C_chronology_with_unchanged_runner":
        monkeypatch.setattr(DynamicBicycleV2, "step", forbidden)
    monkeypatch.setattr(reference, "preprocess", forbidden)


@pytest.mark.parametrize("index", range(6))
def test_progress_clipping_preserves_all_channels_controls_gains_and_source(snapshots, index):
    s = snapshots[index]
    p = packet_from_record(s["clip_solution"])
    before = p.as_dict()
    actual = np.array(s["clip_actual_state"])
    actual[5] += 0.02
    aligned, d = align_progress(p, actual, s["clip_time"])
    original_time = d["original_nominal_time"]
    offset = d["retiming_offset_s"]
    assert aligned.timestamps[0] == pytest.approx(s["clip_time"])
    assert aligned.states[0, 4] == pytest.approx(actual[4])
    assert aligned.states[0, 5] != pytest.approx(actual[5])  # No nominal reset to measurement.
    for t in aligned.timestamps:
        for left, right in zip(aligned.sample(t), p.sample(t - offset)):
            np.testing.assert_allclose(left, right, atol=1e-12, rtol=0)
    np.testing.assert_allclose(aligned.gain_times - offset, p.trim(original_time).gain_times)
    assert p.as_dict() == before
    assert d["retained_horizon_s"] >= 0.05 and not aligned.states.flags.writeable


def test_absolute_progress_crosses_laps_without_modulo_ambiguity(snapshots, rig):
    s = snapshots[-1]
    p = packet_from_record(s["clip_solution"])
    track = rig[1]
    states = p.states.copy()
    states[:, 4] += 2 * track.length
    state = np.array(s["clip_actual_state"])
    state[4] += 2 * track.length
    a, d = align_progress(replace(p, states=states), state, s["clip_time"])
    assert a.states[0, 4] == pytest.approx(state[4])
    assert d["clipped_duration_s"] < 0.8
    state[4] %= track.length
    with pytest.raises(ValueError, match="absolute progress"):
        align_progress(replace(p, states=states), state, s["clip_time"])


@pytest.mark.parametrize(
    "kind", ["plateau", "reverse", "before", "exhausted", "stale", "future", "gains"]
)
def test_alignment_failures_preserve_protections(snapshots, kind):
    s = snapshots[0]
    p = packet_from_record(s["clip_solution"])
    x = np.array(s["clip_actual_state"])
    time = s["clip_time"]
    if kind in ("plateau", "reverse"):
        states = p.states.copy()
        states[1, 4] = states[0, 4] - (1e-10 if kind == "reverse" else 0)
        p = replace(p, states=states)
    elif kind == "before":
        x[4] = p.states[0, 4] - 0.001
    elif kind == "exhausted":
        x[4] = p.states[-1, 4]
    elif kind == "stale":
        time = p.horizon_end_time
    elif kind == "future":
        time = p.actual_completion_time - 0.001
    else:
        p = replace(p, gain_times=np.empty(0), gains=np.empty((0, 4)))
    with pytest.raises(ValueError):
        align_progress(p, x, time)


def test_pending_proxy_resolves_at_latest_state_and_buffer_gets_plain_packet(snapshots):
    s = snapshots[0]
    p = packet_from_record(s["clip_solution"])
    authority = AuthoritativeState(s["clip_actual_state"], s["clip_time"])
    records = []
    proxy = EligiblePacket(
        **{f.name: getattr(p, f.name) for f in fields(type(p))},
        authority=authority,
        alignment_records=records,
    )
    proxy = replace(proxy, actual_completion_time=s["clip_time"])
    ref, _, _ = proxy.sample(s["clip_time"])
    buffer = TrajectoryBuffer()
    assert buffer.insert(proxy, s["clip_time"]) == (True, "accepted")
    assert type(buffer.active) is type(p)
    assert len(records) == 1
    np.testing.assert_array_equal(buffer.sample(s["clip_time"])[0], ref)
    authority.publish(s["clip_actual_state"], s["clip_time"] + 0.01)
    np.testing.assert_array_equal(buffer.sample(s["clip_time"])[0], ref)


@pytest.mark.parametrize("offset", [-0.001, 0.001])
def test_stale_or_future_authority_never_serves_handoff(snapshots, offset):
    s = snapshots[0]
    p = packet_from_record(s["clip_solution"])
    authority = AuthoritativeState(s["clip_actual_state"], s["clip_time"] + offset)
    proxy = EligiblePacket(
        **{f.name: getattr(p, f.name) for f in fields(type(p))},
        authority=authority,
        alignment_records=[],
    )
    with pytest.raises(ValueError, match="stale or from the future"):
        proxy.sample(s["clip_time"])


@pytest.mark.parametrize("method", list("ABC"))
def test_actual_preparation_reaches_solver_without_solving_or_mutating_source(
    snapshots, rig, method
):
    c, track, _ = rig
    s = next(x for x in snapshots if x["point"] == "G2G10")
    engines = Strategies(c.problem.model, track)
    before = json.dumps(s, sort_keys=True)
    r = measure_preparation(c, engines, s, method, detailed=True)
    assert r["solver_invocations"] == 0 and len(r["request_initial"]) == 88
    assert "warm_start_shift" in r["stages"]
    assert "solver_parameter_initial_condition_update" in r["stages"]
    assert r["preparation"]["wall_s"] >= r["solve_state_or_forecast"]["wall_s"]
    assert before == json.dumps(s, sort_keys=True)
    if method == "C":
        np.testing.assert_array_equal(r["request_parameters"][:6], s["release"]["context"]["state"])
        np.testing.assert_array_equal(r["previous_input"], s["release"]["tracker_previous"])
    elif method == "B":
        release = decode(s["release"])
        expected = Candidate("C", c.problem.model, track)(
            Release.capture(release, s["release"]["tracker_previous"])
        )
        np.testing.assert_array_equal(r["initial_state"], expected[0])
        np.testing.assert_array_equal(r["previous_input"], expected[1])
    else:
        release = decode(s["release"])
        buffer, tracker = release.forecast_inputs()
        tracker.previous[:] = s["release"]["tracker_previous"]
        expected = engines.a.predict(
            release.state, release.prefix.release_time, release.estimated_delay, buffer, tracker
        )
        np.testing.assert_array_equal(r["initial_state"], expected[0])


def test_C_never_invokes_forward_handoff_predictor(snapshots, rig, monkeypatch):
    from apex.control.trajectory.prediction import ActuationPredictor

    c, track, _ = rig
    s = snapshots[-1]
    engines = Strategies(c.problem.model, track)
    monkeypatch.setattr(
        ActuationPredictor, "predict", lambda *a, **k: pytest.fail("forward forecast")
    )
    r = measure_preparation(c, engines, s, "C")
    np.testing.assert_array_equal(r["initial_state"], s["release"]["context"]["state"])
    assert not r["stages"]


def test_prediction_free_planner_uses_original_solution_and_gains(rig, snapshots, monkeypatch):
    from apex.control.trajectory.planner import TrajectoryPlanner

    c, track, _ = rig
    s = snapshots[0]
    context = decode(s["release"])
    authority = AuthoritativeState(context.state, context.prefix.release_time)
    packet = packet_from_record(s["gain_solution"])
    calls = []

    def prepare(self, pid, state, time, estimate, buffer, tracker, **kw):
        calls.append((estimate, kw))
        return packet, {}

    monkeypatch.setattr(TrajectoryPlanner, "prepare", prepare)
    planner = PredictionFreePlanner(c, track, authority)
    p, event = planner.prepare(1, context.state, context.prefix.release_time, 0.060, None, None)
    assert calls[0][0] == 0
    np.testing.assert_array_equal(p.states, packet.states)
    np.testing.assert_array_equal(p.gains, packet.gains)
    assert event["solve_state_timestamp"] == context.prefix.release_time


def test_current_state_refuses_prediction_and_returns_owned_copies(snapshots):
    context = decode(snapshots[0]["release"])
    buffer, tracker = context.forecast_inputs()
    x, u = CurrentState().predict(context.state, context.prefix.release_time, 0, buffer, tracker)
    u[:] = 0
    x[:] = 0
    assert tuple(context.state) != tuple(x)
    with pytest.raises(ValueError):
        CurrentState().predict(context.state, 0, 0.01, buffer, tracker)


def test_formulation_contrast_has_matched_request_dimensions_and_frozen_settings(snapshots):
    from experiments.a1_pi.preparation import request_only

    s = snapshots[-1]
    requests = []
    for model in ("V1", "V2"):
        c, _, _ = controller("G2G10", model)
        request = request_only(
            c,
            s["release"]["context"]["state"],
            s["release"]["context"]["prefix"]["applied_control"],
        ).request
        requests.append(request)
        assert c.config.horizon == 8 and c.config.dt == 0.1 and c.config.substeps == 4
        assert len(c.problem.lbx) == 88
    np.testing.assert_array_equal(requests[0].parameters[:8], requests[1].parameters[:8])


def test_backend_clock_retains_identity_failure_bits_and_backend_stats():
    answer = {"x": np.array([np.nan, -0.0])}

    class Backend:
        def __call__(self, **kwargs):
            return answer

        def stats(self):
            return {"success": False}

    b = BackendClock(Backend())
    assert b(x0=np.zeros(2)) is answer and not b.stats()["success"]
    assert b.last["answer"]["x"]["float64_le_hex"] == answer["x"].astype("<f8").tobytes().hex()
    assert safe(b.last)["answer"]["x"]["values"][0] is None


def test_statistics_never_invent_tail_precision_or_discard_failures():
    assert distribution([1.0] * 19)["p95_s"] is None
    assert distribution([1.0] * 99)["p99_s"] is None
    assert distribution([1.0] * 100)["p99_s"] == 1
    with pytest.raises(ValueError):
        distribution([np.nan])


def test_supervisor_resource_fields_do_not_override_actual_nested_smoke_evidence(tmp_path):
    from experiments.a1_pi.cli import task_disposition

    status = dict(
        reason="worker_exit",
        returncode=0,
        scientific_pass=False,
        persisted_evidence={"unavailable_in_flight_data": True},
    )
    (tmp_path / "evidence").mkdir()
    (tmp_path / "evidence/evidence_status.json").write_text(
        json.dumps({"raw_result_reconciled": True, "unavailable_in_flight_data": False})
    )
    (tmp_path / "segment_summary.json").write_text(json.dumps({"pass_gate": True}))
    d = task_disposition(status, tmp_path, "smoke")
    assert d["task_disposition"]["scientific_pass"]
    assert not d["scientific_pass"]  # Original generic report remains preserved.
    assert not d["task_disposition"]["evidence_status"]["unavailable_in_flight_data"]
    assert (
        task_disposition(status, tmp_path, "preparation")["task_disposition"]["scientific_pass"]
        is None
    )


def test_segment_creates_evidence_directory_before_recording_or_physical_start(
    rig, tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from experiments.a1_pi import synthetic

    class RecordedOrigin(BaseException):
        pass

    def evidence(folder, identity):
        assert folder.is_dir()
        assert identity["duration"] == 0.65
        raise RecordedOrigin()

    monkeypatch.setattr(synthetic, "controller", lambda point: rig)
    monkeypatch.setattr(synthetic, "IpoptSolver", lambda *a, **k: SimpleNamespace())
    monkeypatch.setattr(synthetic, "ExecutionEvidence", evidence)
    with pytest.raises(RecordedOrigin):
        synthetic.run_segment("C", tmp_path, point="G2G10")


def test_measured_trace_requires_actual_source_and_complete_Pi_timing(tmp_path):
    p = tmp_path / "trace.json"
    p.write_text(
        json.dumps(
            dict(
                schema="apex.a1-pi.complete-timing/1",
                configuration="C",
                source_revision="exact",
                hardware_identity="Raspberry Pi 5",
                complete_preparation_including_gains=True,
                planner_delay_s=[0, 0.06, 0.25],
                codriver_delay_s=[0.005, 0.005],
            )
        )
    )
    t = measured_timing(p, "C", "exact")
    assert t.planner_delay(1) == 0 and t.planner_delay(3) == 0.25
    with pytest.raises(ValueError):
        measured_timing(p, "C", "other-source")
    with pytest.raises(ValueError):
        t.planner_delay(4)


def test_solve_driver_records_failed_seed_and_never_uses_foreign_warm_seed(
    snapshots, tmp_path, monkeypatch
):
    """Driver/serialization fixture only: no numerical optimizer is constructed."""
    from types import SimpleNamespace

    from experiments.a1_pi import benchmark

    snapshot = snapshots[-1]
    preceding = snapshot["preceding_release"]["context"]["state"][4]

    class DummyController:
        def __init__(self):
            self.problem = SimpleNamespace(lbx=np.zeros(88), lbg=np.zeros(386))
            self.config = SimpleNamespace(dt=0.1)

        def reset(self):
            self.solution = None

        def compute_control(self, state, context):
            self.solver.backend(x0=np.zeros(88), p=np.asarray(state))
            self.last = dict(success=state[4] != preceding, iterations=0, status="driver_fixture")

        def diagnostics(self):
            return self.last.copy()

    class DummySolver:
        def __init__(self, problem, options):
            self.options = options
            self.backend = lambda **kw: {"x": np.array([np.nan, -0.0]), "g": np.zeros(1)}

    monkeypatch.setattr(benchmark, "controller", lambda *a: (DummyController(), None, None))
    monkeypatch.setattr(benchmark, "IpoptSolver", DummySolver)
    result = benchmark.solve([snapshot], tmp_path, repetitions=1)
    rows = [
        json.loads(line) for line in (tmp_path / "solve_samples.jsonl").read_text().splitlines()
    ]
    assert result["optimizer_invocations"] == 4
    assert sum(r["phase"] == "warm_not_run" for r in rows) == 2
    assert not any(r["phase"] == "warm_successive_release" for r in rows)
    raw = next(r["invocation"]["answer"]["x"] for r in rows if "invocation" in r)
    assert raw["values"][0] is None and raw["float64_le_hex"]


@pytest.mark.parametrize(
    "mode,delay", [("zero", 0.0), ("injected", 0.060), ("measured", 0.0), ("injected", 0.150)]
)
def test_C_chronology_with_unchanged_runner(dynamic_vehicle, straight_geometry, mode, delay):
    """Actual V2 straight physics and exact feasible solver-free trajectory fixture.

    Checks chronology, not optimizer success or comparative performance. Zero
    lateral states/inputs are an exact V2 equilibrium, not an invented force law.
    """
    from apex.control.baseline import ConstantSpeed
    from apex.control.mpc.controller import MPCController
    from apex.control.mpc.problem import MPCConfig, MPCProblem
    from apex.control.trajectory.tracker import TrajectoryTracker
    from apex.optimization.base import SolverResult
    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.physics_v2.symbolic import SymbolicBicycleV2
    from apex.physics_v2.tire import TirePhysicsV2
    from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
    from experiments.a1_pi.handoff import ObservedPlant

    tire = TirePhysicsV2()
    model = SymbolicBicycleV2(dynamic_vehicle, tire)
    config = MPCConfig(horizon=8, dt=0.1, substeps=4, tire_physics=tire)
    problem = MPCProblem(dynamic_vehicle, config, prediction_model=model)

    class ExactStraightSolution:
        def solve(self, request):
            x = np.repeat(np.asarray(request.parameters[:6])[:, None], 9, axis=1)
            x[4] += np.arange(9) * 0.1 * x[0, 0]
            z = problem.pack(x, np.zeros((2, 8)), np.zeros((2, 9)))
            return SolverResult(True, "exact_straight_fixture", z, {"iterations": 0})

    c = MPCController(
        dynamic_vehicle, straight_geometry, ExactStraightSolution(), problem, ConstantSpeed(2.0)
    )
    initial = np.array([2.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    authority = AuthoritativeState(initial)
    planner = PredictionFreePlanner(c, straight_geometry, authority)
    tracker = TrajectoryTracker(
        dynamic_vehicle,
        problem.lbx[problem.nx : problem.nx + 2],
        problem.ubx[problem.nx : problem.nx + 2],
    )
    plant = ObservedPlant(
        DynamicBicycleV2(dynamic_vehicle, straight_geometry, tire_physics=tire), authority
    )
    runner = AsyncRunner(
        plant,
        planner,
        tracker,
        straight_geometry,
        AsyncConfig(
            duration=0.35,
            planner_dt=0.1,
            latency_mode=mode,
            injected_delay=delay,
            codriver_delay=0.0,
        ),
        strict_model_handoffs=True,
        stop_after_laps=False,
    )
    raw = runner.run(initial)
    assert raw["failure"] is None and raw["stop_reason"] == "duration"
    assert not raw["fallbacks"] and all(h["accepted"] for h in raw["handoffs"])
    assert planner.alignments
    for p in raw["plans"][1:]:
        if p["completed"]:
            assert p["actual_state"][4] >= p["source_state"][4]
            if mode == "measured":
                assert p["physical_delay"] == p["planner_total_time"]
    if delay > 0.1:
        assert raw["misses"]
    if delay > 0:
        assert any(a["clipped_duration_s"] > 0 for a in planner.alignments)
