"""Small bounded compiler adapter used by CasADi's supported shell importer."""

import json
import os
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
                if monotonic() - start >= 35:
                    reason = "compiler_timeout"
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
    )
    path.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n")
    return record["returncode"] if reason == "returned" else 124


if __name__ == "__main__":
    raise SystemExit(compile_call(sys.argv[1:]))
