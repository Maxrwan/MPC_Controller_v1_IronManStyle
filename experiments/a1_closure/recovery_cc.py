"""One-use reserve compiler with the Primary-approved recovery deadline."""

import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import traceback
from pathlib import Path
from time import monotonic, sleep

import psutil

from .compiler import main as denied_compiler
from .persistent import check

WATCHDOG = 870


def normalized_c(path):
    """Normalize only CasADi's per-build symbol prefix."""
    data = path.read_bytes()
    generated = b"#define CASADI_PREFIX(ID) " + path.stem.encode() + b"_ ## ID"
    check(
        data.count(generated) == 1,
        "AC-REC-GEN-01",
        "generated C",
        "one generated prefix",
        data.count(generated),
        "compare original generated C",
    )
    return hashlib.sha256(
        data.replace(generated, b"#define CASADI_PREFIX(ID) bound_ ## ID")
    ).hexdigest()


def main(args):
    if os.environ.get("APEX_CLOSURE_NATIVE_PHASE") != "installation":
        return denied_compiler(args)
    root = Path(os.environ["APEX_JIT_LOG_DIRECTORY"])
    worker = int(os.environ["APEX_JIT_WORKER_PID"])
    command = [os.environ["APEX_JIT_CC"], *args]
    stage = "compile" if "-c" in args else "link"
    wall = monotonic()
    peak, minimum, reason = 0, None, "returned"
    process = None
    try:
        with (root / f"{stage}.claim").open("x") as stream:
            json.dump(dict(phase=stage, command=command), stream)
        if stage == "compile":
            check(
                set(arg for arg in args if arg.startswith(("-O", "-f")))
                == {"-O2", "-fno-fast-math", "-ffp-contract=off", "-fPIC"},
                "AC-REC-FLAGS-01",
                "compiler",
                "original strict O2 compiler flags",
                args,
                "start recovery build",
            )
            source = next(Path(arg) for arg in args if arg.endswith(".c"))
            old = Path(os.environ["APEX_CLOSURE_ORIGINAL_C"])
            expected, observed = normalized_c(old), normalized_c(source)
            check(
                expected == observed,
                "AC-REC-GEN-02",
                "generated C",
                expected,
                observed,
                "compile identical reserve graph",
            )
            (root / "generated_identity.json").write_text(
                json.dumps(
                    dict(
                        original=old.name,
                        recovery=source.name,
                        normalized_sha256=observed,
                        equality="byte equality after replacing only the CasADi temporary symbol prefix",
                    ),
                    indent=2,
                )
                + "\n"
            )
            (root / "compiler_start.txt").write_text(str(wall) + "\n")
        deadline = float((root / "compiler_start.txt").read_text()) + WATCHDOG
        check(
            monotonic() < deadline,
            "AC-REC-CLOCK-01",
            "compiler watchdog",
            f"shared compile/link window {WATCHDOG} s",
            monotonic() - deadline,
            "invoke compiler/linker",
        )
        progress_at = 0.0
        with (
            (root / f"{stage}.log").open("xb") as log,
            (root / f"{stage}.progress.jsonl").open("x") as progress,
        ):
            process = subprocess.Popen(command, stdout=log, stderr=log, start_new_session=True)
            while process.poll() is None:
                now = monotonic()
                if not psutil.pid_exists(worker):
                    reason = "worker_gone"
                    break
                if now >= deadline:
                    reason = "compiler_watchdog"
                    break
                memory = psutil.virtual_memory()
                minimum = (
                    min(memory.available, minimum) if minimum is not None else memory.available
                )
                free = shutil.disk_usage(root).free
                try:
                    proc = psutil.Process(process.pid)
                    rows = [proc, *proc.children(recursive=True)]
                    rss, cpu = 0, 0.0
                    for item in rows:
                        try:
                            rss += item.memory_info().rss
                            times = item.cpu_times()
                            cpu += times.user + times.system
                        except psutil.NoSuchProcess:
                            continue
                except psutil.NoSuchProcess:
                    rss, cpu = 0, 0.0
                peak = max(peak, rss)
                if now >= progress_at:
                    progress.write(
                        json.dumps(
                            dict(
                                elapsed_s=now - wall,
                                sampled_cpu_s=cpu,
                                tree_rss_bytes=rss,
                                available_memory_bytes=memory.available,
                                free_storage_bytes=free,
                                log_bytes=log.tell(),
                            )
                        )
                        + "\n"
                    )
                    progress.flush()
                    progress_at = now + 5.0
                if memory.available < 2**30 or peak > memory.total // 2:
                    reason = "compiler_memory_pressure"
                    break
                if free < 2**30 or (root / f"{stage}.log").stat().st_size > 2**20:
                    reason = "free_disk_or_log_limit"
                    break
                sleep(0.05)
    except BaseException as error:
        reason = "blocked_compiler_operation"
        (root / f"{stage}.failure.json").write_text(
            json.dumps(
                dict(
                    diagnostic=getattr(error, "record", repr(error)),
                    traceback=traceback.format_exc(),
                ),
                indent=2,
            )
        )
        raise
    finally:
        if process is not None and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
        receipt = dict(
            phase=stage,
            command=command,
            reason=reason,
            wall_s=monotonic() - wall,
            returncode=None if process is None else process.returncode,
            peak_tree_rss_bytes=peak,
            minimum_available_memory_bytes=minimum,
            compiler_watchdog_s=WATCHDOG,
        )
        (root / f"{stage}.receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt["returncode"] if reason == "returned" else 124


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
