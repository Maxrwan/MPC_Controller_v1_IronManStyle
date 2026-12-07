"""Release-known A/B/C handoff forecasts; recovered P0/P1a with explicit V2 injection.

No future physical history or solver readiness is an input. B/C state approximations
are separate from the historical constrained, ideal-future-latency input preview.
No production planner, model, feedback law or scheduling policy is changed.
"""

from dataclasses import dataclass, replace
from time import perf_counter, process_time

import numpy as np

from apex.control.trajectory.prediction import ActuationPredictor
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.coordinates.angles import wrap_angle
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.simulation.prediction_capture import PredictionRelease
from apex.state import StateIndex as S
from apex.state import control_vector, state_vector

METHODS = ("A", "B", "C")
TIME_TOL = 1e-10  # Existing packet/event representation tolerance.


@dataclass(frozen=True)
class Release:
    context: PredictionRelease
    tracker_previous: tuple[float, float]

    @classmethod
    def capture(cls, context, tracker_previous):
        """Own the snapshot; tracker.previous can differ from physically applied input.

        In accepted Architecture A, an in-flight request may already be held in the
        tracker. Retaining this field avoids silently converting A into prefix mode.
        """
        packet = None if context.packet is None else replace(context.packet)
        copied = replace(
            context,
            state=tuple(state_vector(context.state)),
            packet=packet,
            lower=tuple(control_vector(context.lower)),
            upper=tuple(control_vector(context.upper)),
        )
        return cls(copied, tuple(control_vector(tracker_previous)))


