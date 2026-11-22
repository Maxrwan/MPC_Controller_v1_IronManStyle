"""Additive strict Linux admission. Original Darwin W1 admission is untouched."""

import base64
import importlib.metadata as metadata
import json
import os
import platform
import re
import resource
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from apex.preintegration.profile import MANIFEST, MANIFEST_SHA, git, imported_identities, sha

BASE = "19073ddb318d136f88b0fe45ca122da48fa0e535"
ADDITIONS = (
    "src/apex/sim_ready/",
    "scripts/sim_ready/",
    "configs/sim_ready/",
    "resources/sim_ready_v1/",
    "examples/sim_ready/",
    "docs/sim_ready/",
    "tests/unit/test_sim_ready",
    "tests/integration/test_sim_ready",
)
DOCS = {"docs/DECISIONS.md", "docs/CODEX_HANDOFF.md"}
_admissions = {}


def admit_source(root, revision):
    root = Path(root).resolve()
    if git(root, "remote", "get-url", "origin") != (
        "https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git"
    ):
        raise ValueError("Wrong repository")
    head = git(root, "rev-parse", "HEAD")
    if revision != head or len(revision) != 40:
        raise ValueError("Exact reviewed revision required")
    subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", BASE, head],
        check=True,
        capture_output=True,
    )
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Clean committed source required")
    previous = set(git(root, "ls-tree", "-r", "--name-only", BASE).splitlines())
    changed = git(root, "diff", "--name-only", BASE, head).splitlines()
    for name in changed:
        if name in DOCS:
            continue
        if name in previous or not name.startswith(ADDITIONS):
            raise ValueError("Unapproved source change: " + name)
    if sha(root / MANIFEST) != MANIFEST_SHA:
        raise ValueError("Frozen scientific manifest mismatch")
    from .reference import admit_resources

    admit_resources(root)
    members = {
        str((root / p).resolve()): sha(root / p)
        for p in git(root, "ls-files").splitlines()
        if (root / p).is_file()
    }
    return {"root": str(root), "head": head, "base": BASE, "members": members}


def target_identity(policy, *, system, machine, python):
    if (
        system != policy["system"]
        or machine != policy["machine"]
        or list(python) != policy["python"]
    ):
        raise ValueError(
            "Wrong Linux target: expected Linux/aarch64 CPython "
            + ".".join(map(str, policy["python"]))
        )


def admit_environment(root, site, policy):
    target_identity(
        policy, system=platform.system(), machine=platform.machine(), python=sys.version_info[:3]
    )
    if not sys.flags.no_site or not sys.flags.safe_path or sys.implementation.name != "cpython":
        raise ValueError("Fresh CPython -P -S process required")
    if os.environ.get("PYTHONHASHSEED") != "0" or sys.flags.hash_randomization:
        raise ValueError("Fresh hash seed zero required")
    if any(os.environ.get(k) for k in ("PYTHONPATH", "PYTHONHOME")):
        raise ValueError("Foreign Python environment")
    if any(n in sys.modules for n in ("numpy", "scipy", "casadi")):
        raise ValueError("Numerical import preceded admission")
    executable_hash = sha(Path(sys.executable).resolve())
    if policy.get("executable_sha256", executable_hash) != executable_hash:
        raise ValueError("Pinned executable identity mismatch")
    site = Path(site).resolve()
    inventories, binaries = {}, {}
    for dist in metadata.distributions(path=[str(site)]):
        name = dist.metadata["Name"].lower().replace("_", "-")
        if name == "defensive-racing-ai":
            continue  # No editable .pth is processed; own source is explicit.
        if name in inventories or policy["distributions"].get(name) != dist.version:
            raise ValueError("Unpinned or duplicate distribution: " + name)
        entries = dist.files
        if not entries:
            raise ValueError("Distribution RECORD missing: " + name)
        members = {}
        for entry in entries:
            path = Path(dist.locate_file(entry)).resolve()
            if entry.hash is None:
                if path.name != "RECORD" and path.suffix != ".pyc":
                    raise ValueError("Unhashed distribution member: " + str(path))
                continue
            if entry.hash.mode != "sha256":
                raise ValueError("Unsupported RECORD digest")
            digest = sha(path)
            encoded = base64.urlsafe_b64encode(bytes.fromhex(digest)).rstrip(b"=").decode()
            if encoded != entry.hash.value:
                raise ValueError("Installed RECORD mismatch: " + str(path))
            members[str(path)] = digest
            if ".so" in path.name:
                binaries[str(path)] = digest
        meta = next((p for p in members if Path(p).name == "METADATA"), None)
        expected = policy["metadata_sha256"].get(name)
        if expected and (meta is None or members[meta] != expected):
            raise ValueError("Supplied installed METADATA identity mismatch: " + name)
        record = next((Path(dist.locate_file(e)) for e in entries if e.name == "RECORD"), None)
        if not members or record is None:
            raise ValueError("Incomplete installed inventory: " + name)
        inventories[name] = {
            "version": dist.version,
            "files": members,
            "record_sha256": sha(record),
        }
    if inventories.keys() != policy["distributions"].keys():
        raise ValueError(
            "Missing target distributions: "
            + repr(sorted(policy["distributions"].keys() - inventories.keys()))
        )
    return {
        "python": sys.version,
        "executable": sys.executable,
        "executable_sha256": executable_hash,
        "site": str(site),
        "inventories": inventories,
        "native_binaries": binaries,
        "source_members": {},
        "pth_executed": False,
        "historical_solver_binary_equivalence": "NOT_ASSERTED",
    }


