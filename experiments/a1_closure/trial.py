"""A-JIT and ASAP trial composition around the accepted V2 controller and plant."""

import traceback
from dataclasses import asdict
from time import perf_counter

import numpy as np
from physics_refinement_v2.evidence import reconcile

from apex.control.trajectory.tracker import TrajectoryTracker
from apex.coordinates.angles import wrap_angle
from apex.models.errors import ModelValidationError
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from experiments.a1.runtime import Evidence, provenance
from experiments.a1_ct.run import CheckedPlant, Planner
from experiments.a1_ext.authority import ROOT, write
from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant

from .continual import (
    APPLICATION,
    AVAILABILITY,
    DURATION,
    LEAD,
    PLANT,
    TRACK,
    ContinualRunner,
)
from .persistent import check, load
from .qualification import OUT, configured_controller, read
from .recovery import RECOVERY


def execute(folder, claim, native):
    method, graph = claim["case"], claim["graph"]
    disturbance = claim["disturbance"]
    c, track, initial = configured_controller(graph)
    identity = read(ROOT / "configs/physics_refinement_v2/gamma2_execution_plan.json")
    expected = identity["common_initial"]["state"]
    check(
        initial.tolist() == expected,
        "AC-TRIAL-INITIAL-01",
        "physical initial state",
        expected,
        initial.tolist(),
        "start trajectory authority",
    )
    seal = RECOVERY / "seal.json" if graph == "reserve" else OUT / "installation_seal.json"
    installed = (
        RECOVERY / "build" / "artifact" if graph == "reserve" else OUT / "shared-build" / "artifact"
    )
    c.solver = load(c.problem, installed, read(seal)["manifest_sha256"])
    evidence = Evidence(folder, claim)
    authority = AuthoritativeState(initial)
    planner = Planner(c, track, "A", authority, evidence, claim["id"])
    physical = c.problem.base if graph == "reserve" else c.problem
    lo, hi = (
        physical.lbx[physical.nx : physical.nx + 2],
        physical.ubx[physical.nx : physical.nx + 2],
    )
    tracker = TrajectoryTracker(c.parameters, lo, hi)
    plant = ObservedPlant(
        CheckedPlant(c, track, claim["id"], authority, planner, evidence), authority
    )
    write(
        folder / "configuration.json",
        {
            "initial": initial,
            "preceding_control": tracker.previous,
            "nmpc": asdict(c.config),
            "nominal_reserve": None if graph == "shared" else asdict(c.problem.reserve),
            "actual_control_lower": lo,
            "actual_control_upper": hi,
            "preparation_s": AVAILABILITY,
            "application_s": APPLICATION,
            "tracker_s": TRACK,
            "plant_max_s": PLANT,
            "stitch_lead_s": None if method == "A-JIT" else LEAD,
            "nmpc_nominal_release_s": 0.2 if method == "A-JIT" else None,
            "simulated_duration_s": DURATION,
            "solver_cold_load_wall_s": c.solver.construction_seconds,
            "qualified_artifact_manifest_sha256": read(seal)["manifest_sha256"],
            "runtime": provenance(native),
        },
    )
    failure, raw = None, None
    started = perf_counter()
    try:
        if method == "A-JIT":
            raw = run_predictive(initial, plant, planner, tracker, track, evidence, disturbance)
        else:
            raw = ContinualRunner(plant, planner, tracker, track, evidence, disturbance).run(
                initial
            )
        write(folder / "raw.json", raw)
        checked = reconcile(folder, raw)
        write(folder / "reconciliation.json", checked)
        check(
            checked["passed"],
            "AC-TRIAL-RECONCILE-01",
            "durable evidence",
            "full raw/checkpoint agreement",
            checked,
            "qualify candidate outcome",
        )
    except (ModelValidationError, ValueError) as error:
        failure = {
            "id": "AC-TRIAL-ORIGINAL-01",
            "subsystem": method,
            "simulation_time_s": authority.time,
            "packet": planner.pid,
            "expected": "existing optimizer, model and continuity acceptance",
            "observed": repr(error),
            "operation": "continue applied trajectory",
            "disposition": "scientific stop",
            "traceback": traceback.format_exc(),
        }
        evidence.append("diagnostic", failure)
    qualified = bool(
        raw
        and raw["failure"] is None
        and raw["stop_reason"] == "target_laps"
        and raw["startup_packet_accepted"]
        and len(raw["lap_times"]) == 1
        and not raw["fallbacks"]
        and all(h["accepted"] for h in raw["handoffs"])
        and not raw["codriver_misses"]
    )
    denied = folder / "toolchain-denied.jsonl"
    check(
        not denied.is_file(),
        "AC-TRIAL-TOOLCHAIN-01",
        "normal startup",
        "no compiler or linker invocation",
        str(denied),
        "qualify simulation",
    )
    outcome = "lap_completed" if qualified else "scientific_stop"
    evidence.finish(outcome, reconciled=raw is not None, error=failure)
    write(
        folder / "summary.json",
        {
            "outcome": outcome,
            "worker_compute_wall_s": perf_counter() - started,
            "lap_times": [] if raw is None else raw["lap_times"],
            "confirmed_simulated_time_s": authority.time if raw is None else raw["end_time"],
            "failure": failure if raw is None else raw["failure"],
            "original_backend_calls": sum(
                1
                for row in (folder / "execution.jsonl").open()
                if '"kind":"original_backend"' in row
            ),
        },
    )
    return 0 if qualified else 2


