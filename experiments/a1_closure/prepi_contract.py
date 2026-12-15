"""Immutable input and build-only authority for pre-Pi Assignment 1."""

import sys

from experiments.a1_ext.authority import ROOT, digest, git
from experiments.a1_ext.cli import environment

from .persistent import PHASE_ENV, check
from .qualification import read
from .recovery import block_toolchain

BASE = "8cc34362f6cefe1fc0a1739ce1eaee11270a87aa"
EXPERIMENT = "0aba1d637484ab7c46f4316aa05a513bec7c35d2"
BRANCH = "codex/asap-root-cause-recovery"
DOC = ROOT / "docs/computation/architecture_closure/prepi_assignment1"
OUT = ROOT / "results/prepi_assignment1"
BUILD_LIMIT = 5400
WORKER_LIMIT = 5520
FLAGS = ["-O1", "-fno-fast-math", "-ffp-contract=off"]
SHARED_FLAGS = ["-O2", *FLAGS[1:]]
RESERVE_C_SHA = "71e2ef5a93ee9844e5a116c78c7792a58d2825b7208c7f92a6d59a59f7c820c0"
COMPILER_BINDINGS = ("prepi_build.py", "prepi_guard.py", "prepi_contract.py")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source():
    require(git("branch", "--show-current") == BRANCH, "wrong research branch")
    require(not git("status", "--porcelain"), "workspace must be committed")
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    allowed = (
        "experiments/a1_closure/prepi_",
        "experiments/a1_closure/target_replay.py",
        "docs/computation/architecture_closure/prepi_assignment1/",
        "docs/computation/architecture_closure/prepi_assignment2/",
        "tests/unit/test_a1_closure_prepi",
        "docs/CODEX_HANDOFF.md",
    )
    changed = git("diff", "--name-only", BASE, "HEAD").splitlines()
    require(all(name.startswith(allowed) for name in changed), "change outside pre-Pi scope")
    frozen = read(ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json")[
        "execution_source_sha256"
    ]
    require(len(frozen) == 467, "incomplete protected binding set")
    for name, value in frozen.items():
        require(digest(ROOT / name) == value, f"protected source changed: {name}")
    require(
        git("rev-parse", "physics-refinement-v2") == "6cda06648c240cd869eb7c0a7c09501713c75110"
        and git("rev-parse", "performance-synthetic-v1")
        == "76d9eaa65af02efb0263916adc75d5247a0e778f",
        "protected reference changed",
    )
    return {
        "revision": git("rev-parse", "HEAD"),
        "scientific_bindings": len(frozen),
        "compiler_bindings": {
            name: digest(ROOT / "experiments/a1_closure" / name) for name in COMPILER_BINDINGS
        },
    }


def worker_env(folder, phase, **values):
    env = environment()
    env.update({PHASE_ENV: phase, "TMPDIR": str(folder), **values})
    if phase == "load-only":
        block_toolchain(env, folder)
    return env


def platform_gate(expected):
    check(
        sys.platform == expected,
        "AC-PREPI-HOST-01",
        "local/target identity",
        expected,
        sys.platform,
        "validate authorized host",
    )
