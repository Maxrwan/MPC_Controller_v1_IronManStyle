"""Verify the delivered artifacts before importing the installed controller."""

import hashlib
import importlib.metadata
import importlib.util
import json
import platform
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SDK_ID = "apex.m1-simulation-sdk/levine-rk8-exploratory-1"
FROZEN_COMMIT = "11ee315b0653213df494230d1fab8b28829b5550"
WHEEL_NAME = "apex_control-1.0.1-py3-none-any.whl"
WHEEL_SHA256 = "d35ca660b98db82189dc3f95b0d0249ffd084b08c3fe597e543fcb05e61b9529"
MANIFEST_SHA256 = "1e83aad7601c17d6582361182ddf3c56d43e662dce27d4c7c1ae5cdcd9d3c336"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_manifest():
    path = ROOT / "composition.json"
    if digest(path) != MANIFEST_SHA256:
        raise ValueError("SDK_COMPOSITION_MANIFEST_MISMATCH")
    return json.loads(path.read_bytes())


def verify_installation(*, installed=True):
    manifest = read_manifest()
    for name, expected in manifest["files"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"SDK_PROTECTED_FILE_MISMATCH: {name}")
    wheel = ROOT / "wheels" / WHEEL_NAME
    if digest(wheel) != WHEEL_SHA256:
        raise ValueError("SDK_FROZEN_WHEEL_MISMATCH")
    if not installed:
        return manifest
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12):
        raise ValueError("SDK_REQUIRES_CPYTHON_3_12")
    target = f"{platform.system().lower()}-{platform.machine()}"
    if target not in manifest["environments"]:
        raise ValueError(f"SDK_UNSUPPORTED_HOST: {target}")
    installed_packages = manifest["environments"][target]["wheels"]
    for pkg in installed_packages:
        if importlib.metadata.version(pkg["name"]) != pkg["version"]:
            raise ValueError(f"SDK_BINARY_VERSION_MISMATCH: {pkg['name']}")
    installed_control = importlib.metadata.distribution("apex-control")
    if installed_control.version != "1.0.1":
        raise ValueError("SDK_FROZEN_INSTALL_VERSION_MISMATCH")
    package = Path(installed_control.locate_file("apex")).resolve()
    spec = importlib.util.find_spec("apex")
    if spec is None or not spec.origin or Path(spec.origin).resolve() != package / "__init__.py":
        raise ValueError("SDK_CONTROL_IMPORT_ORIGIN_MISMATCH")
    with zipfile.ZipFile(wheel) as original:
        members = {name for name in original.namelist() if name.startswith("apex/")}
        observed = {
            "apex/" + path.relative_to(package).as_posix()
            for path in package.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts
        }
        if observed != members:
            raise ValueError("SDK_FROZEN_INSTALLED_FILE_SET_MISMATCH")
        for name in sorted(members):
            if original.read(name) != (package.parent / name).read_bytes():
                raise ValueError(f"SDK_FROZEN_INSTALLED_FILE_MISMATCH: {name}")
    for name, expected in manifest["environments"][target]["solver_files"].items():
        dist = importlib.metadata.distribution("casadi")
        path = Path(dist.locate_file(name))
        if digest(path) != expected:
            raise ValueError(f"SDK_SOLVER_LIBRARY_MISMATCH: {name}")
    return manifest
