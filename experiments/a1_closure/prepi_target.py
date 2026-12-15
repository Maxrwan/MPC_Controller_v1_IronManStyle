"""Assignment 2 ready-to-bind target runner. No target authorization is issued here."""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import tarfile
import traceback
from pathlib import Path
from time import monotonic

import psutil
from physics_refinement_v2.run import preflight

from experiments.a1_ext.authority import ROOT, digest, write
from experiments.a1_ext.target import runtime_versions

from .prepi_contract import (
    BUILD_LIMIT,
    DOC,
    FLAGS,
    RESERVE_C_SHA,
    SHARED_FLAGS,
    WORKER_LIMIT,
    platform_gate,
    require,
    source,
    worker_env,
)
from .prepi_guard import (
    PI_TEMPERATURE_LIMIT_C,
    SAMPLE_S,
    THROTTLE_S,
    GiB,
    Health,
    pi_health,
    supervise,
    tree_bytes,
)
from .qualification import configured_controller, read

PLAN = DOC.parent / "prepi_assignment2/TARGET_PLAN.json"
TARGET = ROOT / "results/prepi_pi"
GRANT = ROOT.parent / "PRIMARY_AUTHORIZATION.json"
WINDOW = 12.0
GRAPHS = {"A-JIT": "shared", "ASAP-R-JIT": "reserve"}
CODE = {
    "shared": "b0b0be306ecb137528705c48638209954fe7277d5446a29f58b9c0208e84ce32",
    "reserve": RESERVE_C_SHA,
}
SLUG = re.compile(r"[a-z][a-z0-9-]{0,39}")
HEAVY = (".c", ".o", ".so", ".dylib", ".casadi", ".tmp")
WORKER_WALL = {"build": WORKER_LIMIT, "load": 120, "load-2": 120, "replay": 120}


class HardwareStop(RuntimeError):
    """A campaign-wide resource stop distinct from a candidate failure."""


def slug(value):
    require(isinstance(value, str) and SLUG.fullmatch(value), "invalid campaign identity")
    return value


def authorize(plan, grant, revision, sha):
    """A finished plan and an exact external Primary grant are both required."""
    require(plan.get("status") == "READY_FOR_ASSIGNMENT2", "Assignment 2 plan is not finalized")
    keys = {
        "schema",
        "status",
        "source_revision",
        "plan_sha256",
        "campaign",
        "installation_mode",
        "reuse_campaign",
        "departmental_workloads",
    }
    require(
        set(grant) == keys
        and grant["schema"] == "apex.prepi.target.authorization/1"
        and grant["status"] == "AUTHORIZED_ASSIGNMENT2"
        and grant["source_revision"] == revision
        and grant["plan_sha256"] == sha,
        "missing exact Assignment 2 authorization",
    )
    slug(grant["campaign"])
    require(grant["campaign"] == plan["campaign"], "campaign identity differs from the final plan")
    require(
        grant["installation_mode"] in ("temporary", "persistent")
        and grant["installation_mode"] == plan["installation_mode"],
        "installation mode differs from the final plan",
    )
    if grant["reuse_campaign"] is not None:
        slug(grant["reuse_campaign"])
        require(
            grant["installation_mode"] == "persistent"
            and grant["reuse_campaign"] != grant["campaign"],
            "persistent reuse must be explicit",
        )
    workloads = grant["departmental_workloads"]
    require(isinstance(workloads, list) and bool(workloads), "representative workload required")
    for item in workloads:
        require(
            set(item) == {"label", "process_name", "argv_token"}
            and all(isinstance(v, str) and v for v in item.values()),
            "departmental workload needs a named process and exact command token",
        )
    require(len({r["label"] for r in workloads}) == len(workloads), "duplicate workload label")


def host():
    platform_gate("linux")
    board = Path("/proc/device-tree/model")
    require(
        platform.machine() in ("aarch64", "arm64")
        and board.is_file()
        and "Raspberry Pi 5" in board.read_text(errors="replace"),
        "native Raspberry Pi 5 only",
    )


