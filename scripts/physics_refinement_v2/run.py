"""Serialize one fresh experimental worker with a bounded wall/output budget.

No automatic matrix or retry: use a fresh named output for each authorized case.
The stopped full-lap branch requires Engineering Review before another attempt.
"""

import argparse
import os
import shutil
import subprocess
import sys

from threading_study.config import ROOT, environment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("worker_arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 600 or not args.worker_arguments:
        parser.error("Require worker arguments and timeout in1..600 seconds")
    if shutil.disk_usage(ROOT).free < 2**30:
        raise ValueError("1GiB disk floor")
    guard = ROOT / "results/physics_refinement_v2/MEASURED_ACTIVE"
    guard.parent.mkdir(parents=True, exist_ok=True)
    for pattern in ("MEASURED_ACTIVE", "D3_ACTIVE"):
        if list((ROOT / "results").rglob(pattern)):
            raise ValueError("Conflicting experiment guard")
    with guard.open("x") as stream:
        stream.write(f"owner_pid={os.getpid()}\n")
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "physics_refinement_v2.worker", *args.worker_arguments],
            cwd=ROOT,
            env={
                **environment(1),
                "PYTHONPATH": os.pathsep.join([str(ROOT / "scripts"), str(ROOT / "src")]),
                "APEX_PHYSICS_V2_GUARD_OWNER": str(os.getpid()),
            },
            timeout=args.timeout,
        )
        if sum(p.stat().st_size for p in guard.parent.rglob("*") if p.is_file()) > 512 * 2**20:
            raise RuntimeError("512MiB task output budget exceeded; preserve evidence")
        raise SystemExit(completed.returncode)
    finally:
        guard.unlink()


if __name__ == "__main__":
    main()
