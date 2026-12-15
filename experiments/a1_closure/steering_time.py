"""Causal ASAP release timing and request-scoped nominal steering bounds."""

from contextlib import contextmanager
from dataclasses import dataclass
from itertools import cycle

import numpy as np

from apex.control.trajectory.prediction import RollingDelay
from apex.models.errors import ModelValidationError
from experiments.a1.runtime import constraint_labels

from .continual import ContinualRunner, Job
from .persistent import check
from .stitch import TOL, dense

# Synthetic full-preparation durations. The planner sees a sample only after
# commitment at its logical availability, never ahead of its prospective stitch.
LOGICAL_PREPARATION_S = (0.143, 0.164, 0.136, 0.167, 0.152, 0.146, 0.161, 0.138)
INITIAL_ESTIMATE_S = 0.150
MARGIN_S = 0.040
ESTIMATOR_WINDOW = 5


@dataclass(frozen=True)
class SteeringStep:
    packet_id: int
    knot_s: float
    previous: np.ndarray
    elapsed_s: float


def preceding_step(timeline, stitch, node_period):
    """Get the preceding committed original knot, including at exact node times."""
    packet = timeline.at(stitch, left=True)
    index = int(np.searchsorted(packet.timestamps, stitch - TOL, side="left")) - 1
    check(
        0 <= index < len(packet.controls),
        "AC-STEER-KNOT-01",
        "committed nominal input provenance",
        "left-limit interval with a prior knot",
        {"packet": packet.plan_id, "index": index, "stitch_s": stitch},
        "set first steering bound",
    )
    knot = float(packet.timestamps[index])
    elapsed = stitch - knot
    check(
        TOL < elapsed <= node_period + TOL,
        "AC-STEER-ELAPSED-01",
        "committed nominal input timing",
        {"minimum_s": TOL, "nominal_interval_s": node_period},
        {"packet": packet.plan_id, "knot_s": knot, "stitch_s": stitch, "elapsed_s": elapsed},
        "set first steering bound",
    )
    return SteeringStep(packet.plan_id, knot, packet.controls[index].copy(), elapsed)


class TimeAwareRunner(ContinualRunner):
    """Keep the incumbent event loop and vary only prospective lead/first input bound."""

    def __init__(
        self,
        plant,
        planner,
        tracker,
        track,
        evidence,
        disturbance=None,
        *,
        elapsed_first=True,
        nominal_rate_scale=None,
    ):
        super().__init__(plant, planner, tracker, track, evidence, disturbance)
        self.latency = RollingDelay(initial=INITIAL_ESTIMATE_S, window=ESTIMATOR_WINDOW)
        self.replay_durations = cycle(LOGICAL_PREPARATION_S)
        self.problem = planner.c.problem
        labels = constraint_labels(getattr(self.problem, "base", self.problem))
        self.first_steering_row = labels.index("input0.steering_increment")
        self.elapsed_first = elapsed_first
        if nominal_rate_scale is None:
            reserve = getattr(self.problem, "reserve", None)
            self.nominal_rate = self.problem.config.steering_rate * getattr(
                reserve, "steering_rate", 1.0
            )
            self.nominal_overrides = {}
        else:
            self.nominal_rate = self.problem.config.steering_rate * nominal_rate_scale
            self.nominal_overrides = {
                i: self.nominal_rate * self.problem.config.dt
                for i, label in enumerate(labels)
                if label.endswith(".steering_increment")
            }

    @contextmanager
    def request_bounds(self, first=None):
        overrides = self.nominal_overrides.copy()
        if first is not None:
            overrides[self.first_steering_row] = first
        lo, hi = self.problem.lbg, self.problem.ubg
        original = {i: (lo[i], hi[i]) for i in overrides}
        try:
            for i, bound in overrides.items():
                lo[i], hi[i] = -bound, bound
            # prepare() is synchronous. IPOPT and both admission evaluations
            # share this problem before the numerical row overrides expire.
            yield
        finally:
            for i, (lower, upper) in original.items():
                lo[i], hi[i] = lower, upper

    def startup(self):
        with self.request_bounds():
            super().startup()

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

        estimate = self.latency.estimate()
        lead = estimate + MARGIN_S
        stitch = self.t + lead
        step = preceding_step(self.timeline, stitch, self.problem.config.dt)
        first_override = self.nominal_rate * step.elapsed_s if self.elapsed_first else None
        bound = (
            self.problem.ubg[self.first_steering_row] if first_override is None else first_override
        )
        timing = {
            "estimated_preparation_s": estimate,
            "stitch_lead_s": lead,
            "timing_margin_s": MARGIN_S,
            "previous_nominal_knot_s": step.knot_s,
            "previous_nominal_knot_packet_id": step.packet_id,
            "previous_nominal_command": step.previous,
            "steering_elapsed_s": step.elapsed_s,
            "first_steering_bound_rad": bound,
            "estimator_samples_s": tuple(self.latency.samples),
        }
        packet, cost, failed = None, None, None
        with self.request_bounds(first_override):
            try:
                packet, cost = self.planner.prepare(
                    self.plan_id, self.x, self.t, lead, self.buffer, self.tracker
                )
            except ModelValidationError as error:
                import traceback

                failed = {"exception": repr(error), "traceback": traceback.format_exc()}

        anchor = self.nominal.sampled
        if anchor is not None:
            check(
                np.array_equal(anchor["left_input"], step.previous),
                "AC-STEER-PREVIOUS-01",
                "nominal steering provenance",
                step.previous,
                anchor["left_input"],
                "reconcile optimizer initial command",
            )
        if packet is not None:
            packet = dense(packet, self.gains.step, self.gains.max_step, self.gains.maximum_speed)
            self.evidence.append("original_candidate", packet.as_dict())
            cost.update(timing)

        # The replay clock, rather than the estimator, consumes the next duration.
        duration = (
            self.measured_duration()
            if hasattr(self, "measured_duration")
            else next(self.replay_durations)
        )
        self.job = Job(packet, cost, anchor, self.t, stitch, self.t + duration, failed)
        self.evidence.append(
            "asap_release",
            {
                "plan_id": self.plan_id,
                "time": self.t,
                "active_id": self.buffer.active_plan_id,
                "anchor": anchor,
                "actual_applied": self.command,
                "pending_actuator": self.pending,
                "scheduled_available_s": self.job.available,
                "stitch_s": stitch,
                "logical_preparation_s": duration,
                **timing,
            },
        )

    def completion(self):
        job = self.job
        super().completion()
        if job is not None and self.job is None:
            elapsed = self.t - job.started
            self.latency.observe(elapsed)
            self.events[-1]["observed_preparation_s"] = elapsed
            self.events[-1]["deadline_slack_s"] = job.deadline - self.t


