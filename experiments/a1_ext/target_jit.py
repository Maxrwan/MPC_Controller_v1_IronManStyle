"""Optional native build and same-process timing stage behind the Pi launch gate."""

import json
import platform
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from time import monotonic, perf_counter

from experiments.a1_ext.authority import DOC, ROOT, digest, owner_guard, verify, write


def launch_optional(parent, repetitions, limits):
    from experiments.a1.supervision import supervise
    from experiments.a1_ext.cli import environment

    if shutil.disk_usage(ROOT).free < 8 * 2**30:
        return dict(outcome="unavailable", reason="Optional native dispatch requires 8 GiB free")
    folder = parent / "native_jit"
    folder.mkdir()
    write(folder / "claim.json", dict(limits=limits, repetitions=repetitions, source=verify()))
    env = environment()
    env["TMPDIR"] = str(folder)
    status = supervise(
        [sys.executable, "-m", "experiments.a1_ext.target_jit", str(folder)],
        folder=folder,
        timeout=limits["setup_wall_s"] + limits["timing_wall_s"],
        cwd=ROOT,
        env=env,
        output_root=folder,
        aggregate_limit=limits["output_bytes"],
        minimum_free_bytes=2**30,
        export_allowance_s=limits["timing_wall_s"],
    )
    report = folder / "result.json"
    completed = status["reason"] == "worker_exit" and status["returncode"] == 0
    return dict(
        outcome=json.loads(report.read_bytes())["outcome"]
        if completed and report.exists()
        else "unavailable",
        supervisor=status,
        path=str(folder),
    )


def worker(folder):
    owner_guard()
    if platform.system() != "Linux" or platform.machine() not in ("aarch64", "arm64"):
        raise PermissionError("The optional native compilation stage requires Linux ARM64")
    claim = json.loads((folder / "claim.json").read_bytes())
    manifest = json.loads((DOC / "pi_manifest.json").read_bytes())
    limits = claim["limits"]
    assert claim["source"] == verify() and limits == manifest["optional_jit"]["native_limits"]
    # Terminate in native code too. The compiler wrapper reaps its tree when this worker exits.
    signal.setitimer(signal.ITIMER_REAL, limits["setup_wall_s"])
    from threadpoolctl import threadpool_limits

    from experiments.a1_ext.benchmark import complete
    from experiments.a1_ext.jit import JITUnavailable
    from experiments.a1_ext.jit_recovery import FIXTURES
    from experiments.a1_ext.pipeline import Pipeline
    from experiments.a1_pi.support import environment

    snapshots = json.loads((ROOT / "docs/computation/a1_pi/fixtures/snapshots.json").read_bytes())[
        "snapshots"
    ]
    snapshots = [next(row for row in snapshots if row["id"] == name) for name in FIXTURES]
    with threadpool_limits(limits=1):
        before = environment()
        if not any("Raspberry Pi" in v for v in before["hardware_identity"].values()):
            write(folder / "result.json", dict(outcome="unavailable", reason="Pi identity absent"))
            return 0
        start = perf_counter()
        try:
            pipeline = Pipeline(
                "C-JIT",
                "G2G10",
                None,
                None,
                jit_directory=folder / "jit_G2G10",
                jit_options=dict(optimization="-O2", watchdog_s=limits["compiler_watchdog_s"]),
            )
        except JITUnavailable as error:
            write(folder / "result.json", dict(outcome="unavailable", reason=str(error)))
            return 0
        setup = dict(wall_s=perf_counter() - start, jit=pipeline.initialization)
        checks = validate_oracles(pipeline, snapshots)
        compiler_dir = folder / "jit_G2G10"
        write(
            folder / "native_build.json",
            dict(
                source=claim["source"],
                setup=setup,
                checks=checks,
                environment=before,
                graph_sha256=graph_digest(pipeline.controller.problem),
                artifacts={p.name: digest(p) for p in compiler_dir.iterdir() if p.is_file()},
                compiler_version=subprocess.check_output(["cc", "--version"], text=True),
                platform=platform.platform(),
                machine=platform.machine(),
            ),
        )
        if not all(all(r["passed"] for r in cfg.values()) for cfg in checks.values()):
            write(
                folder / "result.json", dict(outcome="unavailable", reason="Native oracle parity")
            )
            return 0
        # Reuse the supervisor's phase boundary to charge only the later timing window.
        write(folder / "export_boundary.json", dict(monotonic_start_s=monotonic()))
        signal.setitimer(signal.ITIMER_REAL, 0)
        summary = complete(
            snapshots,
            folder,
            ["C-JIT"],
            repetitions=claim["repetitions"],
            source=claim["source"]["revision"],
            hardware=before["hardware_identity"],
            prepared={("G2G10", "C-JIT"): (pipeline, setup)},
        )
        write(
            folder / "result.json",
            dict(
                outcome="completed" if not summary["failures"] else "timing_failures",
                summary=summary,
                environment_after=environment(),
            ),
        )
    return 0


def graph_digest(problem):
    from hashlib import sha256

    return sha256(problem.evaluate.serialize().encode()).hexdigest()


def validate_oracles(pipeline, snapshots):
    import numpy as np

    from apex.optimization.solvers.ipopt import IpoptSolver
    from experiments.a1_ext.jit_recovery_parity import oracles, within
    from experiments.a1_pi.preparation import Strategies, measure_preparation

    c = pipeline.controller
    symbolic = IpoptSolver(c.problem, {"ipopt.warm_start_init_point": "yes"})
    strategies = Strategies(c.problem.model, pipeline.track)
    plan = json.loads((DOC / "final_readiness/CHECK_PLAN.json").read_bytes())
    checks = {}
    for fixture in snapshots:
        prepared = measure_preparation(c, strategies, fixture, "C")
        decision, params = prepared["request_initial"], prepared["request_parameters"]
        tested = oracles(
            symbolic.backend, c.solver.backend, decision, params, np.ones_like(c.problem.lbg), plan
        )
        f, g = c.problem.evaluate(decision, params)
        for name, expected in (("nlp_f", f), ("nlp_g", g)):
            actual = c.solver.backend.get_function(name)(decision, params)
            tested[name] = dict(
                passed=within(
                    expected,
                    actual,
                    plan["oracle_absolute_tolerance"],
                    plan["oracle_relative_tolerance"],
                )
            )
        checks[fixture["id"]] = tested
    return checks


if __name__ == "__main__":
    raise SystemExit(worker(Path(sys.argv[1])))
