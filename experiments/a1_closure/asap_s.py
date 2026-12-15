"""Bounded, one-use comparison of three numerical steering envelopes."""

import argparse
import os
import shutil
import sys
from pathlib import Path

from physics_refinement_v2.run import preflight

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, git, write
from experiments.a1_ext.cli import environment

from .qualification import DOC, LIMITS, read
from .recovery import block_toolchain

BASE = "02e032d78bd918bbd406cc3ce72308a81a2bb85a"
BRANCH = "codex/asap-steering-aware"
OUTPUT = ROOT / "results/asap_s"
CONTROL_RECOVERY = "control-load-recovery"
CONTROL_RELOCATED = "control-relocated"
SEAL = "01e59bc3750bed46838610e8063618404de5b5094ccbcf109b8b014fb42a8c0a"
CORNER_M = 23.117573633192276
SCREEN_PROGRESS_M = 25.0904794678376
WALL = {"control": 65, "s1": 65, "s2": 65, "lap": 130, "disturbance": 130}
POLICIES = {
    "control": {"elapsed_first": False},
    "s1": {},
    "s2": {"nominal_rate_scale": 0.9},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_identity(base=BASE, extra_paths=()):
    revision = git("rev-parse", "HEAD")
    require(git("branch", "--show-current") == BRANCH, "wrong experiment branch")
    git("merge-base", "--is-ancestor", base, revision)
    require(not git("status", "--porcelain"), "numerical execution requires a clean revision")
    allowed = {
        *extra_paths,
        "experiments/a1_closure/steering_time.py",
        "experiments/a1_closure/asap_s.py",
        "experiments/a1_closure/asap_s_readback.py",
        "tests/unit/test_a1_closure_asap_s.py",
    }
    require(
        set(git("diff", "--name-only", base, revision).splitlines()) <= allowed,
        "unexpected executable changes from pinned base",
    )
    freeze = ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
    hashes = read(freeze)["execution_source_sha256"]
    require(len(hashes) == 467, "incomplete set of frozen bindings")
    for name, expected in hashes.items():
        require(digest(ROOT / name) == expected, f"frozen source changed: {name}")
    for tag, expected in {
        "physics-refinement-v2": "6cda06648c240cd869eb7c0a7c09501713c75110",
        "performance-synthetic-v1": "76d9eaa65af02efb0263916adc75d5247a0e778f",
    }.items():
        require(git("rev-parse", tag) == expected, f"protected tag changed: {tag}")
    return {"revision": revision, "base": base, "frozen_bindings": len(hashes)}


def next_policy(stage, attempts):
    require(stage not in attempts, f"one-use {stage} attempt consumed")
    control, s1, s2, lap = (attempts.get(key, {}) for key in ("control", "s1", "s2", "lap"))
    if stage == "control":
        return "control"
    control = attempts.get(CONTROL_RELOCATED, attempts.get(CONTROL_RECOVERY, control))
    require(control.get("screen_observed"), "control must establish an observed comparison")
    if stage == "s1":
        return "s1"
    if stage == "s2":
        require(s1.get("screen_observed") and not s1["passed"], "S2 requires an insufficient S1")
        return "s2"
    selected = "s1" if s1.get("passed") else "s2" if s2.get("passed") else None
    require(selected is not None, "nominal lap requires a passing candidate screen")
    if stage == "disturbance":
        require(
            lap.get("passed") and lap["policy"] == selected, "disturbance requires a passing lap"
        )
    return selected


def dispatch(stage, shared_checkout, *, recover_load=False, recover_relocation=False):
    import psutil

    source = source_identity()
    approved_prior = read(DOC / "prepi_assignment1/EVIDENCE.json")
    prior = approved_prior["resource_accounting"]["cumulative_numerical_and_verification_s"]
    ceiling = min(300.0, LIMITS["aggregate_s"] - prior)
    require(shutil.disk_usage(ROOT).free >= LIMITS["initial_free_bytes"], "4 GiB dispatch reserve")
    require(psutil.virtual_memory().available >= 2**30, "1 GiB available-memory floor")
    # Check both Git inventories because the isolated branch uses an independent
    # ref store to preserve the identically named branch in the shared checkout.
    preflight(ROOT)
    guard = OUTPUT / "MEASURED_ACTIVE"
    ledger_path = OUTPUT / "ledger.json"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with guard.open("x") as lock:
        lock.write(str(os.getpid()))
    try:
        # The shared inventory includes any previous experiment worktrees.
        preflight(shared_checkout)
        ledger = (
            read(ledger_path)
            if ledger_path.exists()
            else {
                "prior_numerical_wall_s": prior,
                "ceiling_worker_wall_s": ceiling,
                "attempts": {},
            }
        )
        require(ledger["prior_numerical_wall_s"] == prior, "changed prior numerical charge")
        attempts = ledger["attempts"]
        run_id = stage
        if recover_relocation:
            failed = attempts.get(CONTROL_RECOVERY, {})
            log = OUTPUT / f"{CONTROL_RECOVERY}.worker.log"
            require(
                stage == "control"
                and CONTROL_RELOCATED not in attempts
                and failed.get("returncode") == 1
                and failed.get("raw_sha256") is None
                and not (OUTPUT / CONTROL_RECOVERY / "execution.jsonl").exists()
                and "AC-LOAD-LIB-01" in log.read_text(),
                "relocation recovery requires the retained pre-solve load-path rejection",
            )
            run_id, policy = CONTROL_RELOCATED, "control"
        elif recover_load:
            failed = attempts.get("control", {})
            log = OUTPUT / "control.worker.log"
            require(
                stage == "control"
                and CONTROL_RECOVERY not in attempts
                and failed.get("returncode") == 1
                and failed.get("raw_sha256") is None
                and not (OUTPUT / "control/execution.jsonl").exists()
                and "AC-LOAD-CASADI-01" in log.read_text()
                and "Failed to create temporary file" in log.read_text(),
                "only the observed pre-solve control load obstruction admits this recovery",
            )
            run_id, policy = CONTROL_RECOVERY, "control"
        else:
            policy = next_policy(stage, attempts)
        require(all("wall_s" in item for item in attempts.values()), "unclosed numerical claim")
        remaining = ceiling - sum(item["wall_s"] for item in attempts.values())
        timeout = min(WALL[stage], remaining - 0.25)
        require(timeout >= 30, "insufficient worker-wall budget")
        folder = OUTPUT / run_id
        folder.mkdir()
        claim = dict(stage=stage, run_id=run_id, policy=policy, source=source, wall_limit_s=timeout)
        if stage == "disturbance":
            nominal = folder.parent / "lap/raw.json"
            require(digest(nominal) == attempts["lap"]["raw_sha256"], "changed nominal data")
            claim["nominal_sha256"] = digest(nominal)
        write(folder / "claim.json", claim)
        attempts[run_id] = dict(policy=policy, claimed=True, wall_limit_s=timeout)
        write(ledger_path, ledger)
        env = environment()
        env.update(APEX_CLOSURE_NATIVE_PHASE="load-only", TMPDIR=str(folder))
        # The sealed Darwin image encodes its original install location.
        # Resolve that name to the checked local payload without changing its bytes.
        env["DYLD_LIBRARY_PATH"] = str(OUTPUT / "native/shared-build/artifact")
        block_toolchain(env, folder)
        receipt = supervise(
            [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_closure.asap_s",
                stage,
                "--worker",
                "--run-id",
                run_id,
            ],
            folder=folder,
            cwd=ROOT,
            env=env,
            timeout=timeout,
            output_root=OUTPUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        summary = folder / "summary.json"
        result = read(summary) if summary.exists() else {}
        exited = receipt["reason"] == "worker_exit" and receipt["returncode"] in (0, 2)
        attempts[run_id].update(
            wall_s=receipt["wall_s"],
            reason=receipt["reason"],
            returncode=receipt["returncode"],
            passed=exited and receipt["returncode"] == 0 and result.get("passed") is True,
            screen_observed=exited and result.get("screen_observed") is True,
            raw_sha256=digest(folder / "raw.json") if (folder / "raw.json").exists() else None,
        )
        write(ledger_path, ledger)
        print(attempts[run_id])
        return 0 if attempts[run_id]["passed"] else 2
    finally:
        guard.unlink()


def injection(nominal, track):
    """Use the retained off-tick, equal-region A1-CT disturbance selection."""
    candidates = [
        row
        for row in nominal["states"]
        if abs(row["s_abs"] - CORNER_M) <= 0.10
        and abs(row["time"] / 0.01 - round(row["time"] / 0.01)) > 0.45
        and max(row["rear_utilization"], row["front_utilization"]) < 0.95
        and track.sample(row["s_abs"]).left_width - row["e_y"] - 0.025 > 0.05
    ]
    require(bool(candidates), "no admissible off-tick disturbance sample in the original region")
    chosen = min(candidates, key=lambda row: abs(row["s_abs"] - CORNER_M))
    return {"time_s": round(chosen["time"], 3), "nominal": chosen}


def worker(folder, claim, native, *, experiment=None):
    from dataclasses import asdict

    import psutil
    from physics_refinement_v2.evidence import reconcile

    from apex.control.trajectory.tracker import TrajectoryTracker
    from experiments.a1.runtime import Evidence, inputs, provenance
    from experiments.a1_ct.run import CheckedPlant, Planner
    from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant

    from . import continual
    from .analysis import case_metrics, disturbance, record_groups
    from .asap_s_readback import audit_requests, track_trace
    from .persistent import load
    from .qualification import configured_controller
    from .steering_time import TimeAwareRunner, protocol

    c, track, initial = configured_controller("shared")
    expected = read(ROOT / "configs/physics_refinement_v2/gamma2_execution_plan.json")
    require(initial.tolist() == expected["common_initial"]["state"], "changed initial state")
    problem = c.problem
    artifact = OUTPUT / "native/shared-build/artifact"
    symbolic = experiment is not None and experiment.symbolic
    if symbolic:
        from apex.optimization.solvers.ipopt import IpoptSolver

        experiment.set_objective(problem)
        c.solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes"})
    else:
        c.solver = load(problem, artifact, SEAL)
    manifest = read(artifact / "artifact.json")
    physical = slice(problem.nx, problem.nx + 2)
    lo, hi = problem.lbx[physical].copy(), problem.ubx[physical].copy()
    stage, policy = claim["stage"], claim["policy"]
    screen = stage not in ("lap", "disturbance")
    continual.DURATION = 8.0 if screen else 40.0
    evidence = Evidence(folder, claim)
    authority = AuthoritativeState(initial)

    class Planned(Planner):
        def check_threads(self, phase, time, packet):
            super().check_threads(phase, time, packet)
            require(psutil.virtual_memory().available >= 2**30, "worker memory floor breached")

    planner = Planned(c, track, "A", authority, evidence, stage)
    tracker = TrajectoryTracker(c.parameters, lo, hi)
    plant = ObservedPlant(CheckedPlant(c, track, stage, authority, planner, evidence), authority)
    specification = None
    if stage == "disturbance":
        path = folder.parent / "lap/raw.json"
        require(digest(path) == claim["nominal_sha256"], "changed nominal reference run")
        specification = injection(read(path), track)
        write(folder / "injection_plan.json", specification)

    class Runner(TimeAwareRunner):
        def activate(self):
            super().activate()
            if not self.disturbance or self.triggers or self.t < self.disturbance["time_s"] - 1e-10:
                return
            actual = self.x
            before = self.plant.diagnostics(actual, self.command)
            require(
                abs(actual[4] - CORNER_M) <= 0.10
                and max(before.front_combined_utilization, before.rear_combined_utilization) < 0.95
                and self.track.sample(actual[4]).left_width - actual[5] - 0.025 > 0.05,
                "perturbed replay failed the original injection-domain checks",
            )
            shifted = actual.copy()
            shifted[5] += 0.025
            self.plant.diagnostics(shifted, self.command)

    if experiment is not None:
        experiment.configure(problem, planner, tracker)
    runner = Runner(plant, planner, tracker, track, evidence, specification, **POLICIES[policy])
    config = dict(
        stage=stage,
        policy=policy,
        initial=initial,
        nmpc=asdict(c.config),
        timing={**protocol(), "startup": "gated prepositioning, excluded from estimator"},
        nominal_steering_rate=runner.nominal_rate,
        first_recurring_bound_uses_elapsed_time=runner.elapsed_first,
        startup_steering_bound_rad=runner.nominal_overrides.get(
            runner.first_steering_row, problem.ubg[runner.first_steering_row]
        ),
        simulated_duration_s=continual.DURATION,
        tracker_s=continual.TRACK,
        application_s=continual.APPLICATION,
        physical_steering_rate=tracker.config.steering_rate,
        actual_control_lower=lo,
        actual_control_upper=hi,
        nominal_reserve=None,
        solver_load_s=c.solver.construction_seconds,
        solver_options=c.solver.options,
        alternative=asdict(experiment) if experiment is not None else None,
        native_manifest_sha256=None if symbolic else SEAL,
        installed_identity=None if symbolic else manifest["scientific_identity"],
        installed_payloads=None if symbolic else manifest["artifacts"],
        signatures=None if symbolic else manifest["signature"],
        runtime=provenance(native),
        disturbance=specification,
        n_decisions=int(problem.nlp["x"].numel()),
        n_parameters=int(problem.nlp["p"].numel()),
        n_constraints=len(problem.lbg),
    )
    if experiment is not None:
        experiment.instrument(runner, config)
    write(folder / "configuration.json", config)
    raw = runner.run(initial)
    write(folder / "raw.json", raw)
    reconciliation = reconcile(folder, raw)
    write(folder / "reconciliation.json", reconciliation)
    groups, torn = record_groups(folder)
    checked = audit_requests(groups, problem, policy)
    parameters, _, _, reference, *_ = inputs("G2G10")
    metrics, observed = case_metrics(folder, reference, problem.model, parameters)
    if experiment is not None:
        experiment.measure(raw, metrics, groups)
    write(folder / "metrics.json", metrics)
    write(folder / "steering_trace.json", track_trace(raw, config))
    recovered = None
    if stage == "disturbance" and observed:
        _, baseline = case_metrics(folder.parent / "lap", reference, problem.model, parameters)
        recovered = disturbance(baseline, observed)
        write(folder / "recovery.json", recovered)
    scientific = (
        reconciliation["passed"]
        and not torn
        and checked["backend_requests"] > 0
        and checked["backend_requests"] == checked["raw_and_restored_admissions"]
        and not (folder / "toolchain-denied.jsonl").exists()
        and raw["startup_packet_accepted"]
        and not raw["fallbacks"]
        and not raw["codriver_misses"]
        and all(row["accepted"] for row in raw["handoffs"])
    )
    reach = raw["terminal_state"]["state"][4] > SCREEN_PROGRESS_M
    full_screen = raw["stop_reason"] == "duration" and raw["end_time"] >= 8 - 1e-9 and reach
    complete_lap = raw["stop_reason"] == "target_laps" and len(raw["lap_times"]) == 1
    passed = (
        scientific
        and raw["failure"] is None
        and (
            full_screen
            if screen
            else complete_lap
            and (
                stage != "disturbance"
                or recovered is not None
                and recovered["status"] == "recovered"
            )
        )
    )
    if experiment is not None and stage == "lap" and passed:
        result_quality = experiment.quality(metrics)
        write(folder / "quality.json", result_quality)
        passed = all(item["passed"] for item in result_quality.values())
    # A real scientific rejection is a valid censored comparison for the next
    # screen. A loader, resource, audit or other infrastructure error is not.
    failure = raw["failure"]
    meaningful_stop = failure is not None and failure["id"] == "AC-ASAP-HANDOFF-01"
    result = dict(
        passed=passed,
        screen_observed=screen and scientific and (full_screen or meaningful_stop),
        status=raw["stop_reason"],
        failure=failure,
        end_time_s=raw["end_time"],
        terminal=raw["terminal_state"],
        lap_times_s=raw["lap_times"],
        request_audit=checked,
        recovery_status=None if recovered is None else recovered["status"],
    )
    evidence.finish("pass" if passed else "stop", reconciled=reconciliation["passed"])
    write(folder / "summary.json", result)
    return 0 if passed else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=WALL)
    parser.add_argument("--shared-checkout", type=Path)
    recovery = parser.add_mutually_exclusive_group()
    recovery.add_argument("--recover-load", action="store_true")
    recovery.add_argument("--recover-relocation", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--run-id", choices=(*WALL, CONTROL_RECOVERY, CONTROL_RELOCATED), help=argparse.SUPPRESS
    )
    args = parser.parse_args()
    if not args.worker:
        require(args.shared_checkout is not None, "provide the shared checkout for preflight")
        return dispatch(
            args.stage,
            args.shared_checkout.resolve(),
            recover_load=args.recover_load,
            recover_relocation=args.recover_relocation,
        )
    folder = OUTPUT / args.run_id
    claim = read(folder / "claim.json")
    require(
        claim["stage"] == args.stage
        and claim["run_id"] == args.run_id
        and (OUTPUT / "MEASURED_ACTIVE").read_text() == str(os.getppid())
        and os.environ.get("APEX_A1_EXT_OWNER") == str(os.getppid())
        and claim["source"] == source_identity(),
        "worker requires its source-bound dispatch",
    )
    from threading_study.config import configure_accelerate
    from threadpoolctl import threadpool_limits

    native = configure_accelerate(1)
    with threadpool_limits(limits=1):
        return worker(folder, claim, native)


if __name__ == "__main__":
    raise SystemExit(main())
