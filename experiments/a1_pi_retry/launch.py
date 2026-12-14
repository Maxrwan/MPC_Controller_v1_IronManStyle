"""Public Raspberry Pi JIT-only CLI. The target worker is always supervised."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import traceback
from time import monotonic

from experiments.a1_ext.authority import digest, write

from .contract import (
    LIMITS,
    OUT,
    ROOT,
    RetryFailure,
    check,
    check_authorization,
    read,
    source_contract,
)


def check_platform():
    from pathlib import Path

    model_path = Path("/proc/device-tree/model")
    model = (
        model_path.read_text(errors="replace").rstrip("\x00\n") if model_path.is_file() else None
    )
    host = dict(os=platform.system(), architecture=platform.machine(), board=model)
    check(
        host["os"] == "Linux"
        and host["architecture"] in ("aarch64", "arm64")
        and model
        and "Raspberry Pi 5" in model,
        "PI-JIT-HOST-01",
        "target environment",
        "preflight",
        "Linux ARM64 Raspberry Pi 5",
        host,
        "launch target worker",
    )
    return host


def memory_observer(event, folder, report):
    """Sample from the parent; clocks and thread count of the worker remain untouched."""
    import psutil

    while not event.wait(0.05):
        marker = folder / "phase.json"
        if not marker.exists():
            continue
        try:
            phase = read(marker)
            process = psutil.Process(phase["pid"])
            if process.ppid() != os.getpid():
                continue
            rss = process.memory_info().rss
        except (OSError, ValueError, psutil.Error) as error:
            if not isinstance(error, psutil.NoSuchProcess):
                report["sampling_errors"].append(repr(error))
            continue
        row = report[phase["phase"]]
        row["samples"] += 1
        row["peak_worker_rss_bytes"] = max(row["peak_worker_rss_bytes"] or 0, rss)


def bounded_run(authorization_path):
    from physics_refinement_v2.run import preflight

    from experiments.a1.supervision import supervise
    from experiments.a1_ext.cli import environment
    from experiments.a1_ext.target import runtime_versions

    source, manifest_sha256 = source_contract()
    try:
        authorization = read(authorization_path)
    except (OSError, ValueError) as error:
        raise RetryFailure(
            "PI-JIT-AUTH-02",
            "Primary approval",
            "preflight",
            "readable approved JSON",
            repr(error),
            "read authorization",
        ) from error
    check_authorization(authorization, source["revision"], manifest_sha256)
    host = check_platform()
    try:
        versions = runtime_versions()
    except Exception as error:
        import re
        from importlib.metadata import PackageNotFoundError, version

        lock = ROOT / "docs/computation/a1_pi/requirements.lock"
        expected = dict(re.findall(r"^([\w-]+)==([^\s]+)", lock.read_text(), re.M))
        observed = {}
        for package in expected:
            try:
                observed[package] = version(package)
            except PackageNotFoundError:
                observed[package] = None
        raise RetryFailure(
            "PI-JIT-RUNTIME-01",
            "pinned Python and wheels",
            "preflight",
            dict(python="3.12.14", packages=expected),
            dict(python=platform.python_version(), packages=observed, exception=repr(error)),
            "validate installed numerical environment",
        ) from error
    try:
        checked = preflight(ROOT, aggregate_limit=3 * 2**30)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise RetryFailure(
            "PI-JIT-PREFLIGHT-01",
            "workload and resource exclusion",
            "preflight",
            "no competing workloads or active guards and intact storage floor",
            repr(error),
            "reserve native retry",
        ) from error
    free = shutil.disk_usage(ROOT).free
    check(
        free >= LIMITS["dispatch_free_bytes"],
        "PI-JIT-DISK-01",
        "filesystem",
        "preflight",
        dict(free_bytes_minimum=LIMITS["dispatch_free_bytes"]),
        dict(free_bytes=free),
        "reserve native retry",
    )
    check(
        not OUT.exists() and not OUT.is_symlink(),
        "PI-JIT-OUTPUT-01",
        "one-use output",
        "preflight",
        "fresh output identity",
        str(OUT),
        "reserve native retry",
    )
    tool = shutil.which("cc")
    check(
        tool is not None,
        "PI-JIT-CC-03",
        "native compiler",
        "preflight",
        "cc on PATH",
        tool,
        "reserve native retry",
    )

    target = subprocess.check_output([tool, "-dumpmachine"], text=True, timeout=5).strip()
    check(
        target.startswith("aarch64"),
        "PI-JIT-CC-04",
        "native compiler",
        "preflight",
        "native ARM64 compiler target",
        target,
        "reserve native retry",
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    lock = OUT.parent / "MEASURED_ACTIVE"
    owner = dict(
        pid=os.getpid(),
        manifest_sha256=manifest_sha256,
        authorization_sha256=digest(authorization_path),
        experiment=OUT.name,
    )
    try:
        with lock.open("x") as stream:
            json.dump(owner, stream)
    except FileExistsError as error:
        raise RetryFailure(
            "PI-JIT-GUARD-01",
            "workload exclusion",
            "preflight",
            "fresh exclusive guard",
            str(lock),
            "reserve native retry",
        ) from error

    try:
        folder = OUT / "native"
        folder.mkdir(parents=True, exist_ok=False)
        write(
            OUT / "claim.json",
            dict(
                source=source,
                setup_start_monotonic_s=monotonic(),
                authorization=authorization,
                host=host,
                runtime=versions,
                guard=owner,
                manifest_sha256=manifest_sha256,
                preflight=checked,
                cc=tool,
                compiler_target=target,
            ),
        )
        report = dict(
            sampling_interval_s=0.05,
            sampling_errors=[],
            **{name: dict(samples=0, peak_worker_rss_bytes=None) for name in ("setup", "timing")},
        )
        done = threading.Event()
        sampler = threading.Thread(target=memory_observer, args=(done, folder, report))
        env = environment()
        env["TMPDIR"] = str(folder)
        sampler.start()
        try:
            result = supervise(
                [sys.executable, "-B", "-m", "experiments.a1_pi_retry.worker", str(folder)],
                folder=folder,
                timeout=LIMITS["setup_wall_s"] + LIMITS["timing_wall_s"],
                cwd=ROOT,
                env=env,
                output_root=OUT,
                aggregate_limit=LIMITS["output_bytes"],
                minimum_free_bytes=LIMITS["minimum_free_bytes"],
                export_allowance_s=LIMITS["timing_wall_s"],
            )
        finally:
            done.set()
            sampler.join()
            write(OUT / "memory.json", report)
        outcome_path = folder / "result.json"
        outcome = read(outcome_path)["outcome"] if outcome_path.exists() else None
        successful = result["reason"] == "worker_exit" and result["returncode"] == 0
        qualified = successful and outcome == "completed" and report["timing"]["samples"] > 0
        last_phase = (
            read(folder / "phase.json")["phase"] if (folder / "phase.json").exists() else "startup"
        )
        status = dict(
            outcome=outcome,
            qualified=qualified,
            source=source,
            last_phase=last_phase,
            supervisor=result,
        )
        if not qualified:
            status["diagnostic"] = RetryFailure(
                "PI-JIT-RESULT-01",
                "bounded native worker",
                last_phase,
                dict(
                    reason="worker_exit", returncode=0, outcome="completed", timing_rss_samples=">0"
                ),
                dict(
                    reason=result["reason"],
                    returncode=result["returncode"],
                    outcome=outcome,
                    memory=report,
                ),
                "qualify native JIT-only result",
            ).details
        write(OUT / "exit.json", status)
        print(json.dumps(dict(output=str(OUT), qualified=qualified, outcome=outcome)))
        return 0 if qualified else 2
    finally:
        check(
            read(lock) == owner,
            "PI-JIT-GUARD-02",
            "workload exclusion",
            "cleanup",
            owner,
            read(lock),
            "release owned measurement guard",
        )
        lock.unlink()


def main():
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--verify-source", action="store_true")
    options.add_argument("--authorization", type=Path)
    args = parser.parse_args()
    try:
        if args.verify_source:
            from experiments.a1_ext.target import runtime_versions

            source, manifest = source_contract()
            print(
                json.dumps(
                    dict(
                        source=source,
                        retry_manifest_sha256=manifest,
                        runtime=runtime_versions(),
                    ),
                    indent=2,
                )
            )
            return 0
        return bounded_run(args.authorization.resolve())
    except Exception as error:
        failure = (
            error
            if isinstance(error, RetryFailure)
            else RetryFailure(
                "PI-JIT-LAUNCH-01",
                "retry launcher",
                "preflight or supervisor",
                "intact environment, authorization and bounded execution",
                repr(error),
                "launch retry",
            )
        )
        print(
            json.dumps(dict(**failure.details, traceback=traceback.format_exc()), indent=2),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
