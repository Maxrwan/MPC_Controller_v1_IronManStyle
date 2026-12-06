"""V2 explicit source admission and reuse of the pinned Darwin runtime policy.

Linux AMD64 remains denied until an exact owner runtime is supplied and admitted.
No cross-platform equivalence or automatic dependency installation is inferred.
"""

import json
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from apex.preintegration.profile import MANIFEST, MANIFEST_SHA, git, imported_identities, sha

V1 = "840df0c0d31173791c7f22ded70e2763ef8dcf34"
SCIENTIFIC = "48adbdf64d492592d15e23c917aca71fa58aa8a5"
ALLOWED = (
    "src/apex/sim_ready/v2/",
    "scripts/sim_ready/v2/",
    "configs/sim_ready/v2/",
    "schemas/sim_ready/v2/",
    "examples/sim_ready/v2/",
    "docs/sim_ready/v2/",
    "tests/unit/test_sim_ready_v2",
    "tests/unit/test_optimizer_admission.py",
    "resources/sim_ready_v2/upstream_f1tenth/",
)
HOOKS = {
    "src/apex/sim_ready/module.py",
    "src/apex/sim_ready/timing.py",
    "src/apex/control/mpc/controller.py",
    "src/apex/optimization/solvers/ipopt.py",
}
CORRECTIVE_ADDITIONS = {
    "src/apex/control/mpc/admission.py",
    "tests/fixtures/sim_ready_v2_corrective/startup_failure.json",
}
DOCS = {"docs/CODEX_HANDOFF.md", "docs/DECISIONS.md"}
_owners = {}


@dataclass(frozen=True)
class Admission:
    root: Path
    source: dict
    environment: dict
    native: dict


def admit_source(root, revision):
    root = Path(root).resolve()
    if (
        git(root, "remote", "get-url", "origin")
        != "https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git"
        or len(revision) != 40
        or git(root, "rev-parse", "HEAD") != revision
    ):
        raise ValueError("EXACT_SOURCE_IDENTITY_REQUIRED")
    subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", V1, revision],
        capture_output=True,
        check=True,
    )
    if git(root, "diff", "--name-only", "HEAD"):
        raise ValueError("TRACKED_SOURCE_DIRTY")
    untracked = git(root, "ls-files", "--others", "--exclude-standard").splitlines()
    if any(
        p.startswith(
            ("src/", "scripts/", "configs/", "schemas/", "resources/", "examples/", "tests/")
        )
        for p in untracked
    ):
        raise ValueError("UNCOMMITTED_EXECUTABLE_SOURCE")
    changed = git(root, "diff", "--name-only", V1, revision).splitlines()
    previous = set(git(root, "ls-tree", "-r", "--name-only", V1).splitlines())
    for name in changed:
        if name in HOOKS | DOCS | CORRECTIVE_ADDITIONS:
            continue
        if name in previous or not name.startswith(ALLOWED):
            raise ValueError("UNAUTHORIZED_SOURCE_CHANGE:" + name)
    if sha(root / MANIFEST) != MANIFEST_SHA:
        raise ValueError("SCIENTIFIC_PROFILE_CHANGED")
    # Facade hooks and the bounded admission/diagnostic overlay are review-bound in delivery.
    # Other scientific implementation/configuration and V1 files remain byte-identical.
    from apex.sim_ready.reference import admit_resources

    admit_resources(root)
    members = {
        str((root / p).resolve()): sha(root / p)
        for p in git(root, "ls-files").splitlines()
        if (root / p).is_file()
    }
    return {
        "revision": revision,
        "v1": V1,
        "scientific": SCIENTIFIC,
        "members": members,
        "changed": changed,
        "excluded_untracked": untracked,
    }


