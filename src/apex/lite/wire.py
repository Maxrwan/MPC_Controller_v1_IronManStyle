"""Validate original Perception and Embedded observations without incumbent dependencies."""

import json
from dataclasses import dataclass
from math import isfinite

from apex.supervision.native import decode_native_latch, stamp_ns, valid_latch, window

from .control import State

SCHEMA = "apex-state-estimate/1.2"
STATE_FIELDS = ("x_m", "y_m", "psi_rad", "s_abs_m", "vx_mps", "vy_mps", "r_radps")
OBSERVATIONS = (
    "e_y_m", "e_psi_rad", "s_track_m", "lap", "ax_mps2", "ay_mps2",
    "std_xy_m", "std_psi_rad", "std_vx_mps", "std_vy_mps", "std_r_radps",
    "std_e_y_m", "std_e_psi_rad",
)
# Critical transport/estimate faults and event flags, according to StateEstimate.msg.
REJECT_FLAGS = 2 | 4 | 64 | 128 | 256 | 512 | 1024 | 2048 | 4096 | 8192 | 16384


@dataclass(frozen=True)
class Estimate:
    state: State
    stamp: int
    until: int
    sequence: int
    row: dict


def estimate(msg, now, identity):
    stamp = stamp_ns(msg.header)
    until = stamp + msg.valid_for_ms * 1_000_000
    values = tuple(getattr(msg, field) for field in STATE_FIELDS)
    track = (msg.track_id, msg.track_hash, msg.header.frame_id)
    if not (
        msg.schema_version == SCHEMA
        and track == identity
        and stamp > 0
        and stamp // 1_000 == msg.stamp_us <= msg.publish_us <= now // 1_000
        and 0 < msg.valid_for_ms <= 50
        and window(stamp, now, until)
        and 0 <= msg.sequence_id < 2**32
        and msg.mode == 1
        and 0 <= msg.flags < 32768
        and not msg.flags & REJECT_FLAGS
        and all(map(isfinite, values))
    ):
        raise ValueError("invalid Perception schema, identity, freshness, health or state")
    row = {field: getattr(msg, field) for field in (
        *STATE_FIELDS, *OBSERVATIONS, "schema_version", "stamp_us", "publish_us", "sequence_id",
        "mode", "flags", "valid_for_ms", "track_id", "track_hash",
    )}
    row.update(stamp_ns=stamp, frame=track[2])
    return Estimate(State(*values), stamp, until, msg.sequence_id, row)


def actuator(data, now, producer, digest):
    row = json.loads(data)
    stamp, until = row["stamp_ns"], row["valid_until_ns"]
    if not (
        row["schema"] == "apex.embedded.actuator-status/1"
        and row["producer"] == producer and row["clock"] == "ros"
        and row["profile_sha256"] == digest
        and 0 < stamp and window(stamp, now, until)
        and until - stamp <= 150_000_000
        and all(type(row[key]) is bool for key in ("ready", "estop_clear", "expiry_ready"))
    ):
        raise ValueError("invalid ESP actuator status")
    return row


def latch(data, now, producer):
    report = decode_native_latch(data)
    if not (
        valid_latch(report, now, producer, "ros") and report.stamp_ns > 0
        and report.valid_until_ns - report.stamp_ns <= 80_000_000
    ):
        raise ValueError("invalid ESP native latch")
    return report


def drive_message(msg, command, now, frame):
    msg.header.stamp.sec, msg.header.stamp.nanosec = divmod(now, 1_000_000_000)
    msg.header.frame_id = frame
    msg.drive.steering_angle = command.delta
    msg.drive.acceleration = command.a_cmd
    return msg
