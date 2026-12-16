"""Load-only port of the accepted Pi persistent solver. Installation is external."""

import hashlib
import importlib.metadata
import json
import os
import platform
import struct
import sys
import threading
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from .profile import INSTALLATION_SOURCE, PI_EXECUTABLE, PI_MANIFEST, PI_SEAL


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


ORACLES = ("nlp_f", "nlp_g", "nlp_grad_f", "nlp_jac_g", "nlp_hess_l")


class Blocked(RuntimeError):
    def __init__(self, check, subsystem, expected, observed, operation, remedy=None):
        self.record = dict(
            id=check,
            subsystem=subsystem,
            expected=expected,
            observed=observed,
            operation=operation,
            disposition="startup blocked",
            suggested_corrective_action=remedy,
        )
        super().__init__(json.dumps(self.record, default=str))


def check(ok, identifier, subsystem, expected, observed, operation, remedy=None):
    if not ok:
        raise Blocked(identifier, subsystem, expected, observed, operation, remedy)


def numeric_identity(problem):
    import casadi as ca
    import numpy as np

    from apex.optimization.solvers.ipopt import DEFAULT_OPTIONS

    binary_dir = Path(ca.__file__).parent
    dependencies = {
        path.name: digest(path)
        for path in sorted(binary_dir.iterdir())
        if path.is_file()
        and path.name.startswith(("libcasadi", "libipopt", "libcoin", "libopenblas", "libgfortran"))
        and (
            path.name.startswith(("libipopt", "libcoin", "libopenblas", "libgfortran"))
            or path.name.startswith("libcasadi_nlpsol_ipopt")
            or path.name.startswith(("libcasadi.", "libcasadi_"))
            and "nlpsol" not in path.name
        )
        and (".so" in path.name or ".dylib" in path.name)
        and not path.is_symlink()
    }
    return dict(
        graph_sha256=hashlib.sha256(problem.evaluate.serialize().encode()).hexdigest(),
        nmpc_config=asdict(problem.config),
        vehicle_parameters=asdict(problem.parameters),
        bounds={
            field: dict(
                size=len(getattr(problem, field)),
                sha256=hashlib.sha256(
                    np.asarray(getattr(problem, field), dtype="<f8").tobytes()
                ).hexdigest(),
            )
            for field in ("lbx", "ubx", "lbg", "ubg")
        },
        solver_options={**DEFAULT_OPTIONS, "ipopt.warm_start_init_point": "yes"},
        library_packages={
            name: importlib.metadata.version(name)
            for name in ("casadi", "numpy", "scipy", "psutil", "threadpoolctl")
        },
        library_digests=dependencies,
        abi=dict(
            platform=platform.system(),
            machine=platform.machine(),
            release=platform.release(),
            mac_version=platform.mac_ver()[0],
            libc=platform.libc_ver()[0:2],
            python=platform.python_version(),
            pointer_bits=8 * struct.calcsize("P"),
            byteorder=sys.byteorder,
        ),
        source=INSTALLATION_SOURCE,
    )


def signatures(function):
    def io(names, sparsity):
        return [
            dict(name=name, shape=list(sparsity(i).shape), nonzeros=sparsity(i).get_triplet())
            for i, name in enumerate(names)
        ]

    return dict(
        inputs=io(function.name_in(), function.sparsity_in),
        outputs=io(function.name_out(), function.sparsity_out),
    )


def linked_library_loaded(path):
    """Observe the installed native image in the current process."""
    maps = Path("/proc/self/maps")
    return maps.is_file() and any(
        line.endswith(" " + str(path)) for line in maps.read_text().splitlines()
    )


def load(problem, folder, manifest_sha256):
    """Fail closed on identity or loader failures. Startup cannot dispatch a compiler."""
    from threadpoolctl import threadpool_limits

    if platform.system() != "Linux" or platform.machine() != "aarch64":
        raise RuntimeError("Selected artifact requires its admitted Linux ARM64 ABI")
    if manifest_sha256 != PI_SEAL:
        raise RuntimeError("Selected M1 profile requires the admitted Pi seal")
    if threading.active_count() != 1:
        raise RuntimeError("Load linked solver at process startup, before spawning workers")
    limits = threadpool_limits(limits=1)
    mapped_limits = None
    try:
        solver = _sealed_backend(problem, Path(folder).resolve(), manifest_sha256)
        # Mapping IPOPT can introduce a new BLAS/OpenMP pool.
        mapped_limits = threadpool_limits(limits=1)
        from threadpoolctl import threadpool_info

        pools = threadpool_info()
        if not pools or any(pool["num_threads"] != 1 for pool in pools):
            raise RuntimeError("Unable to verify deterministic SINGLE thread pools")
    except BaseException:
        if mapped_limits is not None:
            mapped_limits.restore_original_limits()
        limits.restore_original_limits()
        raise
    solver.thread_limits = limits, mapped_limits
    return solver


