"""Injected preparation/handoff/interruption failures; no replacement racing solves."""

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from physics_refinement_v2.evidence import (
    ExecutionEvidence,
    inspect_journal,
    reconcile,
    run_recorded,
)
from physics_refinement_v2.run import supervise
from test_async_chronology import StraightPlanner
from test_optimizer_admission import ReplaySolver, straight_decision

from apex.control.mpc.controller import MPCController
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory import planner as planner_module
from apex.control.trajectory.packet import TrajectoryBuffer
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.models.errors import ModelValidationError
from apex.models.tire.config import RACING_TIRE_PHYSICS
from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.physics_v2.tire import TirePhysicsV2
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner


@pytest.fixture
def replay_preparation(dynamic_vehicle, straight_geometry, tmp_path):
    tire = TirePhysicsV2()
    problem = MPCProblem(
        dynamic_vehicle,
        MPCConfig(horizon=4, dt=0.1, substeps=4, tire_physics=tire),
        prediction_model=SymbolicBicycleV2(dynamic_vehicle, tire),
    )
    initial, _, raw, _ = straight_decision(problem, straight_geometry)
    raw[4] = -5.447932501988259e-55
    controller = MPCController(dynamic_vehicle, straight_geometry, ReplaySolver(raw), problem)
    tracker = TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2])
    evidence = ExecutionEvidence(tmp_path, dict(case="UNIT_INJECTED_NOT_RACING"))
    planner = TrajectoryPlanner(
        controller, straight_geometry, optimizer_observer=evidence.optimizer
    )
    return planner, initial, tracker, evidence


@pytest.mark.parametrize("stage", ["packet", "gain"])
def test_optimizer_diagnostics_survive_failed_preparation(replay_preparation, monkeypatch, stage):
    planner, initial, tracker, evidence = replay_preparation

    def fail(*args):
        raise ValueError("Injected " + stage + " failure")

    if stage == "packet":
        monkeypatch.setattr(planner_module, "TrajectoryPacket", fail)
    else:
        monkeypatch.setattr(planner.gain_builder, "compute", fail)
    packet, event = planner.prepare(0, initial, 0, 0, TrajectoryBuffer(), tracker, startup=True)
    assert packet is None and not event["success"] and event["optimizer_stage_success"]
    assert event["status"] == "Injected_regression_fixture"
    assert event["preparation_failure"]["reason"] == "Injected " + stage + " failure"
    assert event["optimizer_output_admission"]["original_decision"][4] < 0
    record = inspect_journal(evidence.folder)["records"][-1]
    assert record["kind"] == "optimizer_output"
    assert record["payload"]["diagnostics"]["optimizer_output_admission"]["accepted"]


def test_prediction_failure_cannot_inherit_preceding_optimizer_diagnostics(
    replay_preparation, monkeypatch
):
    planner, initial, tracker, evidence = replay_preparation
    _, first = planner.prepare(0, initial, 0, 0, TrajectoryBuffer(), tracker, startup=True)
    assert first["success"]

    def denied(*args):
        raise ValueError("Injected prediction rejection")

    monkeypatch.setattr(planner.predictor, "predict", denied)
    _, second = planner.prepare(1, initial, 0.1, 0.01, TrajectoryBuffer(), tracker)
    assert not second["success"] and not second["solver_attempted"]
    assert "optimizer_output_admission" not in second
    assert second["solve_time"] is None
    assert (
        len(
            [
                r
                for r in inspect_journal(evidence.folder)["records"]
                if r["kind"] == "optimizer_output"
            ]
        )
        == 1
    )


def test_gain_interruption_keeps_already_synced_original_output(replay_preparation, monkeypatch):
    planner, initial, tracker, evidence = replay_preparation

    def interrupted(*args):
        raise KeyboardInterrupt("Injected interruption after optimizer admission")

    monkeypatch.setattr(planner.gain_builder, "compute", interrupted)

    class PreparationOnly:
        def run(self, state):
            return planner.prepare(0, state, 0, 0, TrajectoryBuffer(), tracker, startup=True)

    with pytest.raises(KeyboardInterrupt):
        run_recorded(PreparationOnly(), initial, evidence)
    journal = inspect_journal(evidence.folder)
    assert any(r["kind"] == "optimizer_output" for r in journal["records"])
    status = json.loads((evidence.folder / "evidence_status.json").read_text())
    assert status["unavailable_in_flight_data"] and not status["raw_result_reconciled"]
    assert status["last_confirmed_physical_time"] is None  # No runner checkpoint was emitted.


