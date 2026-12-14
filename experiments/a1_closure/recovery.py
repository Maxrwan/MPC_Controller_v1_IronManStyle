"""Recover the unchanged reserve graph once and preserve the prior build identity."""

import json
import os
import shlex
import shutil
import subprocess
import sys
import traceback
from pathlib import Path
from time import monotonic, perf_counter

from physics_refinement_v2.run import preflight
from threading_study.config import configure_accelerate

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, git, write
from experiments.a1_ext.cli import environment
from experiments.a1_ext.jit import FLAGS, compilation_context

from .persistent import ORACLES, PHASE_ENV, check, numeric_identity, signatures
from .qualification import LIMITS, OUT, configured_controller, load_checks, read, source_gate
from .recovery_cc import WATCHDOG

RECOVERY = OUT / "reserve-recovery01"
REVIEWED = "f712ac89f93ece5fbe77eff743d2ec00e2e41efd"
RESERVE_SOURCE = "08fcc6109c23cb1080dbc9c65b026f1e0ca9cf2a"
SHARED_EXEC = "0a32f5a4094be7f1f9be3962a6741912824a34a1"
SHARED_GRAPH = "da68e0214944dbe6e6df857a3db26b91617c06d0f21963899b57239459a8c0d8"
SHARED_MANIFEST = "01e59bc3750bed46838610e8063618404de5b5094ccbcf109b8b014fb42a8c0a"
COMPILER_WALL = 900
LOAD_WALL = 80


def existing():
    """Verify the existing graph and payloads without a shared optimizer or loader call."""
    original = OUT / "shared-build" / "artifact"
    seal = digest(original / "artifact.json")
    record = read(original / "artifact.json")
    expected = (SHARED_MANIFEST, SHARED_GRAPH, SHARED_EXEC)
    observed = (
        seal,
        record["scientific_identity"]["graph_sha256"],
        record["built_source_revision"],
    )
    check(
        expected == observed,
        "AC-REC-SHARED-01",
        "accepted shared artifact",
        expected,
        observed,
        "retain and reuse without rebuilding",
    )
    for name, item in record["artifacts"].items():
        local = original / name
        check(
            local.is_file()
            and digest(local) == item["sha256"]
            and local.stat().st_size == item["bytes"],
            "AC-REC-SHARED-02",
            "accepted shared payload",
            item,
            name,
            "reuse unrestricted artifact",
        )
    old_ledgers = [OUT / name for name in ("ledger.json", "reserve-ledger.json")]
    original_seconds = sum(read(path)["elapsed_s"] for path in old_ledgers)
    check(
        read(old_ledgers[1])["status"] == "BLOCKED_STOP_FOR_PRIMARY",
        "AC-REC-PRIOR-01",
        "one-use evidence",
        "prior reserve timeout retained",
        read(old_ledgers[1])["status"],
        "bind original reserve attempt",
    )
    return original_seconds, {path.name: digest(path) for path in old_ledgers}