def _sealed_backend(problem, folder, manifest_sha256):
    import casadi as ca

    from apex.optimization.solvers.ipopt import IpoptSolver

    manifest_path = folder / "artifact.json"
    check(
        manifest_path.is_file() and not manifest_path.is_symlink(),
        "AC-LOAD-MANIFEST-01",
        "artifact integrity",
        "installed artifact.json",
        str(manifest_path),
        "load linked solver",
        "Provision the exact qualified installation artifact.",
    )
    observed_manifest = digest(manifest_path)
    check(
        observed_manifest == manifest_sha256,
        "AC-LOAD-MANIFEST-02",
        "artifact integrity",
        manifest_sha256,
        observed_manifest,
        "load linked solver",
    )
    identity = json.loads(manifest_path.read_bytes())
    if (
        identity.get("schema") != "apex.architecture-closure.linked-nlpsol/1"
        or identity.get("source_gate") != {"revision": PI_EXECUTABLE, "manifest": PI_MANIFEST}
        or identity.get("built_source_revision") != PI_EXECUTABLE
        or identity["toolchain"]["flags"] != ["-O2", "-fno-fast-math", "-ffp-contract=off"]
        or any(row["returncode"] != 0 for row in identity["toolchain"]["compiler_receipts"])
        or len(identity["toolchain"]["compiler_receipts"]) != 2
    ):
        raise RuntimeError("Native artifact installation provenance differs")
    current = json.loads(json.dumps(numeric_identity(problem)))
    check(
        identity["scientific_identity"] == current,
        "AC-LOAD-SCIENCE-01",
        "artifact identity",
        identity["scientific_identity"],
        current,
        "load linked solver",
        "Match the installed artifact's graph, options, bindings and native dependencies.",
    )
    expected_files = identity["artifacts"]
    check(
        len(expected_files) == 3
        and "ipopt.casadi" in expected_files
        and identity["native_library"] in expected_files
        and all(Path(name).name == name for name in expected_files),
        "AC-LOAD-PAYLOAD-01",
        "artifact integrity",
        "three local, fully bound payload files",
        list(expected_files),
        "load linked solver",
    )
    for name, expectation in expected_files.items():
        path = folder / name
        observed = dict(sha256=digest(path), bytes=path.stat().st_size) if path.is_file() else None
        check(
            path.parent == folder and not path.is_symlink() and observed == expectation,
            "AC-LOAD-FILE-01",
            "artifact integrity",
            dict(file=name, **expectation),
            observed,
            "load linked solver",
            "Restore the qualified artifact bytes.",
        )
    generated = identity["generated_c_comparison"]
    if (
        not generated["path"].endswith(".c")
        or generated["path"] not in expected_files
        or not identity["native_library"].endswith(".so")
        or generated["path"] in ("ipopt.casadi", identity["native_library"])
    ):
        raise RuntimeError("Invalid generated C or native image binding")
    cwd = Path.cwd()
    start = perf_counter()
    try:
        os.chdir(folder)
        backend = ca.Function.load(str(folder / "ipopt.casadi"))
    except RuntimeError as error:
        raise Blocked(
            "AC-LOAD-CASADI-01",
            "CasADi Function.load",
            "load the linked IPOPT function in a fresh process without toolchain use",
            repr(error),
            "load linked solver",
            "Preserve the installed artifact and original loader traceback for Primary review.",
        ) from error
    finally:
        os.chdir(cwd)
    elapsed = perf_counter() - start
    library = folder / identity["native_library"]
    check(
        linked_library_loaded(library),
        "AC-LOAD-LIB-01",
        "dynamic linker",
        str(library),
        "bound native image not observed in the process",
        "admit linked solver before running any oracle or solve",
    )
    signature = json.loads(json.dumps(signatures(backend)))
    observed_oracles = json.loads(
        json.dumps({name: signatures(backend.get_function(name)) for name in ORACLES})
    )
    check(
        signature == identity["signature"] and observed_oracles == identity["oracles"],
        "AC-LOAD-SIGNATURE-01",
        "linked solver",
        dict(signature=identity["signature"], oracles=identity["oracles"]),
        dict(signature=signature, oracles=observed_oracles),
        "admit linked solver",
    )
    solver = IpoptSolver.__new__(IpoptSolver)
    solver.problem = problem
    solver.options = current["solver_options"]
    solver.backend = backend
    solver.construction_seconds = elapsed
    solver.last_statistics = {}
    return solver
