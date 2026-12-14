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
