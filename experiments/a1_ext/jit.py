"""Optional compiled evaluation of the unchanged C NLP; no alternative solver."""

import json
import os
import shlex
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter

from experiments.a1_ext.authority import ROOT

FLAGS = ["-O2", "-fno-fast-math", "-ffp-contract=off"]


class JITUnavailable(RuntimeError):
    pass


@contextmanager
def compilation_context(folder):
    original = Path.cwd()
    keys = ("APEX_JIT_CC", "APEX_JIT_WORKER_PID", "APEX_JIT_LOG_DIRECTORY")
    previous = {k: os.environ.get(k) for k in keys}
    cc = shutil.which("cc")
    if cc is None:
        raise JITUnavailable("No C compiler: A/B/C remain executable without it")
    os.environ.update(
        APEX_JIT_CC=cc, APEX_JIT_WORKER_PID=str(os.getpid()), APEX_JIT_LOG_DIRECTORY=str(folder)
    )
    try:
        os.chdir(folder)
        yield cc
    finally:
        os.chdir(original)
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def make_solver(problem, folder):
    from apex.optimization.solvers.ipopt import IpoptSolver

    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    wrapper = (
        shlex.quote(sys.executable) + " " + shlex.quote(str(ROOT / "experiments/a1_ext/jit_cc.py"))
    )
    options = dict(
        jit=True,
        compiler="shell",
        jit_cleanup=False,
        jit_name="apex_cjit",
        jit_temp_suffix=True,
        jit_options=dict(compiler=wrapper, linker=wrapper, flags=FLAGS, cleanup=False),
    )
    start = perf_counter()
    try:
        with compilation_context(folder) as cc:
            solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes", **options})
    except (RuntimeError, OSError) as error:
        (folder / "unavailable.json").write_text(
            json.dumps(
                dict(reason=str(error), initialization_wall_s=perf_counter() - start, flags=FLAGS),
                indent=2,
            )
            + "\n"
        )
        raise JITUnavailable(str(error)) from error
    records = [json.loads(p.read_text()) for p in sorted(folder.glob("compiler-*.json"))]
    if not records or any(r["returncode"] != 0 for r in records):
        raise JITUnavailable("Compiler receipts missing or unsuccessful")
    total = perf_counter() - start
    compilation = sum(r["wall_s"] for r in records)
    setup = dict(
        initialization_total_s=total,
        compiler_and_linker_s=compilation,
        remaining_initialization_s=max(0.0, total - compilation),
        compiler=cc,
        flags=FLAGS,
        options=options,
        receipts=records,
        scope="Initialization/compilation excluded from recurring solver/ready clocks",
    )
    (folder / "initialization.json").write_text(json.dumps(setup, indent=2) + "\n")
    return solver, setup
