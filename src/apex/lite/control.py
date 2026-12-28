"""Synchronous steering and native longitudinal commands in SI units."""

import csv
import io
import struct
from bisect import bisect_right
from dataclasses import dataclass
from math import atan, cos, hypot, isfinite, sin

PERIOD_S = 0.01


def clip(value, low, high):
    return min(max(value, low), high)


def wire_float(value, low, high):
    """Round to binary32 inside the admissible interval."""
    raw = struct.pack("<f", clip(value, low, high))
    rounded = struct.unpack("<f", raw)[0]
    if rounded < low or rounded > high:
        bits = struct.unpack("<I", raw)[0]
        increasing = rounded < low
        bits += 1 if increasing != bool(bits >> 31) else -1
        rounded = struct.unpack("<f", struct.pack("<I", bits))[0]
    if not low <= rounded <= high:
        raise ValueError("no representable command in configured envelope")
    return rounded


@dataclass(frozen=True)
class Command:
    delta: float
    a_cmd: float


@dataclass(frozen=True)
class Limits:
    steering_rad: float
    steering_rate_radps: float
    min_a_cmd_mps2: float
    max_a_cmd_mps2: float

    def __post_init__(self):
        if not all(type(v) in (int, float) for v in vars(self).values()):
            raise ValueError("limits must be numeric SI values")
        if not (
            0 < self.steering_rad <= 0.3316
            and isfinite(self.steering_rate_radps)
            and self.steering_rate_radps > 0
            and -3 <= self.min_a_cmd_mps2 < 0 < self.max_a_cmd_mps2 <= 3
        ):
            raise ValueError("invalid Lite limits or limits outside ESP bridge bounds")

    def apply(self, request, previous, dt):
        if not all(map(isfinite, (request.delta, request.a_cmd, previous, dt))) or dt <= 0:
            raise ValueError("invalid command or slew anchor")
        if abs(previous) > self.steering_rad:
            raise ValueError("steering anchor outside configured envelope")
        travel = self.steering_rate_radps * min(dt, PERIOD_S)
        low = max(-self.steering_rad, previous - travel)
        high = min(self.steering_rad, previous + travel)
        return Command(
            wire_float(request.delta, low, high),
            wire_float(request.a_cmd, self.min_a_cmd_mps2, self.max_a_cmd_mps2),
        )


@dataclass(frozen=True)
class State:
    x: float
    y: float
    psi: float
    s: float
    vx: float
    vy: float
    r: float


@dataclass(frozen=True)
class Tuning:
    wheelbase_m: float
    cg_to_rear_m: float
    lookahead_m: float
    kp_per_s: float
    speed_mps: float
    startup_a_cmd_mps2: float
    startup_speed_mps: float
    startup_timeout_s: float
    alignment_rad: float

    def __post_init__(self):
        if not all(type(v) in (int, float) and isfinite(v) and v > 0 for v in vars(self).values()):
            raise ValueError("Lite tuning must contain positive finite SI values")
        if self.cg_to_rear_m >= self.wheelbase_m or self.startup_speed_mps > self.speed_mps:
            raise ValueError("invalid Lite geometry or startup speed")