def install(problem, folder):
    from apex.optimization.solvers.ipopt import IpoptSolver

    check(
        os.environ.get(PHASE_ENV) == "installation",
        "AC-REC-OWNER-01",
        "native tooling",
        "installation phase",
        os.environ.get(PHASE_ENV),
        "build reserve artifact",
    )
    folder.mkdir()
    wrapper = shlex.quote(sys.executable) + " -B -m experiments.a1_closure.recovery_cc"
    options = dict(
        jit=True,
        compiler="shell",
        jit_cleanup=False,
        jit_serialize="link",
        jit_name="apex_closure",
        jit_temp_suffix=True,
        jit_options=dict(compiler=wrapper, linker=wrapper, flags=FLAGS, cleanup=False),
    )
    started = perf_counter()
    with compilation_context(folder, watchdog_s=WATCHDOG) as compiler:
        solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes", **options})
        initialize = perf_counter() - started
        solver.backend.save("ipopt.casadi")
        serialize = perf_counter() - started - initialize
    receipts = [read(folder / f"{name}.receipt.json") for name in ("compile", "link")]
    check(
        all(record["returncode"] == 0 for record in receipts),
        "AC-REC-BUILD-01",
        "reserve installation",
        "one successful compile/link",
        receipts,
        "admit persistent reserve artifact",
    )
    (library,) = [*folder.glob("*.dylib"), *folder.glob("*.so")]
    (code,) = folder.glob("*.c")
    files = [library, code, folder / "ipopt.casadi"]
    identity = dict(
        schema="apex.architecture-closure.linked-nlpsol/1",
        built_source_revision=git("rev-parse", "HEAD"),
        source_gate=source_gate(),
        scientific_identity=numeric_identity(problem),
        native_library=library.name,
        artifacts={
            path.name: dict(sha256=digest(path), bytes=path.stat().st_size) for path in files
        },
        generated_c_comparison=read(folder / "generated_identity.json"),
        toolchain=dict(
            compiler=compiler,
            flags=FLAGS,
            compiler_receipts=receipts,
            recovery_wrapper_sha256=digest(Path(__file__).with_name("recovery_cc.py")),
            compiler_version=subprocess.check_output([compiler, "--version"], text=True, timeout=5),
        ),
        signature=signatures(solver.backend),
        oracles={name: signatures(solver.backend.get_function(name)) for name in ORACLES},
        initialization_s=initialize,
        serialization_s=serialize,
    )
    write(folder / "artifact.json", identity)


def block_toolchain(env, folder):
    directory = folder / "blocked-toolchain"
    directory.mkdir()
    env["PATH"] = str(directory) + os.pathsep + env["PATH"]
    env["APEX_CLOSURE_TOOLCHAIN_DENIAL"] = str(folder / "toolchain-denied.jsonl")
    for tool in ("cc", "c++", "gcc", "clang", "clang++", "g++", "ld", "ar"):
        path = directory / tool
        path.write_text(
            '#!/bin/sh\nprintf "%s\\n" "AC-LOAD-TOOLCHAIN-01: $0 blocked" '
            '>>"$APEX_CLOSURE_TOOLCHAIN_DENIAL"\nexit 125\n'
        )
        path.chmod(0o755)


def worker(action, folder):
    from threadpoolctl import threadpool_limits

    from experiments.a1.runtime import provenance

    claim = read(RECOVERY / "claim.json")
    check(
        str(os.getppid()) == os.environ.get("APEX_A1_EXT_OWNER")
        and claim["source"] == source_gate()
        and folder.parent == RECOVERY,
        "AC-REC-WORKER-01",
        "qualification worker",
        "exact bounded parent and recovery claim",
        dict(actual_parent=os.getppid(), folder=str(folder)),
        "start reserve qualification",
    )
    native = configure_accelerate(1)
    with threadpool_limits(limits=1):
        c, track, _ = configured_controller("reserve")
        write(folder / "native.json", provenance(native))
        if action == "build":
            install(c.problem, folder / "artifact")
        else:
            seal = read(RECOVERY / "seal.json")["manifest_sha256"]
            load_checks(c, track, RECOVERY / "build" / "artifact", folder, seal, "reserve")