def native_probe(environment, policy):
    """Load original plugin without creating an NLP or solving a problem."""
    import casadi as ca
    import numpy as np
    import psutil
    import scipy.linalg
    from threadpoolctl import threadpool_info

    np.dot(np.ones((2, 2)), np.ones((2, 2)))
    scipy.linalg.blas.dgemm(1.0, np.eye(2), np.eye(2))
    if not ca.has_nlpsol("ipopt"):
        raise ValueError("IPOPT plugin unavailable")
    header = Path(environment["site"]) / "casadi/include/coin-or/IpoptConfig.h"
    version = re.search(r'#define\s+IPOPT_VERSION\s+"([^"]+)"', header.read_text())
    if version is None or version[1] != policy["ipopt_header_version"]:
        raise ValueError("IPOPT bundled header version mismatch")
    pools = threadpool_info()
    process = psutil.Process()
    blas = check_threading(pools, process.num_threads())
    loaded = {}
    for mapping in process.memory_maps(grouped=True):
        path = Path(mapping.path)
        if path.is_file() and (".so" in path.name or path.name.startswith("ld-linux")):
            resolved = path.resolve()
            with resolved.open("rb") as stream:
                elf_header = stream.read(20)
            if elf_header[:4] != b"\x7fELF" or int.from_bytes(elf_header[18:20], "little") != 183:
                raise ValueError("Non-AArch64 loaded native library: " + str(path))
            digest = sha(resolved)
            known = environment["native_binaries"].get(str(resolved))
            if resolved.is_relative_to(environment["site"]) and known != digest:
                raise ValueError("Uninventoried loaded numerical library: " + str(path))
            loaded[str(resolved)] = digest
    for required in ("casadi_nlpsol_ipopt", "ipopt", "mumps"):
        if not any(required in Path(p).name.lower() for p in loaded):
            raise ValueError("Loaded native solver identity missing: " + required)
    for pool in blas:
        path = str(Path(pool["filepath"]).resolve())
        if path not in loaded:
            raise ValueError("BLAS identity absent from loaded memory maps")
    return {
        "loaded_libraries": loaded,
        "threadpools": pools,
        "actual_os_threads": process.num_threads(),
        "ipopt_plugin": True,
        "ipopt_header_version": version[1],
        "ipopt_header_sha256": sha(header),
        "linear_solver": "original default mumps; loaded binary observed; no solve",
        "numerical_execution": "NOT_RUN",
    }


def check_threading(pools, actual_os_threads):
    blas = [p for p in pools if p["user_api"] == "blas"]
    if len(blas) < 2 or any(p["internal_api"] != "openblas" or p["num_threads"] != 1 for p in blas):
        raise ValueError("Actual OpenBLAS SINGLE pools not established")
    if any(p["num_threads"] != 1 for p in pools):
        raise ValueError("Unexpected loaded native thread pool")
    if actual_os_threads != 1:
        raise ValueError("Actual process is not single-threaded")
    return blas