def workload(specifications):
    from .target import workload_gate

    allow = []
    for item in specifications:
        found = []
        for process in psutil.process_iter(["pid", "name"]):
            try:
                if (
                    process.info["name"] == item["process_name"]
                    and item["argv_token"] in process.cmdline()
                ):
                    found.append(process)
            except psutil.NoSuchProcess:
                continue
        require(len(found) == 1, f"missing or ambiguous representative workload: {item['label']}")
        p = found[0]
        allow.append(
            {
                "pid": p.pid,
                "name": p.name(),
                "label": item["label"],
                "started_at": p.create_time(),
                "cpu_s": sum(p.cpu_times()[:2]),
                "rss_bytes": p.memory_info().rss,
            }
        )
    workload_gate("departmental" if specifications else "idle", {"departmental_processes": allow})
    return allow


def target_scope():
    return {
        "window_s": WINDOW,
        "graphs": GRAPHS,
        "conditions": ["idle", "departmental"],
        "locally_eligible": list(GRAPHS),
        "native_linux_arm64": True,
        "native_threads": 1,
        "compiler_flags": {"shared": SHARED_FLAGS, "reserve": FLAGS},
        "normalized_generated_c_sha256": CODE,
        "compiler_watchdog_s": BUILD_LIMIT,
        "build_worker_watchdog_s": WORKER_LIMIT,
        "load_worker_watchdog_s": WORKER_WALL["load"],
        "replay_worker_watchdog_s": WORKER_WALL["replay"],
        "compile_attempts_per_graph": 1,
        "fresh_loads_per_graph": 2,
        "windows_per_method_per_condition": 1,
        "initial_free_bytes": 8 * GiB,
        "minimum_available_memory_bytes": GiB,
        "minimum_free_bytes": GiB,
        "campaign_output_bytes": GiB,
        "max_temperature_c": PI_TEMPERATURE_LIMIT_C,
        "sustained_throttle_s": THROTTLE_S,
        "hardware_sample_s": SAMPLE_S,
        "installation_mode": "temporary",
        "commands_drive_actuators": False,
    }


def check_plan(plan):
    require(
        plan["schema"] == "apex.prepi.target.plan/1"
        and plan["status"] == "READY_FOR_ASSIGNMENT2"
        and all(plan.get(key) == value for key, value in target_scope().items()),
        "target plan scope or protections differ from the reviewed comparison",
    )
    slug(plan["campaign"])
    require(
        set(plan["traces"]) == set(GRAPHS)
        and all(digest(DOC / (method + ".json")) == sha for method, sha in plan["traces"].items())
        and digest(DOC / "parity_fixtures.json") == plan["parity_sha256"],
        "target replay or parity input identity mismatch",
    )


def one_phase(workspace, leaf, action, claim):
    leaf.mkdir(parents=True)
    if tree_bytes(workspace) > GiB - 16 * 2**20:
        raise HardwareStop("campaign output bound")
    if shutil.disk_usage(workspace).free < GiB or psutil.virtual_memory().available < GiB:
        raise HardwareStop("storage or memory floor")
    write(leaf / "claim.json", claim)
    phase = leaf.parent.name if action == "replay" else action
    label = f"{claim['method']} | {phase}"
    print(f"{label} starting", flush=True)
    last_notice = -30.0

    def report(sample):
        nonlocal last_notice
        if sample["wall_s"] - last_notice >= 29.9:
            last_notice = sample["wall_s"]
            clocks = f"installation {sample['wall_s']:.0f}s"
            if "compiler_elapsed_s" in sample:
                clocks += f", compiler/link {sample['compiler_elapsed_s']:.0f}s"
            print(
                f"{label} | {clocks} | hardware monitoring active, "
                f"{sample['temperature_c']:.1f}°C, flags 0x{sample['throttled_flags']:x}",
                flush=True,
            )

    baseline = read(workspace.parent / "preflight.json")["hardware"]["throttled_flags"]
    receipt = supervise(
        [sys.executable, "-B", "-m", __spec__.name, "worker", action, str(leaf)],
        leaf,
        cwd=ROOT,
        env=worker_env(
            leaf,
            "installation" if action == "build" else "load-only",
            XDG_CACHE_HOME=str(workspace / "cache"),
            MPLCONFIGDIR=str(workspace / "mpl"),
        ),
        platform=sys.platform,
        wall=WORKER_WALL[action],
        output_cap=GiB,
        output_root=workspace,
        on_sample=report if action == "build" else None,
        initial_pi_flags=baseline,
        compiler_clock=leaf / "artifact/compiler_start.txt" if action == "build" else None,
    )
    if receipt["reason"] not in ("worker_exit", "worker_watchdog", "compiler_watchdog"):
        print(f"{label} stopped after {receipt['wall_s']:.1f}s | {receipt['reason']}", flush=True)
        raise HardwareStop(receipt["reason"])
    result = leaf / "result.json"
    passed = (
        receipt["reason"] == "worker_exit"
        and receipt["returncode"] == 0
        and result.is_file()
        and read(result)["passed"]
    )
    outcome = (
        "complete" if passed else f"failed ({receipt['reason']}, exit {receipt['returncode']})"
    )
    print(f"{label} {outcome} after {receipt['wall_s']:.1f}s", flush=True)
    return passed


