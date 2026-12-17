"""Own the one-use attempt and its aggregate subprocess wall budget."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def supervise(root, interpreter, harness, plant, replacement=None):
    root.mkdir(exist_ok=True)
    previous = root / "1"
    if replacement:
        first = json.loads((previous / "receipt.json").read_text())
        if first["returncode"] == 0:
            raise ValueError("Successful attempt cannot be repeated")
        budget = 300.0 - first["elapsed_s"]
        index = 2
    else:
        budget, index = 300.0, 1
    if budget <= 1:
        raise ValueError("Numerical allocation exhausted")
    folder = root / str(index)
    folder.mkdir()
    (folder / "claim.json").write_text(
        json.dumps(dict(index=index, budget_s=budget, diagnosed_defect=replacement))
    )
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    for key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        env[key] = "1"
    start = time.monotonic()
    with (folder / "worker.log").open("x") as log:
        process = subprocess.Popen(
            [interpreter, "-I", harness, str(folder / "journal.jsonl"), plant],
            cwd=folder,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            process.wait(timeout=budget - 1)
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            receipt = dict(
                returncode=process.returncode,
                elapsed_s=time.monotonic() - start,
                budget_s=budget,
                command=process.args,
            )
            (folder / "receipt.json").write_text(json.dumps(receipt, indent=2))
    return process.returncode


if __name__ == "__main__":
    root, interpreter, harness, plant, *replacement = sys.argv[1:]
    sys.exit(supervise(Path(root).resolve(), interpreter, harness, plant, *replacement))
