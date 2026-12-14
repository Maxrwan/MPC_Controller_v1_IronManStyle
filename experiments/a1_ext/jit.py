"""Optional compiled evaluation of the unchanged C NLP; no alternative solver."""

import json
import os
import shlex
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, perf_counter

from experiments.a1_ext.authority import ROOT

FLAGS = ["-O2", "-fno-fast-math", "-ffp-contract=off"]


class JITUnavailable(RuntimeError):
    pass


@contextmanager
def compilation_context(folder, watchdog_s=35):
    original = Path.cwd()
    keys = (
        "APEX_JIT_CC",
        "APEX_JIT_WORKER_PID",
        "APEX_JIT_LOG_DIRECTORY",
        "APEX_JIT_WATCHDOG_S",
        "APEX_JIT_BUILD_START",
        "TMPDIR",
    )
    previous = {k: os.environ.get(k) for k in keys}
    cc = shutil.which("cc")
    if cc is None:
        raise JITUnavailable("No C compiler: A/B/C remain executable without it")
    os.environ.update(
        APEX_JIT_CC=cc,
        APEX_JIT_WORKER_PID=str(os.getpid()),
        APEX_JIT_LOG_DIRECTORY=str(folder),
        APEX_JIT_WATCHDOG_S=str(watchdog_s),
        APEX_JIT_BUILD_START=str(monotonic()),
        TMPDIR=str(folder),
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


def make_solver(problem, folder, *, optimization="-O2", watchdog_s=35):
    from apex.optimization.solvers.ipopt import IpoptSolver

    valid_legacy = optimization in ("-O1", "-O2") and watchdog_s in (35, 300)
    valid_retry = optimization == "-O2" and watchdog_s == 600
    if not (valid_legacy or valid_retry):
        raise ValueError("Unsupported JIT recovery settings")
    flags = [optimization, *FLAGS[1:]]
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
        jit_options=dict(compiler=wrapper, linker=wrapper, flags=flags, cleanup=False),
    )
    start = perf_counter()
    try:
        with compilation_context(folder, watchdog_s) as cc:
            solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes", **options})
    except (RuntimeError, OSError) as error:
        (folder / "unavailable.json").write_text(
            json.dumps(
                dict(reason=str(error), initialization_wall_s=perf_counter() - start, flags=flags),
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
    build_spans = {
        phase + "_s": sum(row["wall_s"] for row in records if row.get("phase") == phase)
        for phase in ("compile", "link")
    }
    setup = dict(
        initialization_total_s=total,
        compiler_and_linker_s=compilation,
        remaining_initialization_s=max(0.0, total - compilation),
        compiler=cc,
        flags=flags,
        **build_spans,
        pre_compile_oracle_setup_and_generation_s=min(
            (r["since_build_start_s"] for r in records if "since_build_start_s" in r),
            default=None,
        ),
        options=options,
        receipts=records,
        scope="Initialization/compilation excluded from recurring solver/ready clocks",
    )
    (folder / "initialization.json").write_text(json.dumps(setup, indent=2) + "\n")
    return solver, setup