def installed_reuse(previous, method, identity):
    if previous is None:
        return None
    root = TARGET / slug(previous)
    saved = read(root / "campaign.json")
    require(
        saved["mode"] == "persistent"
        and saved["source"] == identity
        and (root / "finished.json").is_file(),
        "persistent installation is not source-compatible",
    )
    directory = root / "persistent/install" / method / "artifact"
    qualified = read(root / "qualified.json").get(method)
    if not qualified:
        return None
    require(
        directory.is_dir()
        and not directory.is_symlink()
        and digest(directory / "artifact.json") == qualified["seal"],
        "persistent artifact manifest missing or corrupt",
    )
    return {"directory": str(directory), "seal": qualified["seal"], "reused": True}


def worker(action, leaf):
    from threadpoolctl import threadpool_limits

    host()
    claim = read(leaf / "claim.json")
    workspace = Path(claim["workspace"])
    campaign = workspace.parent
    owner = read(campaign / "campaign.json")
    identity, plan, grant = source(), read(PLAN), read(GRANT)
    plan_sha = digest(PLAN)
    authorize(plan, grant, identity["revision"], plan_sha)
    permit = read(TARGET / "MEASURED_ACTIVE")
    method = claim["method"]
    require(
        campaign.parent == TARGET
        and grant["campaign"] == campaign.name
        and workspace.name == owner["mode"] == grant["installation_mode"]
        and owner["owner_pid"] == os.getppid()
        and permit == {"owner": os.getppid(), "campaign": campaign.name}
        and owner["plan_sha"] == plan_sha
        and owner["grant_sha"] == digest(GRANT)
        and leaf.resolve().is_relative_to(workspace)
        and claim["action"] == action
        and claim["source"] == identity == owner["source"]
        and method in plan["locally_eligible"],
        "invalid Assignment 2 worker scope",
    )
    graph = GRAPHS[method]
    with threadpool_limits(limits=1):
        require(psutil.Process().num_threads() == 1, "single native thread required")
        if action == "build":
            from .prepi_build import install

            c, _, _ = configured_controller(graph)
            flags = FLAGS if graph == "reserve" else SHARED_FLAGS
            seal = install(c.problem, leaf / "artifact", flags, CODE[graph], claim["source"])
            write(leaf / "result.json", {"passed": True, "seal": seal})
        elif action in ("load", "load-2"):
            artifact, seal = Path(claim["artifact"]["directory"]), claim["artifact"]["seal"]
            if graph == "reserve":
                from .prepi_parity import parity

                require(
                    digest(DOC / "parity_fixtures.json") == claim["parity_sha256"],
                    "parity fixtures changed",
                )
                parity(artifact, seal, leaf, limited=action == "load-2")
            else:
                from .qualification import load_checks

                c, track, _ = configured_controller(graph)
                load_checks(c, track, artifact, leaf, seal, graph)
                result_path = leaf / "result.json"
                write(result_path, {**read(result_path), "passed": True, "seal": seal})
        else:
            from .target_replay import replay

            trace = DOC / (method + ".json")
            require(digest(trace) == claim["trace_sha256"], "replay input changed")
            data = read(trace)
            require(data["states"][-1][4] > 25.0904794678376, "replay past failure region required")
            outcome = replay(
                method,
                data,
                Path(claim["artifact"]["directory"]),
                claim["artifact"]["seal"],
                leaf,
                WINDOW,
                GiB,
                claim["workloads"],
            )
            passed = (
                outcome == "window_completed" and not (leaf / "toolchain-denied.jsonl").exists()
            )
            write(leaf / "result.json", {"passed": passed, "outcome": outcome})
            return 0 if passed else 2
    return 0


