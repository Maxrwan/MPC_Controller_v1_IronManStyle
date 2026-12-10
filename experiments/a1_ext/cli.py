"""Bounded serial screening and prepared (not authorized) consolidated Pi launcher."""

import argparse
import json
import os
import platform
import shutil
import sys
from pathlib import Path
from time import monotonic

from experiments.a1_ext.authority import (
    DOC,
    OUTPUT,
    ROOT,
    bytes_used,
    check_budget,
    digest,
    git,
    load_ledger,
    owner_guard,
    plan,
    save_ledger,
    verify,
    write,
)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "mode",
        choices=(
            "tests",
            "screen",
            "analyze",
            "jit-check",
            "preparation",
            "solve",
            "complete",
            "gains",
            "clipping",
            "profile",
            "all",
        ),
    )
    p.add_argument("--output", type=Path)
    p.add_argument("--authorization", type=Path)
    p.add_argument("--repetitions", type=int, default=100)
    p.add_argument("--solve-repetitions", type=int, default=3)
    p.add_argument("--warmups", type=int, default=3)
    p.add_argument("--configuration", choices=("A", "B", "C", "C-JIT"))
    p.add_argument("--final-readiness", action="store_true")
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--segment", help=argparse.SUPPRESS)
    p.add_argument("--variant", help=argparse.SUPPRESS)
    return p


def worker(args):
    owner_guard()
    native = None
    if platform.system() == "Darwin":
        from threading_study.config import configure_accelerate

        native = configure_accelerate(1)
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        if args.mode == "tests":
            import psutil
            import pytest

            selected = (
                ["-q", "tests/unit/test_a1_final.py", "tests/unit/test_a1_ext.py"]
                if args.final_readiness
                else ["-q", "tests/unit/test_a1_ext.py", "tests/unit/test_a1_pi.py"]
            )
            start = monotonic()
            result = pytest.main(selected)
            write(
                args.output / "test_result.json",
                dict(
                    exit_code=result,
                    selection=selected,
                    source=verify(),
                    native=native,
                    observed_threads=psutil.Process().num_threads(),
                    wall_s=monotonic() - start,
                ),
            )
            return result
        if args.mode == "jit-check":
            from experiments.a1_ext.final_check import parity

            return parity(args.output, native)
        if args.mode == "screen":
            from experiments.a1_ext.screen import execute

            return execute(args.segment, args.variant, args.output, native)
        if args.mode == "analyze":
            from experiments.a1_ext.analysis import analyze

            analyze(args.output)
            return 0
        from experiments.a1_ext import benchmark
        from experiments.a1_pi.support import environment

        before = environment()
        manifest = json.loads((DOC / "pi_manifest.json").read_text())
        snapshots = json.loads(
            (ROOT / "docs/computation/a1_pi/fixtures/snapshots.json").read_text()
        )["snapshots"]
        result = dict(mode=args.mode, source=verify(), environment_before=before, native=native)
        configurations = [args.configuration] if args.configuration else manifest["configurations"]
        if any(v not in manifest["configurations"] for v in configurations):
            raise ValueError("Configuration absent from the approved Pi manifest")
        result["configurations"] = configurations
        result["optional_jit_status"] = manifest.get("optional_jit")
        if args.mode in ("preparation", "profile", "all"):
            result["preparation"] = benchmark.preparation(
                snapshots,
                args.output,
                configurations,
                (1 if args.mode == "profile" else args.repetitions),
                args.warmups,
            )
        if args.mode in ("solve", "all"):
            result["solve"] = benchmark.solve(snapshots, args.output, args.solve_repetitions)
            if "C-JIT" in configurations:
                result["jit_solve"] = benchmark.jit_solver(
                    snapshots, args.output, args.solve_repetitions
                )
        if args.mode in ("complete", "all"):
            result["complete"] = benchmark.complete(
                snapshots,
                args.output,
                configurations,
                args.solve_repetitions,
                git("rev-parse", "HEAD"),
                before["hardware_identity"],
            )
        if args.mode in ("gains", "clipping", "all"):
            result["postprocessing"] = benchmark.postprocessing(
                snapshots,
                args.output,
                args.repetitions,
                args.warmups,
                ("gains", "clipping") if args.mode == "all" else (args.mode,),
            )
        result["environment_after"] = environment()
        result["Raspberry_Pi_identified"] = any(
            "Raspberry Pi" in v for v in before["hardware_identity"].values()
        )
        write(args.output / "benchmark_summary.json", result)
        (args.output / "SUMMARY.md").write_text(
            "# Consolidated A1 benchmark\n\n"
            + "Configurations: "
            + ", ".join(configurations)
            + ".\n\n"
            + "Machine results: benchmark_summary.json; inspect failure/unavailable counts "
            "and initialization separately.\n\n"
            + (
                "Identified Raspberry Pi observations.\n"
                if result["Raspberry_Pi_identified"]
                else "No identified Pi claim.\n"
            )
            + "No adoption, physical or realtime qualification.\n"
        )
        return 0


