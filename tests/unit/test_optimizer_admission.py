"""Boundary restoration, strict rejection and retained V2 startup regression.

No replacement lap or numerical campaign is launched. The retained packet replay
uses an injected solver and zero admissible slacks, not fabricated solver history.
"""

import json
from pathlib import Path

import numpy as np
import pytest

from apex.control.mpc.admission import admit_optimizer_output
from apex.control.mpc.controller import MPCController
from apex.control.mpc.cost import CostScales, TerminalSchedule
from apex.control.mpc.preview import make_preview
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.packet import TrajectoryBuffer
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.optimization.base import SolverResult
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.physics_v2.tire import TirePhysicsV2
from apex.state import state_vector

ROOT = Path(__file__).resolve().parents[2]


class ReplaySolver:
    def __init__(self, decision):
        self.decision = decision

    def solve(self, request):
        return SolverResult(True, "Injected_regression_fixture", self.decision)


@pytest.fixture
def straight_case(dynamic_vehicle, straight_geometry):
    tire = TirePhysicsV2()
    config = MPCConfig(horizon=4, dt=0.1, substeps=4, tire_physics=tire)
    problem = MPCProblem(
        dynamic_vehicle, config, prediction_model=SymbolicBicycleV2(dynamic_vehicle, tire)
    )
    return problem, straight_geometry


def straight_decision(problem, track, progress=0.0, speed=2.0, heading=0.0):
    initial = np.array([speed, 0.0, 0.0, heading, progress, 0.0])
    preview = make_preview(
        track,
        problem.parameters,
        lambda s: max(1.0, speed),
        progress,
        problem.config.horizon,
        problem.config.dt,
    )
    decision = problem.pack(*problem.cold_start(initial, np.zeros(2), preview))
    parameters = problem.parameter_vector(
        initial, np.zeros(2), preview, TerminalSchedule(problem.parameters).matrix(speed)
    )
    return initial, preview, decision, parameters


@pytest.mark.parametrize(
    "progress,offset",
    [(0.0, -5.447932501988259e-55), (0.0, -5e-9), (0.0, 5e-7), (2.0, 0.0), (2.0, 5e-7), (0.0, 0.0)],
)
def test_only_initial_progress_restored(straight_case, progress, offset):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track, progress)
    raw[4] += offset
    raw[1] = 1e-10  # An admissible residual in another channel must not be restored.
    saved, measured = raw.copy(), initial.copy()
    decision, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert decision is not None and record["accepted"]
    assert decision[4] == initial[4]
    np.testing.assert_array_equal(np.delete(decision, 4), np.delete(raw, 4))
    np.testing.assert_array_equal(raw, saved)
    np.testing.assert_array_equal(initial, measured)
    np.testing.assert_array_equal(record["original_decision"], saved)
    assert record["raw_feasibility"]["passed"] and record["restored_feasibility"]["passed"]
    assert record["restored_feasibility"]["initial_equality_violation"] <= 1e-6
    assert record["restored_feasibility"]["initial_progress_equality_violation"] == 0.0


@pytest.mark.parametrize("progress,value", [(0.0, -1.1e-8), (0.0, -1e-3), (2.0, 2.0 + 2e-6)])
def test_material_progress_invalid_not_rescued(straight_case, progress, value):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track, progress)
    raw[4] = value
    restored, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert restored is None and not record["accepted"] and not record["restoration_applied"]
    assert record["original_decision"][4] == value


def test_restoration_rechecks_shooting_equalities(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track)
    states, controls, slacks = problem.unpack(raw)
    states[4, 0] = 0.75e-6
    states[4, 1:] += 1.5e-6
    raw = problem.pack(states, controls, slacks)
    restored, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert record["raw_feasibility"]["passed"]
    assert restored is None and record["restoration_applied"]
    assert not record["restored_feasibility"]["passed"]
    assert record["restored_feasibility"]["constraint_violation"] > 1e-6


def test_canonical_and_physical_domain_not_relaxed(straight_case):
    problem, track = straight_case
    with pytest.raises(ValueError, match="nonnegative"):
        state_vector([2, 0, 0, 0, -5e-55, 0])
    initial, preview, raw, parameters = straight_decision(problem, track, speed=0.5)
    states, controls, slacks = problem.unpack(raw)
    states[0, :] -= 5e-9  # NLP-tolerable, but below the existing physical speed tolerance.
    restored, record = admit_optimizer_output(
        problem, problem.pack(states, controls, slacks), parameters, initial, preview
    )
    assert record["raw_feasibility"]["passed"] and restored is None
    assert "physical domain" in record["reason"]


