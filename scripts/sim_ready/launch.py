"""Bound the isolated admission child and descendants; never run a smoke test."""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def process_group_exists(group):
    try:
        os.killpg(group, 0)
        return True
    except ProcessLookupError:
        return False


def supervise(command, output, *, wall_seconds=180, observer=None):
    if not 1 < wall_seconds <= 180:
        raise ValueError("Finite wall cap in (1,180] seconds required")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    start, reason = time.monotonic(), None
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment.pop("PYTHONHOME", None)
    environment.update(PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    for key in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
    ):
        environment[key] = "1"
    with (output / "probe.log").open("xb") as log:
        worker = subprocess.Popen(
            command, stdout=log, stderr=log, env=environment, start_new_session=True
        )
        try:
            while worker.poll() is None:
                if observer is not None:
                    reason = observer(worker.pid)
                    if reason is not None:
                        break
                if time.monotonic() - start >= wall_seconds - 1:
                    reason = "LAUNCH_THROUGH_CLEANUP_WALL_LIMIT"
                    break
                if (output / "probe.log").stat().st_size > 134000000:
                    reason = "OUTPUT_LIMIT"
                    break
                time.sleep(0.02)
        finally:
            if worker.poll() is None or process_group_exists(worker.pid):
                if reason is None:
                    reason = "SURVIVING_DESCENDANT"
                try:
                    os.killpg(worker.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            worker.wait(timeout=1)
    cleanup = not process_group_exists(worker.pid)
    result = {
        "exit_code": worker.returncode,
        "reason": reason,
        "cleanup_confirmed": cleanup,
        "wall_seconds": time.monotonic() - start,
        "complete": reason is None and cleanup and worker.returncode == 0,
    }
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    if (
        time.monotonic() - start > wall_seconds
        or sum(p.stat().st_size for p in output.iterdir() if p.is_file()) > 134217728
    ):
        result["complete"], result["reason"] = False, "FINALIZATION_LIMIT"
        (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--target", default="linux_arm64")
    parser.add_argument("--verify-interface", action="store_true")
    parser.add_argument("--source-manifest-sha")
    args = parser.parse_args()
    probe = Path(__file__).with_name("probe.py")
    command = [
        sys.executable,
        "-P",
        "-S",
        str(probe),
        "--site",
        args.site,
        "--revision",
        args.revision,
        "--target",
        args.target,
    ]
    if args.verify_interface:
        command.append("--verify-interface")
    if args.source_manifest_sha:
        command.extend(["--source-manifest-sha", args.source_manifest_sha])
    result = supervise(command, args.output)
    print(json.dumps(result))
    return 0 if result["complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