def environment():
    env = dict(
        os.environ,
        APEX_A1_EXT_OWNER=str(os.getpid()),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONHASHSEED="0",
        PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / "scripts"), str(ROOT / "src")]),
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
    return env


def dispatch(args, folder, *, segment=None, variant=None, timeout=45, shared=False):
    from physics_refinement_v2.run import preflight

    from experiments.a1.supervision import supervise

    ledger = load_ledger()
    check_budget(
        ledger, case_reserve=0 if shared else timeout, shared_reserve=timeout if shared else 2.0
    )
    if folder.exists():
        raise FileExistsError("Consumed execution identity: " + str(folder))
    checks = verify()
    checked = preflight(ROOT, aggregate_limit=3 * 2**30)
    final_check = (
        args.final_readiness
        and args.mode in ("tests", "jit-check")
        and folder.name.startswith("final_")
    )
    if args.final_readiness and not final_check:
        raise PermissionError(
            "Local resource amendment is restricted to final_* correctness/JIT checks"
        )
    reservation = (4 if final_check else 8) * 2**30
    if shutil.disk_usage(ROOT).free < reservation:
        raise OSError("Approved dispatch reserve unavailable")
    folder.mkdir(parents=True)
    guard = OUTPUT / "MEASURED_ACTIVE"
    marker = json.dumps(dict(owner_pid=os.getpid(), mode=args.mode, output=str(folder)))
    with guard.open("x") as stream:
        stream.write(marker)
    started = monotonic()
    try:
        write(
            folder / "invocation.json",
            dict(
                source=checks,
                preflight=checked,
                plan_sha256=digest(DOC / "PLAN.json"),
                segment=segment,
                variant=variant,
                mode=args.mode,
                wall_limit_s=timeout,
                dispatch_reservation_bytes=reservation,
                resource_disposition_sha256=(
                    digest(DOC / "final_readiness/RESOURCE_DISPOSITION.md") if final_check else None
                ),
            ),
        )
        command = [
            sys.executable,
            "-m",
            "experiments.a1_ext.cli",
            args.mode,
            "--worker",
            "--output",
            str(folder),
        ]
        if segment:
            command += ["--segment", segment, "--variant", variant]
        if args.final_readiness:
            command += ["--final-readiness"]
        # analysis writes into the immutable screen root, not its log directory.
        if args.mode == "analyze":
            command[command.index("--output") + 1] = str(OUTPUT / "screen_20261210")
        if args.mode in ("preparation", "solve", "complete", "all"):
            command += [
                "--repetitions",
                str(args.repetitions),
                "--solve-repetitions",
                str(args.solve_repetitions),
                "--warmups",
                str(args.warmups),
            ]
        status = supervise(
            command,
            folder=folder,
            timeout=timeout,
            cwd=ROOT,
            env=environment(),
            output_root=OUTPUT,
            aggregate_limit=min(64 * 2**20, bytes_used() + 32 * 2**20)
            if args.final_readiness
            else 64 * 2**20,
            export_allowance_s=None if shared else 2.0,
        )
        boundary = folder / "export_boundary.json"
        export = (
            max(0.0, monotonic() - json.loads(boundary.read_text())["monotonic_start_s"])
            if boundary.exists()
            else 0.0
        )
        item = dict(
            identity=str(folder.relative_to(OUTPUT)),
            wall_s=monotonic() - started,
            export_wall_s=export,
            supervisor=status,
        )
        ledger["noncase" if shared else "cases"].append(item)
        save_ledger(ledger)
        write(
            folder / "exit.json",
            dict(
                supervisor=status,
                task_disposition=(
                    json.loads((folder / "summary.json").read_text())
                    if (folder / "summary.json").exists()
                    else dict(
                        scientific_pass=None,
                        scope="Inspect actual task artifacts; supervisor alone admits nothing.",
                    )
                ),
            ),
        )
        return status
    finally:
        if guard.read_text() != marker:
            raise RuntimeError("Guard ownership changed; retained")
        guard.unlink()


