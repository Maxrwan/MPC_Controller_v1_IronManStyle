"""Planner adapter: nominal optimization, time prediction and gain preparation."""

from copy import deepcopy
from dataclasses import replace
from time import perf_counter, process_time

import numpy as np

from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.prediction import ActuationPredictor
from apex.control.trajectory.tracker import TVLQR


class TrajectoryPlanner:
    def __init__(self, controller, track, tracker_dt=0.01, *, optimizer_observer=None):
        self.controller = controller
        self.optimizer_observer = optimizer_observer
        self.predictor = ActuationPredictor(controller.problem.model, track)
        self.gain_builder = TVLQR(controller.problem.model, track, tracker_dt)

    def prepare(
        self,
        plan_id,
        state,
        time,
        estimate,
        buffer,
        tracker,
        *,
        startup=False,
        committed_prefix=None,
    ):
        wall, cpu = perf_counter(), process_time()
        prediction_time, gain_time, evidence_time = 0.0, 0.0, 0.0
        solver_attempted = False
        # Local to this attempt: prediction failure must never inherit older diagnostics.
        diagnostics = {"success": False, "status": "preparation_not_completed", "solve_time": None}
        preparation_failure = None
        packet, reason = None, "planner_failure"
        predicted = np.array(state, copy=True)
        previous = None
        try:
            phase = perf_counter()
            if startup:
                previous = tracker.previous.copy()
            elif committed_prefix is None:
                predicted, previous = self.predictor.predict(state, time, estimate, buffer, tracker)
            else:
                predicted, previous = self.predictor.predict(
                    state, time, estimate, buffer, tracker, committed_prefix=committed_prefix
                )
            prediction_time = perf_counter() - phase
            solver_attempted = True
            self.controller.compute_control(
                predicted, {"dt": self.controller.config.dt, "previous_control": previous}
            )
            diagnostics = self.controller.diagnostics()
            diagnostics["optimizer_stage_success"] = bool(diagnostics["success"])
            prediction = self.controller.last_prediction or {}
            diagnostics["original_solver_statistics"] = deepcopy(
                prediction.get("solver_statistics", {})
            )
            if self.optimizer_observer is not None:
                phase = perf_counter()
                self.optimizer_observer(plan_id, time, diagnostics)
                evidence_time = perf_counter() - phase
            if diagnostics["success"]:
                x, u, _ = self.controller.solution
                start = time + estimate
                packet = TrajectoryPacket(
                    plan_id,
                    time,
                    time,
                    start,
                    time,
                    start + np.arange(x.shape[1]) * self.controller.config.dt,
                    x.T,
                    u.T,
                    state,
                    predicted,
                    diagnostics["status"],
                    diagnostics["solve_time"],
                    diagnostics["total_compute_time"],
                )
                packet = replace(
                    packet, curvatures=np.asarray(self.controller.last_prediction["preview"])[0]
                )
                phase = perf_counter()
                times, gains = self.gain_builder.compute(packet)
                packet = replace(packet, gain_times=times, gains=gains)
                gain_time = perf_counter() - phase
                reason = "prepared"
        except (ValueError, np.linalg.LinAlgError) as error:
            # A nominal solve alone is insufficient if packet/gain preparation failed.
            packet = None
            diagnostics["success"] = False
            preparation_failure = {"type": type(error).__name__, "reason": str(error)}
            reason = "prediction_or_gain_validation_failed"
        total = perf_counter() - wall
        cpu_time = process_time() - cpu
        if packet is not None:
            packet = replace(packet, total_computation_duration=total)
        return packet, {
            **diagnostics,
            "solver_attempted": solver_attempted,
            "plan_id": plan_id,
            "release_time": time,
            "estimated_delay": estimate,
            "predicted_completion_time": time + estimate,
            "prediction_time": prediction_time,
            "gain_time": gain_time,
            "evidence_write_time": evidence_time,
            "preparation_failure": preparation_failure,
            "planner_total_time": total,
            "planner_cpu_time": cpu_time,
            "preparation": reason,
            "source_state": np.asarray(state).tolist(),
            "predicted_state": predicted.tolist(),
            "predicted_previous_control": None if previous is None else previous.tolist(),
            "prediction_mode": (
                "startup"
                if startup
                else "legacy"
                if committed_prefix is None
                else "committed_prefix"
            ),
        }
