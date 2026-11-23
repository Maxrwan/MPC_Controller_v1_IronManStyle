"""Run admission and the scripted API from a hash-bound exported Control bundle."""

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path
from uuid import uuid4

IMAGE = "sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3"
TARGET = "linux_arm64_py31214"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect_bundle(folder, manifest_sha):
    folder = Path(folder).resolve()
    manifest = folder / "BUNDLE.json"
    if len(manifest_sha) != 64 or manifest.is_symlink() or sha(manifest) != manifest_sha:
        raise ValueError("Bundle trust anchor mismatch")
    data = json.loads(manifest.read_text())
    if (
        data.get("schema") != "apex.sim-ready.control-handoff/1"
        or data.get("image_id") != IMAGE
        or data.get("target") != TARGET
    ):
        raise ValueError("Unsupported Control deployment identity")
    members = data["members"]
    found = {str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file()}
    if found != set(members) | {"BUNDLE.json", "CHECKSUMS.sha256"}:
        raise ValueError("Bundle file inventory mismatch")
    for name, digest in members.items():
        path = folder / name
        if path.is_symlink() or not path.resolve().is_relative_to(folder) or sha(path) != digest:
            raise ValueError("Bundle member mismatch: " + name)
    if sha(folder / "source/SIM_READY_SOURCE.json") != data["source_manifest_sha256"]:
        raise ValueError("Source-export trust anchor mismatch")
    source = json.loads((folder / "source/SIM_READY_SOURCE.json").read_text())
    if source["revision"] != data["source_revision"]:
        raise ValueError("Source revision mismatch")
    expected = {**members, "BUNDLE.json": manifest_sha}
    checksum_lines = {
        line.split("  ", 1)[1]: line.split("  ", 1)[0]
        for line in (folder / "CHECKSUMS.sha256").read_text().splitlines()
    }
    if checksum_lines != expected:
        raise ValueError("Bundle checksums mismatch")
    return data


def image_admission():
    observed = json.loads(
        subprocess.check_output(["docker", "image", "inspect", IMAGE], timeout=10, text=True)
    )[0]
    if observed["Id"] != IMAGE or observed["Os"] != "linux" or observed["Architecture"] != "arm64":
        raise ValueError("Wrong Docker image/platform; the pinned image must be loaded locally")
    return {key: observed[key] for key in ("Id", "Os", "Architecture")}


def docker_command(folder, diagnostics, source, *, name, worker=None):
    folder, diagnostics = Path(folder).resolve(), Path(diagnostics).resolve()
    if diagnostics.is_relative_to(folder) or any(
        "," in str(path) or "\n" in str(path) for path in (folder, diagnostics)
    ):
        raise ValueError("Diagnostics must be a separate unambiguous mount")
    return [
        "docker",
        "run",
        "--rm",
        "--init",
        "--name",
        name,
        "--platform",
        "linux/arm64",
        "--network",
        "none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,size=64m",
        "--memory",
        "1g",
        "--cpus",
        "1",
        "--pids-limit",
        "128",
        "--mount",
        f"type=bind,source={folder / 'source'},target=/workspace/control,readonly",
        "--mount",
        f"type=bind,source={diagnostics},target=/diagnostics",
        "--workdir",
        "/workspace/control",
        "--env",
        "PYTHONHASHSEED=0",
        "--env",
        "PYTHONDONTWRITEBYTECODE=1",
        "--entrypoint",
        "python",
        IMAGE,
        "-P",
        "-S",
        *(
            worker
            or [
                "scripts/sim_ready/launch.py",
                "--site",
                "/usr/local/lib/python3.12/site-packages",
                "--revision",
                source["source_revision"],
                "--target",
                TARGET,
                "--source-manifest-sha",
                source["source_manifest_sha256"],
                "--verify-interface",
                "--output",
                "/diagnostics/verification",
            ]
        ),
    ]


def run_container(command, diagnostics, *, name, started=None):
    started = time.monotonic() if started is None else started
    diagnostics = Path(diagnostics)
    result = {"complete": False, "cleanup_confirmed": False, "command": command}
    try:
        remaining = 180 - (time.monotonic() - started) - 2
        if remaining <= 1:
            raise TimeoutError("Deployment wall budget exhausted before launch")
        with (diagnostics / "docker.log").open("xb") as log:
            completed = subprocess.run(command, stdout=log, stderr=log, timeout=remaining)
        result["docker_exit_code"] = completed.returncode
        result["complete"] = completed.returncode == 0
    except Exception as error:
        result["error"] = type(error).__name__ + ": " + str(error)
    finally:
        try:
            cleanup = subprocess.run(
                ["docker", "rm", "--force", name], capture_output=True, timeout=2, text=True
            )
            # --rm normal exit reports 'No such container'; force-remove is also successful.
            result["cleanup_confirmed"] = (
                cleanup.returncode == 0 or "No such container" in cleanup.stderr
            )
        except Exception as error:
            result["cleanup_error"] = type(error).__name__ + ": " + str(error)
        result["wall_seconds"] = time.monotonic() - started
        result["complete"] = (
            result["complete"] and result["cleanup_confirmed"] and result["wall_seconds"] <= 180
        )
        (diagnostics / "deployment.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def verify(folder, manifest_sha, diagnostics):
    started = time.monotonic()
    source = inspect_bundle(folder, manifest_sha)
    image = image_admission()
    diagnostics = Path(diagnostics).resolve()
    if diagnostics.exists():
        raise ValueError("New diagnostics directory required")
    diagnostics.mkdir(parents=True)
    name = "apex-control-verify-" + uuid4().hex[:12]
    command = docker_command(folder, diagnostics, source, name=name)
    result = run_container(command, diagnostics, name=name, started=started)
    if result["complete"]:
        child = json.loads((diagnostics / "verification/result.json").read_text())
        native = json.loads((diagnostics / "verification/probe.log").read_text())
        result["complete"] = (
            child["complete"]
            and child["cleanup_confirmed"]
            and native["compatibility"]["status"] == "LINUX_COMPATIBILITY_PASS_NO_OPTIMIZATION"
        )
    result.update(
        source_revision=source["source_revision"],
        image=image,
        bundle_manifest_sha256=manifest_sha,
        source_manifest_sha256=source["source_manifest_sha256"],
        status="PACKAGED_INTERFACE_PASS" if result["complete"] else "PACKAGED_INTERFACE_FAIL",
    )
    (diagnostics / "packaged_verification.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--diagnostics", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.bundle, args.manifest_sha, args.diagnostics)
    print(json.dumps(result))
    raise SystemExit(0 if result["complete"] else 1)
