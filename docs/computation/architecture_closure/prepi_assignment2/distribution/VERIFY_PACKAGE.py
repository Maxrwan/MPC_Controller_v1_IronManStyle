"""Verify the transferred files or read one selected Linux process signature."""

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify():
    paths = set()
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        relative = Path(name)
        path = ROOT / relative
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or name in paths
            or not re.fullmatch(r"[0-9a-f]{64}", expected)
            or not path.is_file()
            or path != path.resolve()
            or digest(path) != expected
        ):
            raise ValueError(f"package checksum or path mismatch: {name}")
        paths.add(name)
    if (
        not {"launch.sh", "VERIFY_PACKAGE.py", "RELEASE.json", "AUTHORIZATION_REQUEST.json"}
        <= paths
    ):
        raise ValueError("missing required package bindings")
    release = json.loads((ROOT / "RELEASE.json").read_bytes())
    plan = "repository/docs/computation/architecture_closure/prepi_assignment2/TARGET_PLAN.json"
    if plan not in paths or digest(ROOT / plan) != release["plan_sha256"]:
        raise ValueError("final target plan differs from the release record")
    print(f"Package checksums passed ({len(paths)} files).", flush=True)


def workload(label, pid, index):
    if pid < 1 or index < 0 or not label.strip():
        raise ValueError("provide a nonempty label, positive PID and zero-based argument index")
    try:
        import psutil
    except ImportError as error:
        raise ValueError(
            "use the pinned environment with psutil for workload collection"
        ) from error
    try:
        process = psutil.Process(pid)
        name = process.name()
        argv = process.cmdline()
        if not process.is_running() or not name or index >= len(argv) or not argv[index]:
            raise ValueError("process identity changed or the selected command argument is missing")
    except psutil.Error as error:
        raise ValueError(f"cannot inspect the selected process: {error}") from error
    print(json.dumps({"label": label, "process_name": name, "argv_token": argv[index]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action")
    collect = sub.add_parser("workload")
    collect.add_argument("label")
    collect.add_argument("pid", type=int)
    collect.add_argument("zero_based_argument_index", type=int)
    args = parser.parse_args()
    try:
        if args.action == "workload":
            workload(args.label, args.pid, args.zero_based_argument_index)
        else:
            verify()
    except (OSError, ValueError, IndexError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
