"""Persistent genuine controller; saturated, resettable 2-s windows, fixed evidence size."""

import argparse
import importlib.metadata
import json
import os
import signal
import sys
import time
import tomllib
import traceback
from dataclasses import asdict
from pathlib import Path

from common import ROOT, THREAD_ENV
from load_stats import VERSION, Evidence, atomic_write, verify_package


class LoadStop(BaseException):
    pass


class Boundary:
    def __init__(self, output, deadline, evidence):
        self.output, self.deadline, self.evidence = output, deadline, evidence
        self.reason = None
        self.stage = "initializing"
        self.last_heartbeat = self.last_report = 0.0
        self.window_index = 0
        self.window_simulated_s = 0.0
        self.finalized_simulated_s = 0.0
        self.started = time.monotonic()
        self.cpu_start = time.process_time()

    def signal(self, number, frame):
        self.reason = "interrupted" if number == signal.SIGINT else "stop_requested"

    def check(self, stage):
        self.stage = stage
        now = time.monotonic()
        if self.reason == "interrupted":
            raise LoadStop(self.reason)
        if now >= self.deadline:
            raise LoadStop("duration_reached")
        if self.reason:
            raise LoadStop(self.reason)
        if now - self.last_heartbeat >= 1:
            atomic_write(
                self.output / "heartbeat.json",
                {
                    "monotonic_s": now,
                    "stage": stage,
                    "window_index": self.window_index,
                    "window_simulated_s": self.window_simulated_s,
                },
            )
            self.last_heartbeat = now
        if now - self.last_report >= 10:
            self.report("RUNNING")

    def report(self, status, detail=None):
        begin, cpu = time.monotonic(), time.process_time()
        self.evidence.simulated_seconds = self.finalized_simulated_s + self.window_simulated_s
        value = {
            "version": VERSION,
            "status": status,
            "detail": detail,
            "worker_elapsed_wall_s": time.monotonic() - self.started,
            "worker_process_cpu_s": time.process_time() - self.cpu_start,
            "stage": self.stage,
            "window_index": self.window_index,
            "current_window_simulated_s": self.window_simulated_s,
            "finalized_window_simulated_s": self.finalized_simulated_s,
            "accepted_trajectory_frequency_per_simulated_s": (
                self.evidence.counts["accepted_recurring_trajectories_online"]
                / self.evidence.simulated_seconds
                if self.evidence.simulated_seconds
                else None
            ),
            "partial_window_outcomes": "Busy misses and native applied-request totals "
            "are complete for finalized windows only; an interrupted current window "
            "is censored. Online preparation/tracker/accepted-insert metrics survive "
            "through the last checkpoint; hard kill can lose up to 10 s of aggregates.",
            **self.evidence.snapshot(),
        }
        atomic_write(self.output / "worker_summary.json", value)
        self.last_report = time.monotonic()
        self.evidence.add("instrumentation_checkpoint_wall", time.monotonic() - begin)
        self.evidence.add("instrumentation_checkpoint_cpu", time.process_time() - cpu)


def reset_window(controller, tracker, runner, buffer, estimator, urgent):
    """Keep numerical functions/backend; clear every cross-window control/schedule state."""
    controller.reset()
    tracker.previous[:] = 0.0
    runner.buffer, runner.estimator, runner.urgent = buffer, estimator, urgent
    runner.fallback.reset()


