"""Authorization-gated native Pi installation and sustained retained-state replay."""

import argparse
import json
import os
import platform
import shutil
import sys
import traceback
from pathlib import Path

import psutil

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, git, write
from experiments.a1_ext.cli import environment
from experiments.a1_ext.target import runtime_versions
from experiments.a1_pi.support import environment as observe_platform

from .persistent import PHASE_ENV, check
from .qualification import DOC, configured_controller, load_checks, read, source_gate
from .recovery import block_toolchain, install
from .recovery_cc import WATCHDOG

PLAN = DOC / "target_plan.json"
OUT = ROOT / "results/architecture_closure_pi01"
PROTECTED_ACTIONS = ("install", "idle", "departmental")
ARGUMENTS = ("build", "load", "replay")


def plan_gate():
    observed = {
        "system": platform.system(),
        "machine": platform.machine(),
        "board": Path("/proc/device-tree/model").read_text(errors="replace").strip("\x00\n")
        if Path("/proc/device-tree/model").is_file()
        else None,
    }
    check(
        observed["system"] == "Linux"
        and observed["machine"] in ("aarch64", "arm64")
        and "Raspberry Pi 5" in (observed["board"] or ""),
        "AC-PI-HOST-01",
        "target host",
        "native Linux ARM64 Raspberry Pi 5",
        observed,
        "claim target numerical phase",
    )
    return read(PLAN), source_gate(), runtime_versions(), observed


def authorized(template, sha, action, revision):
    keys = tuple(template["scope"])
    expected = dict(
        schema="apex.architecture-closure.target.authorization/1",
        status="AUTHORIZED",
        source_revision=revision,
        plan_sha256=sha,
        mode=action,
        **{k: template["scope"][k] for k in keys},
    )
    return expected


def workload_gate(action, authority):
    permitted = {int(entry["pid"]): entry["name"] for entry in authority["departmental_processes"]}
    if action == "departmental":
        check(
            bool(permitted),
            "AC-PI-WORKLOAD-01",
            "concurrency preflight",
            "named representative departmental processes",
            "empty approved workload",
            "dispatch documented concurrent phase",
        )
    else:
        check(
            not permitted,
            "AC-PI-WORKLOAD-02",
            "concurrency preflight",
            "no approved concurrent tasks on idle or installation phase",
            permitted,
            "dispatch phase",
        )
    inventory = {}
    others = []
    for process in psutil.process_iter(["pid", "name"]):
        pid, name = process.info["pid"], process.info["name"]
        if pid == os.getpid():
            continue
        if pid in permitted:
            inventory[pid] = name
        elif name is None or any(
            term in name.lower() for term in ("python", "ipopt", "pytest", "benchmark", "streamlit")
        ):
            others.append({"pid": pid, "name": name})
    check(
        inventory == permitted and not others,
        "AC-PI-WORKLOAD-03",
        "concurrency preflight",
        {"approved": permitted, "no_other_numerical_workloads": True},
        {"observed": inventory, "other": others},
        "claim workload condition",
    )
    return inventory


def worker(action, folder):
    from threadpoolctl import threadpool_limits

    claim = read(folder / "claim.json")
    owner = read(OUT / "MEASURED_ACTIVE")
    phase = folder.resolve().parent
    check(
        phase.parent == OUT.resolve()
        and phase.name == owner["mode"]
        and owner["pid"] == os.getppid()
        and str(os.getppid()) == os.environ.get("APEX_A1_EXT_OWNER")
        and action in ARGUMENTS
        and action == claim["worker_mode"]
        and claim["source"] == source_gate(),
        "AC-PI-WORKER-01",
        "target supervision",
        "bound owner and exact source",
        claim,
        "start target worker",
    )
    with threadpool_limits(limits=1):
        write(folder / "hardware_before.json", observe_platform())
        c, track, _ = configured_controller(claim["graph"])
        if action == "build":
            check(
                claim["watchdog_s"] == WATCHDOG,
                "AC-PI-BUILD-WALL-01",
                "native installation",
                WATCHDOG,
                claim["watchdog_s"],
                "compile within authorized watchdog",
            )
            install(c.problem, folder / "artifact")
        elif action == "load":
            root = OUT / "install" / f"{claim['graph']}-build" / "artifact"
            load_checks(c, track, root, folder, claim["seal"], claim["graph"])
        else:
            from .target_replay import replay

            root = OUT / "install" / f"{claim['graph']}-build" / "artifact"
            outcome = replay(
                claim["case"],
                read(Path(claim["trace"])),
                root,
                claim["seal"],
                folder,
                claim["duration_s"],
                claim["minimum_available_memory_bytes"],
                claim["departmental_processes"],
            )
            return 0 if outcome == "window_completed" else 2
    return 0


