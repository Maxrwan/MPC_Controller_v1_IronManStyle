"""Gamma2 protocol/resource checks; tabular integration is not invented dynamics."""

import json
import sys
from types import SimpleNamespace

import pytest
from physics_refinement_v2 import gamma2_contract as gate
from physics_refinement_v2.gamma2_metrics import window_tracking
from physics_refinement_v2.run import supervise


def test_clipped_lap_metric_retains_left_sample_at_crossing():
    class Reference:
        def sample(self, s):
            return dict(v_ref_mps=2.0, e_y_ref_m=0.0, e_psi_ref_rad=0.0)

    raw = dict(
        states=[
            dict(time=t, s_abs=s, vx=2.0, e_psi=0.0, e_y=y)
            for t, s, y in [(0.0, 0.0, 0.01), (0.005, 0.01, 0.03), (0.010, 0.02, 0.0)]
        ],
        end_time=0.015,
    )
    metric = window_tracking(raw, Reference(), 0.0025, 0.0075)
    assert metric[0] == pytest.approx((0.0005) ** 0.5)
    assert metric[1:] == [0.0, 0.0]


def test_closed_gamma_gate_never_needs_numerical_bootstrap(monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "load_plan", lambda: dict(execution_authorized=False))
    with pytest.raises(PermissionError, match="readiness remains closed"):
        gate.require("P1", tmp_path)


@pytest.fixture
def fake_authorized(monkeypatch, tmp_path):
    """Synthetic receipts test gating only; no experiment or scientific authority."""
    outputs = {k: f"results/physics_refinement_v2/fixture/{k}" for k in gate.ACTIONS}
    cache = tmp_path / outputs["CACHE"]
    cache.mkdir(parents=True)
    (cache / "assessment.json").write_text(
        json.dumps(dict(pass_gate=False, status="NOT_RUN_INFEASIBLE"))
    )
    cache.with_name("CACHE.supervisor.json").write_text(
        json.dumps(dict(returncode=2, reason="worker_exit"))
    )
    plan = dict(
        outputs=outputs,
        execution_authorized=True,
        cache_assessment_path=outputs["CACHE"] + "/assessment.json",
        cache_assessment_sha256=gate.digest(cache / "assessment.json"),
    )
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    monkeypatch.setattr(gate, "load_plan", lambda: plan)
    monkeypatch.setattr(gate, "receipt", lambda *a: dict(disposition="PASS"))
    return plan


def successful_fixture(root, plan, key, exit_code=0):
    folder = root / plan["outputs"][key]
    folder.mkdir(parents=True)
    for name, data in [
        ("summary.json", dict(pass_gate=True)),
        ("completed.json", dict(summary=dict(pass_gate=True))),
        ("evidence_reconciliation.json", dict(passed=True)),
    ]:
        (folder / name).write_text(json.dumps(data))
    folder.with_name(key + ".supervisor.json").write_text(
        json.dumps(dict(returncode=exit_code, reason="worker_exit"))
    )


def test_infeasible_optional_cache_does_not_invalidate_core_and_never_admits_P4(
    fake_authorized, tmp_path
):
    plan = fake_authorized
    gate.require("P1", tmp_path / plan["outputs"]["P1"])
    for key in ["P1", "P2", "P3"]:
        successful_fixture(tmp_path, plan, key)
    with pytest.raises(PermissionError, match="P4 cache was not admitted"):
        gate.require("P4", tmp_path / plan["outputs"]["P4"])


def test_failed_baseline_prevents_matched_successor_and_no_retries(fake_authorized, tmp_path):
    plan = fake_authorized
    successful_fixture(tmp_path, plan, "P1", exit_code=1)
    with pytest.raises(PermissionError, match="predecessor failed: P1"):
        gate.require("P2", tmp_path / plan["outputs"]["P2"])
    with pytest.raises(PermissionError, match="Consumed"):
        gate.require("P1", tmp_path / plan["outputs"]["P1"])


def test_live_free_disk_floor_terminates_child_and_journal_cap_stays_original(
    tmp_path, monkeypatch
):
    from physics_refinement_v2 import evidence, run

    monkeypatch.setattr(run.shutil, "disk_usage", lambda p: SimpleNamespace(free=2**30 - 1))
    result = supervise(
        [sys.executable, "-c", "import time; time.sleep(1)"],
        folder=tmp_path / "case",
        timeout=3,
        output_root=tmp_path,
        aggregate_limit=2**30,
    )
    assert result["reason"] == "free_disk_floor_exceeded"
    assert result["scientific_pass"] is False
    assert result["aggregate_output_limit_bytes"] == 2**30
    assert evidence.MAX_OUTPUT_BYTES == 512 * 2**20


