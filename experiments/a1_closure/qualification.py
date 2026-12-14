"""One-use shared-graph artifact build and compiler-blocked fresh-process qualification."""

import argparse
import json
import os
import shutil
import sys
import traceback
from pathlib import Path
from time import monotonic

from physics_refinement_v2.run import preflight
from threading_study.config import configure_accelerate

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, git, verify, write
from experiments.a1_ext.cli import environment

from .persistent import BASE, PHASE_ENV, check

OUT = ROOT / "results/computational_architecture_closure"
DOC = ROOT / "docs/computation/architecture_closure"
LIMITS = dict(
    builds=2,
    per_build_s=300,
    aggregate_s=3000,
    attempts=6,
    per_sim_s=900,
    initial_free_bytes=4 * 2**30,
    minimum_free_bytes=2**30,
    output_bytes=2**30,
)


def source_gate():
    source = verify()
    outside = git("diff", "--name-only", BASE, "HEAD").splitlines()
    allowed = (
        "experiments/a1_closure/",
        "tests/unit/test_a1_closure",
        "docs/computation/architecture_closure/",
        "docs/CODEX_HANDOFF.md",
        "docs/DECISIONS.md",
    )
    violations = [name for name in outside if not name.startswith(allowed)]
    status = git("status", "--porcelain")
    check(
        not violations and not status and source["scientific"] == 467,
        "AC-SOURCE-01",
        "accepted source",
        "clean source with 467 accepted scientific bindings",
        dict(violations=violations, status=status, bindings=source),
        "qualify linked solver",
    )
    return source


def read(path):
    return json.loads(path.read_bytes())


def load_checks(controller, track, built, output, manifest_sha256):
    import numpy as np
    from threadpoolctl import threadpool_limits

    from apex.control.trajectory.planner import TrajectoryPlanner
    from apex.optimization.solvers.ipopt import IpoptSolver
    from experiments.a1.analysis import decode
    from experiments.a1_ext.authority import DOC as EXT_DOC
    from experiments.a1_ext.jit_recovery import FIXTURES
    from experiments.a1_ext.jit_recovery_parity import within
    from experiments.a1_ext.target_jit import validate_oracles
    from experiments.a1_pi.benchmark import BackendClock

    from .persistent import ORACLES, load

    snapshots = read(ROOT / "docs/computation/a1_pi/fixtures/snapshots.json")["snapshots"]
    by_id = {row["id"]: row for row in snapshots}
    retained = [by_id[name] for name in FIXTURES]
    with threadpool_limits(limits=1):
        loaded = load(controller.problem, built, manifest_sha256)
        controller.solver = loaded
        from types import SimpleNamespace

        checks = validate_oracles(SimpleNamespace(controller=controller, track=track), retained)
        write(output / "oracle_parity.json", checks)
        check(
            set(checks) == set(FIXTURES)
            and all(
                set(values) == set(ORACLES) and all(row["passed"] for row in values.values())
                for values in checks.values()
            ),
            "AC-ORACLE-01",
            "compiled oracle parity",
            "five matched oracles on all three fixtures",
            checks,
            "qualify linked solver",
        )
        symbolic = IpoptSolver(controller.problem, {"ipopt.warm_start_init_point": "yes"})
        planner = TrajectoryPlanner(controller, track)
        for backend in (loaded, symbolic):
            backend.backend = BackendClock(backend.backend)
        results = []
        tolerances = read(EXT_DOC / "final_readiness/CHECK_PLAN.json")
        for fixture in retained:
            release = decode(fixture["release"])
            observations = {}
            for key, backend in (("symbolic", symbolic), ("loaded", loaded)):
                controller.reset()
                controller.solution = tuple(
                    np.asarray(value).copy() for value in fixture["warm_seed"]
                )
                controller.solver = backend
                buffer, tracker = release.forecast_inputs()
                tracker.previous[:] = fixture["release"]["tracker_previous"]
                packet, event = planner.prepare(
                    release.plan_id,
                    release.state,
                    release.prefix.release_time,
                    release.estimated_delay,
                    buffer,
                    tracker,
                )
                observations[key] = dict(
                    event=event,
                    candidate=None if packet is None else packet.as_dict(),
                    solution=controller.solution,
                    invocation=backend.backend.last,
                )
            results.append(dict(fixture=fixture["id"], observations=observations))
            write(output / "preparations.json", results)
            a, b = observations["symbolic"], observations["loaded"]
            check(
                all(
                    row["candidate"] is not None and row["event"]["success"]
                    for row in observations.values()
                ),
                "AC-PREP-01",
                "optimizer admission and gains",
                "two admitted gain-ready solutions",
                {name: row["event"] for name, row in observations.items()},
                "qualify linked solver",
            )
            aa, bb = a["event"], b["event"]
            left = a["invocation"]["request"]
            right = b["invocation"]["request"]
            comparisons = dict(
                requests=left == right,
                objective=within(
                    aa["objective"],
                    bb["objective"],
                    tolerances["objective_absolute_tolerance"],
                    tolerances["objective_relative_tolerance"],
                ),
                states=within(
                    a["candidate"]["states"],
                    b["candidate"]["states"],
                    tolerances["state_maximum_absolute_difference"],
                ),
                controls=within(
                    a["candidate"]["controls"],
                    b["candidate"]["controls"],
                    tolerances["input_maximum_absolute_difference"],
                ),
                gains=within(a["candidate"]["gains"], b["candidate"]["gains"], 1e-5, 1e-7),
            )
            results[-1]["parity"] = comparisons
            write(output / "preparations.json", results)
            check(
                all(comparisons.values()),
                "AC-PREP-02",
                "compiled preparation parity",
                "matching requests, objective, states, inputs and gains at existing tolerances",
                dict(checks=comparisons, symbolic=aa, loaded=bb),
                "qualify linked solver",
            )

    denied = output / "toolchain-denied.jsonl"
    check(
        not denied.exists(),
        "AC-LOAD-TOOLCHAIN-01",
        "normal startup",
        "no compiler or linker calls",
        str(denied),
        "qualify load-only startup",
    )
    write(
        output / "result.json",
        dict(
            outcome="pass",
            graph="shared",
            pid=os.getpid(),
            linked_load_s=loaded.construction_seconds,
            preparations=len(results),
            first_invocation=results[0]["fixture"],
            recurring_invocations=[row["fixture"] for row in results[1:]],
        ),
    )