class Candidate:
    def __init__(self, method, model, track):
        if method not in METHODS:
            raise ValueError("A1 method must be A, B or C")
        if not isinstance(model, SymbolicBicycleV2):
            raise TypeError("A1 requires the explicitly injected accepted V2 prediction model")
        self.method, self.model, self.track = method, model, track
        self.baseline = ActuationPredictor(model, track) if method == "A" else None

    def validate(self, x, u, release, *, final=False):
        context = release.context
        x, u = state_vector(x), control_vector(u)
        geometry = self.track.sample(x[S.S_ABS] % self.track.length)
        domain = np.asarray(self.model.domain(x, geometry.curvature)).ravel()
        if domain[0] < 0.5 or domain[0] > self.model.parameters.maximum_speed or domain[1] < 0.01:
            raise ValueError("A1 estimate outside the unchanged speed/Frenet domain")
        if np.any(u < context.lower) or np.any(u > context.upper):
            raise ValueError("A1 input outside captured actuator bounds")
        if (
            np.min(np.asarray(self.model.loads(u))) < 1e-6
            or np.max(abs(np.asarray(self.model.longitudinal_domain(u))))
            > 1 - self.model.longitudinal_margin
        ):
            raise ValueError("A1 estimate violates unchanged load/longitudinal demand bounds")
        if final and context.estimated_delay > 0 and x[S.S_ABS] < context.state[S.S_ABS] - TIME_TOL:
            raise ValueError("A1 target progress reverses from the measured release")

    def __call__(self, release):
        context = release.context
        t, delay, packet = context.prefix.release_time, context.estimated_delay, context.packet
        if not np.isfinite(delay) or delay < 0 or not np.isfinite(t + delay):
            raise ValueError("A1 requires a finite nonnegative release-known delay")
        end = t + delay
        if context.parameters != self.model.parameters:
            raise ValueError("Release and injected V2 parameters differ")
        if (
            packet is None
            or not packet.valid
            or packet.actual_completion_time > t + TIME_TOL
            or packet.horizon_end_time <= t + TIME_TOL
        ):
            raise ValueError("Release-active packet unavailable or exhausted")
        nominal_now = packet.sample(t)[0]
        packet.sample(end)  # Existing no-extrapolation rule, including interior/terminal samples.
        if context.tracker_config.feedback and not len(packet.gains):
            raise ValueError("Release-active feedback gains unavailable")
        self.validate(context.state, context.prefix.applied_control, release)
        self.validate(context.state, release.tracker_previous, release)
        if context.prefix.pending_control is not None:
            self.validate(context.state, context.prefix.pending_control, release)

        if self.method == "A":
            buffer, tracker = context.forecast_inputs()
            tracker.previous[:] = release.tracker_previous
            x, u = self.baseline.predict(context.state, t, delay, buffer, tracker)
            self.validate(x, u, release, final=True)
            return x, u  # No heading wrapping, prefix keyword, repair or altered A arithmetic.

        error = state_vector(context.state) - nominal_now
        error[S.E_PSI] = wrap_angle(error[S.E_PSI])
        if self.method == "B":
            error[:] = 0

        def estimate(time):
            x = packet.sample(time)[0] + error
            x[S.E_PSI] = wrap_angle(x[S.E_PSI])
            return x

        # Recover the P0/P1a input preview, independently of the state approximation.
        tracker = TrajectoryTracker(
            context.parameters, context.lower, context.upper, context.tracker_config
        )
        applied = control_vector(context.prefix.applied_control)
        last = context.prefix.last_application_time
        pending = (
            None
            if context.prefix.pending_control is None
            else control_vector(context.prefix.pending_control)
        )
        due = context.prefix.pending_application_time
        tick = int(np.floor(t / tracker.config.dt)) + 1
        while tick * tracker.config.dt <= t + TIME_TOL:
            tick += 1
        while True:
            if pending is not None and due <= t + TIME_TOL and due <= end:
                applied = ActuationPredictor._apply(
                    pending, applied, t - last, tracker.config.steering_rate
                )
                last, pending = t, None
                self.validate(estimate(t), applied, release)
            if t >= end - 1e-12:
                break  # Due applications precede handoff; new target-tick feedback does not.
            next_tick = tick * tracker.config.dt
            if t >= next_tick - TIME_TOL:
                if pending is None:
                    x = estimate(t)
                    self.validate(x, applied, release)
                    tracker.previous[:] = applied
                    request, *_ = tracker.command(x, *packet.sample(t))
                    applied = ActuationPredictor._apply(
                        request, applied, t - last, tracker.config.steering_rate
                    )
                    last = t
                tick += 1  # Skip busy ticks; never replay them as catch-up work.
                next_tick = tick * tracker.config.dt
            t = min(end, next_tick, due if pending is not None else end)
        x = estimate(end)
        self.validate(x, applied, release, final=True)
        return x, applied.copy()


class PlannerAdapter:
    """Explicit experimental injection into the unchanged planner.predictor seam.

    Bind one release in AsyncRunner's existing release_observer, capturing the
    actual tracker.previous. No new scheduler mode or production selection hook.
    """

    def __init__(self, candidate):
        self.candidate, self.release = candidate, None
        self.capture_timing, self.last_timing = None, None

    def bind(self, context, tracker_previous):
        wall, cpu = perf_counter(), process_time()
        self.release, self.capture_timing = None, None
        try:
            self.release = Release.capture(context, tracker_previous)
        finally:
            self.capture_timing = dict(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)

    def predict(self, state, time, duration, buffer, tracker, *, committed_prefix=None):
        self.last_timing = None
        wall, cpu = perf_counter(), process_time()
        release, self.release = self.release, None  # One release cannot serve a later request.
        try:
            if release is None or committed_prefix is not None:
                raise ValueError(
                    "A1 requires one bound release and the unchanged legacy planner call"
                )
            context = release.context
            if (
                context.prefix.release_time != time
                or context.estimated_delay != duration
                or not np.array_equal(state, context.state)
                or not np.array_equal(tracker.previous, release.tracker_previous)
                or buffer.active is None
                or context.packet is None
                or buffer.active.plan_id != context.packet.plan_id
            ):
                raise ValueError("A1 captured release disagrees with the actual planner request")
            return self.candidate(release)
        finally:
            self.last_timing = dict(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)
