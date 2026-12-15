"""Single guarded native installation using the previously generated, unchanged graph."""

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from time import monotonic, perf_counter

import psutil
from physics_refinement_v2.run import preflight

from experiments.a1_ext.authority import ROOT, digest, write
from experiments.a1_ext.jit import compilation_context

from .persistent import ORACLES, PHASE_ENV, numeric_identity, signatures
from .prepi_contract import (
    BUILD_LIMIT,
    DOC,
    FLAGS,
    OUT,
    RESERVE_C_SHA,
    SHARED_FLAGS,
    WORKER_LIMIT,
    platform_gate,
    require,
    source,
    worker_env,
)
from .prepi_guard import GiB, mac_health, supervise
from .qualification import configured_controller, read
from .recovery_cc import normalized_c


def compiler(args):
    """Record one compile and one link inside the supervised install's process group."""
    if os.environ.get(PHASE_ENV) != "installation":
        from .compiler import main as deny

        return deny(args)
    folder = Path(os.environ["APEX_JIT_LOG_DIRECTORY"])
    require(
        folder.parent == Path(os.environ["APEX_PREPI_INSTALL_WORKSPACE"]),
        "compiler outside claimed installation workspace",
    )
    owner = int(os.environ["APEX_JIT_WORKER_PID"])
    require(owner in [p.pid for p in psutil.Process().parents()], "compiler owner lost")
    stage = "compile" if "-c" in args else "link"
    marker = folder / f"{stage}.claim"
    command = [os.environ["APEX_JIT_CC"], *args]
    with marker.open("x") as stream:
        json.dump(command, stream)
    if stage == "compile":
        flags = os.environ["APEX_PREPI_FLAGS"].split()
        require(flags in (FLAGS, SHARED_FLAGS), "unsupported compiler flags")
        require(
            {v for v in args if v.startswith(("-O", "-f"))} == {*flags, "-fPIC"},
            "unexpected effective compiler optimization or floating-point flags",
        )
        generated = next(Path(v) for v in args if v.endswith(".c"))
        fingerprint = normalized_c(generated)
        require(fingerprint == os.environ["APEX_PREPI_C_SHA"], "generated graph changed")
        write(folder / "generated_identity.json", {"path": generated.name, "sha256": fingerprint})
        write(folder / "compiler_start.txt", monotonic())
    else:
        require(read(folder / "compile.receipt.json")["returncode"] == 0, "link without compile")
    began = perf_counter()
    with (folder / f"{stage}.log").open("xb") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    write(
        folder / f"{stage}.receipt.json",
        {
            "stage": stage,
            "command": command,
            "wall_s": perf_counter() - began,
            "returncode": result.returncode,
        },
    )
    return result.returncode


def install(problem, folder, flags, expected_c, identity, *, verify_source=source):
    from apex.optimization.solvers.ipopt import IpoptSolver

    require(os.environ.get(PHASE_ENV) == "installation", "native installation not scoped")
    folder = Path(folder).resolve()
    folder.mkdir()
    os.environ.update(
        APEX_PREPI_INSTALL_WORKSPACE=str(folder.parent),
        APEX_PREPI_FLAGS=" ".join(flags),
        APEX_PREPI_C_SHA=expected_c,
    )
    wrapper = shlex.quote(sys.executable) + " -B -m experiments.a1_closure.prepi_build compiler"
    options = {
        "jit": True,
        "compiler": "shell",
        "jit_cleanup": False,
        "jit_serialize": "link",
        "jit_name": "apex_closure",
        "jit_temp_suffix": True,
        "jit_options": {"compiler": wrapper, "linker": wrapper, "flags": flags, "cleanup": False},
    }
    start = perf_counter()
    with compilation_context(folder, watchdog_s=BUILD_LIMIT) as cc:
        solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes", **options})
        initialize = perf_counter() - start
        solver.backend.save("ipopt.casadi")
        serialization = perf_counter() - start - initialize
    receipts = [read(folder / f"{stage}.receipt.json") for stage in ("compile", "link")]
    require(all(r["returncode"] == 0 for r in receipts), "incomplete native installation")
    (library,) = [*folder.glob("*.dylib"), *folder.glob("*.so")]
    code = folder / read(folder / "generated_identity.json")["path"]
    require(verify_source() == identity, "source changed while compiling")
    write(
        folder / "artifact.json",
        {
            "schema": "apex.architecture-closure.linked-nlpsol/1",
            "built_source_revision": identity["revision"],
            "source_gate": identity,
            "scientific_identity": numeric_identity(problem),
            "native_library": library.name,
            "artifacts": {
                path.name: {"sha256": digest(path), "bytes": path.stat().st_size}
                for path in (library, code, folder / "ipopt.casadi")
            },
            "generated_c_comparison": read(folder / "generated_identity.json"),
            "toolchain": {
                "compiler": cc,
                "flags": flags,
                "compiler_receipts": receipts,
                "compiler_version": subprocess.check_output(
                    [cc, "--version"], timeout=5, text=True
                ),
            },
            "signature": signatures(solver.backend),
            "oracles": {name: signatures(solver.backend.get_function(name)) for name in ORACLES},
            "initialization_s": initialize,
            "serialization_s": serialization,
        },
    )
    return digest(folder / "artifact.json")


