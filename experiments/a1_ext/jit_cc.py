"""Small bounded compiler adapter used by CasADi's supported shell importer."""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import traceback
from datetime import datetime
from pathlib import Path
from time import monotonic, sleep


def source_emission(arguments):
    """Observe emitted bytes without assuming CasADi exposes its in-memory codegen clock."""
    source = next((Path(arg) for arg in arguments if arg.endswith(".c")), None)
    if source is None:
        return dict(status="unavailable", reason="Compiler arguments contain no C source")
    try:
        birth = subprocess.check_output(
            ["stat", "--format=%w", str(source)], text=True, timeout=2
        ).strip()
        date, clock, zone = birth.split()
        whole, _, decimal = clock.partition(".")
        birth_s = int(datetime.fromisoformat(f"{date}T{whole}{zone}").timestamp())
        ns = birth_s * 10**9 + int(decimal.ljust(9, "0") or "0")
        final = source.stat()
        if final.st_mtime_ns < ns:
            raise ValueError("Source modification precedes file creation")
        return dict(
            status="observed",
            created_unix_ns=ns,
            final_write_unix_ns=final.st_mtime_ns,
            emission_wall_s=(final.st_mtime_ns - ns) / 1e9,
            bytes=final.st_size,
        )
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return dict(status="unavailable", exception=repr(error), traceback=traceback.format_exc())


def compile_call(arguments):
    root = Path(os.environ["APEX_JIT_LOG_DIRECTORY"])
    worker = int(os.environ["APEX_JIT_WORKER_PID"])
    cc = os.environ["APEX_JIT_CC"]
    if any(
        a
        in (
            "-Ofast",
            "-ffast-math",
            "-funsafe-math-optimizations",
            "-ffinite-math-only",
            "-ffp-contract=fast",
        )
        for a in arguments
    ):
        raise ValueError("Unsafe floating-point compiler flag")
    fd, path = tempfile.mkstemp(prefix="compiler-", suffix=".log", dir=root)
    path = Path(path)
    start = monotonic()
    build_start = float(os.environ.get("APEX_JIT_BUILD_START", start))
    watchdog = int(os.environ.get("APEX_JIT_WATCHDOG_S", "35"))
    first = root / "first_compiler_start.txt"
    if not first.exists():
        first.write_text(str(start) + "\n")
    deadline = float(first.read_text()) + watchdog
    peak_rss = 0
    minimum_available = None
    monitor_resources = watchdog in (300, 600)
    phase = "compile" if "-c" in arguments else "link"
    emission = None
    if monitor_resources:
        import psutil
    reason = "returned"
    diagnostic = None
    process = None
    with os.fdopen(fd, "wb") as log:
        try:
            if watchdog == 600:
                # Each stage is a fresh, one-use identity even if the subprocess fails.
                with (root / f"retry-{phase}.claim").open("x") as claim:
                    claim.write(str(start) + "\n")
                if phase == "compile":
                    emission = source_emission(arguments)
                if monotonic() >= deadline:
                    raise TimeoutError("Shared compiler/linker watchdog expired before dispatch")
            process = subprocess.Popen(
                [cc, *arguments], stdout=log, stderr=log, start_new_session=True
            )
            while process.poll() is None:
                try:
                    os.kill(worker, 0)
                except ProcessLookupError:
                    reason = "worker_gone"
                    break
                if monotonic() >= deadline:
                    reason = "compiler_timeout"
                    break
                if monitor_resources:
                    memory = psutil.virtual_memory()
                    minimum_available = min(minimum_available or memory.available, memory.available)
                    try:
                        parent = psutil.Process(process.pid)
                        rss = sum(
                            row.memory_info().rss
                            for row in (parent, *parent.children(recursive=True))
                        )
                    except psutil.NoSuchProcess:
                        rss = 0
                    peak_rss = max(peak_rss, rss)
                    if memory.available < 2**30 or peak_rss > memory.total // 2:
                        reason = "compiler_memory_pressure"
                        break
                    if shutil.disk_usage(root).free < 2**30:
                        reason = "free_disk_floor_exceeded"
                        break
                if path.stat().st_size > 2**20:
                    reason = "compiler_log_limit"
                    break
                sleep(0.05)
        except OSError as error:
            if watchdog != 600:
                raise
            reason = "compiler_dispatch_blocked"
            diagnostic = dict(
                id="PI-JIT-CC-01",
                module="CasADi compiler wrapper",
                phase=phase,
                expected="one fresh compiler or linker launch within the shared 600 s deadline",
                actual=repr(error),
                operation=f"{phase} generated NLP code",
                traceback=traceback.format_exc(),
            )
        finally:
            if process is not None and process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
    record = dict(
        command=[cc, *arguments],
        wall_s=monotonic() - start,
        reason=reason,
        returncode=None if process is None else process.returncode,
        worker_pid=worker,
        phase=phase,
        since_build_start_s=start - build_start,
        peak_tree_rss_bytes=peak_rss if monitor_resources else None,
        minimum_available_memory_bytes=minimum_available,
    )
    if watchdog == 600:
        if reason != "returned" or record["returncode"] != 0:
            record["diagnostic"] = diagnostic or dict(
                id="PI-JIT-CC-02",
                module="CasADi compiler wrapper",
                phase=phase,
                expected="exit code 0 within resource limits",
                actual=dict(
                    reason=reason,
                    returncode=record["returncode"],
                    available_memory_bytes=minimum_available,
                    peak_tree_rss_bytes=peak_rss,
                ),
                operation=f"{phase} generated NLP code",
                log=path.name,
            )
        if phase == "compile":
            record["source_file_emission"] = emission
    path.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n")
    return record["returncode"] if reason == "returned" else 124


if __name__ == "__main__":
    raise SystemExit(compile_call(sys.argv[1:]))
