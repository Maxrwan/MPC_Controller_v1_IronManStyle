"""A completion-triggered queue of immutable nominal reference prefixes."""

from dataclasses import dataclass, fields, replace

import numpy as np

from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.prediction import ActuationPredictor
from apex.coordinates.angles import wrap_angle

from .persistent import check

TOL = 1e-10
STITCH_TOL = 1e-6


def dense_step(model, track):
    return ActuationPredictor(model, track).step


@dataclass(frozen=True)
class DensePacket(TrajectoryPacket):
    step: object = None
    max_step: float = 0.025
    maximum_speed: float = 6.0

    def as_dict(self):
        data = super().as_dict()
        data.pop("step")
        return data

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


class NominalAtStitch:
    def __init__(self):
        self.timeline = None
        self.sampled = None

    def predict(self, state, time, duration, buffer, tracker):
        from time import perf_counter

        clock = perf_counter()
        anchor, previous, plan_id = self.timeline.anchor(time + duration)
        self.sampled = {
            "stitch_s": time + duration,
            "source_plan_id": plan_id,
            "nominal_state": anchor,
            "left_input": previous,
            "sampling_wall_s": perf_counter() - clock,
        }
        return anchor, previous


class DenseGains:
    def __init__(self, builder, step, max_step, maximum_speed):
        self.builder, self.step, self.max_step = builder, step, max_step
        self.maximum_speed = maximum_speed

    def compute(self, packet):
        return self.builder.compute(dense(packet, self.step, self.max_step, self.maximum_speed))