def launch():
    historical_s, historical_hashes = existing()
    unchanged = git(
        "diff",
        "--name-only",
        RESERVE_SOURCE,
        "HEAD",
        "--",
        "experiments/a1_closure/reserve.py",
        "docs/computation/architecture_closure/RESERVE_PROFILE.json",
        "src",
        "configs",
        "scripts",
        "experiments/a1_ext",
    )
    check(
        not unchanged and not RECOVERY.exists(),
        "AC-REC-CLAIM-01",
        "reserve retry identity",
        "unchanged reserve graph, fresh identity",
        dict(diff=unchanged, used=RECOVERY.exists()),
        "claim one additional reserve build",
    )
    source = source_gate()
    checked = preflight(ROOT, aggregate_limit=3 * 2**30)
    free = shutil.disk_usage(OUT).free
    allocated = historical_s + COMPILER_WALL + 2 * LOAD_WALL
    check(
        free >= LIMITS["initial_free_bytes"] and allocated < LIMITS["aggregate_s"],
        "AC-REC-RESOURCES-01",
        "bounded recovery",
        dict(minimum_initial_bytes=LIMITS["initial_free_bytes"], total_s=LIMITS["aggregate_s"]),
        dict(free_bytes=free, reserved_total_s=allocated),
        "claim additional reserve build",
    )
    guard = OUT / "MEASURED_ACTIVE"
    with guard.open("x") as handle:
        json.dump(dict(owner=os.getpid(), revision=source["revision"]), handle)
    RECOVERY.mkdir()
    started = monotonic()
    ledger = dict(
        status="in_progress",
        shared_and_prior_charged_s=historical_s,
        original_ledgers_sha256=historical_hashes,
        attempts=[],
    )
    write(
        RECOVERY / "claim.json",
        dict(
            source=source,
            original_reserve=RESERVE_SOURCE,
            reviewed=REVIEWED,
            prior=historical_hashes,
            preflight=checked,
            compiler_watchdog_s=WATCHDOG,
            worker_wall_s=COMPILER_WALL,
        ),
    )

    def dispatch(name, action, wall, phase):
        folder = RECOVERY / name
        folder.mkdir()
        env = environment()
        env.update(
            TMPDIR=str(folder), MPLCONFIGDIR=str(OUT / "mpl"), XDG_CACHE_HOME=str(OUT / "cache")
        )
        env[PHASE_ENV] = phase
        if phase == "load-only":
            block_toolchain(env, folder)
        else:
            (old,) = (OUT / "reserve-build" / "artifact").glob("*.c")
            env["APEX_CLOSURE_ORIGINAL_C"] = str(old)
        attempt = dict(id=name, action=action, wall_limit_s=wall, status="claimed")
        ledger["attempts"].append(attempt)
        write(RECOVERY / "ledger.json", ledger)
        receipt = supervise(
            [sys.executable, "-B", "-m", "experiments.a1_closure.recovery", action, str(folder)],
            folder=folder,
            timeout=wall,
            cwd=ROOT,
            env=env,
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        attempt.update(
            status="closed",
            **{
                k: receipt[k]
                for k in ("reason", "returncode", "wall_s", "minimum_observed_free_disk_bytes")
            },
        )
        write(RECOVERY / "ledger.json", ledger)
        check(
            receipt["reason"] == "worker_exit" and receipt["returncode"] == 0,
            "AC-REC-DISPOSITION-01",
            name,
            "successful bounded reserve worker",
            attempt,
            "qualify ASAP-R for racing",
        )
        return folder

    try:
        installed = dispatch("build", "build", COMPILER_WALL, "installation")
        write(
            RECOVERY / "seal.json",
            dict(manifest_sha256=digest(installed / "artifact" / "artifact.json")),
        )
        for repeat in (1, 2):
            dispatch(f"load-{repeat}", "load", LOAD_WALL, "load-only")
        ledger["status"] = "reserve_artifact_qualified"
    except BaseException as error:
        ledger["status"] = "reserve_unavailable"
        ledger["error"] = getattr(error, "record", repr(error))
        ledger["traceback"] = traceback.format_exc()
    finally:
        ledger["charged_s"] = monotonic() - started
        write(RECOVERY / "ledger.json", ledger)
        guard.unlink()
    print(json.dumps(ledger, indent=2))
    return 0 if ledger["status"] == "reserve_artifact_qualified" else 2


def main():
    if len(sys.argv) == 1:
        return launch()
    action, argument = sys.argv[1:]
    folder = Path(argument)
    try:
        worker(action, folder)
    except BaseException as error:
        report = dict(
            phase=action,
            diagnostic=getattr(error, "record", repr(error)),
            traceback=traceback.format_exc(),
        )
        write(folder / "failure.json", report)
        print(json.dumps(report, indent=2), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
