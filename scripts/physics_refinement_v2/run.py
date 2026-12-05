"""Serialize a fresh bounded worker; preserve durable evidence on interruption/timeout."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from time import monotonic

from threading_study.config import ROOT, environment

from physics_refinement_v2.evidence import MAX_OUTPUT_BYTES, atomic_json, inspect_journal


def preflight(root=ROOT, *, aggregate_limit=None):
    """Mandatory checks raise before guard acquisition or any worker dispatch."""
    import psutil

    root = Path(root)
    if aggregate_limit is None:
        aggregate_limit = MAX_OUTPUT_BYTES
    if shutil.disk_usage(root).free < 2**30:
        raise ValueError("1GiB disk floor")
    output_bytes = sum(
        p.stat().st_size for p in (root / "results/physics_refinement_v2").rglob("*") if p.is_file()
    )
    if output_bytes > aggregate_limit:
        raise ValueError("Aggregate output budget exceeded before dispatch")
    inventory = subprocess.check_output(
        ["git", "worktree", "list", "--porcelain"], cwd=root, text=True
    )
    roots = {
        root.resolve(),
        *(
            Path(line[9:]).resolve()
            for line in inventory.splitlines()
            if line.startswith("worktree ")
        ),
    }
    inactive = []
    for tree in sorted(roots):
        for pattern in ("MEASURED_ACTIVE", "D3_ACTIVE"):
            for marker in sorted((tree / "results").rglob(pattern)):
                # Only explicit inactive JSON fixtures are excluded. Unknown, stale,
                # malformed, unreadable or active markers remain blocking evidence.
                try:
                    value = json.loads(marker.read_text())
                except (ValueError, UnicodeError):
                    value = None
                if isinstance(value, dict) and value.get("active") is False:
                    inactive.append(str(marker))
                else:
                    raise ValueError("Conflicting experiment guard: " + str(marker))
    for process in psutil.process_iter(["pid", "name"]):
        try:
            if process.pid == os.getpid():
                continue
            observed_name = process.info["name"]
            if not observed_name:
                raise ValueError("Process inventory unavailable: " + str(process.pid))
            name = observed_name.lower()
            if any(tag in name for tag in ("python", "pytest", "streamlit", "ipopt", "benchmark")):
                raise ValueError("Competing numerical-capable process: " + str(process.pid))
        except psutil.NoSuchProcess:
            continue
    return dict(
        passed=True,
        worktrees_checked=[str(p) for p in sorted(roots)],
        explicit_inactive_fixtures=inactive,
        task_output_bytes=output_bytes,
        aggregate_output_limit_bytes=aggregate_limit,
        free_bytes=shutil.disk_usage(root).free,
        competing_processes=[],
    )


def supervise(
    command,
    *,
    folder,
    timeout,
    cwd=None,
    env=None,
    output_root=None,
    aggregate_limit=None,
    minimum_free_bytes=2**30,
):
    """Testable with a nonnumerical child. This function does not authorize a case."""
    folder = Path(folder)
    if aggregate_limit is None:
        aggregate_limit = MAX_OUTPUT_BYTES
    marker = folder.with_name(folder.name + ".supervisor.json")
    log = folder.with_name(folder.name + ".worker.log")
    if marker.exists() or log.exists():
        raise ValueError("Supervisor evidence identity already consumed")
    start = monotonic()
    grace = min(1.0, timeout / 10)
    process, reason, killed = None, "worker_exit", False
    error = None
    free_observations = []

    def disk_available():
        if output_root is None:
            return True
        free = shutil.disk_usage(output_root).free
        free_observations.append(dict(wall_s=monotonic() - start, free_bytes=free))
        return free >= minimum_free_bytes

    with log.open("xb") as stream:
        try:
            process = subprocess.Popen(
                command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT
            )
            while process.poll() is None:
                remaining = start + timeout - monotonic()
                if remaining <= grace:
                    reason = "supervisor_timeout"
                    break
                if not disk_available():
                    reason = "free_disk_floor_exceeded"
                    break
                if (
                    output_root is not None
                    and sum(p.stat().st_size for p in Path(output_root).rglob("*") if p.is_file())
                    > aggregate_limit
                ):
                    reason = "output_budget_exceeded"
                    break
                try:
                    process.wait(timeout=min(0.25, remaining - grace))
                except subprocess.TimeoutExpired:
                    pass
        except BaseException as exception:
            reason, error = "supervisor_interrupted_or_failed", repr(exception)
        finally:
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=max(0, start + timeout - monotonic()))
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                    killed = True
            stream.flush()
            os.fsync(stream.fileno())
    if (
        output_root is not None
        and sum(p.stat().st_size for p in Path(output_root).rglob("*") if p.is_file())
        > aggregate_limit
    ):
        reason = "output_budget_exceeded"
    if not disk_available():
        reason = "free_disk_floor_exceeded"
    try:
        persisted = inspect_journal(folder)
        persisted.pop("records")
    except (ValueError, OSError) as exception:
        persisted = dict(journal_error=repr(exception), unavailable_in_flight_data=True)
    result = dict(
        reason=reason,
        error=error,
        command=command,
        returncode=None if process is None else process.returncode,
        forced_kill=killed,
        wall_s=monotonic() - start,
        wall_limit_s=timeout,
        aggregate_output_limit_bytes=aggregate_limit,
        minimum_free_disk_bytes=minimum_free_bytes,
        disk_free_observations=free_observations,
        minimum_observed_free_disk_bytes=(
            min(item["free_bytes"] for item in free_observations) if free_observations else None
        ),
        shutdown_reserve_s=grace,
        persisted_evidence=persisted,
        # Parent cannot assert that unpersisted/in-flight observations survived.
        scientific_pass=False,
        evidence_log=str(log),
    )
    atomic_json(marker, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("worker_arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 600 or not args.worker_arguments:
        parser.error("Require worker arguments and timeout in 1..600 seconds")
    output_parser = argparse.ArgumentParser(add_help=False)
    output_parser.add_argument("--output", type=Path, required=True)
    output_parser.add_argument("--case-id")
    selected, _ = output_parser.parse_known_args(args.worker_arguments)
    if args.worker_arguments[0] == "case":
        from physics_refinement_v2.execution_plan import prepared_case, require_case_execution

        require_case_execution(case_id=selected.case_id, output=selected.output, phase="supervisor")

        case = prepared_case(selected.case_id)
        limit = 180 if case["completion"]["kind"] == "window" else 600
        if args.timeout > limit:
            raise ValueError("Prepared case wall budget exceeded")
    if selected.output.exists():
        raise ValueError("A fresh output identity is required")
    checked = preflight()
    guard = ROOT / "results/physics_refinement_v2/MEASURED_ACTIVE"
    guard.parent.mkdir(parents=True, exist_ok=True)
    with guard.open("x") as stream:
        stream.write(f"owner_pid={os.getpid()}\n")
    try:
        atomic_json(selected.output.with_name(selected.output.name + ".preflight.json"), checked)
        outcome = supervise(
            [sys.executable, "-m", "physics_refinement_v2.worker", *args.worker_arguments],
            folder=selected.output,
            timeout=args.timeout,
            cwd=ROOT,
            output_root=guard.parent,
            env={
                **environment(1),
                "PYTHONPATH": os.pathsep.join([str(ROOT / "scripts"), str(ROOT / "src")]),
                "APEX_PHYSICS_V2_GUARD_OWNER": str(os.getpid()),
            },
        )
        raise SystemExit(outcome["returncode"] if outcome["reason"] == "worker_exit" else 124)
    finally:
        guard.unlink()


if __name__ == "__main__":
    main()