@dataclass(frozen=True)
class LinuxAdmission:
    root: Path
    source: dict
    environment: dict
    native: dict


def resource_envelope():
    """Require actual kernel enforcement, retaining process-local finite CPU/output caps."""
    memory, pids = Path("/sys/fs/cgroup/memory.max"), Path("/sys/fs/cgroup/pids.max")
    if not memory.is_file() or not pids.is_file():
        raise ValueError("cgroup v2 memory/PID enforcement required")
    mem, pid = memory.read_text().strip(), pids.read_text().strip()
    if mem == "max" or not 0 < int(mem) <= 1073741824:
        raise ValueError("Kernel memory limit must be at most 1 GiB")
    if pid == "max" or not 0 < int(pid) <= 128:
        raise ValueError("Kernel PID limit must be at most 128")
    for kind, cap in ((resource.RLIMIT_CPU, 120), (resource.RLIMIT_FSIZE, 134217728)):
        soft, hard = resource.getrlimit(kind)
        finite_hard = cap if hard == resource.RLIM_INFINITY else min(cap, hard)
        finite_soft = finite_hard if soft == resource.RLIM_INFINITY else min(soft, finite_hard)
        resource.setrlimit(kind, (finite_soft, finite_hard))
    return {
        "memory_max_bytes": int(mem),
        "pids_max": int(pid),
        "cpu_limit_seconds": resource.getrlimit(resource.RLIMIT_CPU)[0],
        "file_limit_bytes": resource.getrlimit(resource.RLIMIT_FSIZE)[0],
    }


def bootstrap_linux(root, site, *, revision, target="linux_arm64", source_manifest_sha=None):
    root = Path(root).resolve()
    if source_manifest_sha is None:
        source = admit_source(root, revision)
    else:
        from .source_export import admit_export

        source = admit_export(root, revision, source_manifest_sha)
    if target not in ("linux_arm64", "linux_arm64_py31214"):
        raise ValueError("Unknown explicitly admitted runtime target")
    policy = json.loads((root / "configs/sim_ready" / (target + ".json")).read_text())
    environment = admit_environment(root, site, policy)
    environment["resource_limits"] = resource_envelope()
    environment["target"] = target
    environment["image_identity_basis"] = policy.get("image_id", "SUPPLIED_SIDECAR_NOT_PRESENT")
    environment["source_members"] = source["members"]
    sys.dont_write_bytecode = True
    cache = Path("/__apex_sim_ready_no_cache__")
    if cache.exists():
        raise ValueError("Unqualified bytecode cache prefix exists")
    sys.pycache_prefix = str(cache)
    for path in sys.path:
        if "site-packages" in path and Path(path).resolve() != Path(site).resolve():
            raise ValueError("Conflicting installed package root")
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
    native = native_probe(environment, policy)
    imported_identities(root, environment)
    admission = LinuxAdmission(root, source, environment, native)
    _admissions[root] = admission
    return admission


def require_admission(root, admission):
    root = Path(root).resolve()
    if _admissions.get(root) is not admission:
        raise ValueError("Live process-owned Linux admission required")
    for path, digest in admission.source["members"].items():
        if sha(path) != digest:
            raise ValueError("Source changed after admission: " + path)
    imported_identities(root, admission.environment)


def open_control(
    root,
    site,
    *,
    revision,
    endpoint_id,
    timing_mode="strict",
    journal=None,
    target="linux_arm64",
    source_manifest_sha=None,
):
    """Callable Linux entry point for Simulation's isolated Python 3.12 host."""
    admission = bootstrap_linux(
        root, site, revision=revision, target=target, source_manifest_sha=source_manifest_sha
    )
    from .composition import compose_levine
    from .module import ControlModule

    module = ControlModule(
        lambda: compose_levine(root, admission=admission),
        endpoint_id=endpoint_id,
        timing_mode=timing_mode,
        journal=journal,
    )
    return module, admission
