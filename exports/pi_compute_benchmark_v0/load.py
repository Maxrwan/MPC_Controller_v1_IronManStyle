#!/usr/bin/env python3
"""PI5-LOAD-01 wall-clock supervisor. Ordinary benchmark.py remains unchanged."""

import argparse
import fcntl
import json
import math
import os
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path

from common import ROOT, THREAD_ENV
from load_stats import VERSION, atomic_write, verify_package
from load_telemetry import Telemetry

GRACE_SECONDS = 5.0
WATCHDOG_SECONDS = 120.0


def duration_value(text):
    value = float(text)
    if not math.isfinite(value) or not 1 <= value <= 1800:
        raise argparse.ArgumentTypeError(
            "Wall duration must be finite and between 1 and 1800 seconds"
        )
    return value


def supervise(
    output,
    duration,
    identity,
    *,
    worker_command=None,
    watchdog=WATCHDOG_SECONDS,
    grace=GRACE_SECONDS,
):
    """Only tests supply worker_command; production CLI always launches the genuine worker."""
    import resource

    import psutil

    started, cpu_started = time.monotonic(), time.process_time()
    child_cpu_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    deadline = started + duration
    stop_requested = []

    def receive(number, frame):
        stop_requested[:] = [number]

    old_handlers = {
        number: signal.signal(number, receive) for number in (signal.SIGINT, signal.SIGTERM)
    }
    command = worker_command or [
        sys.executable,
        str(ROOT / "load_worker.py"),
        "--output",
        str(output),
        "--deadline",
        str(deadline),
    ]
    child = None
    tail = bytearray()
    last_publish = last_sample = 0.0
    reason, stop_at, forced, exception = None, None, False, None
    telemetry = None
    worker = None

    def snapshot(final=False):
        nonlocal worker
        path = output / "worker_summary.json"
        if path.is_file() and path.stat().st_size <= 4 * 1024 * 1024:
            try:
                worker = json.loads(path.read_text())
            except (OSError, ValueError):
                pass
        now = time.monotonic()
        actual = now - started
        status = "RUNNING"
        if final:
            if (
                reason == "duration_reached"
                and not forced
                and worker
                and worker.get("status") == "COMPLETE"
                and child is not None
                and child.poll() == 0
            ):
                status = "COMPLETE"
            elif (
                reason == "interrupted"
                and not forced
                and (
                    (
                        worker
                        and worker.get("status") == "INTERRUPTED"
                        and child is not None
                        and child.poll() in (0, 130)
                    )
                    or (
                        child is not None
                        and child.poll() == -signal.SIGTERM
                        and (worker is None or worker.get("status") in ("INITIALIZING", "RUNNING"))
                    )
                )
            ):
                status = "INTERRUPTED"
            else:
                status = "FAILED_OR_INCOMPLETE"
        metrics = (worker or {}).get("metrics", {})
        preparation = metrics.get("preparation_cpu", {}).get("sum_s")
        tracking = metrics.get("tvlqr_update_cpu", {}).get("sum_s")
        value = {
            "version": VERSION,
            "status": status,
            "requested_wall_duration_s": duration,
            "actual_wall_duration_s": actual,
            "duration_includes_setup": True,
            "scheduling": "saturated serial offline 2-s windows; "
            "not wall-clock-paced onboard execution",
            "summary_only": True,
            "stop_reason": reason,
            "forced_kill": forced,
            "exception": exception,
            "worker_exit_code": None if child is None else child.poll(),
            "watchdog_no_heartbeat_seconds": watchdog,
            "stop_grace_seconds": grace,
            "worker": worker,
            "simulated_driving_duration_s": (worker or {}).get("simulated_driving_duration_s"),
            "telemetry": telemetry.snapshot() if telemetry else None,
            "supervisor_process_cpu_s": time.process_time() - cpu_started,
            "controller_cpu_sums": {
                "preparation_including_prediction_and_gains": preparation,
                "tvlqr_update_excluding_validation": tracking,
            },
            "scope_notes": [
                "IPOPT adapter and prediction/preview/gain wall populations are "
                "subsets of preparation.",
                "TVLQR update excludes validation; validated-request metrics overlap both.",
                "Plant-step and other model diagnostics are separate simulation work.",
                "Window-loop totals include controller, simulation and instrumentation.",
                "Checkpoint instrumentation is measured; other probe overhead "
                "is not fully isolated.",
                "No perception process is launched or attributed by this load package.",
                "Approximate quantiles retain histogram bins; exact mean and maximum "
                "are sample aggregates.",
                "Hard kill can lose the current call and up to 10 s of aggregate checkpoints.",
            ],
            "identity": identity,
        }
        if final and child is not None:
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            value["children_process_cpu_s"] = (
                usage.ru_utime
                + usage.ru_stime
                - child_cpu_start.ru_utime
                - child_cpu_start.ru_stime
            )
            value["measured_process_core_seconds_per_elapsed_second"] = (
                value["children_process_cpu_s"] + value["supervisor_process_cpu_s"]
            ) / actual
        atomic_write(output / "summary.json", value)
        (output / "worker_tail.log").write_bytes(tail)
        return status

    try:
        snapshot()
        child = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env={**os.environ, **THREAD_ENV},
            start_new_session=True,
        )
        os.set_blocking(child.stdout.fileno(), False)
        telemetry = Telemetry(psutil.Process(child.pid), output)
        while child.poll() is None:
            now = time.monotonic()
            for _ in range(8):
                chunk = child.stdout.read(65536)
                if not chunk:
                    break
                tail.extend(chunk)
                if len(tail) > 16384:
                    del tail[:-16384]
            if now - last_sample >= 1:
                telemetry.sample()
                last_sample = now
            heartbeat = started
            path = output / "heartbeat.json"
            try:
                if path.stat().st_size <= 4096:
                    heartbeat = float(json.loads(path.read_text())["monotonic_s"])
            except (OSError, ValueError, KeyError, TypeError):
                pass
            if reason is None:
                if stop_requested:
                    reason = "interrupted"
                elif now >= deadline:
                    reason = "duration_reached"
                elif now - heartbeat >= watchdog:
                    reason = "watchdog_expired"
                if reason:
                    stop_at = now
                    try:
                        os.killpg(child.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
            elif now - stop_at >= grace:
                forced = True
                os.killpg(child.pid, signal.SIGKILL)
            if now - last_publish >= 5:
                snapshot()
                last_publish = now
            time.sleep(0.1)
        child.wait()
        chunk = child.stdout.read()
        if chunk:
            tail.extend(chunk)
            del tail[:-16384]
        if reason is None:
            path = output / "worker_summary.json"
            finished = json.loads(path.read_text()) if path.exists() else {}
            reason = (
                "duration_reached"
                if finished.get("status") == "COMPLETE" and time.monotonic() >= deadline
                else "worker_ended_early"
            )
    except BaseException as error:
        exception = repr(error)[:7900]
        reason = "supervisor_exception"
    finally:
        if child is not None:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                forced = True
            child.stdout.close()
        status = snapshot(final=True)
        for number, handler in old_handlers.items():
            signal.signal(number, handler)
    return 0 if status == "COMPLETE" else 130 if status == "INTERRUPTED" else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=duration_value)
    parser.add_argument("--summary-only", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check-package", action="store_true")
    parser.add_argument("--expected-identity")
    args = parser.parse_args()
    identity = verify_package(args.expected_identity or os.environ.get("APEX_LOAD_IDENTITY"))
    if args.check_package:
        print(
            json.dumps(
                {
                    "version": VERSION,
                    "identity": identity["manifest_sha256"],
                    "source_check": "PASS",
                }
            )
        )
        return 0
    if args.duration is None or not args.summary_only:
        parser.error("Load mode requires --duration SECONDS --summary-only")
    if platform.system() != "Linux" or platform.machine() not in ("aarch64", "arm64"):
        parser.error("Use the separately versioned Linux ARM64 image")
    output = (args.output or ROOT / "results" / f"load-{int(time.time())}").resolve()
    if not output.is_relative_to((ROOT / "results").resolve()):
        parser.error("Output must be inside this package's results directory")
    output.mkdir(parents=True, exist_ok=True)
    if any(
        p.name
        not in ("host.txt", "host-telemetry.json", "host-telemetry.json.tmp", "container.cid")
        for p in output.iterdir()
    ):
        parser.error("Refusing to overwrite existing load evidence")
    with (ROOT / "results/.benchmark.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Another benchmark owns this results directory")
        (output / "RUNNING").write_text(str(os.getpid()))
        identity.update(
            image_id=os.environ.get("APEX_LOAD_IMAGE_ID"),
            image_tag=os.environ.get("APEX_LOAD_IMAGE_TAG"),
            uname=list(platform.uname()),
            cpu_count=os.cpu_count(),
        )
        result = supervise(output, args.duration, identity)
        (output / "RUNNING").rename(output / "FINISHED")
        print(json.dumps({"output": str(output), "exit_code": result}))
        return result


if __name__ == "__main__":
    raise SystemExit(main())
