"""Small bounded compiler adapter used by CasADi's supported shell importer."""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from time import monotonic, sleep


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
    if watchdog == 300:
        import psutil
    reason = "returned"
    process = None
    with os.fdopen(fd, "wb") as log:
        try:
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
                if watchdog == 300:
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
        phase="compile" if "-c" in arguments else "link",
        since_build_start_s=start - build_start,
        peak_tree_rss_bytes=peak_rss if watchdog == 300 else None,
        minimum_available_memory_bytes=minimum_available,
    )
    path.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n")
    return record["returncode"] if reason == "returned" else 124


if __name__ == "__main__":
    raise SystemExit(compile_call(sys.argv[1:]))
