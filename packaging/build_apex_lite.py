"""Assemble a versioned, pinned Lite archive from committed Git trees."""

import argparse
import gzip
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

ACCEPTED = "453c1a469973e2e2b672f93215a279977082c437"
RUNTIME_PATHS = (
    "src/apex/__init__.py",
    "src/apex/lite",
    "src/apex/supervision/__init__.py",
    "src/apex/supervision/native.py",
    "configs/apex_lite",
    "docs/apex_lite/VERIFICATION.md",
    "docs/apex_lite/VERIFICATION_PLAN.md",
)
ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def files_from_tree(tree, *paths):
    with tarfile.open(fileobj=io.BytesIO(git("archive", tree, *paths))) as source:
        return {
            member.name: (source.extractfile(member).read(), member.mode)
            for member in source
            if member.isfile()
        }


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def build(revision, directory):
    commit = git("rev-parse", "--verify", f"{revision}^{{commit}}").decode().strip()
    git("diff", "--exit-code", ACCEPTED, commit, "--", *RUNTIME_PATHS)
    payload = files_from_tree(commit + ":packaging/apex_lite")
    for path, row in files_from_tree(ACCEPTED, *RUNTIME_PATHS).items():
        target = PurePosixPath(path).name if path.startswith("docs/") else path
        if target in payload:
            raise ValueError(f"package path collision: {target}")
        payload[target] = row
    version = payload["VERSION"][0].decode().strip()
    release = {
        "package": "apex_lite",
        "version": version,
        "accepted_software_revision": ACCEPTED,
        "packaging_revision": commit,
        "branch": "codex/apex-lite-commissioning",
        "perception_bridge_revision": "917fe1ee0825c7b73b8e37257d357b04d040368e",
    }
    payload["RELEASE.json"] = ((json.dumps(release, indent=2) + "\n").encode(), 0o644)
    sums = "".join(f"{digest(blob)}  {path}\n" for path, (blob, _) in sorted(payload.items()))
    payload["PAYLOAD.sha256"] = (sums.encode(), 0o644)
    prefix = f"APEX-Lite-{version}"
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / f"{prefix}-Commissioning.tar.gz"
    checksum = archive.with_name(archive.name + ".sha256")
    if archive.exists() or checksum.exists():
        raise FileExistsError("use a new output directory for the commissioning release")
    with archive.open("xb") as output, gzip.GzipFile(
        filename="", fileobj=output, mode="wb", mtime=0,
    ) as compressed, tarfile.open(fileobj=compressed, mode="w") as package:
        for path, (blob, mode) in sorted(payload.items()):
            entry = tarfile.TarInfo(f"{prefix}/{path}")
            entry.size = len(blob)
            entry.mode = 0o755 if mode & 0o111 else 0o644
            package.addfile(entry, io.BytesIO(blob))
    checksum.write_text(f"{digest(archive.read_bytes())}  {archive.name}\n")
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    print(build(args.revision, args.directory.resolve()))


if __name__ == "__main__":
    main()
