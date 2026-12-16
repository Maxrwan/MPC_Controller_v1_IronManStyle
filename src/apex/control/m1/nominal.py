"""Nominal dense sampling, immutable commitments and committed steering preview."""

from dataclasses import dataclass, fields, replace
from math import floor

import numpy as np

from apex.control.trajectory.packet import TrajectoryPacket
from apex.coordinates.angles import wrap_angle


def check(ok, identifier, subsystem, expected, observed, operation):
    if not ok:
        raise ValueError(f"{identifier}: {operation}: expected {expected!r}, got {observed!r}")


TOL = 1e-10
STITCH_TOL = 1e-6


@dataclass(frozen=True)
class DensePacket(TrajectoryPacket):
    step: object = None
    max_step: float = 0.025
    maximum_speed: float = 6.0

    def __post_init__(self):
        super().__post_init__()
        for name in (
            "timestamps",
            "states",
            "controls",
            "source_sampled_state",
            "predicted_handoff_state",
            "gain_times",
            "gains",
            "curvatures",
        ):
            original = getattr(self, name)
            value = np.frombuffer(original.tobytes(), dtype=original.dtype).reshape(original.shape)
            object.__setattr__(self, name, value)

    def sample(self, time):
        _, command, gain = super().sample(time)
        i = min(
            int(np.searchsorted(self.timestamps, time + TOL, side="right")) - 1,
            len(self.controls) - 1,
        )
        if time >= self.timestamps[-1] - TOL:
            return self.states[-1].copy(), command, gain
        if time <= self.timestamps[i] + TOL:
            return self.states[i].copy(), command, gain
        # Same stage model, constant preview curvature and RK4 step ceiling as
        # the shooting interval. Exact nodes retain admitted original bytes.
        x = self.states[i].copy()
        interval = time - self.timestamps[i]
        while interval > TOL:
            h = min(interval, self.max_step)
            x, stage_domain = self.step(x, command, self.curvatures[i], h)
            x = np.asarray(x).ravel()
            domain = np.asarray(stage_domain)
            check(
                np.isfinite(x).all()
                and np.isfinite(domain).all()
                and domain[0].min() >= 0.5 - STITCH_TOL
                and domain[0].max() <= self.maximum_speed + STITCH_TOL
                and domain[1].min() >= 0.01 - STITCH_TOL,
                "AC-ASAP-INTERPOLANT-01",
                "RK4 nominal interpolation",
                "finite V2 domain at interpolant substeps",
                domain.tolist(),
                "sample nominal state inside shooting interval",
            )
            interval -= h
        return x, command, gain


def dense(packet, step, max_step, maximum_speed):
    payload = {f.name: getattr(packet, f.name) for f in fields(TrajectoryPacket)}
    return DensePacket(**payload, step=step, max_step=max_step, maximum_speed=maximum_speed)


@dataclass(frozen=True)
class Timeline:
    packets: tuple[TrajectoryPacket, ...]

    def at(self, time, *, left=False):
        admissible = [
            p
            for p in self.packets
            if (p.timestamps[0] < time - TOL if left else p.timestamps[0] <= time + TOL)
        ]
        packet = admissible[-1] if admissible else None
        check(
            packet is not None and time <= packet.horizon_end_time + TOL,
            "AC-ASAP-COVERAGE-01",
            "nominal authority",
            {"anchor_s": time, "left": left, "coverage": "committed valid packet"},
            [[p.plan_id, p.timestamps[0], p.horizon_end_time] for p in admissible],
            "sample future reference",
        )
        return packet

    def prune(self, activated):
        # The original prefix is already retained in the execution journal.
        return replace(self, packets=tuple(p for p in self.packets if p.plan_id >= activated))

    def anchor(self, time):
        at = self.at(time)
        old = self.at(time, left=True)
        x = at.sample(time)[0]
        i = int(
            np.clip(
                np.searchsorted(old.timestamps, time - TOL, side="left") - 1,
                0,
                len(old.controls) - 1,
            )
        )
        return x, old.controls[i].copy(), at.plan_id

    def commit(self, packet, ready, nominal_state, stitch, minimum_reserve=0.05):
        old = self.packets[-1]
        check(
            ready <= stitch + TOL and abs(packet.timestamps[0] - stitch) <= TOL,
            "AC-ASAP-LATE-01",
            "future stitch commitment",
            {"not_later_than_s": stitch, "packet_start_s": stitch},
            {"ready_s": ready, "start_s": packet.timestamps[0]},
            "commit future reference",
        )
        reserve = packet.horizon_end_time - stitch
        self.at(stitch, left=True)
        check(
            stitch > old.timestamps[0] + TOL
            and packet.plan_id > old.plan_id
            and packet.valid
            and reserve >= minimum_reserve,
            "AC-ASAP-VALIDITY-01",
            "future stitch commitment",
            {
                "valid": True,
                "min_plan_id": old.plan_id + 1,
                "min_remaining_s": minimum_reserve,
            },
            {"valid": packet.valid, "plan_id": packet.plan_id, "remaining_s": reserve},
            "commit future reference",
        )
        change = packet.states[0] - nominal_state
        change[3] = wrap_angle(change[3])
        check(
            np.max(np.abs(change)) <= STITCH_TOL,
            "AC-ASAP-STATE-01",
            "nominal stitching",
            STITCH_TOL,
            change.tolist(),
            "commit future reference",
        )
        return replace(self, packets=self.packets + (packet,))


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


def preview_limit(timeline, time, previous, desired, tracker, delay, lookahead):
    """Project onto commands from which upcoming nominal holds can be reached.

    Use only committed knots, including any committed suffix awaiting activation.
    Target the midpoint of each upcoming hold, rounded down to an application
    tick. If targets conflict, prioritize the earliest one. Physical limits
    always have precedence.
    """
    dt = tracker.config.dt
    step = dt * tracker.config.steering_rate
    lower = max(tracker.lower[0], previous - step)
    upper = min(tracker.upper[0], previous + step)
    application = time + delay
    for i, packet in enumerate(timeline.packets):
        cut = (
            timeline.packets[i + 1].timestamps[0]
            if i + 1 < len(timeline.packets)
            else packet.horizon_end_time
        )
        for j, start in enumerate(packet.timestamps[:-1]):
            if start <= time + TOL:
                continue
            if start >= cut - TOL or start > application + lookahead:
                break
            target = packet.controls[j, 0]
            midpoint = (start + min(cut, packet.timestamps[j + 1])) / 2
            reach = step * max(0, floor((midpoint - application + TOL) / dt))
            if lower > target + reach:
                return lower
            if upper < target - reach:
                return upper
            lower = max(lower, target - reach)
            upper = min(upper, target + reach)
    return min(upper, max(lower, desired))