def archive(campaign):
    """Archive diagnostics and manifests; native build payloads stay outside results."""
    paths = [
        p
        for p in sorted(campaign.rglob("*"))
        if p.is_file()
        and not p.is_symlink()
        and not p.name.endswith(HEAVY)
        and p.name not in {"result_files.json", "archived.json", "finished.json"}
        and "blocked-toolchain" not in p.parts
        and "cache" not in p.parts
        and "mpl" not in p.parts
    ]
    heavy = {
        str(path.relative_to(campaign)): {"bytes": path.stat().st_size, "sha256": digest(path)}
        for path in campaign.rglob("*")
        if path.is_file() and not path.is_symlink() and path.name.endswith(HEAVY)
    }
    write(campaign / "native_file_inventory.json", heavy)
    paths = [p for p in paths if p.name != "native_file_inventory.json"]
    paths.append(campaign / "native_file_inventory.json")
    manifest = {str(path.relative_to(campaign)): digest(path) for path in paths}
    write(campaign / "result_files.json", manifest)
    paths.append(campaign / "result_files.json")
    require(
        shutil.disk_usage(campaign).free >= GiB + sum(p.stat().st_size for p in paths),
        "archive handoff would cross the disk floor",
    )
    temp, final = (
        campaign.with_name(campaign.name + ext) for ext in (".partial", "-results.tar.gz")
    )
    with temp.open("xb") as stream:
        with tarfile.open(fileobj=stream, mode="w:gz", compresslevel=5) as result:
            for path in paths:
                result.add(path, arcname=str(path.relative_to(campaign)), recursive=False)
        stream.flush()
        os.fsync(stream.fileno())
    with tarfile.open(temp, mode="r:gz") as result:
        require(len(result.getmembers()) == len(paths), "incomplete archive")
        for name, fingerprint in manifest.items():
            with result.extractfile(name) as stream:
                require(
                    hashlib.file_digest(stream, "sha256").hexdigest() == fingerprint,
                    "archive integrity mismatch",
                )
    require(not final.exists(), "results archive already exists")
    temp.rename(final)
    write(campaign / "archived.json", {"archive": final.name, "sha256": digest(final)})
    return final


def owned_cleanup(campaign, state, qualified):
    receipt = read(campaign / "archived.json")
    require(receipt["archive"] == campaign.name + "-results.tar.gz", "foreign archive receipt")
    final = TARGET / receipt["archive"]
    require(
        final.is_file() and digest(final) == receipt["sha256"], "cleanup requires verified archive"
    )
    workspace = campaign / state["mode"]
    require(workspace.parent == campaign and not workspace.is_symlink(), "safe campaign workspace")
    if state["mode"] == "temporary":
        if workspace.is_dir():
            shutil.rmtree(workspace)
        return
    for path in sorted(workspace.rglob("*"), reverse=True):
        if not path.is_file():
            continue
        persevere = False
        for record in qualified.values():
            artifact = Path(record["directory"])
            if artifact.is_relative_to(workspace) and path.parent == artifact:
                saved = read(artifact / "artifact.json")
                persevere |= path.name in {"artifact.json", *saved["artifacts"]}
        if not persevere:
            path.unlink()


def exclusion():
    inherited = preflight(ROOT, aggregate_limit=3 * GiB)
    for checkout in ROOT.parent.parent.glob("APEX*/repository"):
        for marker in (checkout / "results").rglob("*_ACTIVE"):
            if marker.name in ("MEASURED_ACTIVE", "D3_ACTIVE"):
                require(
                    read(marker).get("active") is False, f"conflicting benchmark lease: {marker}"
                )
    return inherited


def target_preflight():
    host()
    identity, plan = source(), read(PLAN)
    check_plan(plan)
    runtime = runtime_versions()
    tools = {name: shutil.which(name) for name in ("cc", "vcgencmd")}
    require(all(tools.values()), f"missing target prerequisites: {tools}")
    require(
        shutil.disk_usage(ROOT).free >= plan["initial_free_bytes"]
        and psutil.virtual_memory().available >= plan["minimum_available_memory_bytes"],
        "target needs 8 GiB free storage and 1 GiB available RAM",
    )
    health = pi_health()
    stop = Health("linux").stop(health, monotonic())
    require(stop is None, f"unsafe initial hardware observation: {stop}")
    lease = exclusion()
    workload([])
    return identity, plan, runtime, {"hardware": health, "lease": lease, "tools": tools}


