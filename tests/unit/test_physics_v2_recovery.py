"""Preflight dispatch exclusion; all process/worktree fixtures are nonnumerical."""

import hashlib
import json
import sys

import psutil
import pytest
from physics_refinement_v2 import execution_plan as gating
from physics_refinement_v2 import run


@pytest.fixture
def idle(monkeypatch, tmp_path):
    monkeypatch.setattr(run.subprocess, "check_output", lambda *a, **k: f"worktree {tmp_path}\n")
    monkeypatch.setattr(psutil, "process_iter", lambda *a, **k: [])
    return tmp_path


def test_inactive_fixtures_preserved_active_unknown_locks_block(idle):
    marker = idle / "results/fixture/MEASURED_ACTIVE"
    marker.parent.mkdir(parents=True)
    marker.write_text('{"active":false}\n')
    assert run.preflight(idle)["explicit_inactive_fixtures"] == [str(marker)]
    assert marker.read_text() == '{"active":false}\n'
    for value in ['{"active":true}', "owner_pid=1\n", "{}", "broken"]:
        marker.write_text(value)
        with pytest.raises(ValueError, match="Conflicting experiment guard"):
            run.preflight(idle)
        assert marker.read_text() == value


def test_live_process_and_failed_inventory_block(idle, monkeypatch):
    class Process:
        pid = 123456789
        info = dict(name="Python")

    monkeypatch.setattr(psutil, "process_iter", lambda *a: [Process()])
    with pytest.raises(ValueError, match="Competing"):
        run.preflight(idle)
    for unavailable in [None, ""]:
        Process.info = dict(name=unavailable)
        with pytest.raises(ValueError, match="Process inventory unavailable"):
            run.preflight(idle)

    def denied(*args, **kwargs):
        raise psutil.AccessDenied()

    monkeypatch.setattr(psutil, "process_iter", denied)
    with pytest.raises(psutil.AccessDenied):
        run.preflight(idle)


def test_failed_mandatory_preflight_never_dispatches(idle, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["run", "unused", "--output", str(idle / "case")])
    monkeypatch.setattr(run, "ROOT", idle)

    def failed():
        raise ValueError("mandatory check failed")

    def dispatched(*a, **k):
        pytest.fail("Worker dispatched despite failed preflight")

    monkeypatch.setattr(run, "preflight", failed)
    monkeypatch.setattr(run.subprocess, "Popen", dispatched)
    with pytest.raises(ValueError, match="mandatory check failed"):
        run.main()
    assert not (idle / "case").exists()
    assert not (idle / "results/physics_refinement_v2/MEASURED_ACTIVE").exists()


def test_preexisting_output_budget_blocks(idle, monkeypatch):
    monkeypatch.setattr(run, "MAX_OUTPUT_BYTES", -1)
    with pytest.raises(ValueError, match="Aggregate output"):
        run.preflight(idle)


def test_recovery_exception_does_not_admit_failed_later_worker(tmp_path, monkeypatch):
    """Synthetic supervisor receipts exercise authorization only, never physical evidence."""
    base = "results/physics_refinement_v2"
    outputs = {k: f"{base}/fixture/{k}" for k in ["G5", "E5", "G10", "D5", "M5"]}
    cache = tmp_path / "cache"
    cache.write_bytes(b"fixture")
    plan = dict(
        enriched_cache=dict(path="cache", file_sha256=hashlib.sha256(b"fixture").hexdigest())
    )
    monkeypatch.setattr(gating, "load_plan", lambda root: plan)
    checked = []
    monkeypatch.setattr(gating, "require_recovered_g5", lambda *a: checked.append("G5"))
    authorization = dict(
        reviewed_revision="94d339ab277e32355bb88546f683a64813c71f6a",
        execution_authorized=True,
        outputs=outputs,
        source_sha256={},
        recovered_g5={},
    )
    path = tmp_path / gating.AUTHORIZATION
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(authorization))
    folder = tmp_path / outputs["E5"]
    folder.mkdir(parents=True)
    for name, value in [
        ("summary.json", dict(pass_gate=True)),
        ("completed.json", dict(summary=dict(pass_gate=True))),
        ("evidence_reconciliation.json", dict(passed=True)),
    ]:
        (folder / name).write_text(json.dumps(value))
    supervisor = folder.with_name("E5.supervisor.json")
    supervisor.write_text(json.dumps(dict(returncode=1, reason="worker_exit")))
    args = dict(root=tmp_path, case_id="G10", output=tmp_path / outputs["G10"], phase="supervisor")
    with pytest.raises(PermissionError, match="scientific predecessor did not pass: E5"):
        gating.require_case_execution(**args)
    assert checked == ["G5"]
    supervisor.write_text(json.dumps(dict(returncode=0, reason="worker_exit")))
    gating.require_case_execution(**args)


def test_recovery_cannot_be_rebound_to_another_original_case(tmp_path):
    with pytest.raises(ValueError, match="cannot change"):
        gating.require_recovered_g5(tmp_path, dict(outputs=dict(G5="other"), recovered_g5={}))
