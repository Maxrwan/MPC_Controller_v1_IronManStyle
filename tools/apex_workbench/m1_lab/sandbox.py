"""Source and resource boundary for the local laboratory."""

import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path

LAB = Path(__file__).resolve().parent
ASSETS = LAB / "assets"
ROOT = LAB.parents[2]
RESULTS = ROOT / "results" / "workbench-m1-lab"
WORKER_WALL_S = 180
MAX_SIM_S = 40
THREAD_ENV = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    "MKL_NUM_THREADS", "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    policy = json.loads((LAB / "policy_m2.json").read_text())
    for name, expected in policy["files"].items():
        if digest(LAB / name) != expected:
            raise ValueError(f"WB-M1 source identity differs for {name}")
    identity = json.loads((ASSETS / "identity.json").read_text())
    distribution = metadata.distribution("apex-control")
    if distribution.version != identity["version"]:
        raise ValueError("Expected installed APEX Control 1.0.1")
    installed = {str(p) for p in distribution.files or () if str(p).startswith("apex/")}
    installed = {name for name in installed if not name.endswith(".pyc")}
    identity_path = "apex/control/m1/release_identity.json"
    if installed != identity["files"].keys() | {identity_path}:
        raise ValueError("Installed APEX source inventory differs")
    hashes = identity["files"] | {identity_path: policy["files"]["assets/identity.json"]}
    for name, expected in hashes.items():
        if digest(distribution.locate_file(name)) != expected:
            raise ValueError(f"Installed file differs: {name}")
    for name, version in (identity["dependencies"] | identity["sirl"]).items():
        if metadata.version(name) != version:
            raise ValueError(f"Expected {name} {version}")
    return policy
