"""Three one-use stress screens on the accepted preview worker."""

import argparse
import os
import sys
from pathlib import Path
from time import perf_counter

from physics_refinement_v2.run import preflight

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, write
from experiments.a1_ext.cli import environment

from . import asap_s, steering_time
from . import tracking_recovery as recovery
from .asap_s import require
from .qualification import DOC, LIMITS, read
from .recovery import block_toolchain

BASE = "0c636365b341056236ad14c10a65c7486441c15c"
PARTIAL = ROOT / "results/preview_stress"
OUT = ROOT / "results/stress_complete"
ORDER = ("irregular", "late", "early")
PATHS = ("experiments/a1_closure/preview_stress.py", "tests/unit/test_preview_stress.py")
IRREGULAR = (0.155, 0.119, 0.175, 0.136, 0.171, 0.129, 0.163, 0.187)
EARLY = 4.095


def durations(name):
    base = steering_time.LOGICAL_PREPARATION_S
    if name == "irregular":
        return IRREGULAR
    if name == "late":
        # Single fault at packet 28, longer than the entire 8 s screen before repetition.
        seq = list(base * 10)
        seq[27] = 0.210
        return tuple(seq)
    return base


def budget():
    prior = read(DOC / "tracking_recovery/ledger.json")
    total = prior["prior_s"] + sum(a["wall_s"] for a in prior["attempts"].values())
    require(total == prior["prior_s"] + prior["charged_s"], "prior ledger")
    return total, min(180.0, LIMITS["aggregate_s"] - total)


class Screen(recovery.Candidate):
    def instrument(self, runner, config):
        super().instrument(runner, config)
        if config["stage"] == "early":
            runner.disturbance = config["disturbance"] = {"time_s": EARLY, "delta_ey": 0.025}
        original = recovery.preview_limit
        times = []

        def timed(*args):
            require(runner.pending is None and args[2] == runner.command[0], "projection history")
            start = perf_counter()
            value = original(*args)
            times.append(perf_counter() - start)
            return value

        recovery.preview_limit = timed
        sample = runner.sample_tracker

        def record():
            sample()
            runner.pending["projection_s"] = times[-1]

        runner.sample_tracker = record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=ORDER)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    name = args.stage
    folder = OUT / name
    source = asap_s.source_identity(BASE, PATHS)
    prior, limit = budget()
    for partial in ("irregular", "late"):
        summary = read(PARTIAL / partial / "summary.json")
        require(
            summary["failure"]["observed"] == "ValueError('steering history')"
            and summary["end_time_s"] < 0.3,
            "unexpected partial",
        )
        limit -= read(PARTIAL / (partial + ".supervisor.json"))["wall_s"]
    guard = OUT / "MEASURED_ACTIVE"
    claim = dict(
        stage=name,
        policy="s2",
        source=source,
        prior_s=prior,
        limit_s=limit,
        sequence=durations(name),
    )
    if args.worker:
        require(
            __debug__
            and guard.read_text() == str(os.getppid()) == os.environ["APEX_A1_EXT_OWNER"]
            and read(folder / "claim.json") == dict(claim, sequence=list(claim["sequence"])),
            "owner or source",
        )
        from threading_study.config import configure_accelerate
        from threadpoolctl import threadpool_limits

        steering_time.LOGICAL_PREPARATION_S = claim["sequence"]
        if name == "early":
            asap_s.CORNER_M = 21.789484311721004
        native = configure_accelerate(1)
        with threadpool_limits(limits=1):
            return asap_s.worker(folder, claim, native, experiment=Screen(preview_s=0.2))
    import psutil

    for tree in (ROOT, Path(sys.executable).parents[2]):
        require(
            preflight(tree, aggregate_limit=3 * 2**30)["free_bytes"]
            >= LIMITS["initial_free_bytes"],
            "disk",
        )
    require(psutil.virtual_memory().available >= 2**30, "memory")
    OUT.mkdir(exist_ok=True)
    with guard.open("x") as f:
        f.write(str(os.getpid()))
    try:
        for prev in ORDER[: ORDER.index(name)]:
            r = read(OUT / (prev + ".supervisor.json"))
            require(
                r["reason"] == "worker_exit"
                and r["returncode"] in (0, 2)
                and read(OUT / prev / "reconciliation.json")["passed"]
                and (OUT / prev / "summary.json").exists(),
                "unresolved predecessor",
            )
            limit -= r["wall_s"]
        timeout = min(59.0, limit - 0.5)
        require(timeout >= 30, "budget")
        folder.mkdir()
        write(folder / "claim.json", claim)
        env = environment()
        env.update(
            APEX_CLOSURE_NATIVE_PHASE="load-only",
            TMPDIR=str(folder),
            DYLD_LIBRARY_PATH=str(asap_s.OUTPUT / "native/shared-build/artifact"),
        )
        block_toolchain(env, folder)
        r = supervise(
            [sys.executable, "-B", "-m", "experiments.a1_closure.preview_stress", name, "--worker"],
            folder=folder,
            cwd=ROOT,
            env=env,
            timeout=timeout,
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        print(name, r["reason"], r["wall_s"], r["returncode"])
        return r["returncode"]
    finally:
        guard.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
