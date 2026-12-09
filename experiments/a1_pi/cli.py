"""Fresh serial process launcher; target benchmarks and one separately claimed smoke."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from time import monotonic

from experiments.a1_pi.support import DOC, ROOT, verify, write

OUTPUT = ROOT / "results/computational_a1_pi"


def task_disposition(status, output, mode):
    """Keep generic resource-supervisor fields; resolve the actual task evidence path."""
    result = dict(status)
    result["supervisor_scope"] = (
        "Resource guard only; generic scientific_pass/persisted_evidence describe "
        "the worker subdirectory, not A1-Pi task admission."
    )
    result["task_disposition"] = dict(mode=mode, scientific_pass=None)
    if mode == "smoke":
        summary = output / "segment_summary.json"
        evidence = output / "evidence/evidence_status.json"
        task = json.loads(summary.read_text()) if summary.exists() else {}
        boundary = json.loads(evidence.read_text()) if evidence.exists() else {}
        result["task_disposition"].update(
            scientific_pass=bool(
                status["reason"] == "worker_exit"
                and status["returncode"] == 0
                and task.get("pass_gate")
                and boundary.get("raw_result_reconciled")
            ),
            evidence_directory="evidence",
            evidence_status=boundary,
        )
    else:
        result["task_disposition"]["scope"] = (
            "Component/software measurements; no scientific admission"
        )
    return result


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("preparation", "solve", "all", "check", "smoke"))
    p.add_argument("--output", type=Path)
    p.add_argument("--repetitions", type=int, default=100)
    p.add_argument("--solve-repetitions", type=int, default=3)
    p.add_argument("--warmups", type=int, default=3)
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    return p


def worker(args):
    if os.environ.get("APEX_A1_PI_OWNER") != str(os.getppid()):
        raise PermissionError("Use the bounded parent launcher")
    native = None
    if platform.system() == "Darwin":
        from threading_study.config import configure_accelerate

        native = configure_accelerate(1)  # Before any numerical import.
    import numpy as np
    from threadpoolctl import threadpool_limits

    from experiments.a1_pi.support import environment

    with threadpool_limits(limits=1):
        start = monotonic()
        before = environment()
        snapshots = json.loads((DOC / "fixtures/snapshots.json").read_text())["snapshots"]
        pi_identified = any("Raspberry Pi" in v for v in before["hardware_identity"].values())
        result = dict(
            source_checks=verify(),
            native=native,
            environment_before=before,
            numpy_version=np.__version__,
            mode=args.mode,
            benchmark_results_are_Pi_measurements=(
                pi_identified and args.mode not in ("check", "smoke")
            ),
        )
        if args.mode in ("preparation", "all"):
            from experiments.a1_pi.benchmark import preparation

            result["preparation"] = preparation(
                snapshots, args.output, args.repetitions, args.warmups, environment
            )
        if args.mode in ("solve", "all"):
            from experiments.a1_pi.benchmark import solve

            result["solve"] = solve(snapshots, args.output, args.solve_repetitions)
        if args.mode == "smoke":
            from experiments.a1_pi.synthetic import smoke

            result["smoke"] = smoke(args.output)
        if args.mode == "check":
            from experiments.a1_pi.preparation import Strategies, controller, measure_preparation

            c, track, _ = controller("G2G10")
            engines = Strategies(c.problem.model, track)
            sample = next(s for s in snapshots if s["point"] == "G2G10")
            result["request_boundary_checks"] = {
                m: measure_preparation(c, engines, sample, m)["solver_invocations"] for m in "ABC"
            }
            assert not any(result["request_boundary_checks"].values())
            result["note"] = (
                "Software readiness check only; no benchmark statistics or solver call."
            )
        result.update(environment_after=environment(), worker_wall_s=monotonic() - start)
        write(args.output / "summary.json", result)
        lines = [
            "# A1-Pi " + args.mode,
            "",
            "Pi measurements recorded."
            if result["benchmark_results_are_Pi_measurements"]
            else "No identified Pi timing claim; inspect platform/hardware identity and mode.",
            "",
            "Machine-readable results: summary.json and retained sample journals.",
            "No operational/default change or hardware-readiness conclusion.",
        ]
        if "preparation" in result:
            lines += [
                "",
                "| Snapshot/configuration | Samples | Median / p95 / p99 / max [ms] | Failures |",
                "|---|---|---|---|",
            ]
            for key, row in result["preparation"]["summaries"].items():
                if "preparation_wall" in row:
                    d = row["preparation_wall"]
                    values = [
                        "unavailable" if d[k] is None else f"{1000 * d[k]:.6g}"
                        for k in ("median_s", "p95_s", "p99_s", "maximum_s")
                    ]
                    lines.append(
                        f"| {key} | {d['count']} | {' / '.join(values)} | {row['failures']} |"
                    )
        if "solve" in result:
            lines += [
                "",
                "| Snapshot/formulation/phase | Samples | Median / max [ms] | Successful |",
                "|---|---|---|---|",
            ]
            for key, row in result["solve"]["summaries"].items():
                d = row["invocation_wall"]
                lines.append(
                    f"| {key} | {d['count']} | {1000 * d['median_s']:.6g} / "
                    f"{1000 * d['maximum_s']:.6g} | {row['successful']} |"
                )
        (args.output / "SUMMARY.md").write_text("\n".join(lines) + "\n")
        return 0 if "smoke" not in result or result["smoke"]["pass_gate"] else 2


def main():
    args = parser().parse_args()
    if (
        not 1 <= args.repetitions <= 200
        or not 1 <= args.solve_repetitions <= 3
        or not 1 <= args.warmups <= 5
    ):
        raise ValueError("Fixed bounded counts exceeded")
    if args.worker:
        return worker(args)
    if args.mode in ("preparation", "solve", "all") and not (
        platform.system() == "Linux" and platform.machine() in ("aarch64", "arm64")
    ):
        raise PermissionError("Target benchmarks require Linux ARM64; use check for host readiness")
    from physics_refinement_v2.run import preflight

    from experiments.a1.supervision import supervise

    checks = verify()
    checked = preflight(ROOT, aggregate_limit=3 * 2**30)
    if shutil.disk_usage(ROOT).free < 8 * 2**30:
        raise OSError("8GiB pre-dispatch reservation unavailable")
    OUTPUT.mkdir(exist_ok=True, parents=True)
    if args.output is None:
        args.output = OUTPUT / args.mode
    args.output = args.output.resolve()
    if not args.output.is_relative_to(OUTPUT) or args.output == OUTPUT:
        raise ValueError("Use a fresh directory below results/computational_a1_pi")
    if args.mode == "smoke" and args.output != OUTPUT / "smoke_20261209_execution":
        raise PermissionError("Only the single authorized smoke identity is admitted")
    if args.output.exists():
        raise FileExistsError("Consumed output identity; never retry/overwrite")
    args.output.mkdir(parents=True)
    guard = OUTPUT / "MEASURED_ACTIVE"
    with guard.open("x") as stream:
        stream.write(f"owner_pid={os.getpid()}\n")
    try:
        write(
            args.output / "invocation.json",
            dict(
                command=sys.argv,
                source_checks=checks,
                preflight=checked,
                source_manifest=json.loads((DOC / "source_manifest.json").read_text()),
                source_manifest_sha256=hashlib.sha256(
                    (DOC / "source_manifest.json").read_bytes()
                ).hexdigest(),
                revision=subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
                ).strip(),
                counts=vars(args) | {"output": str(args.output)},
            ),
        )
        env = dict(
            os.environ,
            APEX_A1_PI_OWNER=str(os.getpid()),
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONPATH=f"{ROOT}:{ROOT / 'scripts'}:{ROOT / 'src'}",
            PYTHONHASHSEED="0",
            MPLCONFIGDIR=str(args.output / "matplotlib"),
            XDG_CACHE_HOME=str(args.output / "cache"),
        )
        for name in (
            "OPENBLAS_NUM_THREADS",
            "OMP_NUM_THREADS",
            "MKL_NUM_THREADS",
            "BLIS_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS",
            "NUMEXPR_NUM_THREADS",
        ):
            env[name] = "1"
        command = [
            sys.executable,
            "-m",
            "experiments.a1_pi.cli",
            args.mode,
            "--worker",
            "--output",
            str(args.output),
            "--repetitions",
            str(args.repetitions),
            "--solve-repetitions",
            str(args.solve_repetitions),
            "--warmups",
            str(args.warmups),
        ]
        status = supervise(
            command,
            folder=args.output / "worker",
            timeout=90 if args.mode in ("check", "smoke") else 900,
            cwd=ROOT,
            env=env,
            output_root=OUTPUT,
            aggregate_limit=64 * 2**20,
        )
        write(args.output / "exit.json", task_disposition(status, args.output, args.mode))
        print(args.output)
        return status["returncode"] or (0 if status["reason"] == "worker_exit" else 1)
    finally:
        if guard.read_text() != f"owner_pid={os.getpid()}\n":
            raise RuntimeError("Measurement guard ownership changed; retained for inspection")
        guard.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
