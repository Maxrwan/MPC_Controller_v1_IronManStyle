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
