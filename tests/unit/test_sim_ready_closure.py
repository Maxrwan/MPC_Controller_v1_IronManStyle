"""Packaging/ownership checks with scripted observations; zero optimizations or real plant runs."""

import hashlib
import json
import runpy
import subprocess
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from apex.sim_ready.module import ControlModule
from apex.sim_ready.offline import OfflinePlantOwner, run_sequence
from apex.sim_ready.timing import HELD

ROOT = Path(__file__).resolve().parents[2]
DOCKER = runpy.run_path(str(ROOT / "scripts/sim_ready/docker.py"))
GATE = runpy.run_path(str(ROOT / "scripts/sim_ready/closure_gate.py"))
EXAMPLE = runpy.run_path(str(ROOT / "examples/sim_ready/fake_endpoint.py"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture_bundle(tmp_path):
    folder = tmp_path / "bundle"
    (folder / "source").mkdir(parents=True)
    (folder / "source/payload.py").write_text("# harmless source fixture\n")
    (folder / "source/SIM_READY_SOURCE.json").write_text(json.dumps({"revision": "1" * 40}))
    members = {str(p.relative_to(folder)): digest(p) for p in folder.rglob("*") if p.is_file()}
    manifest = {
        "schema": "apex.sim-ready.control-handoff/1",
        "image_id": DOCKER["IMAGE"],
        "target": DOCKER["TARGET"],
        "source_revision": "1" * 40,
        "source_manifest_sha256": digest(folder / "source/SIM_READY_SOURCE.json"),
        "members": members,
    }
    (folder / "BUNDLE.json").write_text(json.dumps(manifest))
    anchor = digest(folder / "BUNDLE.json")
    (folder / "CHECKSUMS.sha256").write_text(
        "".join(f"{value}  {name}\n" for name, value in {**members, "BUNDLE.json": anchor}.items())
    )
    return folder, anchor, manifest


def test_package_inventory_and_read_only_command(tmp_path):
    folder, anchor, manifest = fixture_bundle(tmp_path)
    assert DOCKER["inspect_bundle"](folder, anchor) == manifest
    command = DOCKER["docker_command"](folder, tmp_path / "diagnostics", manifest, name="fixture")
    assert "linux/arm64" in command and DOCKER["IMAGE"] in command
    assert "--read-only" in command and "none" in command and "1g" in command
    assert any("target=/workspace/control,readonly" in value for value in command)
    assert "--verify-interface" in command and "offline_worker.py" not in command
    with pytest.raises(ValueError):
        DOCKER["docker_command"](folder, folder / "diagnostics", manifest, name="fixture")


@pytest.mark.parametrize("fault", ["member", "extra", "anchor", "checksums"])
def test_package_tampering_rejected(tmp_path, fault):
    folder, anchor, _ = fixture_bundle(tmp_path)
    if fault == "member":
        (folder / "source/payload.py").write_text("# altered\n")
    elif fault == "extra":
        (folder / "extra.py").write_text("# unbound\n")
    elif fault == "anchor":
        anchor = "0" * 64
    else:
        (folder / "CHECKSUMS.sha256").write_text("")
    with pytest.raises(ValueError):
        DOCKER["inspect_bundle"](folder, anchor)


def test_wrong_native_image_rejected(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda *a, **k: json.dumps(
            [{"Id": DOCKER["IMAGE"], "Os": "linux", "Architecture": "amd64"}]
        ),
    )
    with pytest.raises(ValueError, match="Wrong Docker image"):
        DOCKER["image_admission"]()


def claim_inputs(tmp_path):
    bundle = {
        "source_revision": "1" * 40,
        "source_manifest_sha256": "2" * 64,
        "image_id": DOCKER["IMAGE"],
    }
    review = tmp_path / "review.json"
    review.write_text(json.dumps({"status": "ENGINEERING_REVIEW_PASS", "revision": "1" * 40}))
    packaged = tmp_path / "packaged.json"
    packaged.write_text(
        json.dumps({**bundle, "status": "PACKAGED_INTERFACE_PASS", "complete": True})
    )
    return bundle, review, packaged


def test_numerical_claim_and_worker_entry_are_once_only(tmp_path):
    bundle, review, packaged = claim_inputs(tmp_path)
    ledger = tmp_path / "fixed-ledger"
    claim = GATE["claim_once"](ledger, bundle, review, digest(review), packaged)
    assert claim["status"] == "CONSUMED_NO_RETRY" and not claim["historical_or_external_allowance"]
    with pytest.raises(FileExistsError):
        GATE["claim_once"](ledger, bundle, review, digest(review), packaged)
    GATE["enter_worker"](ledger, bundle["source_revision"], bundle["source_manifest_sha256"])
    with pytest.raises(FileExistsError):
        GATE["enter_worker"](ledger, bundle["source_revision"], bundle["source_manifest_sha256"])


@pytest.mark.parametrize(
    "fault", ["review_hash", "review_revision", "packaged_status", "source_digest"]
)
def test_failed_prerequisite_never_consumes_numerical_claim(tmp_path, fault):
    bundle, review, packaged = claim_inputs(tmp_path)
    anchor = digest(review)
    if fault == "review_hash":
        anchor = "0" * 64
    elif fault == "review_revision":
        bundle["source_revision"] = "3" * 40
    elif fault == "packaged_status":
        data = json.loads(packaged.read_text())
        data["status"] = "PACKAGED_INTERFACE_FAIL"
        packaged.write_text(json.dumps(data))
    else:
        bundle["source_manifest_sha256"] = "4" * 64
    ledger = tmp_path / "unused-ledger"
    with pytest.raises(ValueError):
        GATE["claim_once"](ledger, bundle, review, anchor, packaged)
    assert not ledger.exists()


def test_cleanup_failure_is_not_complete(monkeypatch, tmp_path):
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if len(calls) == 1:
            return SimpleNamespace(returncode=0)
        raise subprocess.TimeoutExpired(command, 2)

    monkeypatch.setattr(subprocess, "run", run)
    result = DOCKER["run_container"](["fixture"], tmp_path, name="fixture")
    assert not result["complete"] and not result["cleanup_confirmed"]
    assert "cleanup_error" in result and (tmp_path / "deployment.json").exists()


@dataclass
class FixtureDiagnostic:
    scripted: bool = True


class ObservationFixture:
    """Returns predeclared rows only; no physical evolution law is being tested."""

    def __init__(self):
        self.calls = 0
        self.rows = [np.array([2, 0, 0, 0, i / 100, 0.0]) for i in range(49)]

    def diagnostics(self, state, command):
        return FixtureDiagnostic()

    def step(self, state, command, dt):
        assert dt == 0.005
        self.calls += 1
        return self.rows[self.calls].copy()


def scripted_owner(module, events):
    plant = ObservationFixture()
    track = SimpleNamespace(
        length=1000000, sample=lambda s: SimpleNamespace(left_width=1, right_width=1)
    )
    reference = SimpleNamespace(
        sample=lambda s: {"v_ref_mps": 2, "e_y_ref_m": 0, "e_psi_ref_rad": 0}
    )
    owner = OfflinePlantOwner(
        plant,
        track,
        reference,
        plant.rows[0],
        (0, 0),
        lambda kind, value: events.append((kind, value)),
    )
    return owner


def test_offline_owner_event_order_and_terminal_boundary_without_solver():
    module = ControlModule(EXAMPLE["factory"], endpoint_id="scripted-owner", timing_mode=HELD)
    events = []
    owner = scripted_owner(module, events)
    result = run_sequence(
        module, owner, lambda kind, value: events.append((kind, value)), duration=0.24
    )
    assert result["status"] == "PASS" and owner.plant.calls == 48
    assert owner.sample_id == 12 and owner.application_id == 13
    decisions = [value for kind, value in events if kind == "decision"]
    assert len(decisions) == 24 and decisions[1]["capture_time"] == 0
    assert decisions[1]["sample_id"] == decisions[0]["sample_id"] == 0
    assert not decisions[1]["selected"]
    assert module.session.closed and owner.ended
    with pytest.raises(ValueError, match="REVOKED"):
        owner.advance(module)


def test_failed_startup_never_advances_even_scripted_owner():
    module = ControlModule(EXAMPLE["factory"], endpoint_id="scripted-owner", timing_mode=HELD)
    module.session.components.planner.fail = True
    events = []
    owner = scripted_owner(module, events)
    result = run_sequence(
        module, owner, lambda kind, value: events.append((kind, value)), duration=0.24
    )
    assert result["status"] == "FAIL" and owner.plant.calls == 0
    assert not owner.motion_released and owner.ended and module.session.closed


def test_supervisor_monitor_can_revoke_worker_without_numerical_execution(tmp_path):
    import sys

    launch = runpy.run_path(str(ROOT / "scripts/sim_ready/launch.py"))
    result = launch["supervise"](
        [sys.executable, "-c", "import time; time.sleep(10)"],
        tmp_path / "observed",
        wall_seconds=3,
        observer=lambda pid: "TEST_MONITOR_STOP",
    )
    assert not result["complete"] and result["cleanup_confirmed"]
    assert result["reason"] == "TEST_MONITOR_STOP"


def test_worker_index_excludes_still_open_supervisor_stdout(tmp_path, capsys):
    bundle, review, packaged = claim_inputs(tmp_path)
    ledger = tmp_path / "fixture-ledger"
    GATE["claim_once"](ledger, bundle, review, digest(review), packaged)
    output = ledger / "output"
    output.mkdir()
    stdout = output / "probe.log"
    stdout.write_text("supervisor prefix\n")
    worker = runpy.run_path(str(ROOT / "scripts/sim_ready/offline_worker.py"))
    # Deliberately wrong exact revision fails stdlib source admission, before any numerical call.
    assert (
        worker["main"](
            [
                "--revision",
                bundle["source_revision"],
                "--source-manifest-sha",
                bundle["source_manifest_sha256"],
                "--ledger",
                str(ledger),
                "--output",
                str(output),
            ]
        )
        == 1
    )
    stdout.write_text(stdout.read_text() + capsys.readouterr().out)
    index = json.loads((output / "index.json").read_text())
    assert "probe.log" not in index
    assert "worker_result.jsonl" in index
    assert all(digest(output / name) == value for name, value in index.items())
    result = json.loads((output / "worker_result.jsonl").read_text().splitlines()[-1])
    assert result["status"] == "BLOCKED" and not result["genuine_optimization_started"]


def test_late_finalization_cannot_publish_pass_and_preserves_hashes(monkeypatch, tmp_path):
    attempt = runpy.run_path(str(ROOT / "scripts/sim_ready/offline_attempt.py"))
    clock = [179.9]
    monkeypatch.setattr(attempt["finalize"].__globals__["time"], "monotonic", lambda: clock[0])
    (tmp_path / "evidence.json").write_text("{}\n")

    def delayed_hash(path):
        clock[0] += 1
        return digest(path)

    result = attempt["finalize"](tmp_path, {"status": "PASS"}, 0, delayed_hash)
    assert result["status"] == "FAIL" and clock[0] > 180
    assert json.loads((tmp_path / "final_result.json").read_text())["status"] == "FAIL"
    index = json.loads((tmp_path / "final_index.json").read_text())
    assert "final_index.json" not in index
    assert all(digest(tmp_path / name) == value for name, value in index.items())


def test_final_index_counts_toward_retained_output_budget(monkeypatch, tmp_path):
    attempt = runpy.run_path(str(ROOT / "scripts/sim_ready/offline_attempt.py"))
    actual_stat = Path.stat

    def sizes(path, **kwargs):
        result = actual_stat(path, **kwargs)
        if path.name == "final_index.json":
            return SimpleNamespace(st_size=134217729, st_mode=result.st_mode)
        return result

    monkeypatch.setattr(Path, "stat", sizes)
    result = attempt["finalize"](
        tmp_path, {"status": "PASS"}, attempt["finalize"].__globals__["time"].monotonic(), digest
    )
    assert (
        result["status"] == "FAIL" and result["finalization_failure"] == "POST_WRITE_RESOURCE_LIMIT"
    )
