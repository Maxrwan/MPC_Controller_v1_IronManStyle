"""Build the standalone APEX Control wheel from a clean committed tree."""

import base64
import csv
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

VERSION = "1.0.0"
PREFIX = "apex/control/m1"
DIST = f"apex_control-{VERSION}.dist-info"
REQUIRED = dict(
    casadi="3.8.1",
    numpy="2.5.3",
    scipy="1.18.1",
    pandas="3.0.6",
    psutil="7.2.2",
    threadpoolctl="3.7.0",
)
DIRS = (
    "control/m1/",
    "control/mpc/",
    "control/baseline/",
    "control/trajectory/",
    "coordinates/",
    "models/",
    "optimization/",
    "planning_reference/",
    "track/",
    "supervision/",
)
FILES = (
    "__init__.py",
    "state.py",
    "control/__init__.py",
    "physics_v2/__init__.py",
    "physics_v2/config.py",
    "physics_v2/tire.py",
    "physics_v2/symbolic.py",
    "preintegration/__init__.py",
    "preintegration/validation.py",
    "preintegration/records.py",
)


def git(*args):
    return subprocess.check_output(["git", *args])


def build(output):
    if git("status", "--porcelain"):
        raise ValueError("Build from a clean committed tree")
    rev = git("rev-parse", "HEAD").decode().strip()
    paths = (
        f.removeprefix("src/apex/")
        for f in git("ls-tree", "-r", "--name-only", rev, "src/apex").decode().splitlines()
    )
    files = {
        f"apex/{f}": git("show", f"{rev}:src/apex/{f}")
        for f in paths
        if f.endswith(".py") and (f in FILES or f.startswith(DIRS))
    }
    profile = {}
    exec(files[f"{PREFIX}/profile.py"], profile)
    for f, digest in profile["ASSETS"].items():
        data = git("show", f"{rev}:{f}")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Asset identity differs: {f}")
        files[f"{PREFIX}/assets/{f}"] = data
    files[f"{PREFIX}/release_identity.json"] = json.dumps(
        dict(
            version=VERSION,
            source=rev,
            profile=profile["PROFILE"],
            graph=profile["GRAPH"],
            pi_seal=profile["PI_SEAL"],
            dependencies=REQUIRED,
            sirl={"osqp": "1.1.3"},
            files={f: hashlib.sha256(b).hexdigest() for f, b in sorted(files.items())},
        ),
        sort_keys=True,
        indent=2,
    ).encode()
    metadata = [
        "Metadata-Version: 2.3",
        "Name: apex-control",
        f"Version: {VERSION}",
        "Requires-Python: ==3.12.*",
        "Provides-Extra: sirl",
        *(f"Requires-Dist: {k}=={v}" for k, v in REQUIRED.items()),
        'Requires-Dist: osqp==1.1.3; extra == "sirl"',
    ]
    files[f"{DIST}/METADATA"] = ("\n".join(metadata) + "\n\n").encode()
    files[f"{DIST}/WHEEL"] = b"Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    record = io.StringIO(newline="")
    writer = csv.writer(record)
    for f, b in sorted(files.items()):
        digest = base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b"=").decode()
        writer.writerow((f, f"sha256={digest}", len(b)))
    writer.writerow((f"{DIST}/RECORD", "", ""))
    files[f"{DIST}/RECORD"] = record.getvalue().encode()
    output.mkdir(parents=True, exist_ok=True)
    wheel = output / f"apex_control-{VERSION}-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for f, b in sorted(files.items()):
            entry = zipfile.ZipInfo(f)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, b, compress_type=zipfile.ZIP_DEFLATED)
    print(hashlib.sha256(wheel.read_bytes()).hexdigest(), wheel)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
