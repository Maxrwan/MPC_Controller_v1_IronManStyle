"""Correctness checks for retained evidence and the optional target gate."""

import json
from types import SimpleNamespace

import pytest

from experiments.a1_ext.jit_recovery_parity import records
from experiments.a1_ext.target import optional_jit


def test_preparation_id_is_read_from_cost_and_checked_for_duplicates(tmp_path):
    journal = tmp_path / "execution.jsonl"
    row = dict(sequence=0, kind="preparation_cost", payload=dict(cost=dict(plan_id=2)))
    journal.write_text(json.dumps(row) + "\n")
    assert records(tmp_path, "preparation_cost") == {2: row["payload"]}
    with journal.open("a") as stream:
        row["sequence"] = 1
        stream.write(json.dumps(row) + "\n")
    with pytest.raises(ValueError, match="Duplicate"):
        records(tmp_path, "preparation_cost")


def test_native_build_requires_separate_exact_limits():
    args = SimpleNamespace(include_jit=False, mode="all", configuration=None)
    limits = dict(compiler_watchdog_s=300, setup_wall_s=360, timing_wall_s=180)
    manifest = dict(optional_jit=dict(native_limits=limits))
    assert optional_jit(args, manifest, {}) is None
    with pytest.raises(PermissionError, match="requires --include-jit"):
        optional_jit(args, manifest, {"native_jit": limits})
    args.include_jit = True
    with pytest.raises(PermissionError, match="Exact optional"):
        optional_jit(args, manifest, {})
    assert optional_jit(args, manifest, {"native_jit": limits}) == limits
    args.configuration = "C"
    with pytest.raises(PermissionError, match="Exact optional"):
        optional_jit(args, manifest, {"native_jit": limits})


def test_optional_dispatch_failure_preserves_base_result(tmp_path, monkeypatch):
    from physics_refinement_v2 import run

    from experiments.a1 import supervision
    from experiments.a1_ext import target, target_jit

    monkeypatch.setattr(target, "OUTPUT", tmp_path)
    monkeypatch.setattr(target, "runtime_versions", lambda: {})
    monkeypatch.setattr(target, "verify", lambda: {})
    monkeypatch.setattr(run, "preflight", lambda *a, **k: {})
    monkeypatch.setattr(target.shutil, "disk_usage", lambda p: SimpleNamespace(free=8 * 2**30))
    base_status = dict(reason="worker_exit", returncode=0)
    monkeypatch.setattr(supervision, "supervise", lambda *a, **k: base_status)

    def unavailable(*args):
        raise OSError("Compiler unavailable")

    monkeypatch.setattr(target_jit, "launch_optional", unavailable)
    contract = tmp_path / "authorization.json"
    contract.write_text("{}")
    args = SimpleNamespace(
        mode="all",
        include_jit=True,
        configuration=None,
        repetitions=100,
        solve_repetitions=3,
        warmups=3,
        output=tmp_path / "all",
        authorization=contract,
    )
    limits = dict(
        wall_s=900, output_bytes=2**28, minimum_free_bytes=2**30, dispatch_free_bytes=8 * 2**30
    )
    native = dict(compiler_watchdog_s=300, setup_wall_s=360, timing_wall_s=180)
    authorization = dict(
        mode="all",
        configurations=["A", "B", "C"],
        resource_limits=limits,
        counts=dict(repetitions=100, solve_repetitions=3, warmups=3),
        native_jit=native,
    )
    manifest = dict(
        configurations=["A", "B", "C"],
        proposed_future_resource_limits=limits,
        optional_jit=dict(native_limits=native),
    )
    assert target.launch(args, manifest, authorization) == 0
    result = json.loads((args.output / "exit.json").read_bytes())
    assert result["supervisor"] == base_status
    assert result["optional_native_jit"]["outcome"] == "unavailable"
