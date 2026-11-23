"""Bound a single approved offline worker; no retry or output reuse."""

import argparse
import json
import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--source-manifest-sha", required=True)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    launch = runpy.run_path(str(directory / "launch.py"))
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
    )
    print(json.dumps(result))
    raise SystemExit(0 if result["complete"] else 1)
