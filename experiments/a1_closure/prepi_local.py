"""One-use local parity and disturbance after the separately charged installation."""

import argparse
import json
import os
import sys

import psutil
from physics_refinement_v2.run import preflight

from experiments.a1_ext.authority import ROOT, digest, write

from .prepi_contract import DOC, OUT, platform_gate, require, source, worker_env
from .prepi_guard import GiB, supervise
from .qualification import read

STAGES = ("parity-1", "parity-2", "disturbance")
WALL = (100, 85, 265)
PRIOR_S = 1879.4350576249929
ADDITIONAL_S = 500


def artifact():
    ledger = read(OUT / "build-ledger.json")
    require(ledger["status"] == "built_pending_parity", "local compilation did not pass")
    folder = OUT / "mac-build/artifact"
    seal = read(OUT / "mac-build/seal.json")["manifest_sha256"]
    require(digest(folder / "artifact.json") == seal, "installed artifact manifest changed")
    return folder, seal


def native_disturbance(folder, installed, seal):
    import numpy as np
    from physics_refinement_v2.evidence import reconcile

    from apex.control.trajectory.tracker import TrajectoryTracker
    from experiments.a1.runtime import Evidence, inputs
    from experiments.a1_ct.run import CheckedPlant, Planner
    from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant

    from . import continual
    from .analysis import case_metrics, disturbance, nominal_utilization, record_groups
    from .persistent import load
    from .prepi_fixtures import CORNER_M
    from .qualification import configured_controller
    from .steering_time import TimeAwareRunner, verify_requests

    accepted = ROOT / "results/asap_steering_time/lap"
    manifest = read(
        ROOT / "docs/computation/architecture_closure/asap_followup/steering_time/manifest.json"
    )["files"]
    require(
        digest(accepted / "raw.json") == manifest["lap/raw.json"]["sha256"],
        "accepted nominal data changed",
    )
    nominal = read(accepted / "raw.json")
    c, track, initial = configured_controller("reserve")
    np.testing.assert_array_equal(initial, nominal["initial_state"])
    c.solver = load(c.problem, installed, seal)
    cold = c.solver.construction_seconds
    base = c.problem.base
    lo, hi = base.lbx[base.nx : base.nx + 2], base.ubx[base.nx : base.nx + 2]
    candidates = [
        r
        for r in nominal["states"]
        if abs(r["s_abs"] - CORNER_M) <= 0.10
        and abs(r["time"] / 0.01 - round(r["time"] / 0.01)) > 0.45
        and max(r["rear_utilization"], r["front_utilization"]) < 0.95
        and track.sample(r["s_abs"]).left_width - r["e_y"] - 0.025 > 0.05
    ]
    require(bool(candidates), "no admissible retained nominal perturbation sample")
    selected = min(candidates, key=lambda r: abs(r["s_abs"] - CORNER_M))
    specification = {"time_s": round(selected["time"], 3), "nominal": selected}
    write(folder / "injection_plan.json", specification)
    authority = AuthoritativeState(initial)
    evidence = Evidence(folder, read(folder / "claim.json"))
    planner = Planner(c, track, "A", authority, evidence, "time-aware-ASAP-R-JIT")
    plant = ObservedPlant(
        CheckedPlant(c, track, "native-disturbance", authority, planner, evidence), authority
    )
    tracker = TrajectoryTracker(c.parameters, lo, hi)

    class DisturbedRunner(TimeAwareRunner):
        def activate(self):
            super().activate()
            if self.triggers or self.t < specification["time_s"] - 1e-10:
                return
            actual, command = self.x, self.command
            before = self.plant.diagnostics(actual, command)
            require(
                abs(actual[4] - CORNER_M) <= 0.10
                and max(before.front_combined_utilization, before.rear_combined_utilization) < 0.95
                and self.track.sample(actual[4]).left_width - actual[5] - 0.025 > 0.05,
                "native replay did not enter the approved perturbation state domain",
            )
            shifted = actual.copy()
            shifted[5] += 0.025
            self.plant.diagnostics(shifted, command)

    require(continual.DURATION == 40.0, "changed full-lap duration")
    runner = DisturbedRunner(plant, planner, tracker, track, evidence)
    runner.disturbance = specification
    write(
        folder / "configuration.json",
        {
            "actual_control_lower": lo,
            "actual_control_upper": hi,
            "nominal_reserve": vars(c.problem.reserve),
            "solver_load_s": cold,
            "solver_options": c.solver.options,
            "SIRL": False,
            "native_seal": seal,
        },
    )
    raw = runner.run(initial)
    write(folder / "raw.json", raw)
    reconciliation = reconcile(folder, raw)
    write(folder / "reconciliation.json", reconciliation)
    groups, torn = record_groups(folder)
    tire = nominal_utilization(groups.get("original_candidate", []), c.problem.model)
    timing = verify_requests(groups, runner)
    complete = (
        raw["stop_reason"] == "target_laps"
        and reconciliation["passed"]
        and not torn
        and raw["startup_packet_accepted"]
        and len(raw["triggers"]) == 1
        and not raw["fallbacks"]
        and not raw["codriver_misses"]
        and raw["failure"] is None
        and tire is not None
        and max(tire) <= 0.80 + 1e-7
        and all(r["accepted"] for r in raw["handoffs"])
    )
    parameters, _, _, reference, *_ = inputs("G2G10")
    metrics, observed = case_metrics(folder, reference, c.problem.model, parameters)
    _, baseline = case_metrics(accepted, reference, c.problem.model, parameters)
    recovered = disturbance(baseline, observed) if observed else {"status": "no observed trace"}
    write(folder / "metrics.json", metrics)
    write(folder / "recovery.json", recovered)
    result = {
        "passed": bool(complete and recovered["status"] == "recovered"),
        "completed_disturbed_lap": bool(complete),
        "lap_times_s": raw["lap_times"],
        "outcome": raw["stop_reason"],
        "failure": raw["failure"],
        "recovery_status": recovered["status"],
        "timing_verification": timing,
    }
    require(not (folder / "toolchain-denied.jsonl").exists(), "compiler attempted in disturbance")
    evidence.finish("pass" if result["passed"] else "stop", reconciled=reconciliation["passed"])
    write(folder / "result.json", result)
    return 0 if result["passed"] else 2