def launch(action, grant):
    plan, source, versions, host = plan_gate()
    authority = read(grant)
    processes = authority.get("departmental_processes", [])
    check(
        authority
        == {
            **authorized(plan, digest(PLAN), action, source["revision"]),
            "departmental_processes": processes,
        },
        "AC-PI-AUTH-01",
        "Primary approval",
        "exact source, manifest, count and resource-bound human authorization",
        authority,
        "claim target phase",
    )
    workload = workload_gate(action, authority)
    limits = plan["scope"]["resource_limits"]
    check(
        bool(plan["scope"]["eligible"]),
        "AC-PI-ELIGIBLE-01",
        "local qualification",
        "at least one eligible architecture",
        plan["scope"]["eligible"],
        "claim target qualification",
    )
    memory = psutil.virtual_memory().available
    check(
        memory >= limits["minimum_available_memory_bytes"],
        "AC-PI-MEMORY-01",
        "target preflight",
        limits["minimum_available_memory_bytes"],
        memory,
        "reserve target process memory",
    )
    folder = OUT / action
    free = shutil.disk_usage(ROOT).free
    check(
        not folder.exists() and free >= limits["dispatch_free_bytes"],
        "AC-PI-GATE-01",
        "one-use target resources",
        {"fresh": True, "reservation_bytes": limits["dispatch_free_bytes"]},
        {"exists": folder.exists(), "free_bytes": free},
        "start authorized target phase",
    )
    paths = {
        ROOT,
        *(
            Path(line[9:])
            for line in git("worktree", "list", "--porcelain").splitlines()
            if line.startswith("worktree ")
        ),
        *ROOT.parent.parent.glob("APEX*/repository"),
    }
    conflicts = []
    for worktree in paths:
        for pattern in ("MEASURED_ACTIVE", "D3_ACTIVE"):
            for marker in (worktree / "results").rglob(pattern):
                try:
                    active = read(marker).get("active", True)
                except (OSError, ValueError, AttributeError):
                    active = True
                if active is not False:
                    conflicts.append(str(marker))
    check(
        not conflicts,
        "AC-PI-LEASE-01",
        "benchmark exclusion",
        "no active measured workload lease",
        sorted(conflicts),
        "claim target phase",
    )
    OUT.mkdir(parents=True, exist_ok=True)
    guard = OUT / "MEASURED_ACTIVE"
    with guard.open("x") as stream:
        json.dump(
            {"pid": os.getpid(), "mode": action, "authorization_sha256": digest(grant)},
            stream,
        )
    folder.mkdir()
    outcomes = []
    write(
        folder / "invocation.json",
        {
            "authorization": authority,
            "host": host,
            "runtime": versions,
            "source": source,
            "observed_workload": workload,
        },
    )

    def run(name, mode, graph, wall, **kwargs):
        leaf = folder / name
        leaf.mkdir()
        env = environment()
        env.update(
            TMPDIR=str(leaf),
            MPLCONFIGDIR=str(OUT / "mpl"),
            XDG_CACHE_HOME=str(OUT / "cache"),
        )
        claim = dict(source=source, graph=graph, worker_mode=mode, **kwargs)
        if mode == "build":
            env[PHASE_ENV] = "installation"
            asset = plan["graphs"][graph]["generated_c"]
            c_source = ROOT / asset["path"]
            check(
                digest(c_source) == asset["sha256"],
                "AC-PI-CODEGEN-01",
                "native graph receipt",
                asset,
                digest(c_source),
                "compile same qualified graph",
            )
            env["APEX_CLOSURE_ORIGINAL_C"] = str(c_source)
        else:
            env[PHASE_ENV] = "load-only"
            block_toolchain(env, leaf)
        write(leaf / "claim.json", claim)
        result = supervise(
            [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_closure.target",
                "--worker",
                mode,
                str(leaf),
            ],
            folder=leaf,
            timeout=wall,
            cwd=ROOT,
            env=env,
            output_root=OUT,
            aggregate_limit=limits["output_bytes"],
            minimum_free_bytes=limits["minimum_free_bytes"],
        )
        outcomes.append(
            {
                "worker": name,
                "reason": result["reason"],
                "returncode": result["returncode"],
                "wall_s": result["wall_s"],
            }
        )
        write(folder / "dispositions.json", outcomes)
        return result["reason"] == "worker_exit" and result["returncode"] == 0

    try:
        if action == "install":
            qualified = {}
            for graph, model in plan["graphs"].items():
                if not run(
                    graph + "-build",
                    "build",
                    graph,
                    model["installation_wall_s"],
                    watchdog_s=model["compiler_watchdog_s"],
                ):
                    qualified[graph] = None
                    continue
                seal = digest(folder / (graph + "-build") / "artifact" / "artifact.json")
                a = run(graph + "-load-1", "load", graph, limits["load_wall_s"], seal=seal)
                b = a and run(graph + "-load-2", "load", graph, limits["load_wall_s"], seal=seal)
                qualified[graph] = seal if b else None
            write(folder / "qualified_artifacts.json", qualified)
            return 0 if all(qualified.values()) else 2
        qualified = read(OUT / "install" / "qualified_artifacts.json")
        for case in plan["scope"]["eligible"]:
            model = plan["cases"][case]
            graph = model["graph"]
            seal = qualified.get(graph)
            if not seal:
                outcomes.append(
                    {"case": case, "disposition": "skipped unqualified target artifact"}
                )
                continue
            trace = ROOT / model["path"]
            check(
                digest(trace) == model["sha256"],
                "AC-PI-TRACE-HASH-01",
                "retained observation identity",
                model["sha256"],
                digest(trace),
                "start sustained target replay",
            )
            run(
                case,
                "replay",
                graph,
                limits["case_wall_s"],
                seal=seal,
                case=case,
                trace=str(trace),
                duration_s=plan["scope"]["observation_duration_s"],
                departmental_processes=processes,
                minimum_available_memory_bytes=limits["minimum_available_memory_bytes"],
            )
        write(folder / "dispositions.json", outcomes)
        return (
            0
            if all(
                row.get("returncode") == 0 and row.get("reason") == "worker_exit"
                for row in outcomes
            )
            else 2
        )
    finally:
        guard.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=PROTECTED_ACTIONS)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if args.worker:
            phase, path = args.worker
            return worker(phase, Path(path))
        check(
            args.authorization is not None and args.action is not None,
            "AC-PI-AUTH-00",
            "Primary approval",
            "one approved phase and exact JSON",
            args.action,
            "start target program",
        )
        return launch(args.action, args.authorization.resolve())
    except Exception as error:  # noqa: BLE001 - retain the original worker fault
        record = {
            "diagnostic": getattr(error, "record", repr(error)),
            "traceback": traceback.format_exc(),
        }
        if args.worker:
            write(Path(args.worker[1]) / "failure.json", record)
        print(json.dumps(record, indent=2, default=str), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