def launch():
    require(GRANT.is_file(), "waiting for Primary's PRIMARY_AUTHORIZATION.json beside the launcher")
    identity, plan, runtime, checks = target_preflight()
    grant = read(GRANT)
    authorize(plan, grant, identity["revision"], digest(PLAN))
    print("Target preflight passed | two native graphs | temporary installation", flush=True)
    TARGET.mkdir(parents=True, exist_ok=True)
    campaign = TARGET / grant["campaign"]
    permit = TARGET / "MEASURED_ACTIVE"
    with permit.open("x") as lock:
        json.dump({"owner": os.getpid(), "campaign": campaign.name}, lock)
    try:
        campaign.mkdir()
        write(campaign / "preflight.json", checks)
        return campaign_run(campaign, identity, plan, grant, runtime)
    finally:
        permit.unlink()


def campaign_run(campaign, identity, plan, grant, runtime):
    mode = grant["installation_mode"]
    workspace = campaign / mode
    workspace.mkdir()
    state = {
        "owner_pid": os.getpid(),
        "owner_started_at": psutil.Process().create_time(),
        "source": identity,
        "mode": mode,
        "grant_sha": digest(GRANT),
        "plan_sha": digest(PLAN),
        "runtime": runtime,
    }
    write(campaign / "campaign.json", state)
    qualified, outcomes = {}, {}
    try:
        for method in GRAPHS:
            if method not in plan["locally_eligible"]:
                outcomes[method] = {"eligibility": "local gate unavailable"}
                continue
            leaf = workspace / "install" / method
            args = {"source": identity, "method": method, "workspace": str(workspace)}
            try:
                native = installed_reuse(grant["reuse_campaign"], method, identity)
                if native is None:
                    if not one_phase(workspace, leaf, "build", {**args, "action": "build"}):
                        outcomes[method] = {"eligibility": "installation failed"}
                        continue
                    native = {
                        "directory": str(leaf / "artifact"),
                        "seal": read(leaf / "result.json")["seal"],
                        "reused": False,
                    }
                for action in ("load", "load-2"):
                    ok = one_phase(
                        workspace,
                        workspace / action / method,
                        action,
                        {
                            **args,
                            "action": action,
                            "artifact": native,
                            "parity_sha256": plan["parity_sha256"],
                        },
                    )
                    if not ok:
                        break
                if ok:
                    qualified[method] = native
                outcomes[method] = {"eligibility": "qualified" if ok else "native parity failed"}
            except (ValueError, OSError) as error:
                outcomes[method] = {
                    "eligibility": "installation or artifact unavailable",
                    "detail": repr(error),
                }
            write(campaign / "outcomes.json", outcomes)
        write(campaign / "qualified.json", qualified)
        if qualified:
            for phase in ("idle", "departmental"):
                if phase == "departmental":
                    input("Start the approved departmental workload, then press Enter once. ")
                processes = workload([] if phase == "idle" else grant["departmental_workloads"])
                write(campaign / f"{phase}_workloads.json", processes)
                for method, native in qualified.items():
                    current = workload([] if phase == "idle" else grant["departmental_workloads"])
                    require(
                        [(p["pid"], p["started_at"]) for p in current]
                        == [(p["pid"], p["started_at"]) for p in processes],
                        "condition changed between benchmark windows",
                    )
                    p = workspace / phase / method
                    passed = one_phase(
                        workspace,
                        p,
                        "replay",
                        {
                            "action": "replay",
                            "source": identity,
                            "method": method,
                            "workspace": str(workspace),
                            "artifact": native,
                            "trace_sha256": plan["traces"][method],
                            "workloads": current,
                        },
                    )
                    outcomes[method][phase] = passed
                    write(campaign / "outcomes.json", outcomes)
    except (OSError, ValueError, RuntimeError, EOFError, KeyboardInterrupt) as error:
        write(
            campaign / "campaign_failure.json",
            {
                "error": repr(error),
                "traceback": traceback.format_exc(),
            },
        )
        raise
    finally:
        write(campaign / "outcomes.json", outcomes)
        write(campaign / "qualified.json", qualified)
        try:
            final = archive(campaign)
        except (OSError, ValueError, tarfile.TarError):
            print(f"Results archive failed. Original evidence remains at {campaign}.", flush=True)
            raise
        owned_cleanup(campaign, state, qualified)
        write(campaign / "finished.json", {"archive": final.name, "outcomes": outcomes})
        print(
            f"Results archive: {final}\nSHA-256 receipt: {campaign / 'archived.json'}", flush=True
        )
    return (
        0
        if qualified
        and all(outcomes[k].get("idle") and outcomes[k].get("departmental") for k in qualified)
        else 2
    )


