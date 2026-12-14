"""Future Pi dispatch. This module confers no authorization to execute it."""

import json
import os
import shutil
import sys

from experiments.a1_ext.authority import OUTPUT, ROOT, digest, verify, write
from experiments.a1_ext.cli import environment


def runtime_versions():
    import importlib.metadata
    import platform
    import re

    lock = ROOT / "docs/computation/a1_pi/requirements.lock"
    expected = dict(re.findall(r"^([\w-]+)==([^\s]+)", lock.read_text(), re.M))
    actual = {name: importlib.metadata.version(name) for name in expected}
    if actual != expected or platform.python_version() != "3.12.14":
        raise RuntimeError("Pinned Python/dependency versions are required for the Pi benchmark")
    return dict(python=platform.python_version(), packages=actual)


def optional_jit(args, manifest, authorization):
    if not getattr(args, "include_jit", False):
        if "native_jit" in authorization:
            raise PermissionError("A native JIT authorization requires --include-jit")
        return None
    expected = manifest.get("optional_jit", {}).get("native_limits")
    if (
        not expected
        or args.mode not in ("all", "complete")
        or args.configuration
        or authorization.get("native_jit") != expected
    ):
        raise PermissionError("Exact optional native JIT authorization is required")
    return expected


def launch(args, manifest, authorization):
    from physics_refinement_v2.run import preflight

    from experiments.a1.supervision import supervise

    limits = manifest["proposed_future_resource_limits"]
    if authorization.get("mode") != args.mode:
        raise PermissionError("Future authorization must identify this single target mode")
    selected = [args.configuration] if args.configuration else manifest["configurations"]
    if authorization.get("configurations") != selected:
        raise PermissionError("Future authorization must bind selected configurations")
    if authorization.get("counts") != dict(
        repetitions=args.repetitions, warmups=args.warmups, solve_repetitions=args.solve_repetitions
    ):
        raise PermissionError("Future authorization must bind actual bounded counts")
    if authorization.get("resource_limits") != limits:
        raise PermissionError(
            "Future resource disposition must approve the prepared limits explicitly"
        )
    native_limits = optional_jit(args, manifest, authorization)
    versions = runtime_versions()
    checked = preflight(ROOT, aggregate_limit=3 * 2**30)
    sources = verify()
    if shutil.disk_usage(ROOT).free < limits["dispatch_free_bytes"]:
        raise OSError("Pi dispatch disk reservation unavailable")
    folder = args.output or OUTPUT / ("pi_" + args.mode)
    if not folder.resolve().is_relative_to(OUTPUT.resolve()) or folder.exists() or folder == OUTPUT:
        raise ValueError("Fresh output below computational_a1_ext required")
    folder.mkdir(parents=True)
    guard = OUTPUT / "MEASURED_ACTIVE"
    marker = json.dumps(
        dict(owner_pid=os.getpid(), authorization_sha256=digest(args.authorization))
    )
    with guard.open("x") as stream:
        stream.write(marker)
    try:
        write(
            folder / "invocation.json",
            dict(
                sources=sources,
                runtime_versions=versions,
                preflight=checked,
                authorization=authorization,
                manifest=manifest,
                mode=args.mode,
                counts=dict(
                    preparation=args.repetitions,
                    solve=args.solve_repetitions,
                    complete=args.solve_repetitions,
                    warmups=args.warmups,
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
            "--repetitions",
            str(args.repetitions),
            "--solve-repetitions",
            str(args.solve_repetitions),
            "--warmups",
            str(args.warmups),
        ]
        if args.configuration:
            command += ["--configuration", args.configuration]
        status = supervise(
            command,
            folder=folder,
            timeout=limits["wall_s"],
            cwd=ROOT,
            env=environment(),
            output_root=folder,
            aggregate_limit=limits["output_bytes"],
            minimum_free_bytes=limits["minimum_free_bytes"],
        )
        base_ok = status["reason"] == "worker_exit" and status["returncode"] == 0
        native_status = None
        write(folder / "exit.json", dict(supervisor=status, optional_native_jit=None))
        if native_limits and base_ok:
            # Deliberately finish the accepted benchmark before the optional worker.
            from experiments.a1_ext.target_jit import launch_optional

            try:
                native_status = launch_optional(folder, args.solve_repetitions, native_limits)
            except (OSError, ValueError, RuntimeError) as error:
                native_status = dict(outcome="unavailable", reason=repr(error))
        write(
            folder / "exit.json",
            dict(
                supervisor=status,
                optional_native_jit=native_status,
                scope=(
                    "Task observations are in benchmark_summary.json; resource exit is "
                    "not adoption or scientific acceptance."
                ),
            ),
        )
        return status["returncode"] or (0 if status["reason"] == "worker_exit" else 1)
    finally:
        if guard.read_text() != marker:
            raise RuntimeError("Guard ownership changed")
        guard.unlink()
