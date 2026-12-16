"""Native latch wire and steering envelope shared by the Control and ROS consumers."""

import json
from dataclasses import dataclass
from math import isfinite

NS = 1_000_000_000
LATCH_SCHEMA = "apex.embedded.native-latch/1"


def stamp_ns(header):
    seconds, nanos = header.stamp.sec, header.stamp.nanosec
    if type(seconds) is not int or type(nanos) is not int or seconds < 0 or not 0 <= nanos < NS:
        raise ValueError("invalid original ROS timestamp")
    return seconds * NS + nanos


def window(stamp, now, until):
    return (
        type(stamp) is int and type(now) is int and type(until) is int and 0 <= stamp <= now < until
    )


@dataclass(frozen=True)
class NativeLatch:
    producer: str
    epoch: str
    sequence: int
    stamp_ns: int
    valid_until_ns: int
    clock: str
    source: str
    selection_stamp_ns: int | None
    delta_rad: float
    a_cmd_mps2: float

    @property
    def identity(self):
        return self.producer, self.epoch, self.sequence, self.stamp_ns

    @property
    def native(self):
        return self.delta_rad, self.a_cmd_mps2


def decode_native_latch(data):
    wire = json.loads(data)
    if wire.pop("schema") != LATCH_SCHEMA or wire.pop("confirmed_latched") is not True:
        raise ValueError("report is not an exact confirmed native latch")
    return NativeLatch(**wire)


def valid_latch(report, now_ns, producer, clock):
    return (
        report.producer == producer
        and report.clock == clock
        and bool(report.epoch)
        and type(report.sequence) is int
        and report.sequence >= 0
        and report.source in ("NOMINAL", "BACKUP", "SUPERVISOR", "EXTERNAL")
        and (
            report.selection_stamp_ns is None
            or (
                type(report.selection_stamp_ns) is int
                and 0 <= report.selection_stamp_ns <= report.stamp_ns
            )
        )
        and window(report.stamp_ns, now_ns, report.valid_until_ns)
        and all(not isinstance(value, bool) and isfinite(value) for value in report.native)
    )


class LatchAnchor:
    """Latest confirmed event for steering. Full contiguous history stays with Control."""

    def __init__(self, producer, clock, profile):
        if not producer or not clock:
            raise ValueError("explicit native latch source and clock required")
        self.producer, self.clock, self.profile = producer, clock, profile
        self.report = None
        self.last = None

    def receive(self, data, now_ns):
        try:
            report = decode_native_latch(data)
            prior = self.last
            if prior and report.stamp_ns <= prior.stamp_ns:
                return False
            if (
                not valid_latch(report, now_ns, self.producer, self.clock)
                or (abs(report.delta_rad) > self.profile.steering_limit)
                or (prior and prior.epoch == report.epoch and report.sequence <= prior.sequence)
            ):
                raise ValueError("invalid native latch")
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            self.report = None
            return False
        self.report = self.last = report
        return True

    def current(self, now_ns):
        r = self.report
        if r is not None and window(r.stamp_ns, now_ns, r.valid_until_ns):
            return r
        return None


def steering_window(anchor, now_ns, profile):
    """Proposal compatibility at a known time. Embedded must recheck at application."""
    if anchor is None or not window(anchor.stamp_ns, now_ns, anchor.valid_until_ns):
        return None
    step = (now_ns - anchor.stamp_ns) / NS * profile.steering_rate
    return (
        max(-profile.steering_limit, anchor.delta_rad - step),
        min(profile.steering_limit, anchor.delta_rad + step),
    )