def permit_collision(name, pid):
    permit = TARGET / "MEASURED_ACTIVE"
    return permit.exists() and read(permit) != {"owner": pid, "campaign": name}


def recover(name):
    """Retain interrupted diagnostics and clean only a nonrunning owned workspace."""
    host()
    campaign = TARGET / slug(name)
    require(not campaign.is_symlink() and campaign.is_dir(), "unknown campaign")
    state = read(campaign / "campaign.json")
    require(state["mode"] in ("temporary", "persistent"), "invalid stored workspace mode")
    workspace = campaign / state["mode"]
    pid = state["owner_pid"]
    try:
        same = psutil.Process(pid).create_time() == state["owner_started_at"]
    except psutil.NoSuchProcess:
        same = False
    require(not same, "live campaign must be allowed to finish orderly")
    for record in workspace.rglob("process_group.json"):
        try:
            os.killpg(read(record)["pid"], 0)
        except ProcessLookupError:
            continue
        raise ValueError("unfinished worker group still present; preserve the workspace")
    require(not (campaign / "finished.json").exists(), "campaign is already finalized")
    require(not permit_collision(name, pid), "another campaign owns the active guard")
    if not (campaign / "archived.json").is_file():
        final = campaign.with_name(campaign.name + "-results.tar.gz")
        temporary = campaign.with_name(campaign.name + ".partial")
        require(not final.is_symlink() and not temporary.is_symlink(), "invalid recovery archive")
        if final.is_file():
            manifest = read(campaign / "result_files.json")
            with tarfile.open(final, mode="r:gz") as archived:
                for key, fingerprint in manifest.items():
                    with archived.extractfile(key) as stream:
                        require(
                            hashlib.file_digest(stream, "sha256").hexdigest() == fingerprint,
                            "interrupted archive integrity failure",
                        )
            write(campaign / "archived.json", {"archive": final.name, "sha256": digest(final)})
        else:
            temporary.unlink(missing_ok=True)
            archive(campaign)
    # A previous hardware interruption never grants persistent admission.
    owned_cleanup(campaign, state, {})
    write(campaign / "finished.json", {"interrupted": True, "resumed": False})
    permit = TARGET / "MEASURED_ACTIVE"
    if permit.is_file() and read(permit) == {"owner": pid, "campaign": name}:
        permit.unlink()
    print(
        f"Recovered archive: {TARGET / (name + '-results.tar.gz')}\n"
        f"SHA-256 receipt: {campaign / 'archived.json'}",
        flush=True,
    )


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument(
        "action", nargs="?", choices=("start", "check", "worker", "recover"), default="start"
    )
    args.add_argument("parameters", nargs="*")
    parsed = args.parse_args()
    expected = {"worker": 2, "recover": 1}.get(parsed.action, 0)
    if len(parsed.parameters) != expected:
        args.error(f"{parsed.action} requires {expected} positional arguments")
    try:
        if parsed.action == "check":
            identity, plan, runtime, checks = target_preflight()
            print(json.dumps({"passed": True, "source": identity, "runtime": runtime, **checks}))
            print(f"Preflight only. Campaign {plan['campaign']} requires Primary authorization.")
            return 0
        if parsed.action == "worker":
            return worker(parsed.parameters[0], Path(parsed.parameters[1]))
        if parsed.action == "recover":
            return recover(parsed.parameters[0])
        return launch()
    except (OSError, ValueError, RuntimeError, EOFError) as error:
        print(
            json.dumps({"blocked": repr(error), "traceback": traceback.format_exc()}),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