@pytest.mark.parametrize("action", ["P1", "P2", "P3"])
def test_actual_approved_composition_constructs_without_optimization_or_motion(
    action, tmp_path, monkeypatch
):
    """Build the actual new compositions; explicitly forbid solving, generation and stepping."""
    import numpy as np
    from physics_refinement_v2 import gamma2

    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.physics_v2 import reference
    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.simulation.diagnostic_timing import ReplayExhausted

    plan = json.loads((gate.ROOT / gate.PLAN).read_text())
    monkeypatch.setattr(gamma2, "require", lambda *a, **k: plan)

    def forbidden(*a, **k):
        pytest.fail("Construction check launched a numerical experiment")

    monkeypatch.setattr(IpoptSolver, "solve", forbidden)
    monkeypatch.setattr(DynamicBicycle, "step", forbidden)
    monkeypatch.setattr(DynamicBicycleV2, "step", forbidden)
    monkeypatch.setattr(reference, "preprocess", forbidden)

    class ConstructionFinished(Exception):
        pass

    def inspected(runner, initial, sink):
        controller = runner.planner.controller
        assert controller.problem.lbx.size == 88
        assert controller.solution is None
        assert controller.problem.model.__class__.__name__ == (
            "SymbolicBicycle" if action == "P1" else "SymbolicBicycleV2"
        )
        assert runner.config.planner_dt == (0.1 if action in ["P1", "P2"] else 0.2)
        assert runner.config.laps == 2 and runner.config.duration == 80
        assert (
            runner.config.codriver_delay == 0.005 and not runner.config.committed_prefix_prediction
        )
        assert runner.estimator.estimate() == 0.017
        assert np.array_equal(initial, plan["common_initial"]["state"])
        assert np.array_equal(runner.tracker.previous, [0.0, 0.0])
        assert [runner.timing.planner_delay(i) for i in range(1, 6)] == [
            0.035,
            0.055,
            0.045,
            0.025,
            0.035,
        ]
        with pytest.raises(ReplayExhausted):
            runner.timing.codriver_delay(8001)
        raise ConstructionFinished

    monkeypatch.setattr(gamma2, "run_recorded", inspected)
    folder = tmp_path / action
    folder.mkdir()
    with pytest.raises(ConstructionFinished):
        gamma2.moving(action, folder, plan)


def test_reference_observation_distinguishes_completed_roots_and_dense_failure(tmp_path):
    """Pure phase/location protocol fixture; no numerical model or generator executes."""
    from physics_refinement_v2.gamma2 import _ReferenceObservation

    observation = _ReferenceObservation(tmp_path, 2)
    for point in [0.0, 0.1]:
        observation.generation_start(point)
        observation.generation_end(True)
    reference, parameters, tire = object(), object(), object()
    seen = []

    def original(ref, p, t, points):
        assert (ref, p, t) == (reference, parameters, tire)
        for point in points:
            seen.append(point)
            if point == 0.05:
                raise ValueError("injected diagnostic domain failure")

    with pytest.raises(ValueError, match="injected diagnostic domain failure"):
        observation.defects(
            original, reference, parameters, tire, [0.0, 0.05, 0.1, 0.15], "enriched_defects"
        )
    snapshot = observation.summary()
    assert seen == [0.0, 0.05]
    assert snapshot["unattempted_grid_locations_censored"] is False
    assert snapshot["unattempted_diagnostic_locations_censored"] is True
    assert snapshot["location_coverage"]["generation"] == dict(
        expected=2, started=2, completed=2, admissible=2
    )
    assert snapshot["location_coverage"]["enriched_defects"] == dict(
        expected=4, started=2, completed=1
    )
    assert (
        observation.failures[0]["phase"] == "enriched_defects"
        and observation.failures[0]["s_m"] == 0.05
    )
    durable = json.loads((tmp_path / "reference_coverage.json").read_text())
    assert durable["failures"] == observation.failures


def test_reference_observer_preserves_return_and_identifies_geometric_phase(tmp_path):
    from physics_refinement_v2.gamma2 import _ReferenceObservation

    observation = _ReferenceObservation(tmp_path, 1)
    result = object()
    values = [0.0, 0.05]

    def original(ref, p, t, points):
        assert list(points) == values
        return result

    assert observation.defects(original, None, None, None, values, "geometric_defects") is result
    assert observation.coverage["geometric_defects"] == dict(expected=2, started=2, completed=2)
    observation.generation_start(0.0)
    observation.failure(ValueError("injected root domain"), dict(s_m=0.0, trial_state=[1.0]))
    assert observation.failures[-1]["phase"] == "generation"
    assert observation.summary()["unattempted_grid_locations_censored"] is False


def test_cache_assessment_retains_internal_dense_failure_without_mislabeling_roots(
    tmp_path, monkeypatch
):
    """End-to-end metadata fixture; all root and diagnostic functions are protocol stubs."""
    import numpy as np
    from physics_refinement_v2 import gamma2

    from apex.physics_v2 import reference as refmod

    source = SimpleNamespace(length=0.8)
    monkeypatch.setattr(gamma2, "require", lambda *a, **k: None)
    monkeypatch.setattr(
        gamma2, "inputs", lambda: (object(), object(), None, None, object(), source, None)
    )

    def root(fun, x0, **kwargs):
        return SimpleNamespace(
            success=True,
            fun=np.zeros(2),
            x=np.zeros(2),
            message="protocol stub; no numerical solve",
        )

    def dense(ref, p, t, progress):
        for point in progress:
            if point == 0.05:
                raise ValueError("injected post-root dense domain failure")

    def preprocess(ref, p, t):
        for s in [i * 0.1 for i in range(8)]:

            def candidate(z):
                return s

            def residual(z):
                return candidate(z)

            refmod.least_squares(residual, np.zeros(2))
        return refmod.defects(object(), p, t, np.array([0.0, 0.05, 0.1, 0.15]))

    monkeypatch.setattr(refmod, "least_squares", root)
    monkeypatch.setattr(refmod, "defects", dense)
    monkeypatch.setattr(refmod, "preprocess", preprocess)
    result = gamma2.cache_attempt(tmp_path, {})
    assert result["pass_gate"] is False
    assert result["attempted_locations"] == 8
    assert result["unattempted_grid_locations_censored"] is False
    assert result["unattempted_diagnostic_locations_censored"] is True
    assert result["infeasible_locations"][0]["phase"] == "enriched_defects"
    assert result["infeasible_locations"][0]["s_m"] == 0.05
    assert result["location_coverage"]["generation"]["admissible"] == 8
    assert refmod.least_squares is root and refmod.defects is dense
