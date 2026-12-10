"""Final launcher/JIT mechanics only; no optimizer, plant or compiler invocation."""

import json
from types import SimpleNamespace

import pytest


@pytest.fixture(autouse=True)
def no_numerical_experiments(monkeypatch):
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.physics_v2.plant import DynamicBicycleV2

    def forbidden(*a, **k):
        pytest.fail("No optimizer or physical propagation in unit checks")

    monkeypatch.setattr(IpoptSolver, "solve", forbidden)
    monkeypatch.setattr(DynamicBicycleV2, "step", forbidden)


def test_jit_factory_preserves_problem_and_default_solver_options(tmp_path, monkeypatch):
    from apex.optimization.solvers import ipopt
    from experiments.a1_ext import jit

    problem = object()
    seen = []

    def construct(p, options):
        seen.append((p, options))
        (tmp_path / "jit" / "compiler-00.json").write_text(
            json.dumps(dict(returncode=0, wall_s=0.0))
        )
        return SimpleNamespace(problem=p, options=ipopt.DEFAULT_OPTIONS | options)

    monkeypatch.setattr(ipopt, "IpoptSolver", construct)
    solver, setup = jit.make_solver(problem, tmp_path / "jit")
    assert solver.problem is problem and seen[0][0] is problem
    assert setup["flags"] == ["-O2", "-fno-fast-math", "-ffp-contract=off"]
    for name, value in ipopt.DEFAULT_OPTIONS.items():
        assert solver.options[name] == value
    assert solver.options["ipopt.warm_start_init_point"] == "yes"


def test_optional_missing_compiler_is_explicit_without_changing_ABC(tmp_path, monkeypatch):
    from experiments.a1_ext import jit

    monkeypatch.setattr(jit.shutil, "which", lambda name: None)
    with pytest.raises(jit.JITUnavailable, match="A/B/C"):
        jit.make_solver(object(), tmp_path / "jit")


def test_compiler_adapter_rejects_unsafe_math_without_invocation(monkeypatch, tmp_path):
    from experiments.a1_ext import jit_cc

    monkeypatch.setenv("APEX_JIT_LOG_DIRECTORY", str(tmp_path))
    monkeypatch.setenv("APEX_JIT_WORKER_PID", "123")
    monkeypatch.setenv("APEX_JIT_CC", "never-executed")
    with pytest.raises(ValueError, match="Unsafe"):
        jit_cc.compile_call(["-ffast-math"])
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "mode", ["preparation", "solve", "complete", "gains", "clipping", "profile", "all"]
)
def test_single_launcher_accepts_component_and_configuration_selection(mode):
    from experiments.a1_ext.cli import parser

    args = parser().parse_args([mode, "--configuration", "C"])
    assert args.mode == mode and args.configuration == "C"


def test_future_authorization_binds_configuration_and_counts():
    from experiments.a1_ext.target import launch

    args = SimpleNamespace(
        mode="all", configuration="C", repetitions=100, warmups=3, solve_repetitions=3
    )
    with pytest.raises(PermissionError, match="selected configurations"):
        launch(
            args,
            dict(configurations=["A", "B", "C"], proposed_future_resource_limits={}),
            dict(mode="all", configurations=["A"]),
        )


def test_jit_local_claim_rejects_unapproved_or_repeated_identity():
    from pathlib import Path

    from experiments.a1_ext.cli import jit_preconditions

    with pytest.raises(PermissionError, match="single claimed"):
        jit_preconditions(SimpleNamespace(final_readiness=True, output=Path("/tmp/another_jit")))


def test_summary_preserves_failure_counts_missing_tails_and_actual_units():
    from experiments.a1_ext.summary import render

    text = render(
        dict(
            configurations=["C"],
            Raspberry_Pi_identified=False,
            complete=dict(
                summaries={
                    "fixture/C/steady": dict(
                        attempted=3,
                        failures=1,
                        joint_ready=dict(
                            count=2, mean_s=0.01, median_s=0.01, maximum_s=0.012, p95_s=None
                        ),
                    )
                }
            ),
            optional_jit_status=dict(status="DEFERRED_COMPILATION_TIMEOUT"),
        )
    )
    assert "| 2 | 1 | 10 / 10 / 12 |" in text
    assert "No identified Pi" in text and "DEFERRED_COMPILATION_TIMEOUT" in text