def claim_local():
    platform_gate("darwin")
    evidence = preflight(ROOT, aggregate_limit=3 * GiB)
    require(evidence["free_bytes"] >= 4 * GiB, "4 GiB build reservation unavailable")
    require(psutil.virtual_memory().available >= GiB, "1 GiB available memory required")
    telemetry = mac_health()
    require(telemetry["ac"] and telemetry["thermal_state"] <= 1, "Mac build power/thermal gate")
    identity = source()
    OUT.mkdir(parents=True, exist_ok=True)
    folder = OUT / "mac-build"
    folder.mkdir()  # Exclusive and one-use even if the worker subsequently fails.
    guard = OUT / "MEASURED_ACTIVE"
    with guard.open("x") as stream:
        json.dump({"pid": os.getpid(), "stage": "mac-reserve-install"}, stream)
    try:
        write(
            folder / "claim.json",
            {
                "source": identity,
                "authority": digest(DOC / "BUILD.md"),
                "stage": "mac-reserve-install",
                "history_preserved": True,
                "separate_build_only_cost": True,
                "preflight": evidence,
                "hardware": telemetry,
                "flags": FLAGS,
                "watchdog_s": BUILD_LIMIT,
            },
        )
        receipt = supervise(
            [sys.executable, "-B", "-m", __spec__.name, "mac-worker"],
            folder,
            env=worker_env(folder, "installation"),
            cwd=ROOT,
            wall=WORKER_LIMIT,
            platform=sys.platform,
            output_cap=512 * 2**20,
            compiler_clock=folder / "artifact/compiler_start.txt",
        )
        passed = (
            receipt["reason"] == "worker_exit"
            and receipt["returncode"] == 0
            and (folder / "seal.json").is_file()
        )
        write(
            OUT / "build-ledger.json",
            {
                "status": "built_pending_parity" if passed else "installation_failed",
                "separate_build_only_wall_s": receipt["wall_s"],
                "assigned_worker_limit": WORKER_LIMIT,
                "compiler_watchdog_s": BUILD_LIMIT,
                "attempt_count": 1,
                "source": identity,
                "receipt": receipt,
                "charged_to_original_numerical_ledger": False,
            },
        )
        print(json.dumps({"built": passed, **receipt}))
        return 0 if passed else 2
    finally:
        guard.unlink()


def build_local():
    from threading_study.config import configure_accelerate
    from threadpoolctl import threadpool_limits

    folder = OUT / "mac-build"
    owner = read(OUT / "MEASURED_ACTIVE")
    claim = read(folder / "claim.json")
    require(owner == {"pid": os.getppid(), "stage": claim["stage"]}, "wrong build parent")
    require(claim["source"] == source(), "invalid build source")
    configure_accelerate(1)
    with threadpool_limits(limits=1):
        controller, _, _ = configured_controller("reserve")
        require(psutil.Process().num_threads() == 1, "native SINGLE required")
        sha = install(
            controller.problem, folder / "artifact", FLAGS, RESERVE_C_SHA, claim["source"]
        )
        write(folder / "seal.json", {"manifest_sha256": sha})


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "compiler":
        return compiler(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("dispatch-mac", "mac-worker"))
    args = parser.parse_args()
    return claim_local() if args.action == "dispatch-mac" else build_local()


if __name__ == "__main__":
    raise SystemExit(main())