def test_startup_optimizer_rejection_has_origin_and_original_output(
    replay_preparation, dynamic_vehicle, straight_geometry
):
    planner, initial, tracker, evidence = replay_preparation
    planner.controller.solver.decision = np.zeros(2)  # Malformed injected optimizer output.
    runner = AsyncRunner(
        DynamicBicycle(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS),
        planner,
        tracker,
        straight_geometry,
        AsyncConfig(duration=0.2, latency_mode="zero"),
        strict_model_handoffs=True,
    )
    result = run_recorded(runner, initial, evidence)
    assert result["stop_reason"] == "startup_failed"
    assert not result["states"] and not result["controls"]
    admission = result["plans"][0]["optimizer_output_admission"]
    assert not admission["accepted"] and admission["original_decision"] == [0, 0]
    assert (
        json.loads((evidence.folder / "evidence_status.json").read_text())[
            "last_confirmed_physical_time"
        ]
        == 0
    )
    assert json.loads((evidence.folder / "evidence_reconciliation.json").read_text())["passed"]


class CandidatePlanner(StraightPlanner):
    offset = 0.02

    def prepare(self, *args, **kwargs):
        packet, event = super().prepare(*args, **kwargs)
        if args[0] > 0:
            states = packet.states.copy()
            states[:, 5] = self.offset
            packet = replace(packet, states=states)
        return packet, event


class RejectNominalPlant(DynamicBicycle):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.advances = []

    def diagnostics(self, state, command):
        if abs(state[5] - 0.02) < 1e-12:
            raise ModelValidationError("Injected nominal physical-domain failure")
        return super().diagnostics(state, command)

    def step(self, state, command, dt):
        result = super().step(state, command, dt)
        self.advances.append(result[4])
        return result


@pytest.mark.parametrize("delay,fixed", [(0.025, None), (0.0, None), (0.025, 0.07)])
def test_model_invalid_handoff_stops_direct_waiting_and_fixed_paths(
    dynamic_vehicle, straight_geometry, tmp_path, delay, fixed
):
    plant = RejectNominalPlant(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS)
    tracker = TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2])
    runner = AsyncRunner(
        plant,
        CandidatePlanner(),
        tracker,
        straight_geometry,
        AsyncConfig(
            duration=0.3,
            latency_mode="injected",
            injected_delay=delay,
            fixed_handoff_offset=fixed,
            urgent=False,
        ),
        strict_model_handoffs=True,
    )
    evidence = ExecutionEvidence(tmp_path, dict(case="INJECTED_HANDOFF_NOT_RACING"))
    result = run_recorded(runner, [2, 0, 0, 0, 0, 0], evidence)
    assert result["stop_reason"] == "scientific_model_invalid_handoff"
    rejected = result["handoffs"][-1]
    assert rejected["rejection_kind"] == "model_invalid" and not rejected["accepted"]
    assert rejected["active_plan_id"] == runner.buffer.active_plan_id == 0
    assert rejected["nominal_state"][5] == pytest.approx(0.02, rel=0, abs=1e-14)
    assert rejected["physical_state"][5] == 0
    assert len(rejected["nominal_command"]) == len(rejected["applied_control"]) == 2
    assert all(c["application_time"] <= rejected["time"] for c in result["controls"])
    assert max(plant.advances) == pytest.approx(result["terminal_state"]["state"][4])
    assert result["end_time"] == rejected["time"] < 0.3
    persisted = [r for r in inspect_journal(tmp_path)["records"] if r["kind"] == "handoff"][-1]
    assert persisted["payload"]["candidate"]["plan_id"] == 1
    assert persisted["payload"]["event"] == rejected
    assert json.loads((tmp_path / "evidence_reconciliation.json").read_text())["passed"]