def test_preparation_single_configuration_keeps_one_separate_profile(tmp_path, monkeypatch):
    from experiments.a1_ext import benchmark

    calls = []
    monkeypatch.setattr(
        benchmark,
        "controller",
        lambda point: (SimpleNamespace(problem=SimpleNamespace(model=None)), None, None),
    )
    monkeypatch.setattr(benchmark, "Strategies", lambda *a: None)

    def measure(c, engines, s, method, *, detailed=False):
        calls.append((method, detailed))
        return dict(configuration=method, snapshot=s["id"], preparation=dict(wall_s=0.001))

    monkeypatch.setattr(benchmark, "measure_preparation", measure)
    s = dict(id="fixture", point="G2G10", release=dict(context=dict(estimated_delay=0.06)))
    r = benchmark.preparation([s], tmp_path, ["A"], repetitions=1, warmups=1)
    assert calls == [("A", False), ("A", False), ("A", True)]
    assert r["optimizer_invocations"] == 0 and r["summaries"]["fixture/A"]["attempted"] == 1


def test_complete_context_change_reuses_backend_but_marks_only_real_first_call(
    tmp_path, monkeypatch
):
    import json

    from task007d.forensics import packet_from_record

    from experiments.a1_ext import benchmark
    from experiments.a1_pi.support import DOC

    ss = json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"][-2:]
    packet = packet_from_record(ss[0]["gain_solution"])
    made = []
    states = []

    class Fake:
        def __init__(self, *args, **kwargs):
            made.append(self)
            self.controller = SimpleNamespace(solution=None)
            self.inner = SimpleNamespace()
            self.preparations = []
            self.backend_calls = 0

        def observe(self, *args):
            pass

        def prepare(self, pid, state, *args):
            self.backend_calls += 1
            states.append(list(state))
            self.preparations.append(dict(plan_id=pid, solution_ready_controller=dict(wall_s=0.1)))
            return SimpleNamespace(original=lambda: packet), {}

    monkeypatch.setattr(benchmark, "Pipeline", Fake)
    benchmark.complete(ss, tmp_path, ["C"], 1)
    rows = json.loads((tmp_path / "complete_samples.json").read_text())
    assert len(made) == 1
    assert [r["partition"] for r in rows] == ["first_invocation", "same_retained_warm_seed"]
    assert states == [s["release"]["context"]["state"] for s in ss]


def test_target_dependency_gate_rejects_version_drift(monkeypatch):
    import importlib.metadata

    from experiments.a1_ext.target import runtime_versions

    monkeypatch.setattr(importlib.metadata, "version", lambda name: "wrong-version")
    with pytest.raises(RuntimeError, match="Pinned Python"):
        runtime_versions()


@pytest.mark.parametrize("failure", ["before_first_backend", "next_fixture_same_pid"])
def test_complete_pre_backend_failure_preserves_first_call_and_never_reuses_cost(
    tmp_path, monkeypatch, failure
):
    from task007d.forensics import packet_from_record

    from experiments.a1_ext import benchmark
    from experiments.a1_pi.support import DOC

    ss = json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"][-2:]
    packet = packet_from_record(ss[0]["gain_solution"])

    class Fake:
        def __init__(self, *args, **kwargs):
            self.controller = SimpleNamespace(solution=None)
            self.inner = SimpleNamespace()
            self.preparations = []
            self.backend_calls = 0
            self.attempts = 0

        def observe(self, *args):
            pass

        def prepare(self, pid, *args):
            self.attempts += 1
            if self.attempts == (1 if failure == "before_first_backend" else 2):
                raise ValueError("retained pre-backend failure")
            self.backend_calls += 1
            self.preparations.append(dict(plan_id=pid, solution_ready_controller=dict(wall_s=0.1)))
            return SimpleNamespace(original=lambda: packet), {}

    monkeypatch.setattr(benchmark, "Pipeline", Fake)
    benchmark.complete(
        ss[:1] if failure == "before_first_backend" else ss,
        tmp_path,
        ["C"],
        2 if failure == "before_first_backend" else 1,
    )
    rows = json.loads((tmp_path / "complete_samples.json").read_text())
    failed = next(r for r in rows if not r["success"])
    assert failed["cost"] is None and failed["partition"] == "no_backend_invocation"
    actual = next(r for r in rows if r["success"])
    assert actual["partition"] == "first_invocation"
    assert actual["backend_calls_before"] == 0 and actual["backend_calls_after"] == 1
