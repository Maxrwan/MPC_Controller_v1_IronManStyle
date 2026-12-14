"""Optimizer-free installation and load-gate checks before the one-use build."""

import json

import pytest

from experiments.a1_closure import compiler, persistent


def test_runtime_toolchain_guard_records_exact_denial(tmp_path, monkeypatch):
    denied = tmp_path / "denial.jsonl"
    monkeypatch.setenv("APEX_CLOSURE_NATIVE_PHASE", "load-only")
    monkeypatch.setenv("APEX_CLOSURE_TOOLCHAIN_DENIAL", str(denied))

    def forbidden(args):
        pytest.fail(f"Entered compiler despite load-only phase: {args}")

    monkeypatch.setattr(compiler, "compile_call", forbidden)
    assert compiler.main(["-c", "native.c"]) == 125
    assert json.loads(denied.read_bytes())["id"] == "AC-COMPILER-BLOCK-01"


def test_missing_artifact_never_attempts_function_load(tmp_path, monkeypatch):
    import casadi as ca

    monkeypatch.setenv("APEX_CLOSURE_NATIVE_PHASE", "load-only")
    monkeypatch.setattr(
        ca.Function, "load", lambda *_: pytest.fail("Attempted to load absent artifact")
    )
    with pytest.raises(persistent.Blocked) as error:
        persistent.load(None, tmp_path, "expected")
    assert error.value.record["id"] == "AC-LOAD-MANIFEST-01"


def test_untrusted_manifest_never_attempts_function_load(tmp_path, monkeypatch):
    import casadi as ca

    monkeypatch.setenv("APEX_CLOSURE_NATIVE_PHASE", "load-only")
    monkeypatch.setattr(
        ca.Function, "load", lambda *_: pytest.fail("Attempted to load corrupt artifact")
    )
    (tmp_path / "artifact.json").write_text("{}")
    with pytest.raises(persistent.Blocked) as error:
        persistent.load(None, tmp_path, "expected")
    assert error.value.record["id"] == "AC-LOAD-MANIFEST-02"


def test_backend_signature_fingerprints_order_shape_and_nonzeros():
    import casadi as ca

    x = ca.SX.sym("x", ca.Sparsity.diag(2))
    func = ca.Function("signature_test", [x], [x], ["state"], ["echo"])
    actual = persistent.signatures(func)
    assert actual["inputs"] == [
        {"name": "state", "shape": [2, 2], "nonzeros": ([0, 1], [0, 1])},
    ]
    assert actual["outputs"][0]["name"] == "echo"
