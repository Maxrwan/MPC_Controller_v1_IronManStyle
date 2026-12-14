"""ASAP-only event loop over the accepted plant and 100 Hz tracker."""

from dataclasses import dataclass, replace
from time import perf_counter

import numpy as np

from apex.control.trajectory.packet import TrajectoryBuffer
from apex.coordinates.angles import wrap_angle
from apex.models.errors import ModelValidationError
from apex.state import STATE_NAMES
from experiments.a1_ct.contract import CONTINUITY_LIMITS

from .persistent import Blocked, check
from .stitch import TOL, DenseGains, NominalAtStitch, Timeline, dense, dense_step

AVAILABILITY = 0.150
LEAD = 0.200
APPLICATION = 0.005
TRACK = 0.010
PLANT = 0.005
DURATION = 40.0


@dataclass(frozen=True)
class Job:
    packet: object
    cost: dict
    anchor: dict
    started: float
    deadline: float
    available: float
    failure: dict | None = None


class ContinualRunner:
    def __init__(self, plant, planner, tracker, track, evidence, disturbance=None):
        self.plant, self.planner, self.tracker = plant, planner, tracker
        self.track, self.evidence, self.disturbance = track, evidence, disturbance
        self.buffer = TrajectoryBuffer()
        self.nominal = NominalAtStitch()
        self.planner.inner.predictor = self.nominal
        problem = planner.c.problem
        step = dense_step(problem.model, track)
        self.gains = DenseGains(
            planner.inner.gain_builder,
            step,
            problem.config.dt / problem.config.substeps,
            problem.model.parameters.maximum_speed,
        )
        self.planner.inner.gain_builder = self.gains
        self.job = None
        self.waiting = []
        self.timeline = None
        self.plan_id = 0
        self.t = 0.0
        self.command = np.zeros(2)
        self.last_application = 0.0
        self.pending = None
        self.controls, self.states, self.events, self.handoffs, self.triggers = (
            [],
            [],
            [],
            [],
            [],
        )
        self.lap_times = []
        self.last_checkpoint_counts = {
            "states": 0,
            "controls": 0,
            "plans": 0,
            "handoffs": 0,
        }
        self.last_checkpoint_time = -1.0
        self.startup_packet_accepted = False

    def store(self):
        collections = {
            "states": self.states,
            "controls": self.controls,
            "plans": self.events,
            "handoffs": self.handoffs,
        }
        self.evidence.append(
            "checkpoint",
            {
                "physical_time": self.t,
                "physical_state": self.x,
                "active_plan_id": self.buffer.active_plan_id,
                "applied_control": self.command,
                "lap_times": self.lap_times,
                "records": {
                    k: rows[self.last_checkpoint_counts[k] :] for k, rows in collections.items()
                },
            },
        )
        self.last_checkpoint_counts = {k: len(rows) for k, rows in collections.items()}
        self.last_checkpoint_time = self.t

    def startup(self):
        self.store()
        packet, event = self.planner.prepare(
            0, self.x, 0.0, 0.0, self.buffer, self.tracker, startup=True
        )
        packet = dense(packet, self.gains.step, self.gains.max_step, self.gains.maximum_speed)
        self.plant.diagnostics(packet.states[0], packet.controls[0])
        success, reason = self.buffer.insert(packet, 0.0)
        check(
            success,
            "AC-ASAP-STARTUP-01",
            "gated startup",
            "valid original startup packet",
            reason,
            "activate initial reference",
        )
        self.timeline = Timeline((packet,))
        self.command = packet.controls[0].copy()
        self.tracker.previous = self.command.copy()
        self.startup_packet_accepted = True
        self.events.append(
            dict(
                **event,
                startup=True,
                completion_time=0.0,
                available=True,
                prepositioned_control=self.command,
            )
        )
        self.evidence.append("original_candidate", packet.as_dict())

    def release(self):
        check(
            self.job is None,
            "AC-ASAP-OVERLAP-01",
            "planner exclusivity",
            "no in-flight solve",
            self.job is not None,
            "start next solve",
        )
        self.plan_id += 1
        self.tracker.previous = self.command.copy()
        self.nominal.timeline = self.timeline
        self.nominal.sampled = None
        failed = None
        try:
            packet, cost = self.planner.prepare(
                self.plan_id, self.x, self.t, LEAD, self.buffer, self.tracker
            )
        except ModelValidationError as error:
            # Wall-time preparation has already happened. In logical-time racing
            # the known future outcome cannot change the current authority.
            import traceback

            failed = {"exception": repr(error), "traceback": traceback.format_exc()}
            packet, cost = None, None
        if packet is not None:
            packet = dense(packet, self.gains.step, self.gains.max_step, self.gains.maximum_speed)
            self.evidence.append("original_candidate", packet.as_dict())
        self.job = Job(
            packet,
            cost,
            self.nominal.sampled,
            self.t,
            self.t + LEAD,
            self.t + AVAILABILITY,
            failed,
        )
        self.evidence.append(
            "asap_release",
            {
                "plan_id": self.plan_id,
                "time": self.t,
                "active_id": self.buffer.active_plan_id,
                "anchor": self.job.anchor,
                "actual_applied": self.command,
                "pending_actuator": self.pending,
                "scheduled_available_s": self.job.available,
                "stitch_s": self.job.deadline,
            },
        )

    def completion(self):
        job = self.job
        if job is None or self.t < min(job.deadline, job.available) - TOL:
            return
        check(
            job.available <= job.deadline + TOL,
            "AC-ASAP-DEADLINE-01",
            "trajectory readiness",
            {"deadline_s": job.deadline, "plan_id": self.plan_id},
            {"availability_s": job.available, "now_s": self.t},
            "commit candidate without replacing valid authority",
        )
        self.job = None
        check(
            job.packet is not None and job.failure is None,
            "AC-ASAP-PREP-01",
            "completed optimizer and gain preparation",
            "admitted ready packet",
            {
                "plan_id": self.plan_id,
                "logical_available_s": self.t,
                "original": job.failure,
            },
            "commit candidate while preserving prior authority",
        )
        packet = replace(job.packet, actual_completion_time=self.t)
        started = perf_counter()
        self.timeline = self.timeline.commit(
            packet, self.t, job.anchor["nominal_state"], job.deadline
        )
        self.waiting.append(packet)
        self.events.append(
            dict(
                **job.cost,
                startup=False,
                completion_time=self.t,
                available=True,
                commit_time=self.t,
                intended_stitch_time=job.deadline,
                anchor=job.anchor,
                stitch_wall_s=perf_counter() - started,
            )
        )

    def activate(self):
        if not self.waiting or self.waiting[0].timestamps[0] > self.t + TOL:
            return
        packet = self.waiting.pop(0)
        state, command, gain = packet.sample(self.t)
        x = self.x
        old = self.buffer.active
        a = old.sample(self.t)[0]
        _, u, k = old.sample(self.t - 4 * TOL)
        dx = state - a
        dx[3] = wrap_angle(dx[3])
        error = x - state
        error[3] = wrap_angle(error[3])
        check(
            np.all(np.abs(error) <= CONTINUITY_LIMITS),
            "AC-ASAP-HANDOFF-01",
            "established physical handoff",
            {"limits": CONTINUITY_LIMITS, "units": "canonical SI"},
            {"error": error.tolist(), "plan_id": packet.plan_id, "time_s": self.t},
            "activate new future segment",
        )
        self.plant.diagnostics(state, command)
        commit_reserve = packet.horizon_end_time - self.t
        # The deadline is represented by the original node, within event
        # tolerance. Existing insertion checks then keep trim() a no-op.
        timestamp = float(packet.timestamps[0])
        check(
            abs(timestamp - self.t) <= TOL,
            "AC-ASAP-EVENT-01",
            "physical activation",
            timestamp,
            self.t,
            "activate committed packet on its original node",
        )
        ok, reason = self.buffer.insert(packet, timestamp)
        check(
            ok,
            "AC-ASAP-AUTHORITY-01",
            "trajectory buffer",
            "existing buffer insertion checks",
            {
                "plan_id": packet.plan_id,
                "time_s": self.t,
                "reserve_s": commit_reserve,
                "reason": reason,
            },
            "activate committed authority",
        )
        self.timeline = self.timeline.prune(packet.plan_id)
        old_tracker, new_tracker = self.tracker.clone(), self.tracker.clone()
        old_tracker.previous[:] = self.command
        new_tracker.previous[:] = self.command
        _, _, _, da = old_tracker.command(x, a, u, k)
        _, _, _, db = new_tracker.command(x, state, command, gain)
        row = {
            "time": self.t,
            "plan_id": packet.plan_id,
            "old_plan_id": old.plan_id,
            "accepted": True,
            "state_jump": dx,
            "nominal_input_jump": command - u,
            "gain_jump": gain - k,
            "desired_command_jump": db - da,
            "actual_state": self.x,
            "physical_error": error,
            "applied_control": self.command,
            "pending_actuator": self.pending,
            "reserve": commit_reserve,
        }
        self.handoffs.append(row)
        self.evidence.append("handoff", row)

    def apply(self):
        if self.pending is None or self.t < self.pending["application_time"] - TOL:
            return
        row = self.pending
        proposed = np.array([row["requested_delta"], row["requested_a_cmd"]])
        allowed = self.tracker.config.steering_rate * max(0.0, self.t - self.last_application)
        command = proposed.copy()
        command[0] = np.clip(command[0], self.command[0] - allowed, self.command[0] + allowed)
        self.controls.append(
            dict(
                **row,
                delta=command[0],
                a_cmd=command[1],
                application_rate_clamped=command[0] != proposed[0],
            )
        )
        self.command, self.pending, self.last_application = command, None, self.t

    def sample_tracker(self):
        self.tracker.previous = self.command.copy()
        start = perf_counter()
        prospective, trace = self.tracker.update(self.x, self.buffer, self.t)
        self.plant.diagnostics(self.x, prospective)
        self.pending = dict(
            time=self.t,
            application_time=self.t + APPLICATION,
            plan_id=self.buffer.active_plan_id,
            requested_delta=prospective[0],
            requested_a_cmd=prospective[1],
            reserve=self.buffer.reserve(self.t),
            **{f"error_{name}": value for name, value in zip(STATE_NAMES, trace["error"])},
            **{f"reference_{name}": value for name, value in zip(STATE_NAMES, trace["reference"])},
            nominal_delta=trace["nominal"][0],
            nominal_a_cmd=trace["nominal"][1],
            delta_correction=trace["correction"][0],
            acceleration_correction=trace["correction"][1],
            total_time=perf_counter() - start,
        )

    def run(self, initial):
        self.x = np.asarray(initial).copy()
        stop, failure, tick = "duration", None, 0
        try:
            self.startup()
            while self.t < DURATION - TOL:
                self.apply()
                self.completion()
                self.activate()
                if (
                    self.disturbance
                    and not self.triggers
                    and self.t >= self.disturbance["time_s"] - TOL
                ):
                    before = self.x.copy()
                    self.x[5] += 0.025
                    self.triggers.append(
                        {
                            "time": self.t,
                            "kind": "approved_state_perturbation",
                            "before": before,
                            "after": self.x.copy(),
                            "delta_ey": 0.025,
                            "delta_heading": 0.0,
                        }
                    )
                    self.evidence.append("disturbance", self.triggers[-1])
                check(
                    self.buffer.reserve(self.t) > TOL,
                    "AC-ASAP-EXPIRED-01",
                    "active reference",
                    "strictly positive remaining horizon",
                    {"reserve_s": self.buffer.reserve(self.t), "time_s": self.t},
                    "sample active trajectory",
                    "Stop the scientific case and report authority loss.",
                )
                if self.t >= tick * TRACK - TOL:
                    check(
                        self.pending is None,
                        "AC-ASAP-CODRIVER-01",
                        "codriver chronology",
                        "free application slot",
                        self.pending,
                        "issue tracker command",
                    )
                    self.sample_tracker()
                    tick += 1
                if self.job is None:
                    self.release()
                diagnostic = self.plant.diagnostics(self.x, self.command)
                self.states.append(
                    dict(
                        time=self.t,
                        **dict(zip(STATE_NAMES, self.x)),
                        delta=self.command[0],
                        a_cmd=self.command[1],
                        plan_id=self.buffer.active_plan_id,
                        reserve=self.buffer.reserve(self.t),
                        front_utilization=diagnostic.front_combined_utilization,
                        rear_utilization=diagnostic.rear_combined_utilization,
                    )
                )
                events = [
                    self.t + PLANT,
                    tick * TRACK,
                    DURATION,
                    self.job.available,
                    self.job.deadline,
                    self.buffer.active.horizon_end_time,
                ]
                if self.waiting:
                    events.append(float(self.waiting[0].timestamps[0]))
                if self.pending is not None:
                    events.append(self.pending["application_time"])
                if self.disturbance and not self.triggers:
                    events.append(self.disturbance["time_s"])
                nxt = min(item for item in events if item > self.t + TOL)
                old_s = self.x[4]
                self.x = self.plant.step(self.x, self.command, nxt - self.t)
                if self.x[4] >= self.track.length:
                    crossed = self.t + (nxt - self.t) * (self.track.length - old_s) / (
                        self.x[4] - old_s
                    )
                    self.lap_times.append(float(crossed))
                    stop = "target_laps"
                    self.t = nxt
                    break
                self.t = nxt
                if self.t - self.last_checkpoint_time >= 0.25 - TOL:
                    self.store()
        except (ValueError, ModelValidationError, Blocked) as error:
            import traceback

            stop = "scientific_stop"
            failure = getattr(
                error,
                "record",
                {
                    "id": "AC-ASAP-ORIGINAL-01",
                    "subsystem": "frozen planner, model or tracker",
                    "expected": "original accepted physical and numerical conditions",
                    "observed": repr(error),
                    "operation": "continue authorized reference",
                    "disposition": "preserve valid reference and stop scientific case",
                },
            )
            pending_id = (
                [] if self.job is None or self.job.packet is None else [self.job.packet.plan_id]
            )
            failure = dict(
                **failure,
                simulated_time_s=self.t,
                plan_id=self.plan_id,
                active_plan_id=self.buffer.active_plan_id,
                active_reserve_s=self.buffer.reserve(self.t),
                discarded_future_plan_ids=[p.plan_id for p in self.waiting] + pending_id,
                traceback=traceback.format_exc(),
            )
            self.evidence.append("diagnostic", failure)
        self.store()
        return {
            "states": self.states,
            "controls": self.controls,
            "plans": self.events,
            "handoffs": self.handoffs,
            "triggers": self.triggers,
            "releases": [
                {"time": e["release_time"], "plan_id": e["plan_id"]}
                for e in self.events
                if not e["startup"]
            ],
            "initial_state": initial,
            "end_time": self.t,
            "lap_times": self.lap_times,
            "failure": failure,
            "stop_reason": stop,
            "startup_packet_accepted": self.startup_packet_accepted,
            "terminal_state": {"state": self.x, "time": self.t},
            "pending_at_end": self.job is not None,
            "pending_actuator_at_end": self.pending,
            "pending_nominal_at_end": None
            if self.job is None
            else {
                "plan_id": self.plan_id,
                "started_s": self.job.started,
                "availability_s": self.job.available,
                "deadline_s": self.job.deadline,
            },
            "future_committed_at_end": [p.plan_id for p in self.waiting],
            "misses": [],
            "codriver_misses": [],
            "fallbacks": [],
        }