def run_predictive(
    initial,
    plant,
    planner,
    tracker,
    track,
    evidence,
    disturbance,
    *,
    measured=None,
    duration=DURATION,
):
    timing = AsyncConfig(
        planner_dt=0.2,
        tracker_dt=TRACK,
        plant_dt=PLANT,
        duration=duration,
        laps=1,
        latency_mode="injected" if measured is None else "measured",
        injected_delay=AVAILABILITY,
        codriver_delay=APPLICATION,
        **(
            {}
            if disturbance is None
            else {
                "disturbance_time": disturbance["time_s"],
                "disturbance_ey": 0.025,
                "disturbance_heading": 0.0,
            }
        ),
    )
    runner = AsyncRunner(plant, planner, tracker, track, timing, strict_model_handoffs=True)

    if measured is not None:
        runner.estimator = measured

    class NoFallback:
        def compute_control(self, *args, **kwargs):
            raise ModelValidationError(
                "AC-A-FALLBACK-01: scientific stop on loss of trajectory authority"
            )

    runner.fallback = NoFallback()
    previous = None

    def observe(kind, payload):
        nonlocal previous
        if kind == "checkpoint" and previous is None and runner.buffer.active is not None:
            previous = runner.buffer.active
        if kind == "handoff" and payload["event"]["accepted"]:
            event = payload["event"]
            current = runner.buffer.active
            if previous is not None:
                timestamp = event["time"]
                x = np.array(event["physical_state"])
                a, u, k = previous.sample(timestamp)
                b, v, j = current.sample(timestamp)
                before, after = tracker.clone(), tracker.clone()
                before.previous[:] = after.previous[:] = event["applied_control"]
                _, _, _, da = before.command(x, a, u, k)
                _, _, _, db = after.command(x, b, v, j)
                dx = b - a
                dx[3] = wrap_angle(dx[3])
                evidence.append(
                    "handoff_transition",
                    {
                        "time": timestamp,
                        "plan_id": current.plan_id,
                        "old_plan_id": previous.plan_id,
                        "state_jump": dx,
                        "nominal_input_jump": v - u,
                        "gain_jump": j - k,
                        "desired_command_jump": db - da,
                    },
                )
            previous = current
        evidence.append(kind, payload)
        if kind == "handoff" and not payload["event"]["accepted"]:
            event = payload["event"]
            report = {
                "id": "AC-A-HANDOFF-01",
                "subsystem": "frozen variable handoff",
                "expected": "original continuity, freshness, reserve and physical validity",
                "observed": event,
                "packet": event["plan_id"],
                "simulation_time_s": event["time"],
                "operation": "replace applied trajectory",
                "disposition": "scientific stop; preserve preceding authority during validity",
            }
            evidence.append("diagnostic", report)
            raise ModelValidationError(str(report))

    runner.execution_observer = observe
    return runner.run(initial)