def worker(action, folder):
    claim = read(OUT / "claim.json")
    owner = os.environ.get("APEX_A1_EXT_OWNER")
    check(
        owner == str(os.getppid()) and claim["source"] == source_gate(),
        "AC-WORKER-01",
        "qualification owner",
        dict(parent=os.getppid(), exact_source=True),
        dict(owner=owner, claimed_source=claim["source"]),
        "start native qualification",
    )
    native = configure_accelerate(1)
    from threadpoolctl import threadpool_limits

    from experiments.a1.runtime import provenance
    from experiments.a1_pi.preparation import controller

    from .persistent import build

    with threadpool_limits(limits=1):
        c, track, _ = controller("G2G10")
        write(folder / "native.json", provenance(native))
        if action == "build":
            build(c.problem, folder / "artifact")
        else:
            artifact = OUT / "shared-build" / "artifact"
            seal = read(OUT / "installation_seal.json")["manifest_sha256"]
            load_checks(c, track, artifact, folder, seal)


def qualify():
    source = source_gate()
    check(
        not OUT.exists(),
        "AC-ATTEMPT-01",
        "resource ownership",
        "fresh closure identity",
        str(OUT),
        "allocate shared graph build",
    )
    available = shutil.disk_usage(ROOT).free
    check(
        available >= LIMITS["initial_free_bytes"],
        "AC-DISK-01",
        "resource preflight",
        LIMITS["initial_free_bytes"],
        available,
        "allocate shared graph build",
        "Free unrelated storage.",
    )
    ready = preflight(ROOT, aggregate_limit=3 * 2**30)
    started = monotonic()
    OUT.mkdir(parents=True, exist_ok=False)
    guard = OUT / "MEASURED_ACTIVE"
    guard.write_text(json.dumps(dict(owner=os.getpid(), revision=source["revision"])))
    claim = dict(
        source=source,
        protocol_sha256=digest(DOC / "CORRESPONDENCE.md"),
        limits=LIMITS,
        preflight=ready,
        graph="unrestricted",
        targeted_platform="Mac ARM64 local only",
    )
    write(OUT / "claim.json", claim)
    ledger = dict(
        source=source,
        build_attempts=[],
        load_attempts=[],
        nominal_attempts=[],
        disturbance_attempts=[],
        status="qualification_in_progress",
    )
    write(OUT / "ledger.json", ledger)
    env = environment()
    env.update(TMPDIR=str(OUT), MPLCONFIGDIR=str(OUT / "mpl"), XDG_CACHE_HOME=str(OUT / "cache"))

    def run(name, action, wall, phase):
        folder = OUT / name
        folder.mkdir()
        current = {**env, PHASE_ENV: phase}
        if phase == "load-only":
            denied = folder / "toolchain-denied.jsonl"
            deny = folder / "blocked-toolchain"
            deny.mkdir()
            current["APEX_CLOSURE_TOOLCHAIN_DENIAL"] = str(denied)
            current["PATH"] = str(deny) + os.pathsep + current["PATH"]
            for tool in ("cc", "c++", "gcc", "clang", "clang++", "g++", "ld", "ar"):
                path = deny / tool
                path.write_text(
                    '#!/bin/sh\nprintf "%s\\n" "AC-LOAD-TOOLCHAIN-01: $0 blocked" '
                    '>>"$APEX_CLOSURE_TOOLCHAIN_DENIAL"\nexit 125\n'
                )
                path.chmod(0o755)
        group = "build_attempts" if action == "build" else "load_attempts"
        attempt = dict(id=name, allocation_s=wall, status="claimed")
        ledger[group].append(attempt)
        write(OUT / "ledger.json", ledger)
        result = supervise(
            [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_closure.qualification",
                action,
                str(folder),
            ],
            folder=folder,
            timeout=wall,
            cwd=ROOT,
            env=current,
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        attempt.update(
            result={
                k: result[k]
                for k in ("reason", "returncode", "wall_s", "minimum_observed_free_disk_bytes")
            }
        )
        success = result["reason"] == "worker_exit" and result["returncode"] == 0
        attempt["status"] = "completed" if success else "blocked"
        write(OUT / "ledger.json", ledger)
        check(
            success,
            "AC-GATE-WORKER-01",
            name,
            "worker exit 0 with original evidence retained",
            attempt["result"],
            "qualify persistent backend; stop before simulation",
        )
        return folder

    try:
        native = run("shared-build", "build", 300, "installation") / "artifact"
        write(
            OUT / "installation_seal.json", dict(manifest_sha256=digest(native / "artifact.json"))
        )
        for index in (1, 2):
            run(f"shared-load-{index}", "load", 80, "load-only")
        ledger["status"] = "shared_artifact_qualified"
    except BaseException as error:
        ledger["status"] = "BLOCKED_STOP_FOR_PRIMARY"
        ledger["error"] = getattr(error, "record", {"exception": repr(error)})
        raise
    finally:
        ledger["elapsed_s"] = monotonic() - started
        write(OUT / "ledger.json", ledger)
        guard.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("qualify-shared", "build", "load"))
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        if args.action == "qualify-shared":
            qualify()
        else:
            worker(args.action, args.folder)
    except BaseException as error:
        details = getattr(
            error,
            "record",
            dict(
                id="AC-UNHANDLED-01",
                subsystem=args.action,
                expected="completed check",
                observed=repr(error),
                operation=args.action,
                disposition="blocked",
            ),
        )
        record = dict(**details, phase=args.action, traceback=traceback.format_exc())
        if args.folder and args.folder.parent == OUT and args.folder.is_dir():
            write(args.folder / "failure.json", record)
        print(json.dumps(record, indent=2), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
