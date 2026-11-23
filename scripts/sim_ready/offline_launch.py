"""Bound a single approved offline worker; no retry or output reuse."""

import argparse
import json
import os
import runpy
import sys
from pathlib import Path


class WorkerSamples:
    def __init__(self):
        self.rows = []

    def __call__(self, pid):
        try:
            status = dict(
                line.split(":", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines()
            )
            fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        except FileNotFoundError:
            return None
        row = {
            "threads": int(status["Threads"]),
            "rss_bytes": int(status.get("VmRSS", "0 kB").split()[0]) * 1024,
            "cpu_seconds": (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK"),
        }
        self.rows.append(row)
        if row["threads"] > 1:
            return "WORKER_NATIVE_THREADS_EXCEED_SINGLE"
        if row["rss_bytes"] > 1073741824 or row["cpu_seconds"] >= 120:
            return "WORKER_RESOURCE_LIMIT"
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--source-manifest-sha", required=True)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    launch = runpy.run_path(str(directory / "launch.py"))
    samples = WorkerSamples()
    result = launch["supervise"](
        [
            sys.executable,
            "-P",
            "-S",
            str(directory / "offline_worker.py"),
            "--revision",
            args.revision,
            "--source-manifest-sha",
            args.source_manifest_sha,
            "--ledger",
            "/diagnostics",
            "--output",
            "/diagnostics/output",
        ],
        Path("/diagnostics/output"),
        observer=samples,
    )
    Path("/diagnostics/output/supervision_samples.json").write_text(json.dumps(samples.rows) + "\n")
    print(json.dumps(result))
    raise SystemExit(0 if result["complete"] else 1)
