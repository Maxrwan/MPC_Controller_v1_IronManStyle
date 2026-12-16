"""Experimental inputs around the original strict event loops, in a fresh process."""

from dataclasses import asdict, replace
from types import SimpleNamespace

import numpy as np
import psutil
from physics_refinement_v2.evidence import reconcile

from apex.control.trajectory.tracker import TrajectoryTracker
from apex.models.errors import ModelValidationError
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from apex.state import STATE_NAMES
from experiments.a1.runtime import Evidence, provenance
from experiments.a1_closure import continual
from experiments.a1_closure.asap_s import POLICIES, SEAL, require
from experiments.a1_closure.persistent import load
from experiments.a1_closure.preview_stress import IRREGULAR
from experiments.a1_closure.qualification import configured_controller, read
from experiments.a1_closure.steering_time import LOGICAL_PREPARATION_S, TimeAwareRunner
from experiments.a1_closure.tracking_recovery import Candidate
from experiments.a1_ct.run import CheckedPlant, Planner
from experiments.a1_ext.authority import ROOT, write
from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant


def observe(x, t, bias):
    y = x.copy()
    if bias and t >= 2 - 1e-10:
        y[5] += 0.010
        y[3] += 0.010
    return y


def plant_parameters(p, friction, m):
    return replace(
        p,
        mass=p.mass * (1 + m),
        yaw_inertia=p.yaw_inertia * (1 + m),
        front_cornering_stiffness=p.front_cornering_stiffness * (1 - m),
        rear_cornering_stiffness=p.rear_cornering_stiffness * (1 - m),
        tire_road_friction_coefficient=p.tire_road_friction_coefficient * (0.9 if friction else 1),
    )


def execute(folder, claim, native, image):
    case, method = claim["name"]
    m, impulse = claim["mechanical"], claim["impulse"]
    sequence = IRREGULAR if case == "I" else LOGICAL_PREPARATION_S
    c, track, initial = configured_controller("shared")
    expected = read(ROOT / "configs/physics_refinement_v2/gamma2_execution_plan.json")
    require(initial.tolist() == expected["common_initial"]["state"], "initial")
    problem = c.problem
    c.solver = load(problem, image, SEAL)
    evidence = Evidence(folder, claim)
    authority = AuthoritativeState(initial)
    changed = plant_parameters(c.parameters, case == "F", m)

    class InstrumentedPlanner(Planner):
        def check_threads(self, *args):
            super().check_threads(*args)
            require(psutil.virtual_memory().available >= 2**30, "memory floor")

        def prepare(self, pid, state, time, *args, **kwargs):
            return super().prepare(pid, observe(state, time, case == "B"), time, *args, **kwargs)

    class Feedback(TrajectoryTracker):
        def update(self, state, buffer, time):
            return super().update(observe(state, time, case == "B"), buffer, time)

    class Physical(CheckedPlant):
        fired = False

        def step(self, state, command, dt):
            # Latched steering and realized road-wheel steering are separate.
            u = command.copy()
            u[0] *= 1 - m
            if m:
                self.diagnostics(state, u)
            x = super().step(state, u, dt)
            t = authority.time + dt
            if impulse and not self.fired and t >= impulse["time"] - 1e-10:
                nominal = impulse["nominal"]
                require(
                    abs(t - impulse["time"]) < 1e-9
                    and np.allclose(x, [nominal[k] for k in STATE_NAMES], atol=1e-7, rtol=0),
                    "impulse alignment",
                )
                diag = self.diagnostics(x, u)
                y = x + impulse["offset"]
                geometry = track.sample(y[4])
                require(
                    max(diag.front_combined_utilization, diag.rear_combined_utilization) < 0.95
                    and min(geometry.left_width - y[5], geometry.right_width + y[5]) > 0.05,
                    "domain",
                )
                self.diagnostics(y, u)
                evidence.append("disturbance", dict(time=t, before=x, after=y))
                self.fired = True
                x = y
            return x

    planner = InstrumentedPlanner(c, track, "A", authority, evidence, claim["name"])
    physical = Physical(
        SimpleNamespace(parameters=changed, problem=problem),
        track,
        case,
        authority,
        planner,
        evidence,
    )
    plant = ObservedPlant(physical, authority)
    part = slice(problem.nx, problem.nx + 2)
    tracker = Feedback(c.parameters, problem.lbx[part], problem.ubx[part])
    config = dict(
        claim=claim,
        initial=initial,
        native_manifest_sha256=SEAL,
        runtime=provenance(native),
        controller=asdict(c.parameters),
        plant=asdict(changed),
        steering_gain=1 - m,
        actual_control_lower=tracker.lower,
        actual_control_upper=tracker.upper,
        sequence=sequence,
        nominal_reserve=None,
    )
    if method == "P":
        continual.DURATION = claim["duration"]
        runner = TimeAwareRunner(plant, planner, tracker, track, evidence, **POLICIES["s2"])
        Candidate(preview_s=0.2).instrument(runner, config)
    else:

        class Scheduled(AsyncConfig):
            def delay(self, plan_id, measured):
                return sequence[(plan_id - 1) % len(sequence)]

        timing = Scheduled(
            planner_dt=0.2,
            tracker_dt=0.01,
            plant_dt=0.005,
            duration=claim["duration"],
            laps=1,
            latency_mode="injected",
            codriver_delay=0.005,
        )
        runner = AsyncRunner(plant, planner, tracker, track, timing, strict_model_handoffs=True)

        def stop(*args, **kw):
            raise ModelValidationError("AC-A-FALLBACK-01")

        def record(kind, payload):
            evidence.append(kind, payload)
            if kind == "handoff" and not payload["event"]["accepted"]:
                raise ModelValidationError("AC-A-HANDOFF-01 " + str(payload["event"]))

        runner.fallback = SimpleNamespace(compute_control=stop)
        runner.execution_observer = record
    write(folder / "configuration.json", config)
    raw = runner.run(initial)
    write(folder / "raw.json", raw)
    checked = reconcile(folder, raw)
    write(folder / "reconciliation.json", checked)
    require(checked["passed"], "checkpoint reconciliation")
    ok = (
        raw["startup_packet_accepted"]
        and not raw["failure"]
        and raw["stop_reason"] == ("target_laps" if case == "N" else "duration")
        and not raw["codriver_misses"]
        and not raw["fallbacks"]
        and all(h["accepted"] for h in raw["handoffs"])
        and (not impulse or physical.fired)
    )
    evidence.finish("completed" if ok else "scientific_stop", reconciled=True)
    write(
        folder / "summary.json",
        dict(
            complete=bool(ok),
            time=raw["end_time"],
            failure=raw["failure"],
            injected=physical.fired,
            reason=raw["stop_reason"],
        ),
    )
    return 0 if ok else 2