def run(output, deadline):
    evidence = Evidence()
    boundary = Boundary(output, deadline, evidence)
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, boundary.signal)
    boundary.report("INITIALIZING")
    status, detail = "FAILED", None
    try:
        for key, value in THREAD_ENV.items():
            if os.environ.get(key) != value:
                raise ValueError("Pre-import single-thread policy missing: " + key)
        verify_package()
        if sys.version_info[:3] != (3, 12, 14):
            raise ValueError("Expected pinned Python 3.12.14")
        for package in tomllib.loads((ROOT / "vendor/uv.lock").read_text())["package"]:
            if package["name"] in {
                "numpy",
                "scipy",
                "casadi",
                "pandas",
                "pyyaml",
                "psutil",
                "threadpoolctl",
                "python-dateutil",
                "six",
            }:
                if importlib.metadata.version(package["name"]) != package["version"]:
                    raise ValueError("Locked distribution mismatch: " + package["name"])
        boundary.check("numerical_imports")
        sys.path.insert(0, str(ROOT / "vendor/src"))
        import numpy as np
        from runtime import compose
        from threadpoolctl import threadpool_info, threadpool_limits

        from apex.control.trajectory.packet import TrajectoryBuffer
        from apex.control.trajectory.prediction import RollingDelay, UrgentReplan
        from apex.control.trajectory.tracker import TrajectoryTracker
        from apex.models.tire.config import RACING_TIRE_PHYSICS
        from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
        from apex.simulation.asynchronous import AsyncConfig, AsyncRunner

        class Tracker(TrajectoryTracker):
            def update(self, state, buffer, when):
                boundary.check("tvlqr")
                wall, cpu = time.perf_counter(), time.process_time()
                try:
                    result = super().update(state, buffer, when)
                finally:
                    elapsed, used = time.perf_counter() - wall, time.process_time() - cpu
                    evidence.add("tvlqr_update_wall", elapsed, 0.01)
                    evidence.add("tvlqr_update_cpu", used)
                evidence.counts["tvlqr_updates"] += 1
                plant.validation_pending = True
                return result

        class Plant(DynamicBicycle):
            in_step = validation_pending = False

            def step(self, state, control, dt=None):
                boundary.check("plant_step")
                wall, cpu = time.perf_counter(), time.process_time()
                self.in_step = True
                try:
                    result = super().step(state, control, dt)
                finally:
                    self.in_step = False
                    evidence.add("plant_step_wall", time.perf_counter() - wall)
                    evidence.add("plant_step_cpu", time.process_time() - cpu)
                boundary.window_simulated_s += dt
                return result

            def diagnostics(self, state, control):
                boundary.check("plant_diagnostics")
                validation = self.validation_pending and not self.in_step
                self.validation_pending = False
                wall, cpu = time.perf_counter(), time.process_time()
                try:
                    return super().diagnostics(state, control)
                finally:
                    prefix = "validation" if validation else "other_plant_diagnostics"
                    if not self.in_step:
                        evidence.add(prefix + "_wall", time.perf_counter() - wall)
                        evidence.add(prefix + "_cpu", time.process_time() - cpu)

        class Buffer(TrajectoryBuffer):
            def insert(self, packet, when):
                answer = super().insert(packet, when)
                if answer[0]:
                    key = (
                        "startup_packets_online"
                        if packet.plan_id == 0
                        else "accepted_recurring_trajectories_online"
                    )
                    evidence.counts[key] += 1
                return answer

        with threadpool_limits(limits=1):
            boundary.check("compose_once")
            wall, cpu = time.perf_counter(), time.process_time()
            controller, planner, tracker, track, snapshot = compose(Tracker)
            plant = Plant(controller.parameters, track, tire_physics=RACING_TIRE_PHYSICS)
            config = AsyncConfig(duration=2.0, laps=2, latency_mode="measured", codriver_delay=None)
            if config.planner_dt != 0.1 or config.tracker_dt != 0.01:
                raise ValueError("Frozen nominal periods changed")
            solver = controller.solver
            latest = {}

            class Solver:
                def solve(self, request):
                    boundary.check("ipopt")
                    latest.clear()
                    wall, cpu = time.perf_counter(), time.process_time()
                    try:
                        answer = solver.solve(request)
                    finally:
                        evidence.add("ipopt_adapter_wall", time.perf_counter() - wall)
                        evidence.add("ipopt_adapter_cpu", time.process_time() - cpu)
                    latest.update(
                        {
                            "success": bool(answer.success),
                            "status": answer.status,
                            **{
                                key: answer.statistics.get(key)
                                for key in ("solve_time", "iterations", "primal_infeasibility")
                            },
                        }
                    )
                    evidence.add("ipopt_solve_wall", latest.get("solve_time"), 0.1)
                    evidence.counts["ipopt_success" if answer.success else "ipopt_failed"] += 1
                    return answer

            controller.solver = Solver()

            class Planner:
                def prepare(self, plan_id, state, when, estimate, buffer, active_tracker, **kwargs):
                    boundary.check("prepare")
                    latest.clear()
                    wall, cpu = time.perf_counter(), time.process_time()
                    completed = False
                    try:
                        packet, diagnostic = planner.prepare(
                            plan_id, state, when, estimate, buffer, active_tracker, **kwargs
                        )
                        completed = True
                    except Exception as error:
                        completed = (
                            True  # A failed call returned via an exception; not deadline censoring.
                        )
                        evidence.counts["preparations_failed"] += 1
                        evidence.counts["controller_failures"] += 1
                        evidence.failure(
                            "preparation_exception",
                            {
                                "window": boundary.window_index,
                                "plan_id": plan_id,
                                "release_time": when,
                                "exception": repr(error),
                                "solver": latest,
                            },
                        )
                        raise
                    finally:
                        prefix = "preparation" if completed else "censored_preparation"
                        evidence.add(prefix + "_wall", time.perf_counter() - wall, 0.1)
                        evidence.add(prefix + "_cpu", time.process_time() - cpu)
                        if not completed:
                            evidence.counts["preparations_censored"] += 1
                    prefix = "startup" if kwargs.get("startup") else "recurring"
                    evidence.add(
                        prefix + "_preparation_wall", diagnostic["planner_total_time"], 0.1
                    )
                    evidence.add(prefix + "_ipopt_wall", latest.get("solve_time"), 0.1)
                    for source, target in (
                        ("prediction_time", "prediction_wall"),
                        ("preview_time", "reference_preview_wall"),
                        ("gain_time", "gain_preparation_wall"),
                    ):
                        evidence.add(target, diagnostic.get(source))
                    ok = packet is not None and bool(diagnostic.get("success"))
                    evidence.counts["preparations_successful" if ok else "preparations_failed"] += 1
                    if not ok:
                        evidence.counts["controller_failures"] += 1
                        evidence.failure(
                            "preparation_failed",
                            {
                                "window": boundary.window_index,
                                "plan_id": plan_id,
                                "release_time": when,
                                "source_state": state,
                                "solver": latest,
                                "diagnostic": diagnostic,
                            },
                        )
                        raise LoadStop("controller_failure")
                    return packet, diagnostic

            runner = AsyncRunner(plant, Planner(), tracker, track, config)

            def fallback(*args, **kwargs):
                evidence.counts["fallback_requests"] += 1
                evidence.failure("fallback_requested", {"window": boundary.window_index})
                raise LoadStop("fallback_requested")

            runner.fallback.compute_control = fallback
            evidence.add("setup_wall", time.perf_counter() - wall)
            evidence.add("setup_cpu", time.process_time() - cpu)
            pools = threadpool_info()
            if any(p.get("num_threads") != 1 for p in pools):
                raise ValueError("Numerical pool policy mismatch")
            atomic_write(
                output / "resolved_configuration.json",
                {
                    "controller": snapshot,
                    "simulation": asdict(config),
                    "numerical_pools": pools,
                    "packages": {
                        p: importlib.metadata.version(p)
                        for p in ("numpy", "scipy", "casadi", "pandas", "psutil", "threadpoolctl")
                    },
                },
            )
            scenarios = json.loads((ROOT / "scenarios.json").read_text())["windows"]
            while True:
                boundary.check("window_reset")
                scenario = scenarios[boundary.window_index % len(scenarios)]
                reset_wall, reset_cpu = time.perf_counter(), time.process_time()
                reset_window(controller, tracker, runner, Buffer(), RollingDelay(), UrgentReplan())
                evidence.add("window_reset_wall", time.perf_counter() - reset_wall)
                evidence.add("window_reset_cpu", time.process_time() - reset_cpu)
                plant.validation_pending = False
                boundary.window_simulated_s = 0.0
                evidence.counts["windows_started"] += 1
                wall, cpu = time.perf_counter(), time.process_time()
                raw = runner.run(np.asarray(scenario["initial_state"], dtype=float))
                evidence.add("window_loop_wall", time.perf_counter() - wall)
                evidence.add("window_loop_cpu", time.process_time() - cpu)
                evidence.counts["windows_finalized"] += 1
                evidence.counts["planner_busy_misses_finalized"] += len(raw.get("misses", []))
                evidence.counts["tracker_misses_finalized"] += len(raw.get("codriver_misses", []))
                evidence.counts["fallback_entries_finalized"] += len(raw.get("fallbacks", []))
                evidence.counts["rejected_handoffs_finalized"] += sum(
                    not h["accepted"] for h in raw.get("handoffs", [])
                )
                for row in raw.get("controls", []):
                    evidence.add("validated_request_wall_finalized", row["total_time"], 0.01)
                    evidence.add("validated_request_cpu_finalized", row["cpu_time"])
                evidence.windows.append(
                    {
                        "index": boundary.window_index,
                        "scenario": scenario["name"],
                        "simulated_s": boundary.window_simulated_s,
                        "stop_reason": raw["stop_reason"],
                        "failure": raw["failure"],
                        "pending_at_end": raw.get("pending_at_end"),
                        "planner_busy_misses": len(raw.get("misses", [])),
                    }
                )
                if (
                    raw["failure"]
                    or raw["stop_reason"] != "duration"
                    or raw.get("fallbacks")
                    or abs(boundary.window_simulated_s - config.duration) > 1e-8
                ):
                    evidence.counts["controller_failures"] += 1
                    evidence.failure("window_failure", evidence.windows[-1])
                    boundary.finalized_simulated_s += boundary.window_simulated_s
                    boundary.window_simulated_s = 0.0
                    raise LoadStop("controller_failure")
                boundary.finalized_simulated_s += boundary.window_simulated_s
                boundary.window_simulated_s = 0.0
                boundary.window_index += 1
                del raw
                if time.monotonic() - boundary.last_report >= 10:
                    boundary.report("RUNNING")
    except LoadStop as stop:
        detail = str(stop)
        status = (
            "COMPLETE"
            if detail == "duration_reached"
            else "INTERRUPTED"
            if detail in ("interrupted", "stop_requested")
            else "FAILED"
        )
    except BaseException:
        detail = traceback.format_exc()[-7900:]
        evidence.counts["worker_exceptions"] += 1
        evidence.failure("worker_exception", detail)
    finally:
        evidence.counts["terminations"] += 1
        boundary.report(status, detail)
    return 0 if status == "COMPLETE" else 130 if status == "INTERRUPTED" else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--deadline", type=float, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.output, args.deadline))