def run_screen(args):
    p = plan()
    root = OUTPUT / "screen_20261210"
    if root.exists():
        raise FileExistsError("The twelve-case claim has already been consumed")
    # The receipt must bind all current executable/plan files; a documentation
    # descendant cannot silently substitute another screening implementation.
    receipts = list(OUTPUT.glob("software*/test_result.json"))
    current = verify()["manifest_sha256"]
    applicable = [json.loads(f.read_text()) for f in receipts]
    if not any(
        r["exit_code"] == 0 and r["source"]["manifest_sha256"] == current for r in applicable
    ):
        raise PermissionError(
            "Current focused correctness PASS required before numerical execution"
        )
    if git(
        "status",
        "--porcelain",
        "--",
        "experiments",
        "tests/unit/test_a1_ext.py",
        "docs/computation/a1_ext/PLAN.json",
        "docs/computation/a1_ext/source_manifest.json",
        "tools/a1_ext.sh",
    ):
        raise PermissionError("Pin the screened executable in a clean committed revision first")
    root.mkdir()
    write(root / "claim.json", dict(revision=git("rev-parse", "HEAD"), plan=p, source=verify()))
    for segment in p["initial_segments"]:
        for variant in p["variants"]:
            status = dispatch(
                args, root / (segment + "-" + variant), segment=segment, variant=variant
            )
            if status["reason"] != "worker_exit" or status["returncode"] not in (0, 2):
                raise RuntimeError(
                    "Shared resource/implementation failure; matrix stopped without retry"
                )
    analyze_args = argparse.Namespace(**(vars(args) | dict(mode="analyze")))
    status = dispatch(analyze_args, OUTPUT / "analysis_initial", timeout=45, shared=True)
    if status["returncode"] != 0:
        raise RuntimeError("Initial retained analysis failed")
    result = json.loads((root / "analysis.json").read_text())
    for v in result["requested_heldout"]:
        status = dispatch(
            args, root / (p["heldout_segment"] + "-" + v), segment=p["heldout_segment"], variant=v
        )
        if status["reason"] != "worker_exit" or status["returncode"] not in (0, 2):
            raise RuntimeError("Heldout shared failure; no retry")
    if result["requested_heldout"]:
        status = dispatch(analyze_args, OUTPUT / "analysis_heldout", timeout=45, shared=True)
        if status["returncode"] != 0:
            raise RuntimeError("Heldout analysis failed")
    return 0


def jit_preconditions(args):
    if not args.final_readiness or args.output != OUTPUT / "final_jit01":
        raise PermissionError("Only the single claimed final_jit01 identity is authorized")
    current = verify()["manifest_sha256"]
    receipts = [json.loads(p.read_text()) for p in OUTPUT.glob("final_software*/test_result.json")]
    if not any(r["exit_code"] == 0 and r["source"]["manifest_sha256"] == current for r in receipts):
        raise PermissionError("Current source-bound focused correctness PASS required")
    if git(
        "status",
        "--porcelain",
        "--",
        "experiments",
        "tests/unit/test_a1_final.py",
        "tests/unit/test_a1_ext.py",
        "docs/computation/a1_ext/source_manifest.json",
    ):
        raise PermissionError("Commit the exact JIT implementation before dispatch")


def main():
    args = parser().parse_args()
    if (
        not 1 <= args.repetitions <= 200
        or not 1 <= args.solve_repetitions <= 3
        or not 1 <= args.warmups <= 5
    ):
        raise ValueError("Prepared bounded counts exceeded")
    if args.worker:
        return worker(args)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if args.mode == "screen":
        return run_screen(args)
    if args.mode in ("tests", "analyze", "jit-check"):
        if args.mode == "jit-check":
            jit_preconditions(args)
        folder = args.output or OUTPUT / (
            "software02" if args.mode == "tests" else "analysis_manual"
        )
        if folder.parent.resolve() != OUTPUT.resolve():
            raise ValueError("Fixed output root required")
        status = dispatch(
            args,
            folder,
            timeout=(
                90
                if args.mode == "jit-check"
                else 40
                if args.final_readiness
                else 60
                if args.mode == "tests"
                else 45
            ),
            shared=args.mode != "jit-check",
        )
        return status["returncode"] or (0 if status["reason"] == "worker_exit" else 1)
    if not (platform.system() == "Linux" and platform.machine() in ("aarch64", "arm64")):
        raise PermissionError(
            "No Pi execution in this assignment; prepared target launcher requires Linux ARM64"
        )
    manifest = json.loads((DOC / "pi_manifest.json").read_text())
    if args.authorization is None:
        raise PermissionError("A future Primary-authorized Pi execution contract is required")
    auth = json.loads(args.authorization.read_text())
    if (
        auth.get("status") != "AUTHORIZED"
        or auth.get("manifest_sha256") != digest(DOC / "pi_manifest.json")
        or auth.get("source_revision") != git("rev-parse", "HEAD")
    ):
        raise PermissionError("Missing exact source/manifest-bound future Pi authorization")
    # Pi gets its own future allowance, never debits/resets the consumed local ledger.
    from experiments.a1_ext.target import launch

    return launch(args, manifest, auth)


if __name__ == "__main__":
    raise SystemExit(main())
