"""Primary-authorized local JIT recovery with separate resource and evidence identity."""

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from experiments.a1_ext.authority import ROOT, git, owner_guard, verify, write

OUT = ROOT / "results/computational_a1_jit"
BASE = "b83f07f39387411b75041cf2af41d5a78b1750f0"
MAX_BYTES = 512 * 2**20
ATTEMPT_S = 420
FIXTURES = ("G2G10_straight", "G2G10_braking", "G2G10_corner_entry")
REPETITIONS = 6
AUTHORIZED_S = 900
RETRYABLE = ("compiler_timeout", "compiler_memory_pressure")


def read(path):
    return json.loads(path.read_bytes())


def dispatch(level, baseline_checkout):
    from physics_refinement_v2.run import preflight

    from experiments.a1.supervision import supervise
    from experiments.a1_ext.cli import environment
    from experiments.a1_ext.target import runtime_versions

    assert level in ("O2", "O1")
    assert platform.system() == "Darwin" and platform.machine() == "arm64"
    source = verify()
    roots = [ROOT, Path(baseline_checkout).resolve()]
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit the sealed experiment sources before dispatch")
    versions = runtime_versions()
    if level == "O1":
        earlier = read(OUT / "O2/result.json")
        prior_exit = read(OUT / "O2.supervisor.json")
        if (
            earlier["outcome"] not in RETRYABLE
            or prior_exit["reason"] != "worker_exit"
            or prior_exit["returncode"] != 0
        ):
            raise PermissionError("O1 requires an observed O2 compiler timeout or memory limit")
        if prior_exit["wall_s"] + ATTEMPT_S > AUTHORIZED_S:
            raise PermissionError("Aggregate local worker allowance")
    checks = [preflight(tree, aggregate_limit=3 * 2**30) for tree in roots]
    OUT.mkdir(exist_ok=True, parents=True)
    if shutil.disk_usage(OUT).free < 4 * 2**30 + MAX_BYTES:
        raise OSError("4 GiB dispatch reservation plus projected artifact allowance unavailable")
    lock = OUT / "MEASURED_ACTIVE"
    folder = OUT / level
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        folder.mkdir()
        write(
            folder / "invocation.json",
            dict(
                baseline=BASE,
                source=source,
                versions=versions,
                preflight=checks,
                fixtures=FIXTURES,
                repetitions=REPETITIONS,
                compilation_watchdog_s=300,
                compiler_version=subprocess.check_output(["cc", "--version"], text=True),
                aggregate_worker_limit_s=AUTHORIZED_S,
                worker_wall_limit_s=ATTEMPT_S,
                aggregate_artifact_limit_bytes=MAX_BYTES,
                minimum_free_bytes=2**30,
            ),
        )
        env = environment()
        env["TMPDIR"] = str(folder)
        outcome = supervise(
            [sys.executable, "-m", "experiments.a1_ext.jit_recovery", "worker", level],
            folder=folder,
            output_root=OUT,
            cwd=ROOT,
            env=env,
            timeout=ATTEMPT_S,
            aggregate_limit=MAX_BYTES,
        )
    finally:
        if lock.read_text() == str(os.getpid()):
            lock.unlink()
    print(json.dumps({k: outcome[k] for k in ("reason", "returncode", "wall_s")}))
    return 0 if outcome["reason"] == "worker_exit" and outcome["returncode"] == 0 else 1


def worker(level):
    import resource

    owner_guard()
    from threading_study.config import configure_accelerate

    native = configure_accelerate(1)
    import psutil
    from threadpoolctl import threadpool_limits

    from experiments.a1_ext.benchmark import complete
    from experiments.a1_ext.jit import JITUnavailable
    from experiments.a1_ext.jit_recovery_parity import compare
    from experiments.a1_ext.pipeline import Pipeline

    folder = OUT / level
    snapshots = read(ROOT / "docs/computation/a1_pi/fixtures/snapshots.json")["snapshots"]
    snapshots = [next(row for row in snapshots if row["id"] == name) for name in FIXTURES]
    result = dict(source=verify(), native=native, outcome="initializing", optimizer_calls=0)
    write(folder / "result.json", result)
    with threadpool_limits(limits=1):
        start = perf_counter()
        try:
            pipeline = Pipeline(
                "C-JIT",
                "G2G10",
                None,
                None,
                jit_directory=folder / "jit_G2G10",
                jit_options=dict(optimization="-" + level, watchdog_s=300),
            )
        except JITUnavailable as error:
            receipts = [read(p) for p in (folder / "jit_G2G10").glob("compiler-*.json")]
            reasons = {r["reason"] for r in receipts}
            result.update(
                outcome=next((r for r in RETRYABLE if r in reasons), "compiler_unavailable"),
                error=str(error),
                compiler_receipts=receipts,
                setup_wall_s=perf_counter() - start,
            )
            write(folder / "result.json", result)
            return 0
        setup = dict(wall_s=perf_counter() - start, jit=pipeline.initialization)
        result.update(outcome="sampling", compiled_setup=setup)
        write(folder / "result.json", result)
        live = {}
        summary = complete(
            snapshots,
            folder,
            ["C", "C-JIT"],
            repetitions=REPETITIONS,
            source=result["source"]["revision"],
            prepared={("G2G10", "C-JIT"): (pipeline, setup)},
            retain_pipelines=live,
        )
        report = compare(
            folder,
            snapshots,
            live["G2G10", "C"].controller,
            pipeline.controller.solver.backend,
            REPETITIONS,
        )
        result.update(
            outcome="parity_pass" if report["passed"] else "parity_failed",
            optimizer_calls=sum(p.backend_calls for p in live.values()),
            summary=summary,
            parity=report,
            worker_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            observed_threads=psutil.Process().num_threads(),
        )
        write(folder / "result.json", result)
    return 0


if __name__ == "__main__":
    mode, level, *args = sys.argv[1:]
    if mode == "worker" and not args:
        raise SystemExit(worker(level))
    if mode == "run" and len(args) == 1:
        raise SystemExit(dispatch(level, args[0]))
    raise SystemExit("Use run O2|O1 ORIGINAL_CHECKOUT")
