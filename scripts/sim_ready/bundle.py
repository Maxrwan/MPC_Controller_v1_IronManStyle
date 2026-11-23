"""Build a portable source handoff. The required Docker image is not redistributed."""

import argparse
import gzip
import hashlib
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from apex.sim_ready.source_export import export_source  # noqa: E402


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bundle(root, destination, revision):
    root, destination = Path(root).resolve(), Path(destination).resolve()
    if destination.exists() or destination.is_relative_to(root):
        raise ValueError("New bundle directory outside the repository required")
    destination.mkdir(parents=True)
    exported = export_source(root, destination / "source", revision=revision)
    shutil.copyfile(
        destination / "source/scripts/sim_ready/docker.py", destination / "run_control.py"
    )
    shutil.copyfile(
        destination / "source/docs/sim_ready/FINAL_HANDOFF.md", destination / "README.md"
    )
    members = {
        str(p.relative_to(destination)): sha(p)
        for p in sorted(destination.rglob("*"))
        if p.is_file()
    }
    manifest = {
        "schema": "apex.sim-ready.control-handoff/1",
        "name": "SIM_READY_V1_CONTROL_HANDOFF",
        "source_revision": revision,
        "source_manifest_sha256": exported["manifest_sha256"],
        "reviewed_base_implementation": "4fe3a45e1138f4a5b5a0a26186f9e33e82a4bf04",
        "image_id": "sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3",
        "target": "linux_arm64_py31214",
        "docker_image_included": False,
        "members": members,
    }
    manifest_path = destination / "BUNDLE.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    manifest_sha = sha(manifest_path)
    checksums = {**members, "BUNDLE.json": manifest_sha}
    (destination / "CHECKSUMS.sha256").write_text(
        "".join(f"{digest}  {name}\n" for name, digest in sorted(checksums.items()))
    )
    archive_path = destination.with_suffix(".tar.gz")
    with archive_path.open("xb") as target:
        with gzip.GzipFile(fileobj=target, mode="wb", filename="", mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                for path in sorted(destination.rglob("*")):
                    if not path.is_file():
                        continue
                    data = path.read_bytes()
                    item = tarfile.TarInfo(
                        str(Path(destination.name) / path.relative_to(destination))
                    )
                    item.size, item.mode, item.mtime = len(data), 0o644, 0
                    archive.addfile(item, io.BytesIO(data))
    return {
        "bundle": str(destination),
        "archive": str(archive_path),
        "archive_sha256": sha(archive_path),
        "bundle_manifest_sha256": manifest_sha,
        "source_manifest_sha256": exported["manifest_sha256"],
        "source_revision": revision,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(bundle(ROOT, args.destination, args.revision), indent=2))
