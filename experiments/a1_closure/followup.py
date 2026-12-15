"""One-use symbolic ASAP-R screens under the original architecture ledger."""

import argparse
import json
import os
import shutil
import sys
import traceback
from dataclasses import asdict
from pathlib import Path

from physics_refinement_v2.run import preflight

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, git, write
from experiments.a1_ext.cli import environment

from .qualification import LIMITS, read
from .recovery import block_toolchain

BASE = "6f37159da30f5c0d184738bc471213805110e23c"
OLD_RACE = "3679d48c5d72b699e9182c62cd8a960ea74adf15"
OUT = ROOT / "results/asap_followup"
TIMED_OUT = ROOT / "results/asap_steering_time"
TIMED_START = "7090107a2c35753c19a5b57d83e167b8584d7a2b"
TIMED_WALL = {"short": 85, "lap": 210}
TIMED_PROGRESS = 25.0904794678376
BRANCH = "codex/asap-root-cause-recovery"
DOC = ROOT / "docs/computation/architecture_closure/asap_followup"
WALL = {"fixtures": 100, "short": 160, "lap": 550, "disturbance": 480}
BASE_STUDY_SHA = "e8157ffd283be6a0fd729fd69f2c04af8b48e1cc362a3b7035476319fbbc6e0f"
STEPS = ("fixtures", "short", "lap", "disturbance")
CORNER_PLAN = 26
FAILURE_PROGRESS = 23.102862472867827


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_source():
    require(git("branch", "--show-current") == BRANCH, "wrong research branch")
    require(not git("status", "--porcelain"), "research tree must be clean")
    allowed = (
        "experiments/a1_closure/followup.py",
        "experiments/a1_closure/followup_diagnose.py",
        "experiments/a1_closure/steering_time.py",
        "tests/unit/test_a1_closure_steering_time.py",
        "docs/computation/architecture_closure/asap_followup/",
        "docs/CODEX_HANDOFF.md",
    )
    diff = git("diff", "--name-only", BASE, "HEAD").splitlines()
    require(all(p.startswith(allowed) for p in diff), f"unexpected source changes: {diff}")
    frozen = read(ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json")[
        "execution_source_sha256"
    ]
    require(len(frozen) == 467, "incomplete approved bindings")
    for name, expected in frozen.items():
        require(digest(ROOT / name) == expected, f"scientific source changed: {name}")
    require(
        git("rev-parse", "physics-refinement-v2") == "6cda06648c240cd869eb7c0a7c09501713c75110"
        and git("rev-parse", "performance-synthetic-v1")
        == "76d9eaa65af02efb0263916adc75d5247a0e778f",
        "protected tags changed",
    )
    return {"revision": git("rev-parse", "HEAD"), "scientific_bindings": len(frozen)}


def verify_retained(retained):
    ledger = retained / "study-ledger.json"
    require(digest(ledger) == BASE_STUDY_SHA, "original racing receipt changed")
    require(read(ledger)["source"]["revision"] == OLD_RACE, "wrong original executable")
    manifest = read(ROOT / "docs/computation/architecture_closure/retained_recovery_manifest.json")[
        "files"
    ]
    for case in ("A-JIT", "ASAP-JIT"):
        for name in ("raw.json", "configuration.json", "execution.jsonl"):
            path = f"{case}/{name}"
            require(digest(retained / path) == manifest[path]["sha256"], f"changed evidence {path}")