def protocol():
    return {
        "estimator": "median of up to five completed logical end-to-end preparations",
        "initial_estimate_s": INITIAL_ESTIMATE_S,
        "window": ESTIMATOR_WINDOW,
        "estimator_safety_cap_s": 0.30,
        "timing_margin_s": MARGIN_S,
        "logical_duration_sequence_s": list(LOGICAL_PREPARATION_S),
        "logical_duration_sequence_repeats": True,
        "startup": "gated prepositioning, original first bound, excluded from estimator",
    }


def verify_requests(groups, runner):
    """Reconcile the exact backend bounds, parameters and admitted first input."""
    original = runner.problem
    first = runner.first_steering_row
    releases = {r["plan_id"]: r for r in groups.get("asap_release", [])}
    packets = {r["plan_id"]: r for r in groups.get("original_candidate", [])}
    records = groups.get("original_backend", [])
    increments = []
    for row in records:
        pid, request = row["plan_id"], row["request"]
        lo, hi = original.lbg.copy(), original.ubg.copy()
        for i, limit in getattr(runner, "nominal_overrides", {}).items():
            lo[i], hi[i] = -limit, limit
        step = releases.get(pid)
        if pid:
            check(
                step is not None and step["anchor"] is not None,
                "AC-STEER-EVIDENCE-01",
                "recorded optimizer",
                "prospective timing and nominal anchor",
                pid,
                "verify solver request",
            )
            limit = step["first_steering_bound_rad"]
            lo[first], hi[first] = -limit, limit
            np.testing.assert_array_equal(
                np.asarray(request["p"]).ravel()[:8],
                [*step["anchor"]["nominal_state"], *step["previous_nominal_command"]],
            )
            if pid in packets:
                applied = packets[pid]["controls"][0][0]
                delta = abs(applied - step["previous_nominal_command"][0])
                np.testing.assert_array_less(delta, limit + 1.000001e-6)
                increments.append(delta - limit)

        for key, expected in (
            ("lbg", lo),
            ("ubg", hi),
            ("lbx", original.lbx),
            ("ubx", original.ubx),
        ):
            observed = np.asarray(request[key]).ravel()
            recorded = [float(x["nonfinite"]) if isinstance(x, dict) else x for x in observed]
            np.testing.assert_array_equal(recorded, expected)

    return {
        "verified_backend_requests": len(records),
        "admitted_first_steps_checked": len(increments),
        "maximum_increment_minus_bound_rad": max(increments, default=None),
    }
