"""Bounded Docker supervisor for the existing exact ARM64 runtime; no image rebuild."""

import argparse
import hashlib
import json
import shutil
import subprocess
import time
import uuid
from pathlib import Path

IMAGE = "sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3"


def launch(
    source, manifest_sha, revision, output, *, smoke=False, readiness=None, replacement_smoke=False
):
    if smoke and replacement_smoke:
        raise ValueError("ONE_EXPERIMENT_MODE_REQUIRED")
    experiment = smoke or replacement_smoke
    source, output = Path(source).resolve(), Path(output).resolve()
    manifest = source / "SIM_READY_SOURCE.json"
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != manifest_sha:
        raise ValueError("SOURCE_MANIFEST_TRUST_ANCHOR")
    if shutil.disk_usage(output.parent).free < 1073741824:
        raise ValueError("ONE_GIB_FREE_REQUIRED")
    image = json.loads(subprocess.check_output(["docker", "image", "inspect", IMAGE]))[0]
    if image["Id"] != IMAGE or image["Architecture"] != "arm64" or image["Os"] != "linux":
        raise ValueError("EXACT_ARM64_IMAGE_REQUIRED")
    output.mkdir(parents=True, exist_ok=False)
    name = "apex-v2-" + uuid.uuid4().hex[:12]
    command = [
        "docker",
        "run",
        "--rm",
        "--name",
        name,
        "--network",
        "none",
        "--cpus",
        "1",
        "--memory",
        "1g",
        "--memory-swap",
        "1g",
        "--pids-limit",
        "128",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,size=64m",
        "--mount",
        f"type=bind,src={source},dst=/source,readonly",
        "--mount",
        f"type=bind,src={output},dst=/diagnostics",
        "-e",
        "PYTHONHASHSEED=0",
        "-e",
        "PYTHONDONTWRITEBYTECODE=1",
        "--workdir",
        "/source",
        "--entrypoint",
        "python",
    ]
    if experiment:
        if readiness is None:
            raise ValueError("INDEPENDENT_READINESS_REQUIRED")
        readiness = Path(readiness).resolve()
        command.extend(["--mount", f"type=bind,src={readiness},dst=/readiness.json,readonly"])
        ledger = Path(__file__).resolve().parents[3] / (
            "results/sim_ready_v2_corrective/attempts"
            if replacement_smoke
            else "results/sim_ready_v2/attempts"
        )
        ledger_name = (
            "SIM_READY_V2_REPLACEMENT_2S_ATTEMPT.json"
            if replacement_smoke
            else "SIM_READY_V2_2S_ATTEMPT.json"
        )
        ledger.mkdir(parents=True, exist_ok=True)
        if (ledger / ledger_name).exists():
            raise ValueError("V2_ONE_SHOT_ALREADY_CLAIMED_NO_RETRY")
        command.extend(["--mount", f"type=bind,src={ledger},dst=/attempts"])
    command.extend(
        [
            IMAGE,
            "-P",
            "-S",
            "scripts/sim_ready/v2/worker.py",
            "--revision",
            revision,
            "--source-manifest-sha",
            manifest_sha,
            "--output",
            "/diagnostics/worker",
        ]
    )
    if experiment:
        command.extend(
            [
                "--replacement-smoke" if replacement_smoke else "--smoke",
                "--readiness",
                "/readiness.json",
                "--attempt-ledger",
                "/attempts/" + ledger_name,
            ]
        )
    started = time.monotonic()
    reason = None
    process = None
    try:
        with (output / "worker.log").open("wb") as log:
            process = subprocess.Popen(
                command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True
            )
            while process.poll() is None:
                elapsed = time.monotonic() - started
                total = sum(p.stat().st_size for p in output.rglob("*") if p.is_file())
                if (
                    elapsed > 180
                    or total > 134217728
                    or shutil.disk_usage(output).free < 1073741824
                ):
                    reason = "SUPERVISOR_WALL_OUTPUT_OR_DISK_LIMIT"
                    break
                time.sleep(0.25)
            if reason:
                subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, text=True, timeout=20)
        running = subprocess.run(
            ["docker", "ps", "-aq", "--filter", "name=^/" + name + "$"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        record = {
            "schema": "apex.supervisor/2",
            "source_revision": revision,
            "manifest_sha256": manifest_sha,
            "image": IMAGE,
            "scope": (
                "GENUINE_CORRECTIVE_REPLACEMENT"
                if replacement_smoke
                else "GENUINE_SMOKE"
                if smoke
                else "PREFLIGHT_ONLY"
            ),
            "exit_code": None if process is None else process.returncode,
            "reason": reason,
            "wall_seconds": time.monotonic() - started,
            "limits": {
                "wall_seconds": 180,
                "memory_bytes": 1073741824,
                "cpus": 1,
                "pids": 128,
                "output_bytes": 134217728,
                "tmp_bytes": 67108864,
            },
            "container_removed": running.returncode == 0 and not running.stdout.strip(),
            "automatic_retry": False,
            "launch_command": command,
        }
        (output / "supervisor.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", required=True)
    p.add_argument("--manifest-sha", required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--replacement-smoke", action="store_true")
    p.add_argument("--readiness")
    a = p.parse_args()
    result = launch(
        a.source,
        a.manifest_sha,
        a.revision,
        a.output,
        smoke=a.smoke,
        readiness=a.readiness,
        replacement_smoke=a.replacement_smoke,
    )
    print(json.dumps(result))
    raise SystemExit(
        0
        if result["exit_code"] == 0 and result["container_removed"] and not result["reason"]
        else 1
    )
