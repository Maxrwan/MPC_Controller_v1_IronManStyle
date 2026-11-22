"""Admission rejection and bounded supervisor tests; no optimizer execution."""

import base64
import hashlib
import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from apex.sim_ready import runtime

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "target,version", [("linux_arm64", [3, 12, 16]), ("linux_arm64_py31214", [3, 12, 14])]
)
def test_only_explicit_patch_targets_accepted(target, version):
    policy = json.loads((ROOT / "configs/sim_ready" / (target + ".json")).read_text())
    runtime.target_identity(policy, system="Linux", machine="aarch64", python=version)
    for system, machine, python in [
        ("Darwin", "aarch64", version),
        ("Linux", "x86_64", version),
        ("Linux", "aarch64", [3, 12, 15]),
    ]:
        with pytest.raises(ValueError, match="Wrong Linux target"):
            runtime.target_identity(policy, system=system, machine=machine, python=python)


@pytest.mark.parametrize("fault", ["missing", "backend", "pool_threads", "os_threads"])
def test_actual_thread_evidence_is_required(fault):
    pool = {"user_api": "blas", "internal_api": "openblas", "num_threads": 1}
    pools, threads = [pool.copy(), pool.copy()], 1
    if fault == "missing":
        pools = []
    elif fault == "backend":
        pools[0]["internal_api"] = "mkl"
    elif fault == "pool_threads":
        pools[0]["num_threads"] = 2
    else:
        threads = 2
    with pytest.raises(ValueError):
        runtime.check_threading(pools, threads)


def test_exact_source_revision_and_unrelated_changes_rejected(monkeypatch):
    revision = "1" * 40

    def git(root, *args):
        if args[:2] == ("remote", "get-url"):
            return "https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git"
        if args[0] == "rev-parse":
            return revision
        if args[0] == "status":
            return ""
        if args[0] == "ls-tree":
            return "src/apex/state.py"
        if args[0] == "diff":
            return "src/apex/state.py"
        raise AssertionError(args)

    monkeypatch.setattr(runtime, "git", git)
    monkeypatch.setattr(runtime.subprocess, "run", lambda *a, **kw: None)
    with pytest.raises(ValueError, match="Exact reviewed"):
        runtime.admit_source(ROOT, "2" * 40)
    with pytest.raises(ValueError, match="Unapproved source change"):
        runtime.admit_source(ROOT, revision)


def test_live_admission_cannot_be_forged():
    forged = runtime.LinuxAdmission(ROOT, {}, {}, {})
    with pytest.raises(ValueError, match="Live process-owned"):
        runtime.require_admission(ROOT, forged)


def test_portable_source_manifest_requires_host_trust_anchor(monkeypatch, tmp_path):
    from apex.sim_ready import source_export

    member = tmp_path / "example.py"
    member.write_text("# source fixture only\n")
    receipt = {
        "schema": "apex.sim-ready.source-export/1",
        "origin": source_export.ORIGIN,
        "revision": "1" * 40,
        "verified_w1_base": runtime.BASE,
        "members": {"example.py": runtime.sha(member)},
    }
    manifest = tmp_path / source_export.MANIFEST
    manifest.write_text(json.dumps(receipt))
    anchor = runtime.sha(manifest)
    monkeypatch.setattr("apex.sim_ready.reference.admit_resources", lambda root: {})
    assert source_export.admit_export(tmp_path, "1" * 40, anchor)["head"] == "1" * 40
    for wrong in [None, "0" * 64]:
        with pytest.raises(ValueError):
            source_export.admit_export(tmp_path, "1" * 40, wrong)
    with pytest.raises(ValueError, match="identity mismatch"):
        source_export.admit_export(tmp_path, "2" * 40, anchor)
    member.write_text("# changed source\n")
    with pytest.raises(ValueError, match="member mismatch"):
        source_export.admit_export(tmp_path, "1" * 40, anchor)


@pytest.mark.parametrize("fault", ["record", "version", "metadata", "missing", "duplicate"])
def test_installed_identity_failures(monkeypatch, tmp_path, fault):
    content = tmp_path / "METADATA"
    content.write_text("fixture only")
    digest = hashlib.sha256(content.read_bytes()).digest()
    member = SimpleNamespace(
        hash=SimpleNamespace(
            mode="sha256", value=base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
        )
    )
    record = tmp_path / "RECORD"
    record.write_text("fixture RECORD")
    record_member = SimpleNamespace(hash=None, name="RECORD", suffix="")
    member.name, member.suffix = "METADATA", ""

    class Distribution:
        metadata = {"Name": "numpy"}
        version = "test-version"
        files = [member, record_member]

        def locate_file(self, entry):
            return record if entry is record_member else content

    policy = {
        "system": "Linux",
        "machine": "aarch64",
        "python": [3, 12, 14],
        "distributions": {"numpy": "test-version"},
        "metadata_sha256": {"numpy": digest.hex()},
    }
    monkeypatch.setattr(runtime.platform, "system", lambda: "Linux")
    monkeypatch.setattr(runtime.platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(runtime.sys, "version_info", (3, 12, 14))
    monkeypatch.setattr(
        runtime.sys,
        "flags",
        SimpleNamespace(no_site=True, safe_path=True, hash_randomization=False),
    )
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.delenv("PYTHONPATH", raising=False)
    monkeypatch.delenv("PYTHONHOME", raising=False)
    # Work gate invokes this stdlib-only; numerical imports in pytest are explicitly excluded.
    monkeypatch.setattr(
        runtime,
        "sys",
        SimpleNamespace(
            version_info=(3, 12, 14),
            version="test",
            executable=sys.executable,
            flags=SimpleNamespace(no_site=True, safe_path=True, hash_randomization=False),
            implementation=SimpleNamespace(name="cpython"),
            modules={},
        ),
    )
    distributions = [Distribution()]
    if fault == "record":
        content.write_text("corrupt")
    elif fault == "version":
        distributions[0].version = "other"
    elif fault == "metadata":
        policy["metadata_sha256"]["numpy"] = "0" * 64
    elif fault == "missing":
        distributions = []
    else:
        distributions *= 2
    monkeypatch.setattr(runtime.metadata, "distributions", lambda **kw: distributions)
    with pytest.raises(ValueError):
        runtime.admit_environment(ROOT, tmp_path, policy)


def test_bounded_worker_exit_and_timeout_cleanup(tmp_path):
    launcher = runpy.run_path(str(ROOT / "scripts/sim_ready/launch.py"))
    success = launcher["supervise"](
        [sys.executable, "-c", "print('fixture')"], tmp_path / "normal", wall_seconds=3
    )
    assert success["complete"] and success["cleanup_confirmed"]
    failure = launcher["supervise"](
        [sys.executable, "-c", "import time; time.sleep(10)"],
        tmp_path / "timeout",
        wall_seconds=1.1,
    )
    assert not failure["complete"] and failure["cleanup_confirmed"]
    assert failure["reason"] == "LAUNCH_THROUGH_CLEANUP_WALL_LIMIT"