def dispatch(stage, retained, *, timed=False):
    import psutil

    identity = pinned_source()
    if timed:
        git("merge-base", "--is-ancestor", TIMED_START, "HEAD")
        require(stage in TIMED_WALL, "timed steering authorizes only short and conditional lap")
    verify_retained(retained)
    pre = preflight(ROOT, aggregate_limit=3 * 2**30)
    require(shutil.disk_usage(ROOT).free >= LIMITS["initial_free_bytes"], "4 GiB reservation")
    require(psutil.virtual_memory().available >= 2**30, "1 GiB available memory floor")
    authority_path = DOC / ("steering_time/PROTOCOL.json" if timed else "AUTHORITY.json")
    authority = read(authority_path)
    output = TIMED_OUT if timed else OUT
    ledger_path = output / "ledger.json"
    folder = output / stage
    output.mkdir(parents=True, exist_ok=True)
    guard = output / "MEASURED_ACTIVE"
    with guard.open("x") as lock:
        json.dump({"owner": os.getpid(), "stage": stage}, lock)
    try:
        ledger = (
            read(ledger_path)
            if ledger_path.exists()
            else {
                "accepted_prior_s": authority["accepted_prior_s"],
                "analysis_before_dispatch_s": authority["analysis_before_dispatch_s"],
                "attempts": {},
            }
        )
        attempts = ledger["attempts"]
        require(stage not in attempts and not folder.exists(), f"one-use stage {stage} consumed")
        sequence = ("short", "lap") if timed else STEPS
        index = sequence.index(stage)
        if index:
            predecessor = sequence[index - 1]
            require(
                attempts.get(predecessor, {}).get("passed") is True,
                f"{stage} blocked by {predecessor}",
            )
        charged = sum(r["wall_s"] for r in attempts.values())
        prior = ledger["accepted_prior_s"] + ledger["analysis_before_dispatch_s"]
        if timed:
            remaining = (
                min(
                    authority["additional_ceiling_s"] - ledger["analysis_before_dispatch_s"],
                    LIMITS["aggregate_s"] - prior,
                )
                - charged
                - authority["postprocess_reservation_s"]
            )
            wall = min(TIMED_WALL[stage], remaining)
        else:
            remaining = LIMITS["aggregate_s"] - prior - charged - 90
            wall = min(WALL[stage], remaining)
        require(wall >= 30, f"insufficient total wall budget for {stage}")
        old_bytes = sum(p.stat().st_size for p in retained.rglob("*") if p.is_file())
        if timed:
            old_bytes += sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
        require(old_bytes < LIMITS["output_bytes"], "inherited output cap already exhausted")
        folder.mkdir()
        claim = dict(
            stage=stage,
            source=identity,
            retained=str(retained),
            preflight=pre,
            wall_s=wall,
            authority_sha256=digest(authority_path),
            timed=timed,
        )
        write(folder / "claim.json", claim)
        attempts[stage] = {"status": "claimed"}
        write(ledger_path, ledger)
        env = environment()
        env.update(APEX_CLOSURE_NATIVE_PHASE="load-only", TMPDIR=str(folder))
        block_toolchain(env, folder)
        receipt = supervise(
            [sys.executable, "-B", "-m", "experiments.a1_closure.followup", "worker", stage]
            + (["--timed"] if timed else []),
            folder=folder,
            timeout=wall,
            cwd=ROOT,
            env=env,
            output_root=output,
            aggregate_limit=LIMITS["output_bytes"] - old_bytes,
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        result = folder / "summary.json"
        qualified = (
            receipt["reason"] == "worker_exit"
            and receipt["returncode"] == 0
            and result.exists()
            and read(result)["passed"] is True
        )
        entry = {
            "passed": qualified,
            "wall_s": receipt["wall_s"],
            "reason": receipt["reason"],
            "returncode": receipt["returncode"],
            "source": identity,
        }
        attempts[stage] = entry
        ledger["cumulative_charged_s"] = prior + charged + receipt["wall_s"]
        if timed:
            ledger["additional_charged_s"] = (
                ledger["cumulative_charged_s"] - ledger["accepted_prior_s"]
            )
        write(ledger_path, ledger)
        print(json.dumps(entry))
        return 0 if qualified else 2
    finally:
        guard.unlink()


def corner(retained, as_dense):
    from task007d.forensics import packet_from_record

    anchor, packet, seed, sampled = None, None, None, None
    with (retained / "ASAP-JIT/execution.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            value = row["payload"]
            if row["kind"] == "asap_release" and value["plan_id"] == CORNER_PLAN:
                anchor = value
            if row["kind"] == "original_candidate" and value["plan_id"] == CORNER_PLAN - 1:
                packet = as_dense(packet_from_record(value))
            if row["kind"] == "original_candidate" and value["plan_id"] == CORNER_PLAN:
                sampled = value["source_sampled_state"]
            if row["kind"] == "optimizer_output" and value["plan_id"] == CORNER_PLAN - 1:
                seed = value["admitted"]
            if all(item is not None for item in (anchor, packet, seed, sampled)):
                return anchor, packet, seed, sampled
    raise ValueError("incomplete retained corner-entry fixture")


def run(stage, folder, retained, native, *, timed=False):
    import numpy as np
    import psutil
    from physics_refinement_v2.evidence import reconcile

    from apex.control.trajectory.tracker import TrajectoryTracker
    from apex.optimization.solvers.ipopt import IpoptSolver
    from experiments.a1.runtime import Evidence, inputs, provenance
    from experiments.a1_ct.run import CheckedPlant, Planner
    from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant

    from . import continual
    from .analysis import case_metrics, nominal_utilization, read, record_groups
    from .qualification import configured_controller
    from .stitch import Timeline, dense

    c, track, initial = configured_controller("reserve")
    expected = read(ROOT / "configs/physics_refinement_v2/gamma2_execution_plan.json")
    require(initial.tolist() == expected["common_initial"]["state"], "common initial state changed")
    physical = c.problem.base
    lo = physical.lbx[physical.nx : physical.nx + 2]
    hi = physical.ubx[physical.nx : physical.nx + 2]
    c.solver = IpoptSolver(c.problem, {"ipopt.warm_start_init_point": "yes"})
    evidence = Evidence(folder, read(folder / "claim.json"))
    authority = AuthoritativeState(initial)

    class Planned(Planner):
        def check_threads(self, phase, time, packet):
            super().check_threads(phase, time, packet)
            require(psutil.virtual_memory().available >= 2**30, "available memory floor breached")

    planner = Planned(c, track, "A", authority, evidence, stage)
    tracker = TrajectoryTracker(c.parameters, lo, hi)
    plant = ObservedPlant(CheckedPlant(c, track, stage, authority, planner, evidence), authority)
    duration = (8.0 if timed else 6.0) if stage == "short" else 40.0
    continual.DURATION = duration
    disturbance = None
    if stage == "disturbance":
        raw_nominal = read(OUT / "lap/raw.json")
        candidates = [
            row
            for row in raw_nominal["states"]
            if abs(row["s_abs"] - 23.117573633192276) <= 0.10
            and abs(row["time"] / 0.01 - round(row["time"] / 0.01)) > 0.45
            and max(row["rear_utilization"], row["front_utilization"]) < 0.95
            and track.sample(row["s_abs"]).left_width - row["e_y"] - 0.025 > 0.05
        ]
        require(bool(candidates), "no retained admissible A1-CT injection location")
        chosen = min(candidates, key=lambda r: abs(r["s_abs"] - 23.117573633192276))
        disturbance = {"time_s": round(chosen["time"], 3), "nominal": chosen}
    timing = {"preparation_s": continual.AVAILABILITY, "stitch_lead_s": continual.LEAD}
    if timed:
        from .steering_time import TimeAwareRunner, protocol

        timing = protocol()
        declared = read(DOC / "steering_time/PROTOCOL.json")
        require(timing == declared["timing"], "executed timing deviates from prospective protocol")
        runner = TimeAwareRunner(plant, planner, tracker, track, evidence)
    else:
        runner = continual.ContinualRunner(plant, planner, tracker, track, evidence, disturbance)
    write(
        folder / "configuration.json",
        {
            "runtime": provenance(native),
            "initial": initial,
            "nmpc": asdict(c.config),
            "solver_options": c.solver.options,
            "solver_construction_s": c.solver.construction_seconds,
            "nominal_reserve": asdict(c.problem.reserve),
            "actual_control_lower": lo,
            "actual_control_upper": hi,
            "simulated_duration_s": duration,
            "disturbance": disturbance,
            **timing,
            "tracker_s": continual.TRACK,
            "application_s": continual.APPLICATION,
            "plant_max_s": continual.PLANT,
            "SIRL": False,
        },
    )
    result = {"passed": False}
    reconciled = False
    try:
        if stage == "fixtures":
            tests = []

            def as_dense(packet):
                return dense(
                    packet, runner.gains.step, runner.gains.max_step, runner.gains.maximum_speed
                )

            for index, name in enumerate(("startup", "corner-entry")):
                c.reset()
                if index == 0:
                    args = (0, initial, 0, 0, runner.buffer, tracker)
                else:
                    release, old, seed, sampled = corner(retained, as_dense)
                    runner.nominal.timeline = Timeline((old,))
                    c.solution = tuple(np.asarray(e).copy() for e in seed)
                    args = (
                        CORNER_PLAN,
                        sampled,
                        release["time"],
                        continual.LEAD,
                        runner.buffer,
                        tracker,
                    )
                try:
                    packet, event = planner.prepare(*args, startup=index == 0)
                    if index:
                        np.testing.assert_allclose(
                            runner.nominal.sampled["nominal_state"],
                            release["anchor"]["nominal_state"],
                            atol=1e-10,
                            rtol=0,
                        )
                        np.testing.assert_array_equal(
                            runner.nominal.sampled["left_input"],
                            release["anchor"]["left_input"],
                        )
                    plant.diagnostics(packet.states[0], packet.controls[0])
                    stage_util = nominal_utilization([packet.as_dict()], c.problem.model)
                    passed = bool(np.max(stage_util) <= 0.8 + 1e-7)
                    tests.append(
                        {
                            "name": name,
                            "passed": passed,
                            "event": event,
                            "stage_and_endpoint_tire_max": stage_util,
                            "packet": packet.as_dict(),
                        }
                    )
                except (RuntimeError, ValueError, AssertionError) as error:
                    tests.append({"name": name, "passed": False, "failure": repr(error)})
                    evidence.append("fixture_failure", tests[-1])
                write(folder / "fixtures.json", tests)
            result.update(passed=all(t["passed"] for t in tests), fixtures=tests)
        else:
            raw = runner.run(initial)
            write(folder / "raw.json", raw)
            checked = reconcile(folder, raw)
            reconciled = checked["passed"]
            write(folder / "reconciliation.json", checked)
            groups, torn = record_groups(folder)
            stage_util = nominal_utilization(groups.get("original_candidate", []), c.problem.model)
            healthy = (
                checked["passed"]
                and not torn
                and raw["failure"] is None
                and raw["startup_packet_accepted"]
                and not raw["fallbacks"]
                and not raw["codriver_misses"]
                and all(h["accepted"] for h in raw["handoffs"])
                and stage_util is not None
                and np.max(stage_util) <= 0.8 + 1e-7
            )
            timing_check = None
            if timed:
                from .steering_time import verify_requests

                timing_check = verify_requests(groups, runner)
            reach = raw["terminal_state"]["state"][4] > (
                TIMED_PROGRESS if timed else FAILURE_PROGRESS
            )
            passed = healthy and (
                raw["stop_reason"] == "duration" and raw["end_time"] >= duration - 1e-9 and reach
                if stage == "short"
                else raw["stop_reason"] == "target_laps"
            )
            result = dict(
                passed=bool(passed),
                status=raw["stop_reason"],
                failure=raw["failure"],
                end_time=raw["end_time"],
                reach=reach,
                stage_and_endpoint_tire_max=stage_util,
                terminal=raw["terminal_state"],
                lap_times=raw["lap_times"],
                timing_verification=timing_check,
            )
            write(
                folder / "summary.json",
                {
                    "outcome": ("short_completed" if stage == "short" else "lap_completed")
                    if passed
                    else raw["stop_reason"]
                },
            )
            parameters, _, _, reference, *_ = inputs("G2G10")
            metrics, traces = case_metrics(folder, reference, c.problem.model, parameters)
            write(folder / "metrics.json", metrics)
            if stage == "disturbance":
                from .analysis import disturbance as recovery

                _, base = case_metrics(OUT / "lap", reference, c.problem.model, parameters)
                write(folder / "disturbance.json", recovery(base, traces))
    except (RuntimeError, ValueError, AssertionError) as error:
        result.update(passed=False, failure=repr(error), traceback=traceback.format_exc())
        evidence.append("worker_failure", result)
    result["toolchain_calls"] = (folder / "toolchain-denied.jsonl").exists()
    result["passed"] &= not result["toolchain_calls"]
    evidence.finish("pass" if result["passed"] else "stop", reconciled=reconciled)
    write(folder / "summary.json", result)
    print(
        json.dumps({key: value for key, value in result.items() if key != "fixtures"}, default=str)
    )
    return 0 if result["passed"] else 2


def main():
    import psutil

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dispatch", "worker"))
    parser.add_argument("stage", choices=STEPS)
    parser.add_argument("--retained", type=Path)
    parser.add_argument("--timed", action="store_true")
    args = parser.parse_args()
    if args.mode == "dispatch":
        require(args.retained is not None, "provide the historical evidence path")
        return dispatch(args.stage, args.retained.resolve(), timed=args.timed)
    output = TIMED_OUT if args.timed else OUT
    folder = output / args.stage
    claim = read(folder / "claim.json")
    guard = read(output / "MEASURED_ACTIVE")
    if args.timed:
        require(args.stage in TIMED_WALL and claim["timed"], "wrong timed-stage claim")
        require(
            claim["authority_sha256"] == digest(DOC / "steering_time/PROTOCOL.json"),
            "timed protocol changed after claim",
        )
    require(guard == {"owner": os.getppid(), "stage": args.stage}, "not the authorized supervisor")
    require(claim["source"] == pinned_source(), "worker source changed")
    require(psutil.virtual_memory().available >= 2**30, "worker memory floor")
    from threading_study.config import configure_accelerate
    from threadpoolctl import threadpool_limits

    native = configure_accelerate(1)
    with threadpool_limits(limits=1):
        return run(args.stage, folder, Path(claim["retained"]), native, timed=args.timed)


if __name__ == "__main__":
    raise SystemExit(main())