@pytest.mark.parametrize("strict,offset", [(False, 0.02), (True, 0.25)])
def test_operational_recovery_and_continuity_rejections_remain_distinct(
    dynamic_vehicle, straight_geometry, strict, offset
):
    planner = CandidatePlanner()
    planner.offset = offset
    runner = AsyncRunner(
        RejectNominalPlant(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS),
        planner,
        TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2]),
        straight_geometry,
        AsyncConfig(duration=0.3, latency_mode="injected", injected_delay=0.025, urgent=False),
        strict_model_handoffs=strict,
    )
    result = runner.run([2, 0, 0, 0, 0, 0])
    assert result["failure"] is None and result["end_time"] == pytest.approx(0.3)
    assert any(not h["accepted"] for h in result["handoffs"])
    if strict:
        assert all(h["rejection_kind"] == "continuity" for h in result["handoffs"])


def test_successful_result_reconciles_checkpointed_states_controls_and_events(
    dynamic_vehicle, straight_geometry, tmp_path
):
    evidence = ExecutionEvidence(tmp_path, dict(case="STRAIGHT_UNIT_NOT_RACING"))
    runner = AsyncRunner(
        DynamicBicycle(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS),
        StraightPlanner(),
        TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2]),
        straight_geometry,
        AsyncConfig(duration=0.6, latency_mode="zero", urgent=False),
        strict_model_handoffs=True,
    )
    result = run_recorded(runner, [2, 0, 0, 0, 0, 0], evidence)
    checked = json.loads((tmp_path / "evidence_reconciliation.json").read_text())
    assert checked["passed"] and checked["counts"]["states"] == len(result["states"])
    status = json.loads((tmp_path / "evidence_status.json").read_text())
    assert status["raw_result_reconciled"] and not status["unavailable_in_flight_data"]
    assert status["last_confirmed_physical_time"] == result["end_time"]
    result["terminal_state"]["state"][4] += 1
    assert not reconcile(tmp_path, result)["passed"]


def test_torn_tail_is_not_claimed_as_a_preserved_record(tmp_path):
    evidence = ExecutionEvidence(tmp_path, dict(case="TORN_UNIT"))
    with evidence.path.open("ab") as stream:
        stream.write(b'{"sequence":1')
    record = inspect_journal(tmp_path)
    assert record["torn_final_record"] and record["last_complete_sequence"] == 0


def test_supervisor_timeout_retains_last_checkpoint_and_marks_inflight_unknown(tmp_path):
    folder = tmp_path / "child"
    code = """
import pathlib,signal,time
from physics_refinement_v2.evidence import ExecutionEvidence
p=pathlib.Path(__import__('sys').argv[1]);p.mkdir()
e=ExecutionEvidence(p, {'case':'TIMEOUT_TEST_DOUBLE'})
e.append('checkpoint', {'physical_time':0.25,'physical_state':[2,0,0,0,0.5,0],
                        'records':{'states':[{'time':0.25,'s_abs':0.5}]}})
signal.signal(signal.SIGTERM, signal.SIG_IGN)
time.sleep(10)
"""
    outcome = supervise(
        [sys.executable, "-c", code, str(folder)],
        folder=folder,
        timeout=1,
        env={**os.environ, "PYTHONPATH": str(Path.cwd() / "scripts")},
    )
    assert outcome["reason"] == "supervisor_timeout" and outcome["forced_kill"]
    assert not outcome["scientific_pass"]
    assert outcome["persisted_evidence"]["last_confirmed_physical_time"] == 0.25
    assert outcome["persisted_evidence"]["unavailable_in_flight_data"]
    assert folder.with_name("child.supervisor.json").is_file()


def test_runtime_model_failure_retains_confirmed_partial_history(
    dynamic_vehicle, straight_geometry, tmp_path
):
    class FailingPlant(DynamicBicycle):
        def step(self, state, command, dt):
            if state[4] >= 0.2:
                raise ModelValidationError("Injected runtime failure before next confirmed step")
            return super().step(state, command, dt)

    evidence = ExecutionEvidence(tmp_path, dict(case="RUNTIME_UNIT"))
    runner = AsyncRunner(
        FailingPlant(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS),
        StraightPlanner(),
        TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2]),
        straight_geometry,
        AsyncConfig(duration=0.6, latency_mode="zero", urgent=False),
        strict_model_handoffs=True,
    )
    result = run_recorded(runner, [2, 0, 0, 0, 0, 0], evidence)
    assert result["failure"] and result["states"] and result["end_time"] < 0.6
    assert json.loads((tmp_path / "evidence_reconciliation.json").read_text())["passed"]
    assert inspect_journal(tmp_path)["last_confirmed_physical_time"] == result["end_time"]