class Path:
    """Task 007A world-coordinate columns with centreline progress as the lookup key."""

    def __init__(self, rows, rear_offset, closed):
        rows = tuple(rows)
        if len(rows) < 2 or not all(isfinite(v) for row in rows for v in row):
            raise ValueError("path needs at least two finite reference rows")
        self.s = tuple(row[0] for row in rows)
        self.xy = tuple(
            (x - rear_offset * cos(yaw), y - rear_offset * sin(yaw))
            for _, x, y, yaw in rows
        )
        if self.s[0] < 0 or any(b <= a for a, b in zip(self.s, self.s[1:])):
            raise ValueError("reference progress must increase")
        if closed and (self.s[0] != 0 or hypot(
            self.xy[-1][0] - self.xy[0][0], self.xy[-1][1] - self.xy[0][1],
        ) > 1e-4):
            raise ValueError("closed path requires zero origin and the repeated seam endpoint")
        distance = [0.0]
        for (x0, y0), (x1, y1) in zip(self.xy, self.xy[1:]):
            length = hypot(x1 - x0, y1 - y0)
            if length <= 1e-9:
                raise ValueError("reference contains a zero-length segment")
            distance.append(distance[-1] + length)
        self.distance = tuple(distance)
        self.closed = closed

    @classmethod
    def from_csv(cls, contents, rear_offset, closed):
        fields = ("s_track_m", "x_ref_m", "y_ref_m", "psi_ref_rad")
        rows = csv.DictReader(io.StringIO(contents, newline=""))
        if not set(fields).issubset(rows.fieldnames or []):
            raise ValueError("reference CSV is missing Task 007A world-coordinate columns")
        return cls((tuple(float(row[key]) for key in fields) for row in rows), rear_offset, closed)

    @staticmethod
    def segment(nodes, value):
        i = min(bisect_right(nodes, value) - 1, len(nodes) - 2)
        return i, (value - nodes[i]) / (nodes[i + 1] - nodes[i])

    def target(self, progress, lookahead):
        s = progress % self.s[-1] if self.closed else clip(progress, self.s[0], self.s[-1])
        i, fraction = self.segment(self.s, s)
        distance = self.distance[i] + fraction * (self.distance[i + 1] - self.distance[i])
        distance += lookahead
        distance = (distance % self.distance[-1] if self.closed
                    else min(distance, self.distance[-1]))
        i, fraction = self.segment(self.distance, distance)
        a, b = self.xy[i:i + 2]
        return tuple(v + fraction * (w - v) for v, w in zip(a, b))


class Finished(Exception):
    """An explicit command-source termination reason."""


class PurePursuit:
    def __init__(self, tuning, path, limits):
        if not 0 < tuning.startup_a_cmd_mps2 <= limits.max_a_cmd_mps2:
            raise ValueError("startup force request outside configured limits")
        if tuning.alignment_rad >= limits.steering_rad:
            raise ValueError("startup alignment tolerance must be below steering limit")
        if path.closed and tuning.lookahead_m >= path.distance[-1] / 2:
            raise ValueError("lookahead must be below half of the closed reference length")
        self.tuning, self.path, self.limits = tuning, path, limits
        self.start_s = None
        self.phase = "alignment"

    def steering(self, state):
        p = self.tuning
        tx, ty = self.path.target(state.s, p.lookahead_m)
        c, s = cos(state.psi), sin(state.psi)
        dx, dy = tx - state.x + p.cg_to_rear_m * c, ty - state.y + p.cg_to_rear_m * s
        d2 = dx * dx + dy * dy
        if d2 <= 1e-12:
            raise Finished("lookahead_target_coincident")
        if c * dx + s * dy <= 0:
            raise Finished("lookahead_target_not_forward")
        # sin(alpha) = body-y offset divided by actual target distance.
        return atan(2 * p.wheelbase_m * (-s * dx + c * dy) / d2)

    def request(self, elapsed, state, latch):
        p = self.tuning
        if self.start_s is None:
            if not self.path.closed and not self.path.s[0] <= state.s < self.path.s[-1]:
                raise Finished("initial_progress_outside_reference")
            self.start_s = state.s
        end = self.start_s + self.path.s[-1] if self.path.closed else self.path.s[-1]
        if state.s >= end:
            raise Finished("reference_complete")
        steering = self.steering(state)
        if self.phase != "tracking" and elapsed >= p.startup_timeout_s:
            raise Finished("startup_timeout")
        if self.phase == "alignment":
            target = clip(steering, -self.limits.steering_rad, self.limits.steering_rad)
            if abs(latch.delta_rad - target) > p.alignment_rad:
                return Command(steering, 0.0)
            self.phase = "launch"
        if self.phase == "launch":
            if state.vx < p.startup_speed_mps:
                return Command(steering, p.startup_a_cmd_mps2)
            self.phase = "tracking"
        return Command(steering, p.kp_per_s * (p.speed_mps - state.vx) - state.r * state.vy)