def dispatch(stage):
    platform_gate("darwin")
    installed, seal = artifact()
    evidence = preflight(ROOT, aggregate_limit=3 * GiB)
    require(
        evidence["free_bytes"] >= 4 * GiB and psutil.virtual_memory().available >= GiB,
        "local 4 GiB disk or 1 GiB memory prerequisite",
    )
    identity = source()
    path = OUT / "numerical-ledger.json"
    ledger = read(path) if path.exists() else {"baseline_wall_s": PRIOR_S, "attempts": {}}
    attempts = ledger["attempts"]
    require(stage not in attempts, "one-use stage already consumed")
    index = STAGES.index(stage)
    require(
        all(attempts.get(k, {}).get("passed") for k in STAGES[:index]),
        "missing prior native admission",
    )
    charged = sum(row["wall_s"] for row in attempts.values())
    wall = min(WALL[index], ADDITIONAL_S - charged - 60, 3000 - PRIOR_S - charged - 60)
    require(wall >= 40, "insufficient remaining authorized worker time")
    folder = OUT / stage
    folder.mkdir()
    guard = OUT / "MEASURED_ACTIVE"
    with guard.open("x") as stream:
        json.dump({"pid": os.getpid(), "stage": stage}, stream)
    try:
        write(
            folder / "claim.json",
            {
                "source": identity,
                "artifact": str(installed),
                "seal": seal,
                "stage": stage,
                "preflight": evidence,
                "worker_wall_limit_s": wall,
                "fixtures_sha256": digest(DOC / "parity_fixtures.json"),
            },
        )
        attempts[stage] = {"status": "claimed"}
        write(path, ledger)
        receipt = supervise(
            [sys.executable, "-B", "-m", __spec__.name, "worker", stage],
            folder,
            cwd=ROOT,
            env=worker_env(folder, "load-only"),
            wall=wall,
            platform=sys.platform,
            output_cap=512 * 2**20,
        )
        result = folder / "result.json"
        passed = (
            receipt["reason"] == "worker_exit"
            and receipt["returncode"] == 0
            and result.is_file()
            and read(result)["passed"]
        )
        attempts[stage] = {"passed": bool(passed), **receipt}
        ledger["additional_worker_s"] = charged + receipt["wall_s"]
        ledger["cumulative_numerical_before_software_and_readbacks_s"] = (
            PRIOR_S + ledger["additional_worker_s"]
        )
        write(path, ledger)
        print(json.dumps({"passed": passed, **receipt}))
        return 0 if passed else 2
    finally:
        guard.unlink()


def worker(stage):
    from threading_study.config import configure_accelerate
    from threadpoolctl import threadpool_limits

    installed, seal = artifact()
    folder = OUT / stage
    claim = read(folder / "claim.json")
    require(
        read(OUT / "MEASURED_ACTIVE") == {"pid": os.getppid(), "stage": stage}, "wrong phase owner"
    )
    require(
        claim["source"] == source()
        and claim["seal"] == seal
        and claim["fixtures_sha256"] == digest(DOC / "parity_fixtures.json"),
        "phase source, seal or inputs changed",
    )
    configure_accelerate(1)
    with threadpool_limits(limits=1):
        require(psutil.Process().num_threads() == 1, "native SINGLE required")
        if stage != "disturbance":
            from .prepi_parity import parity

            parity(installed, seal, folder, limited=stage == "parity-2")
            return 0
        return native_disturbance(folder, installed, seal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("dispatch", "worker"))
    parser.add_argument("stage", choices=STAGES)
    args = parser.parse_args()
    return dispatch(args.stage) if args.action == "dispatch" else worker(args.stage)


if __name__ == "__main__":
    raise SystemExit(main())
