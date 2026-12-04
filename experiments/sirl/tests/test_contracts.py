"""Reference, native-data, parameter-isolation and lineage contracts."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from task007dcx.worker import frozen_config

from apex.config import load_vehicle_parameters
from apex.control.mpc.controller import MPCController
from apex.control.mpc.problem import MPCProblem
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from experiments.sirl.alignment import align, native_samples
from experiments.sirl.basis import PeriodicBasis
from experiments.sirl.config import TARGET
from experiments.sirl.history import History
from experiments.sirl.reference import build_reference, offset_geometry, package_identity
from experiments.sirl.source import FrozenImports
from experiments.sirl.worker import nominal_backup, parameter_composition

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def loaded():
    folder = ROOT / TARGET
    track, _, track_id = load_track(folder / "track_source.json")
    return folder, track_id, PlanningReference(folder, track, track_id), PeriodicBasis(track.length)


def test_zero_weights_exact_package_and_speed(tmp_path, loaded):
    folder, track_id, target, basis = loaded
    result, admission = build_reference(
        folder, tmp_path / "zero", target, track_id, basis, np.zeros(basis.count)
    )
    assert package_identity(folder) == admission["package_sha256"]
    assert np.array_equal(result.splines["v_ref_mps"].c, target.splines["v_ref_mps"].c)
    assert basis.count == 310


def test_nonzero_reference_geometry_and_exact_speed(tmp_path, loaded):
    folder, track_id, target, basis = loaded
    weights = 0.003 * np.sin(np.arange(basis.count) * 2 * np.pi / basis.count)
    result, admission = build_reference(
        folder, tmp_path / "candidate", target, track_id, basis, weights
    )
    assert admission["export_error_m"] < 1e-5
    assert result.validation["accepted"]
    assert (
        json.loads((tmp_path / "candidate/planning_validation.json").read_text())
        == result.validation
    )
    assert np.array_equal(result.splines["v_ref_mps"].c, target.splines["v_ref_mps"].c)
    s = np.linspace(0, basis.length, 111)
    assert max(abs(result.splines["e_y_ref_m"](s) - target.splines["e_y_ref_m"](s))) > 0.002


def test_offset_circle_curvature():
    class Circle:
        class Centerline:
            def geometry(self, s):
                return [5 * np.cos(s / 5), 5 * np.sin(s / 5), s / 5 + np.pi / 2, 0.2]

        centerline = Centerline()

    s = np.linspace(0, 10 * np.pi, 1001)
    geometry = offset_geometry(Circle(), s, np.full(len(s), 0.05))
    np.testing.assert_allclose(geometry["kappa_ref_1pm"], 1 / 4.95, atol=1e-6)


def segments():
    result = []
    for i in range(20):
        before = [2, 0, 0, 0, 1 + i * 0.01, i * 0.001]
        after = [2, 0, 0, 0, 1 + (i + 1) * 0.01, (i + 1) * 0.001]
        result.append(
            dict(start=i * 0.005, end=(i + 1) * 0.005, state_before=before, state_after=after)
        )
    return result


def test_spatial_alignment_has_native_support():
    data = align(segments(), np.array([1.005, 1.105, 1.195]))
    np.testing.assert_allclose(data["actual_offset_m"], [0.0005, 0.0105, 0.0195])
    with pytest.raises(ValueError, match="Incomplete"):
        align(segments(), np.array([1.1, 1.3]))


@pytest.mark.parametrize("bad", ["nan", "reverse", "gap", "state"])
def test_invalid_native_data_rejected(bad):
    values = segments()
    if bad == "nan":
        values[3]["state_after"][5] = np.nan
    if bad == "reverse":
        values[-1]["state_after"][4] = 1.0
    if bad == "gap":
        values[3]["start"] += 0.01
    if bad == "state":
        values[3]["state_before"][5] += 0.01
    with pytest.raises(ValueError):
        native_samples(values)


def test_nominal_predictor_tracker_and_backup_separation(loaded):
    nominal = load_vehicle_parameters(ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
    plant, backup = parameter_composition(nominal, 0.15, 1.0)
    assert plant.front_cornering_stiffness == pytest.approx(38.25)
    assert replace(plant, front_cornering_stiffness=45.0) == nominal
    problem = MPCProblem(nominal, frozen_config())  # Symbolic construction, no optimizer.
    controller = MPCController(
        nominal, loaded[2].track, None, problem, loaded[2], racing_reference=loaded[2]
    )
    planner = TrajectoryPlanner(controller, loaded[2].track)
    assert problem.model.parameters == nominal
    assert planner.gain_builder.dt == 0.01
    fake_runner = SimpleNamespace(track=loaded[2].track, config=SimpleNamespace(tracker_dt=0.01))
    nominal_backup(fake_runner, backup)
    assert fake_runner.fallback.parameters.front_cornering_stiffness == 45
    assert controller.fallback.parameters.front_cornering_stiffness == 45


def test_lineage_and_rejection_keep_previous_reference(tmp_path):
    history = History(tmp_path / "history", "basis-a")
    history.record("baseline", [0.0], None, "retained", {})
    history.record("rejected", [0.01], "baseline", "rejected", {"reason": "test"})
    assert history.current == "baseline"
    with pytest.raises(ValueError):
        history.record("bad", [0.1], "rejected", "retained", {})
    with pytest.raises(ValueError, match="Basis change"):
        history.record("bad_basis", [0.1], "baseline", "retained", {}, "basis-b")


def test_source_escape_rejected():
    guard = object.__new__(FrozenImports)
    guard.runtime = Path("/unlikely/accepted/runtime")
    with pytest.raises(ImportError, match="escaped"):
        guard.check(__file__)
