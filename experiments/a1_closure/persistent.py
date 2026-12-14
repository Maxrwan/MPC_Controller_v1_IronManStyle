"""Install and load a linked solver against the unchanged IPOPT adapter."""

import hashlib
import importlib.metadata
import json
import os
import platform
import shlex
import struct
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from experiments.a1_ext.authority import DOC, ROOT, digest, git, verify, write
from experiments.a1_ext.jit import FLAGS, compilation_context

BASE = "d9e5925aebe31671007b768863bf23ee60b16059"
PHASE_ENV = "APEX_CLOSURE_NATIVE_PHASE"
ORACLES = ("nlp_f", "nlp_g", "nlp_grad_f", "nlp_jac_g", "nlp_hess_l")


class Blocked(RuntimeError):
    def __init__(self, check, subsystem, expected, observed, operation, remedy=None):
        self.record = dict(
            id=check,
            subsystem=subsystem,
            expected=expected,
            observed=observed,
            operation=operation,
            disposition="startup or experiment blocked",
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
        source=dict(
            frozen_manifest_sha256=digest(
                ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
            ),
            accepted_ext_manifest_sha256=digest(DOC / "source_manifest.json"),
            artifact_controller_sha256=digest(__file__),
            compiler_wrapper_sha256=digest(Path(__file__).with_name("compiler.py")),
        ),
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


def build(problem, folder):
    from apex.optimization.solvers.ipopt import IpoptSolver

    check(
        os.environ.get(PHASE_ENV) == "installation",
        "AC-BUILD-OWNER-01",
        "installation",
        "bounded installation phase",
        os.environ.get(PHASE_ENV),
        "compile linked solver",
    )
    folder = Path(folder).resolve()
    folder.mkdir(exist_ok=False)
    wrapper = shlex.quote(sys.executable) + " -B -m experiments.a1_closure.compiler"
    opts = dict(
        jit=True,
        compiler="shell",
        jit_cleanup=False,
        jit_serialize="link",
        jit_name="apex_closure",
        jit_temp_suffix=True,
        jit_options=dict(compiler=wrapper, linker=wrapper, flags=FLAGS, cleanup=False),
    )
    start = perf_counter()
    with compilation_context(folder, watchdog_s=300) as cc:
        solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes", **opts})
        constructed = perf_counter() - start
        solver.backend.save("ipopt.casadi")
        serialize_wall = perf_counter() - start - constructed
    receipts = [json.loads(p.read_text()) for p in sorted(folder.glob("compiler-*.json"))]
    check(
        len(receipts) == 2
        and {r["phase"] for r in receipts} == {"compile", "link"}
        and all(r["returncode"] == 0 for r in receipts),
        "AC-BUILD-RECEIPT-01",
        "installation",
        "one successful compile and link",
        receipts,
        "admit native build",
    )
    libraries = sorted([*folder.glob("*.dylib"), *folder.glob("*.so")])
    generated = list(folder.glob("*.c"))
    check(
        len(libraries) == 1 and len(generated) == 1,
        "AC-BUILD-PAYLOAD-01",
        "installation",
        "one local library and generated C source",
        [p.name for p in libraries + generated],
        "admit native build",
    )
    files = [libraries[0], generated[0], folder / "ipopt.casadi"]
    identity = dict(
        schema="apex.architecture-closure.linked-nlpsol/1",
        built_source_revision=git("rev-parse", "HEAD"),
        source_gate=verify(),
        scientific_identity=numeric_identity(problem),
        native_library=libraries[0].name,
        artifacts={p.name: dict(sha256=digest(p), bytes=p.stat().st_size) for p in files},
        toolchain=dict(
            compiler=cc,
            flags=FLAGS,
            compiler_version=subprocess.check_output([cc, "--version"], text=True, timeout=5),
            compiler_receipts=receipts,
        ),
        signature=signatures(solver.backend),
        oracles={name: signatures(solver.backend.get_function(name)) for name in ORACLES},
        initialization_s=constructed,
        serialization_s=serialize_wall,
    )
    write(folder / "artifact.json", identity)
    return identity


def linked_library_loaded(path):
    """Observe the installed native image in the current process."""
    if sys.platform == "darwin":
        import ctypes

        dyld = ctypes.CDLL(None)
        dyld._dyld_image_count.restype = ctypes.c_uint32
        dyld._dyld_get_image_name.argtypes = [ctypes.c_uint32]
        dyld._dyld_get_image_name.restype = ctypes.c_char_p
        images = [dyld._dyld_get_image_name(i) for i in range(dyld._dyld_image_count())]
        return any(
            image is not None and Path(os.fsdecode(image)).resolve() == path for image in images
        )
    maps = Path("/proc/self/maps")
    return maps.is_file() and any(
        line.endswith(" " + str(path)) for line in maps.read_text().splitlines()
    )


def load(problem, folder, manifest_sha256):
    """Fail closed on identity or loader failures. Startup cannot dispatch a compiler."""
    import casadi as ca

    from apex.optimization.solvers.ipopt import IpoptSolver

    folder = Path(folder).resolve()
    check(
        os.environ.get(PHASE_ENV) == "load-only",
        "AC-LOAD-OWNER-01",
        "linked solver",
        "compiler-blocked load-only phase",
        os.environ.get(PHASE_ENV),
        "load linked solver",
    )
    manifest_path = folder / "artifact.json"
    check(
        manifest_path.is_file(),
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
