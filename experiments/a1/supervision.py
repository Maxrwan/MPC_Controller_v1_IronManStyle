"""A1-only bounded supervision, derived from the frozen V2 supervisor.

Adds a prospective shared export deadline and uses small durable exit metadata;
full partial-journal inspection is deferred to the bounded analysis process.
No numerical modules, controller logic or solver calls are present.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path
from time import monotonic

from physics_refinement_v2.evidence import MAX_OUTPUT_BYTES, atomic_json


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
    export_allowance_s=None,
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
    export_deadline = None
    export_boundary = folder / "export_boundary.json"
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
                if export_allowance_s is not None and export_boundary.exists():
                    boundary = json.loads(export_boundary.read_text())["monotonic_start_s"]
                    if not start <= boundary <= monotonic():
                        raise ValueError("Invalid export budget boundary")
                    export_deadline = boundary + export_allowance_s
                    reserve = min(1.0, export_allowance_s / 2)
                    if export_deadline - monotonic() <= reserve:
                        reason = "shared_analysis_export_timeout"
                        break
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
                    export_wait = (
                        0.25 if export_allowance_s is None else min(0.25, export_allowance_s / 20)
                    )
                    if export_deadline is not None:
                        export_wait = min(
                            export_wait,
                            max(
                                0.001,
                                export_deadline - monotonic() - min(1.0, export_allowance_s / 2),
                            ),
                        )
                    process.wait(timeout=min(0.25, remaining - grace, export_wait))
                except subprocess.TimeoutExpired:
                    pass
        except BaseException as exception:
            reason, error = "supervisor_interrupted_or_failed", repr(exception)
        finally:
            if process is not None and process.poll() is None:
                if reason == "shared_analysis_export_timeout":
                    process.kill()
                    killed = True
                else:
                    process.terminate()
                try:
                    cleanup_deadline = min(
                        start + timeout,
                        monotonic() + 0.5,
                        export_deadline if export_deadline is not None else start + timeout,
                    )
                    process.wait(timeout=max(0, cleanup_deadline - monotonic()))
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
    # Full journal parsing belongs to the bounded analysis allocation. Reading a
    # small existing durable status here avoids an unbounded post-deadline export.
    try:
        status = folder / "evidence_status.json"
        persisted = (
            json.loads(status.read_text())
            if status.exists()
            else dict(
                journal_retained=(folder / "execution.jsonl").exists(),
                checkpoint_inspection_deferred_to_analysis=True,
                unavailable_in_flight_data=True,
            )
        )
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
        shared_export_allowance_s=export_allowance_s,
        export_phase_observed=export_deadline is not None,
        evidence_log=str(log),
    )
    atomic_json(marker, result)
    return result
