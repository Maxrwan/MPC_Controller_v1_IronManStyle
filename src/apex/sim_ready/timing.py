"""Explicit simulation-only sample admission, extending the unchanged W1 Session."""

from apex.preintegration import validation as v
from apex.preintegration.records import Feedback, Output
from apex.preintegration.session import ControlSession

STRICT = "strict"
HELD = "simulation_50hz_held_feedback"
GENUINE = "simulation_100hz_genuine_feedback"


def tick(time, *, period=0.01):
    time = v.number(time, "TIME")
    index = round(time / period)
    if abs(time - index * period) > 1e-10:
        raise v.BoundaryError("OFF_SIMULATION_GRID")
    return index


def held_feedback(value, now, clock, last_time, previous):
    """Allow only original sample at its 20 ms capture and next 10 ms event.

    Multiple operations at one event are allowed; they are not new measurements.
    Consecutive genuine step IDs and times are required, so a missing step faults.
    """
    from apex.state import state_vector

    event = tick(now)
    if now < last_time:
        raise v.BoundaryError("TIME_BACKWARDS")
    if not isinstance(value, Feedback):
        raise v.BoundaryError("FEEDBACK_MISSING")
    v.identity(value.sample_id, "SAMPLE_ID")
    capture = tick(value.time, period=0.02)
    if value.clock != clock:
        raise v.BoundaryError("CLOCK_MISMATCH")
    age = event - 2 * capture
    if age < 0:
        raise v.BoundaryError("FUTURE_FEEDBACK")
    if age > 1:
        raise v.BoundaryError("STALE_FEEDBACK")
    if previous is None:
        if age or capture or value.sample_id:
            raise v.BoundaryError("GENUINE_INITIAL_SAMPLE_REQUIRED")
    elif value.sample_id == previous.sample_id:
        if value != previous:
            raise v.BoundaryError("SAMPLE_CONFLICT")
    else:
        if value.sample_id != previous.sample_id + 1:
            raise v.BoundaryError("SAMPLE_REORDERED_OR_MISSING")
        if age or tick(previous.time, period=0.02) + 1 != capture:
            raise v.BoundaryError("SAMPLE_RESTAMPED_OR_MISSING")
    return state_vector(value.state)


class SimulationSession(ControlSession):
    """W1 operations and authority; strict behavior is the default.

    In held mode, every proposal restores the actual preceding input supplied by
    the caller. The native tracker may mutate a private command during a call,
    but an ignored proposal never changes the persistent application context.
    """

    def __init__(self, factory, *, timing_mode=STRICT, **kwargs):
        if timing_mode not in (STRICT, HELD, GENUINE):
            raise ValueError("Unknown timing mode")
        self.timing_mode = timing_mode
        super().__init__(factory, **kwargs)

    def _check(self, feedback, now):
        if self.timing_mode == STRICT:
            return super()._check(feedback, now)
        if self.timing_mode == GENUINE:
            event = tick(now)
            if self.last_sample is None:
                if event != 0 or feedback.sample_id != 0:
                    raise v.BoundaryError("GENUINE_INITIAL_SAMPLE_REQUIRED")
            elif feedback.sample_id != self.last_sample.sample_id:
                if (
                    feedback.sample_id != self.last_sample.sample_id + 1
                    or event != tick(self.last_sample.time) + 1
                ):
                    raise v.BoundaryError("SAMPLE_REORDERED_OR_MISSING")
            elif now != self.last_sample.time:
                raise v.BoundaryError("SAMPLE_RESTAMPED_OR_MISSING")
            return super()._check(feedback, now)
        if self.closed or self.inhibited:
            raise v.BoundaryError("SESSION_CLOSED_OR_INHIBITED")
        x = held_feedback(feedback, now, self.clock, self.last_time, self.last_sample)
        self.components.validator(x, self.components.tracker.previous)
        self.last_time, self.last_sample = float(now), feedback
        return x

    def submit_feedback(self, feedback, now):
        try:
            self._check(feedback, now)
            self._event(
                "feedback",
                now,
                "FEEDBACK_ACCEPTED",
                sample_id=feedback.sample_id,
                capture_time=feedback.time,
                decision_time=now,
                age=now - feedback.time,
            )
            return Output("FEEDBACK_ACCEPTED", self.session_id, now)
        except Exception as error:
            return self._failure("feedback", now, error)

    def propose(self, feedback, now, applied):
        if self.timing_mode == STRICT:
            return super().propose(feedback, now, applied)
        tracker = self.components.tracker
        try:
            actual = v.command(applied, tracker.lower, tracker.upper)
        except Exception as error:
            return self._failure("propose", now, error)
        try:
            return super().propose(feedback, now, actual)
        finally:
            tracker.previous = actual.copy()