def test_startup_model_invalid_packet_never_prepositions_or_advances(
    dynamic_vehicle, straight_geometry, tmp_path
):
    class BadStartup(CandidatePlanner):
        def prepare(self, *args, **kwargs):
            packet, event = super().prepare(*args, **kwargs)
            states = packet.states.copy()
            states[:, 5] = 0.02
            return replace(packet, states=states), event

    plant = RejectNominalPlant(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS)
    tracker = TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2])
    runner = AsyncRunner(
        plant,
        BadStartup(),
        tracker,
        straight_geometry,
        AsyncConfig(duration=0.2, latency_mode="zero"),
        strict_model_handoffs=True,
    )
    result = run_recorded(runner, [2, 0, 0, 0, 0, 0], ExecutionEvidence(tmp_path, {"case": "UNIT"}))
    assert result["stop_reason"] == "scientific_model_invalid_handoff"
    assert result["states"] == result["controls"] == plant.advances == []
    assert not result["startup_packet_accepted"] and runner.buffer.active is None
    np.testing.assert_array_equal(tracker.previous, [0, 0])


def test_execution_observer_cannot_mutate_controller_authority(dynamic_vehicle, straight_geometry):
    def execute(observer):
        runner = AsyncRunner(
            DynamicBicycle(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS),
            StraightPlanner(),
            TrajectoryTracker(dynamic_vehicle, [-0.4, -2], [0.4, 2]),
            straight_geometry,
            AsyncConfig(duration=0.3, latency_mode="zero", urgent=False),
            execution_observer=observer,
        )
        return runner.run([2, 0, 0, 0, 0, 0])

    def mutate(kind, payload):
        payload.clear()

    baseline, observed = execute(None), execute(mutate)
    assert baseline["states"] == observed["states"]
    assert baseline["lap_times"] == observed["lap_times"]


def test_v2_startup_stop_flushes_admission_before_raising(
    replay_preparation, dynamic_vehicle, straight_geometry
):
    from physics_refinement_v2.scientific_planner import ScientificPlanner

    old, initial, tracker, evidence = replay_preparation
    old.controller.solver.decision = np.zeros(2)
    planner = ScientificPlanner(old.controller, straight_geometry, evidence)
    runner = AsyncRunner(
        DynamicBicycle(dynamic_vehicle, straight_geometry, tire_physics=RACING_TIRE_PHYSICS),
        planner,
        tracker,
        straight_geometry,
        AsyncConfig(duration=0.2, latency_mode="zero"),
        strict_model_handoffs=True,
    )
    with pytest.raises(ValueError, match="planner/slack scientific stop"):
        run_recorded(runner, initial, evidence)
    recorded = inspect_journal(evidence.folder)
    original = next(r for r in recorded["records"] if r["kind"] == "optimizer_output")
    assert original["payload"]["diagnostics"]["optimizer_output_admission"][
        "original_decision"
    ] == [0, 0]
    assert recorded["last_confirmed_physical_time"] == 0
    assert not (evidence.folder / "raw.json").exists()
    assert (evidence.folder / "evidence_status.json").is_file()


@pytest.mark.parametrize("code", [0, 7])
def test_supervisor_retains_normal_and_failed_child_exit_evidence(tmp_path, code):
    folder = tmp_path / "child_exit"
    script = """
import pathlib,sys
from physics_refinement_v2.evidence import ExecutionEvidence
p=pathlib.Path(sys.argv[1]);p.mkdir()
e=ExecutionEvidence(p, {'case':'CHILD_EXIT_TEST_DOUBLE'})
e.append('checkpoint', {'physical_time':0.0,'records':{}})
print('Test double exited; this is not scientific execution', flush=True)
sys.exit(int(sys.argv[2]))
"""
    result = supervise(
        [sys.executable, "-c", script, str(folder), str(code)],
        folder=folder,
        timeout=10,
        env={**os.environ, "PYTHONPATH": str(Path.cwd() / "scripts")},
    )
    assert result["returncode"] == code and result["reason"] == "worker_exit"
    assert not result["forced_kill"] and not result["scientific_pass"]
    assert "not scientific execution" in folder.with_name("child_exit.worker.log").read_text()
