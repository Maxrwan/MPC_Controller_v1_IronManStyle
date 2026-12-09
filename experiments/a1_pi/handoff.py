"""Progress clipping of an unchanged nominal solution; no state propagation."""

from dataclasses import dataclass, field, fields, replace
from time import perf_counter

import numpy as np

from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.state import StateIndex as S
from apex.state import state_vector

TOL = 1e-10  # Existing physical-event representation tolerance.


def align_progress(packet, actual_state, time, *, minimum_reserve=0.05):
    """Interpolate a unique forward absolute-progress point, trim, then translate time.

    Absolute progress already carries lap identity. Wrapped-only observations and
    plateaus are rejected rather than selecting a favorable lap/branch. Gains are
    generated on the full solution before clipping; no nominal value is reset.
    """
    start = perf_counter()
    actual = state_vector(actual_state)
    if (
        not packet.valid
        or packet.valid_from is not None
        or not np.isfinite(time)
        or time < packet.actual_completion_time - TOL
        or time < packet.planner_sample_time - TOL
        or time > packet.horizon_end_time - minimum_reserve + TOL
    ):
        raise ValueError("Prediction-free packet unavailable, stale or fixed-commitment")
    if not len(packet.gains):
        raise ValueError("Prediction-free handoff requires the original TVLQR gains")
    progress = packet.states[:, S.S_ABS]
    s = actual[S.S_ABS]
    if np.any(np.diff(progress) <= 0):
        raise ValueError("Ambiguous or reversing nominal progress")
    if s < progress[0] or s >= progress[-1]:
        raise ValueError("Actual absolute progress outside usable nominal solution")
    i = min(int(np.searchsorted(progress, s, side="right") - 1), len(progress) - 2)
    fraction = float((s - progress[i]) / (progress[i + 1] - progress[i]))
    nominal_time = float(
        packet.timestamps[i] + fraction * (packet.timestamps[i + 1] - packet.timestamps[i])
    )
    remaining = packet.horizon_end_time - nominal_time
    if remaining < minimum_reserve:
        raise ValueError("Progress-aligned suffix has insufficient remaining horizon")
    clipped = packet.trim(nominal_time)
    offset = time - nominal_time
    aligned = replace(
        clipped,
        timestamps=clipped.timestamps + offset,
        gain_times=clipped.gain_times + offset,
    )
    # Existing buffer will recheck availability, freshness, reserve and validity.
    return aligned, dict(
        time=float(time),
        original_segment=i,
        segment_fraction=fraction,
        original_nominal_time=nominal_time,
        original_nominal_origin=float(packet.timestamps[0]),
        clipped_duration_s=nominal_time - float(packet.timestamps[0]),
        retained_horizon_s=remaining,
        solution_age_s=time - packet.planner_sample_time,
        retiming_offset_s=offset,
        actual_state=actual.tolist(),
        nominal_state=aligned.states[0].tolist(),
        gains="full original horizon, then clipped and translated with the states/inputs",
        alignment_wall_s=perf_counter() - start,
    )


class AuthoritativeState:
    """Explicit perfect-state source in synthetic runs; injectable estimate in other uses."""

    def __init__(self, state, time=0.0):
        self.time, self.state = float(time), state_vector(state).copy()

    def publish(self, state, time):
        if not np.isfinite(time) or time < self.time:
            raise ValueError("Authoritative state time reversed")
        self.time, self.state = float(time), state_vector(state).copy()

    def at(self, time):
        if abs(time - self.time) > TOL:
            raise ValueError("Latest authoritative state is stale or from the future")
        return self.state.copy()


class ObservedPlant:
    """Transparent perfect-state observation; delegates all physical operations unchanged."""

    def __init__(self, plant, authority):
        self.plant, self.authority = plant, authority

    def __getattr__(self, name):
        return getattr(self.plant, name)

    def step(self, state, command, dt):
        result = self.plant.step(state, command, dt)
        self.authority.publish(result, self.authority.time + dt)
        return result


@dataclass(frozen=True)
class EligiblePacket(TrajectoryPacket):
    """Resolve exactly at AsyncRunner's existing candidate-sample phase.

    Only a pending experimental packet uses this proxy. The active buffer receives
    an ordinary immutable TrajectoryPacket. The original runner checks continuity
    on the aligned sample before insert; no production module is patched.
    """

    authority: object = field(default=None, repr=False, compare=False)
    alignment_records: object = field(default=None, repr=False, compare=False)
    resolution: dict = field(default_factory=dict, repr=False, compare=False)

    def original(self):
        return TrajectoryPacket(**{f.name: getattr(self, f.name) for f in fields(TrajectoryPacket)})

    @property
    def horizon_end_time(self):
        packet = self.resolution.get("packet")
        return float(self.timestamps[-1]) if packet is None else packet.horizon_end_time

    def sample(self, time):
        if not self.resolution:
            try:
                packet, record = align_progress(self.original(), self.authority.at(time), time)
            except ValueError as error:
                self.alignment_records.append(
                    dict(
                        plan_id=self.plan_id, time=time, accepted_alignment=False, error=str(error)
                    )
                )
                raise
            self.resolution.update(packet=packet, record=record)
            self.alignment_records.append(
                dict(plan_id=self.plan_id, accepted_alignment=True, **record)
            )
        return self.resolution["packet"].sample(time)

    def trim(self, time):
        if not self.resolution:
            self.sample(time)
        return self.resolution["packet"].trim(time)

    def as_dict(self):
        return {
            **self.original().as_dict(),
            "experimental_mode": "prediction_free_progress_alignment",
            "alignment": self.resolution.get("record"),
            "original_solution_preserved": True,
        }


class CurrentState:
    """Current solve-start state and applied input only; no future feedback preview."""

    def predict(self, state, time, duration, buffer, tracker, *, committed_prefix=None):
        if duration != 0 or committed_prefix is not None:
            raise ValueError("Prediction-free preparation must use the solve-start origin")
        return state_vector(state).copy(), tracker.previous.copy()


class PredictionFreePlanner(TrajectoryPlanner):
    def __init__(self, controller, track, authority, *, optimizer_observer=None):
        super().__init__(controller, track, optimizer_observer=optimizer_observer)
        self.predictor = CurrentState()
        self.authority, self.alignments = authority, []

    def prepare(self, plan_id, state, time, estimate, buffer, tracker, *, startup=False):
        if not np.array_equal(state, self.authority.at(time)):
            raise ValueError("Solve-start state disagrees with the latest authoritative estimate")
        packet, event = super().prepare(plan_id, state, time, 0.0, buffer, tracker, startup=startup)
        event.update(
            prediction_mode="current_state_no_forward_prediction",
            estimated_delay=estimate,
            predicted_completion_time=time + estimate,
            solve_state_timestamp=time,
            state_drift_is_not_prediction_error=True,
        )
        if packet is not None and not startup:
            values = {f.name: getattr(packet, f.name) for f in fields(TrajectoryPacket)}
            values["intended_handoff_time"] = time + estimate
            packet = EligiblePacket(
                **values, authority=self.authority, alignment_records=self.alignments
            )
        return packet, event