def bootstrap(root, site, *, revision, source_manifest_sha=None):
    root = Path(root).resolve()
    if platform.system() == "Linux":
        return bootstrap_linux(
            root, site, revision=revision, source_manifest_sha=source_manifest_sha
        )
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("TARGET_RUNTIME_NOT_QUALIFIED")
    if (
        not sys.flags.safe_path
        or not sys.flags.no_site
        or os.environ.get("PYTHONHASHSEED") != "0"
        or sys.flags.hash_randomization
    ):
        raise ValueError("FRESH_PYTHON_P_S_HASHSEED_ZERO_REQUIRED")
    if any(n in sys.modules for n in ("numpy", "scipy", "casadi")):
        raise ValueError("NUMERICAL_IMPORT_BEFORE_ADMISSION")
    if any(os.environ.get(k) for k in ("PYTHONPATH", "PYTHONHOME")):
        raise ValueError("FOREIGN_PYTHON_ENVIRONMENT")
    source = admit_source(root, revision)
    from apex.preintegration.profile import admit_environment

    environment = admit_environment(root, site)
    environment["source_members"] = source["members"]
    sys.dont_write_bytecode = True
    for path in (Path(site).resolve(), root / "src", root / "scripts"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    from threading_study.config import THREAD_VARIABLES, configure_accelerate

    for key in THREAD_VARIABLES:
        os.environ.pop(key, None)
    os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
    native = configure_accelerate(1)
    import casadi as ca
    import numpy as np
    import psutil
    import scipy.linalg
    from threadpoolctl import threadpool_info

    if not ca.has_nlpsol("ipopt"):
        raise ValueError("PINNED_IPOPT_UNAVAILABLE")
    np.dot(np.eye(2), np.eye(2))
    scipy.linalg.blas.dgemm(1, np.eye(2), np.eye(2))
    pools = threadpool_info()
    if any(p["num_threads"] != 1 for p in pools):
        raise ValueError("NATIVE_THREAD_POOL_NOT_SINGLE")
    native.update(
        actual_os_threads=psutil.Process().num_threads(),
        threadpools=pools,
        ipopt_plugin=True,
        executable_sha256=environment["executable_sha256"],
        target="Darwin-arm64-CPython3.12.14",
    )
    if native["actual_os_threads"] != 1:
        raise ValueError("PROCESS_NOT_SINGLE_THREADED")
    native["loaded_imports"] = imported_identities(root, environment)
    result = Admission(root, source, environment, native)
    _owners[root] = result
    return result


def require_admission(root, admission):
    root = Path(root).resolve()
    if _owners.get(root) is not admission:
        raise ValueError("LIVE_PROCESS_ADMISSION_REQUIRED")
    for path, digest in admission.source["members"].items():
        if sha(path) != digest:
            raise ValueError("SOURCE_CHANGED_AFTER_ADMISSION:" + path)
    imported_identities(root, admission.environment)


def open_control(root, site, *, revision, output, configuration, source_manifest_sha=None):
    admission = bootstrap(root, site, revision=revision, source_manifest_sha=source_manifest_sha)
    from apex.sim_ready.reference import load_levine

    from .composition import compose_selected
    from .control import APEXControl
    from .evidence import Evidence

    track, _ = load_levine(root)
    evidence = Evidence(
        output,
        {
            "source": {k: v for k, v in admission.source.items() if k != "members"},
            "source_hashes": admission.source["members"],
            "runtime": admission.native,
            "configuration": configuration,
            "timing_mode": "deterministic_logical_fixed_100ms",
            "scope": "offline synthetic integration; no external motion authority",
        },
    )
    control = APEXControl(
        configuration,
        track=track,
        factory=lambda ref: compose_selected(root, ref, admission=admission),
        evidence=evidence,
    )
    return control, evidence, admission


def bootstrap_linux(root, site, *, revision, source_manifest_sha=None):
    from apex.sim_ready import runtime as original

    if source_manifest_sha is None:
        source = admit_source(root, revision)
    else:
        from apex.sim_ready.source_export import admit_export

        source = admit_export(root, revision, source_manifest_sha)
    policy = json.loads((root / "configs/sim_ready/linux_arm64_py31214.json").read_text())
    environment = original.admit_environment(root, site, policy)
    environment["source_members"] = source["members"]
    environment["resource_limits"] = original.resource_envelope()
    sys.dont_write_bytecode = True
    sys.pycache_prefix = "/__apex_sim_ready_v2_no_cache__"
    for path in sys.path:
        if "site-packages" in path and Path(path).resolve() != Path(site).resolve():
            raise ValueError("CONFLICTING_INSTALLED_PACKAGE_ROOT")
    for key in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
    ):
        os.environ[key] = "1"
    sys.path.insert(0, str(Path(site).resolve()))
    native = original.native_probe(environment, policy)
    # threadpoolctl does not enumerate CasADi's private OpenBLAS.
    import ctypes

    library = ctypes.CDLL(
        str(Path(site) / "casadi/libcasadi-tp-openblas.so.0"), mode=os.RTLD_NOLOAD | os.RTLD_NOW
    )
    getter = library.openblas_get_num_threads
    getter.argtypes, getter.restype = [], ctypes.c_int
    if getter() != 1:
        raise ValueError("CASADI_PRIVATE_BLAS_NOT_SINGLE")
    native.update(
        casadi_private_openblas_threads=getter(),
        target="linux_arm64_py31214",
        image_id=policy["image_id"],
    )
    imported_identities(root, environment)
    result = Admission(root, source, environment, native)
    _owners[root] = result
    return result
