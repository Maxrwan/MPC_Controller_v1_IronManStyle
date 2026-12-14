"""Native Pi retry contract checks with no optimizer or compiler invocation."""

import json
import os
import sys
from types import SimpleNamespace

import pytest

from experiments.a1_ext import jit, jit_cc
from experiments.a1_pi_retry import launch
from experiments.a1_pi_retry.contract import (
    COUNTS,
    FIXTURES,
    LIMITS,
    RetryFailure,
    authorization_request,
    check_authorization,
)
from experiments.a1_pi_retry.worker import check_oracles


@pytest.mark.parametrize(
    "key",
    [
        "status",
        "mode",
        "counts",
        "resource_limits",
        "output_identity",
        "fixtures",
        "source_revision",
        "manifest_sha256",
    ],
)
def test_authorization_binds_each_field(key):
    complete = authorization_request("revision", "manifest", authorized=True)
    check_authorization(complete, "revision", "manifest")
    wrong = {**complete, key: "invalid"}
    with pytest.raises(RetryFailure) as failure:
        check_authorization(wrong, "revision", "manifest")
    assert failure.value.details["id"] == "PI-JIT-AUTH-01"
    assert failure.value.details["actual"] == wrong


def test_inactive_template_refuses_dispatch():
    with pytest.raises(RetryFailure):
        check_authorization(authorization_request("revision", "manifest"), "revision", "manifest")


def test_oracle_validation_requires_all_five_per_fixture():
    names = ("nlp_f", "nlp_g", "nlp_grad_f", "nlp_jac_g", "nlp_hess_l")
    rows = {fixture: {key: dict(passed=True) for key in names} for fixture in FIXTURES}
    check_oracles(rows)
    del rows[FIXTURES[0]]["nlp_hess_l"]
    with pytest.raises(RetryFailure) as error:
        check_oracles(rows)
    assert error.value.details["id"] == "PI-JIT-ORACLE-01"


def test_jit_only_route_sends_one_worker_and_never_runs_baseline(monkeypatch, tmp_path):
    from physics_refinement_v2 import run

    from experiments.a1 import supervision
    from experiments.a1_ext import target

    folder = tmp_path / "pi_native_jit_retry01"
    monkeypatch.setattr(launch, "OUT", folder)
    monkeypatch.setattr(launch, "ROOT", tmp_path)
    monkeypatch.setattr(launch, "check_platform", lambda: {"board": "Raspberry Pi 5"})
    monkeypatch.setattr(launch, "source_contract", lambda: ({"revision": "sha"}, "manifest"))
    monkeypatch.setattr(target, "runtime_versions", lambda: {})
    monkeypatch.setattr(run, "preflight", lambda *a, **k: {})
    monkeypatch.setattr(launch.shutil, "disk_usage", lambda _: SimpleNamespace(free=10 * 2**30))
    monkeypatch.setattr(launch.shutil, "which", lambda _: "/mock/cc")
    monkeypatch.setattr(launch.subprocess, "check_output", lambda *a, **k: "aarch64-linux-gnu")
    monkeypatch.setattr(
        launch,
        "memory_observer",
        lambda event, folder, memory: memory["timing"].update(samples=1, peak_worker_rss_bytes=9),
    )
    sent = []

    def bounded(command, **options):
        sent.append((command, options))
        (folder / "native/result.json").write_text('{"outcome": "completed"}')
        return dict(reason="worker_exit", returncode=0)

    monkeypatch.setattr(supervision, "supervise", bounded)
    request = tmp_path / "approval.json"
    request.write_text(json.dumps(authorization_request("sha", "manifest", authorized=True)))
    assert launch.bounded_run(request) == 0
    command, options = sent[0]
    assert command == [
        sys.executable,
        "-B",
        "-m",
        "experiments.a1_pi_retry.worker",
        str(folder / "native"),
    ]
    assert options["timeout"] == 840 and options["export_allowance_s"] == 180
    assert options["aggregate_limit"] == 128 * 2**20 and options["output_root"] == folder
    assert options["minimum_free_bytes"] == 2**30
    assert json.loads((folder / "claim.json").read_bytes())["authorization"]["counts"] == COUNTS
    assert not (tmp_path / "MEASURED_ACTIVE").exists()
    with pytest.raises(RetryFailure):
        launch.bounded_run(request)
    assert len(sent) == 1


def test_600s_factory_only_allows_reviewed_O2(monkeypatch, tmp_path):
    from apex.optimization.solvers import ipopt

    used = []

    def no_compile(problem, options):
        used.append(options)
        receipt = tmp_path / "native/compiler-test.json"
        receipt.write_text('{"phase":"compile","returncode":0,"wall_s":1.0}')
        return object()

    monkeypatch.setattr(ipopt, "IpoptSolver", no_compile)
    monkeypatch.setattr(jit.shutil, "which", lambda _: "/mock/cc")
    with pytest.raises(ValueError):
        jit.make_solver(None, tmp_path / "rejected", optimization="-O1", watchdog_s=600)
    assert jit.make_solver(None, tmp_path / "native", watchdog_s=600)[1]["compile_s"] == 1
    assert used[0]["jit_options"]["flags"] == ["-O2", "-fno-fast-math", "-ffp-contract=off"]
    assert used[0]["ipopt.warm_start_init_point"] == "yes"


def test_compiler_wrapper_records_single_compile_and_link(monkeypatch, tmp_path):
    monkeypatch.setenv("APEX_JIT_LOG_DIRECTORY", str(tmp_path))
    monkeypatch.setenv("APEX_JIT_WORKER_PID", str(os.getpid()))
    monkeypatch.setenv("APEX_JIT_CC", "/mock/cc")
    monkeypatch.setenv("APEX_JIT_WATCHDOG_S", str(LIMITS["compiler_watchdog_s"]))
    monkeypatch.setattr(jit_cc, "source_emission", lambda args: {"status": "observed"})
    attempts = []

    def mock_process(command, **kwargs):
        attempts.append(command)
        return SimpleNamespace(poll=lambda: 0, returncode=0)

    monkeypatch.setattr(jit_cc.subprocess, "Popen", mock_process)
    assert jit_cc.compile_call(["-c", "fixture.c"]) == 0
    assert jit_cc.compile_call(["-c", "fixture.c"]) == 124
    assert jit_cc.compile_call(["-shared", "fixture.o"]) == 0
    assert jit_cc.compile_call(["-shared", "fixture.o"]) == 124
    assert len(attempts) == 2
    receipts = [json.loads(path.read_bytes()) for path in tmp_path.glob("compiler-*.json")]
    blocked = [e for e in receipts if e["reason"] == "compiler_dispatch_blocked"]
    assert len(blocked) == 2
    assert all(r["diagnostic"]["id"] == "PI-JIT-CC-01" for r in blocked)
