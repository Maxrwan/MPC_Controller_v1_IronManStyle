"""V1 admission tests with injected results and genuine recorded full slacks.

Historical NLP parameters are reconstructed and explicitly labeled. No solve runs.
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
from apex.models.tire.config import RACING_TIRE_PHYSICS
from apex.optimization.base import SolverResult
from apex.state import state_vector

ROOT = Path(__file__).resolve().parents[2]


class ReplaySolver:
    def __init__(self, decision):
        self.decision = decision

    def solve(self, request):
        return SolverResult(True, "Injected_regression_fixture", self.decision)


@pytest.fixture
def straight_case(dynamic_vehicle, straight_geometry):
    config = MPCConfig(
        horizon=8,
        dt=0.1,
        substeps=4,
        tire_physics=RACING_TIRE_PHYSICS,
        costs=CostScales(lateral=2),
        tracker_margin=0.08,
        racing_reference=True,
        progress_weight=0,
    )
    problem = MPCProblem(dynamic_vehicle, config)
    return problem, straight_geometry


class StraightReference:
    def __init__(self, speed):
        self.speed = speed

    def __call__(self, progress):
        return self.speed

    def sample(self, progress):
        return {
            "v_ref_mps": self.speed,
            "e_y_ref_m": 0.0,
            "e_psi_ref_rad": 0.0,
            "kappa_ref_1pm": 0.0,
            "a_ref_mps2": 0.0,
        }


def straight_decision(problem, track, progress=0.0, speed=2.0, heading=0.0):
    initial = np.array([speed, 0.0, 0.0, heading, progress, 0.0])
    preview = make_preview(
        track,
        problem.parameters,
        lambda s: max(1.0, speed),
        progress,
        problem.config.horizon,
        problem.config.dt,
        racing_reference=StraightReference(max(1.0, speed)),
    )
    decision = problem.pack(*problem.cold_start(initial, np.zeros(2), preview))
    parameters = problem.parameter_vector(
        initial, np.zeros(2), preview, TerminalSchedule(problem.parameters).matrix(speed)
    )
    return initial, preview, decision, parameters


@pytest.mark.parametrize(
    "progress,offset",
    [(0.0, -3.032290599135673e-57), (0.0, -5e-9), (0.0, 5e-7), (2.0, 0.0), (2.0, 5e-7), (0.0, 0.0)],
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
    raw[4] = -3.032290599135673e-57
    controller = MPCController(
        problem.parameters,
        track,
        ReplaySolver(raw),
        problem,
        StraightReference(2.0),
        racing_reference=StraightReference(2.0),
    )
    controller.compute_control(initial, {})
    assert controller.diagnostics()["success"]
    record = controller.diagnostics()["optimizer_output_admission"]
    assert record["original_decision"][4] < 0 and controller.solution[0][4, 0] == 0
    record["original_decision"][4] = 999.0
    raw[:] = 999.0
    assert controller.diagnostics()["optimizer_output_admission"]["original_decision"][4] < 0
    assert controller.solution[0][4, 0] == 0 and initial[4] == 0


def test_signed_zero_and_vector_shape(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track)
    raw[4] = -0.0
    decision, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert decision is not None and not np.signbit(decision[4])
    assert np.signbit(raw[4]) and record["restoration_applied"]
    decision, record = admit_optimizer_output(
        problem, raw.reshape(-1, 1), parameters, initial, preview
    )
    assert decision is None and "Malformed" in record["reason"]


def test_invalid_later_progress_is_not_restored(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track, heading=np.pi / 2)
    states, controls, slacks = problem.unpack(raw)
    states[4, 1] = -1e-57
    raw = problem.pack(states, controls, slacks)
    decision, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert record["raw_feasibility"]["passed"]
    assert decision is None and "nonnegative" in record["reason"]
    assert record["original_decision"][10] < 0


def test_retained_v1_failure_full_slacks_and_downstream(dynamic_vehicle):
    from apex.config import load_vehicle_parameters
    from apex.control.trajectory.packet import TrajectoryBuffer
    from apex.control.trajectory.planner import TrajectoryPlanner
    from apex.control.trajectory.tracker import TrajectoryTracker
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.preintegration.validation import continuity
    from apex.sim_ready.reference import load_levine
    from apex.sim_ready.v2.reference import ExternalReference, levine_message

    fixture = json.loads(
        (ROOT / "tests/fixtures/sim_ready_v2_corrective/startup_failure.json").read_text()
    )
    track, provider = load_levine(ROOT)
    reference = ExternalReference(levine_message(ROOT, track, provider), track, frame="map")
    config = MPCConfig(
        horizon=8,
        dt=0.1,
        substeps=4,
        tire_physics=RACING_TIRE_PHYSICS,
        costs=CostScales(lateral=2),
        tracker_margin=0.08,
        racing_reference=True,
        progress_weight=0,
    )
    parameters = load_vehicle_parameters(
        ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
    )
    problem = MPCProblem(parameters, config)
    recorded = fixture["prediction"]
    raw = problem.pack(
        np.array(recorded["states"]), np.array(recorded["controls"]), np.array(recorded["slacks"])
    )
    assert len(raw) == 88 and raw[4] == -3.032290599135673e-57
    with pytest.raises(ValueError, match="nonnegative"):
        state_vector(np.array(recorded["states"])[:, 0])
    initial = np.array(fixture["initial"])
    controller = MPCController(
        parameters, track, ReplaySolver(raw), problem, reference, racing_reference=reference
    )
    tracker = TrajectoryTracker(parameters, [-0.4, -3], [0.4, 2])
    packet, diagnostics = TrajectoryPlanner(controller, track).prepare(
        0, initial, 0, 0, TrajectoryBuffer(), tracker, startup=True
    )
    assert diagnostics["success"] and packet is not None
    evidence = controller.last_prediction
    admission = evidence["optimizer_output_admission"]
    assert admission["accepted"] and admission["raw_feasibility"]["passed"]
    assert admission["restored_feasibility"]["passed"]
    np.testing.assert_array_equal(admission["original_decision"], raw)
    np.testing.assert_array_equal(
        np.delete(admission["admitted_candidate_decision"], 4), np.delete(raw, 4)
    )
    assert packet.states[0, 4] == controller.solution[0][4, 0] == 0.0
    assert packet.gains.shape == (80, 4)
    plant = DynamicBicycle(parameters, track, tire_physics=RACING_TIRE_PHYSICS)
    continuity(packet, initial, 0, track, plant.diagnostics)
    np.testing.assert_array_equal(
        evidence["nlp_request"]["parameters"], admission["nlp_parameters"]
    )
    assert evidence["nlp_request"]["known_initial_state"] == fixture["initial"]
    controller.compute_control(initial, {"previous_control": fixture["previous"]})
    assert controller.diagnostics()["warm_start"]
    assert controller.solution[0][4, 0] == 0.0
    assert raw[4] < 0


def test_request_and_admission_survive_gain_failure(straight_case):
    from apex.control.trajectory.packet import TrajectoryBuffer
    from apex.control.trajectory.planner import TrajectoryPlanner
    from apex.control.trajectory.tracker import TrajectoryTracker

    problem, track = straight_case
    initial, _, raw, _ = straight_decision(problem, track)
    raw[4] = -3.032290599135673e-57
    reference = StraightReference(2.0)
    controller = MPCController(
        problem.parameters, track, ReplaySolver(raw), problem, reference, racing_reference=reference
    )

    class FailingGains:
        def compute(self, packet):
            raise ValueError("Injected gain failure")

    planner = TrajectoryPlanner(controller, track)
    planner.gain_builder = FailingGains()
    packet, diagnostics = planner.prepare(
        0,
        initial,
        0,
        0,
        TrajectoryBuffer(),
        TrajectoryTracker(problem.parameters, [-0.4, -3], [0.4, 2]),
        startup=True,
    )
    assert packet is None and not diagnostics["success"]
    assert controller.last_prediction["optimizer_output_admission"]["original_decision"][4] < 0
    assert controller.last_prediction["nlp_request"]["known_initial_state"] == initial.tolist()


def test_solver_mutation_of_original_request_rejected(straight_case):
    problem, track = straight_case
    initial, _, raw, _ = straight_decision(problem, track)

    class Mutator(ReplaySolver):
        def solve(self, request):
            request.parameters[8] += 0.01
            return super().solve(request)

    reference = StraightReference(2.0)
    controller = MPCController(
        problem.parameters, track, Mutator(raw), problem, reference, racing_reference=reference
    )
    controller.compute_control(initial, {})
    record = controller.diagnostics()["optimizer_output_admission"]
    assert not record["accepted"] and record["reason"] == "SOLVER_MUTATED_NLP_REQUEST"
    assert controller.solution is None


@pytest.mark.parametrize("kind", ["failed", "infeasible", "nonfinite"])
def test_original_failed_backend_output_retained(kind):
    from types import SimpleNamespace

    from apex.optimization.base import NLPRequest
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.sim_ready.v2.evidence import preserve_nonfinite

    class Backend:
        def __call__(self, **kwargs):
            self.raw_x = np.array([0.0, 3.0 if kind == "infeasible" else 0.0])
            self.raw_g = np.array([np.nan if kind == "nonfinite" else 0.0])
            return {"x": self.raw_x, "g": self.raw_g, "f": 1.0}

        def stats(self):
            return {"success": kind != "failed", "return_status": "INJECTED", "iter_count": 2}

    solver = IpoptSolver.__new__(IpoptSolver)
    solver.backend = Backend()
    solver.problem = SimpleNamespace(
        lbx=np.array([-1.0, -1.0]),
        ubx=np.array([1.0, 1.0]),
        lbg=np.array([0.0]),
        ubg=np.array([0.0]),
    )
    result = solver.solve(NLPRequest(np.zeros(2), np.zeros(1)))
    assert not result.success and result.solution is None
    raw = result.statistics["original_optimizer_output"]
    assert raw["decision"] == [0.0, 3.0 if kind == "infeasible" else 0.0]
    if kind == "nonfinite":
        assert raw["constraints"] is None
        assert np.isnan(
            np.frombuffer(bytes.fromhex(raw["constraints_float64_le_hex"]), dtype="<f8")[0]
        )
    json.dumps(preserve_nonfinite(result.statistics), allow_nan=False)
    solver.backend.raw_x[0] = 9
    assert raw["decision"][0] == 0
    assert solver.last_statistics["original_optimizer_output"]["decision"][0] == 0


def test_both_evaluations_use_the_same_owned_parameter_snapshot(straight_case):
    problem, track = straight_case
    initial, preview, raw, parameters = straight_decision(problem, track)
    raw[4] = -1e-57
    saved = parameters.copy()
    original = problem.evaluate
    calls = []

    def evaluate(decision, owned):
        calls.append((id(owned), owned.copy(), owned is parameters))
        return original(decision, owned)

    problem.evaluate = evaluate
    decision, record = admit_optimizer_output(problem, raw, parameters, initial, preview)
    assert decision is not None and len(calls) == 2
    assert calls[0][0] == calls[1][0] and not any(call[2] for call in calls)
    np.testing.assert_array_equal(calls[0][1], saved)
    np.testing.assert_array_equal(record["nlp_parameters"], saved)
    np.testing.assert_array_equal(parameters, saved)