def test_packet_progress_domain_not_relaxed(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(
        problem, track, progress=2.0, heading=np.pi
    )
    restored, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert record["raw_feasibility"]["passed"] and restored is None
    assert "packet contract" in record["reason"]


@pytest.mark.parametrize("output", [None, [np.nan], ["invalid"], np.zeros(2)])
def test_malformed_output_rejected_json_safe(straight_case, output):
    problem, track = straight_case
    initial, preview, _, parameters = straight_decision(problem, track)
    decision, record = admit_optimizer_output(problem, output, parameters, initial, preview)
    assert decision is None
    json.dumps(record, allow_nan=False)


def test_complex_decision_not_silently_cast_to_real(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track)
    raw = raw.astype(complex)
    raw[0] += 1j
    decision, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert decision is None and "Complex" in record["reason"]
    assert raw[0].imag == 1


def test_known_initial_state_must_match_original_nlp_parameters(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track)
    parameters[4] += 1e-9
    decision, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert decision is None and "known state" in record["reason"]
    assert initial[4] == 0


def test_controller_diagnostics_own_original_output(straight_case):
    problem, track = straight_case
    initial, _, raw, _ = straight_decision(problem, track)
    raw[4] = -5.447932501988259e-55
    controller = MPCController(problem.parameters, track, ReplaySolver(raw), problem)
    controller.compute_control(initial, {})
    assert controller.diagnostics()["success"]
    record = controller.diagnostics()["optimizer_output_admission"]
    assert record["original_decision"][4] < 0 and controller.solution[0][4, 0] == 0
    record["original_decision"][4] = 999.0
    raw[:] = 999.0
    assert controller.diagnostics()["optimizer_output_admission"]["original_decision"][4] < 0
    assert controller.solution[0][4, 0] == 0 and initial[4] == 0


def test_retained_failure_startup_packet_and_downstream_tracking():
    from physics_refinement_v2.worker import load

    fixture = json.loads(
        (ROOT / "tests/fixtures/physics_v2/retained_startup_boundary.json").read_text()
    )
    p, tire, _, _, track, reference = load()
    config = MPCConfig(
        horizon=8,
        dt=0.1,
        substeps=4,
        tire_physics=tire,
        costs=CostScales(lateral=2),
        tracker_margin=0.08,
        racing_reference=True,
    )
    problem = MPCProblem(p, config, prediction_model=SymbolicBicycleV2(p, tire))
    raw = problem.pack(
        np.array(fixture["states"]).T, np.array(fixture["controls"]).T, np.zeros((2, 9))
    )
    assert raw[4] == -5.447932501988259e-55
    initial = np.array(fixture["initial_state"])
    controller = MPCController(
        p, track, ReplaySolver(raw), problem, reference, racing_reference=reference
    )
    tracker = TrajectoryTracker(
        p, problem.lbx[problem.nx : problem.nx + 2], problem.ubx[problem.nx : problem.nx + 2]
    )
    packet, event = TrajectoryPlanner(controller, track).prepare(
        0, initial, 0.0, 0.0, TrajectoryBuffer(), tracker, startup=True
    )
    assert packet is not None and event["success"]
    assert event["optimizer_output_admission"]["original_decision"][4] < 0
    assert packet.states[0, 4] == 0.0 and initial[4] == 0.0
    np.testing.assert_array_equal(packet.source_sampled_state, initial)
    np.testing.assert_array_equal(packet.predicted_handoff_state, initial)
    buffer = TrajectoryBuffer()
    assert buffer.insert(packet, 0.0) == (True, "accepted")
    command, _ = tracker.update(initial, buffer, 0.0)
    plant = DynamicBicycleV2(p, track, tire_physics=tire)
    plant.diagnostics(initial, command)
    # One existing5ms RK4 regression step, not a replacement moving experiment.
    advanced = plant.step(initial, command, 0.005)
    next_command, _ = tracker.update(advanced, buffer, 0.005)
    plant.diagnostics(advanced, next_command)
    assert advanced[4] > 0 and np.isfinite(next_command).all()
    assert raw[4] < 0 and fixture["states"][0][4] < 0
