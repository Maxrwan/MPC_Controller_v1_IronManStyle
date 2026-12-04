"""Preparation and GUI data do not authorize or launch replacement experiments."""

import json
import sys

import numpy as np
import pytest
from physics_refinement_v2.execution_plan import (
    ROOT,
    common_initial_state,
    load_plan,
    require_case_execution,
)


def test_plan_fixed_initial_state_and_predeclared_criteria():
    plan = load_plan()
    assert not plan["execution_authorized"]
    assert {case["common_initial_id"] for case in plan["cases"]} == {plan["common_initial"]["id"]}
    assert plan["common_initial"]["state"][4] == 0.0
    assert plan["adoption_criteria"]["minimum_improvement_one_of_three"] == 0.1
    assert plan["adoption_criteria"]["maximum_degradation_other_two"] == 0.1
    assert plan["adoption_criteria"]["minimum_reference_defect_reduction"] == 0.3
    assert {case["id"] for case in plan["cases"]} == {"G5", "E5", "G10", "D5", "M5"}
    assert all(case["status"] == "NOT_RUN_NOT_PASS" for case in plan["cases"])


def test_common_state_uses_planning_and_rejects_changed_source():
    from apex.physics_v2.reference import reference_state

    initial = load_plan()["common_initial"]["state"]

    class Source:
        def sample(self, s):
            return dict(
                v_ref_mps=initial[0],
                vy_ref_mps=initial[1],
                r_ref_radps=initial[2],
                e_psi_ref_rad=initial[3],
                e_y_ref_m=initial[5],
                kappa_ref_1pm=0.2,
                a_ref_mps2=0.0,
            )

    from apex.config import load_vehicle_parameters

    p = load_vehicle_parameters(ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
    state = common_initial_state(Source(), p)
    np.testing.assert_array_equal(state, initial)
    state[4] = 123.0
    assert common_initial_state(Source(), p)[4] == 0.0
    assert reference_state(Source(), p, 0.0)[0][4] == 0.0

    class Changed(Source):
        def sample(self, s):
            return {**super().sample(s), "v_ref_mps": initial[0] + 0.1}

    with pytest.raises(ValueError, match="Planning"):
        common_initial_state(Changed(), p)


def test_review_gate_blocks_before_native_bootstrap_and_output(monkeypatch, tmp_path):
    from physics_refinement_v2 import worker

    with pytest.raises(PermissionError, match="Independent Engineering Review"):
        require_case_execution()

    def denied(*args, **kwargs):
        pytest.fail("Execution gate must run before any numerical bootstrap")

    monkeypatch.setattr(worker, "configure_accelerate", denied)
    output = tmp_path / "must_not_exist"
    monkeypatch.setattr(
        sys, "argv", ["worker", "case", "--duration", "90", "--output", str(output)]
    )
    with pytest.raises(PermissionError, match="replacement-execution"):
        worker.main()
    with pytest.raises(PermissionError, match="replacement-execution"):
        worker.racing(None, output, None, None, None, None)
    assert not output.exists()


def test_additive_gui_snapshot_is_preparation_only():
    import importlib.util

    path = ROOT / "tools/apex_workbench/physics_v2_panel.py"
    spec = importlib.util.spec_from_file_location("physics_v2_panel", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plan, vehicle = module.snapshot()
    assert plan["preset_id"] == "physics_refinement_v2_experimental"
    assert not plan["execution_authorized"]
    assert vehicle["model_version"] == "physics-refinement-v2.1"
    json.dumps(plan, allow_nan=False)


def test_supervisor_gate_blocks_before_child_or_output(monkeypatch, tmp_path):
    from physics_refinement_v2 import run

    def denied(*args, **kwargs):
        pytest.fail("Closed case gate must prevent child launch")

    monkeypatch.setattr(run, "supervise", denied)
    output = tmp_path / "closed_case"
    monkeypatch.setattr(sys, "argv", ["run", "case", "--case-id", "G5", "--output", str(output)])
    with pytest.raises(PermissionError, match="replacement-execution"):
        run.main()
    assert not output.exists()


def test_exact_retained_cache_binding_rejects_missing_stale_and_overrides(monkeypatch, tmp_path):
    import hashlib
    import tarfile
    from dataclasses import replace

    from physics_refinement_v2 import execution_plan
    from physics_refinement_v2.worker import load

    plan = execution_plan.load_plan()
    p, tire, _, _, _, source = load()
    monkeypatch.setattr(execution_plan, "load_plan", lambda root: plan)
    with pytest.raises(ValueError, match="Missing, stale"):
        execution_plan.admitted_cache(source, p, tire, root=tmp_path)
    spec = plan["enriched_cache"]
    path = tmp_path / spec["path"]
    path.parent.mkdir(parents=True)
    archive = ROOT / spec["archive"]
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == spec["archive_sha256"]
    with tarfile.open(archive) as bundled:
        original = bundled.extractfile(spec["archive_member"]).read()
    path.write_bytes(original)
    admitted = execution_plan.admitted_cache(source, p, tire, root=tmp_path)
    assert admitted.payload["sha256"] == spec["payload_sha256"]
    with pytest.raises(ValueError, match="selection differs"):
        execution_plan.admitted_cache(
            source, p, tire, root=tmp_path, selected_path=tmp_path / "reference/cache.json"
        )
    with pytest.raises(ValueError, match="Stale"):
        execution_plan.admitted_cache(source, replace(p, mass=p.mass + 0.1), tire, root=tmp_path)
    path.write_bytes(original + b" ")
    with pytest.raises(ValueError, match="Missing, stale"):
        execution_plan.admitted_cache(source, p, tire, root=tmp_path)
