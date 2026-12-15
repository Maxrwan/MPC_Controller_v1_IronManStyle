"""Validate external evidence and expose only incumbent-authorized nominal output."""

from collections import deque
from dataclasses import dataclass, replace
from math import isfinite

from apex.preintegration.validation import command
from apex.state import STATE_UNITS, state_vector

from .diagnostics import Health, Observation, Quantity

NS = 1_000_000_000
ESTIMATE_SCHEMA = "apex-state-estimate/1.1"
LATCH_SCHEMA = "apex.embedded.native-latch/1"
MODE_OK, MODE_DEGRADED = 1, 2
FLAG_OFF_TRACK = 64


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
class Estimate:
    sequence: int
    stamp_ns: int
    valid_until_ns: int
    publish_us: int
    state: tuple
    mode: int
    flags: int
    track_id: str
    track_hash: str
    frame: str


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


@dataclass(frozen=True)
class Authority:
    plan_id: int
    start_ns: int
    expires_ns: int
    valid: bool


@dataclass(frozen=True)
class Proposal:
    stamp_ns: int
    valid_until_ns: int
    plan_id: int
    estimate_key: tuple[int, int]
    history_start_ns: int
    latch_identity: tuple
    command: tuple[float, float]


@dataclass(frozen=True)
class Publication:
    health: Health
    proposal: Proposal | None


class ControlAdapter:
    """Boundary only. The incumbent runtime supplies authority, proposal and readiness."""

    def __init__(
        self,
        *,
        controller,
        session,
        clock,
        track_id,
        track_hash,
        frame,
        latch_producer,
        minimum_speed,
        bounds,
        history_capacity,
        telemetry=None,
    ):
        if not all((controller, session, clock, track_id, track_hash, frame, latch_producer)):
            raise ValueError("explicit Control, feedback and actuator identities required")
        if type(history_capacity) is not int or history_capacity < 1:
            raise ValueError("positive applied history capacity required")
        self.controller, self.session, self.clock = controller, session, clock
        self.track = track_id, track_hash, frame
        self.latch_producer = latch_producer
        self.minimum_speed, self.bounds = minimum_speed, bounds
        self.telemetry = telemetry
        self._estimate = None
        self._estimate_stamp = -1
        self._latched = deque(maxlen=history_capacity)
        self._last_latch_stamp = -1
        self._feedback_reason = "FEEDBACK_MISSING"
        self._history_reason = "NATIVE_HISTORY_MISSING"
        self._status_seq = 0
        self._last_command_stamp = -1
        self._latest = None
        self._sent_sequence = 0

    def observe_estimate(self, msg, now_ns):
        try:
            timestamp = stamp_ns(msg.header)
            if timestamp <= self._estimate_stamp:
                return False
            if timestamp > now_ns:
                raise ValueError("future estimator message")
            self._estimate_stamp = timestamp
            track = msg.track_id, msg.track_hash, msg.header.frame_id
            if track != self.track:
                self._feedback_reason = "FEEDBACK_TRACK_FRAME_MISMATCH"
                self._estimate = None
                return False
            sequence, mode, flags = msg.sequence_id, msg.mode, msg.flags
            until = timestamp + msg.valid_for_ms * 1_000_000
            if (
                msg.schema_version != ESTIMATE_SCHEMA
                or msg.stamp_us != timestamp // 1_000
                or not msg.stamp_us <= msg.publish_us <= now_ns // 1_000
                or type(sequence) is not int
                or sequence < 0
                or type(mode) is not int
                or not 0 <= mode <= 3
                or type(flags) is not int
                or not 0 <= flags <= 65535
                or not window(timestamp, now_ns, until)
            ):
                raise ValueError("invalid estimator provenance")
            state = tuple(
                float(x)
                for x in state_vector(
                    (
                        msg.vx_mps,
                        msg.vy_mps,
                        msg.r_radps,
                        msg.e_psi_rad,
                        msg.s_abs_m,
                        msg.e_y_m,
                    )
                )
            )
        except (AttributeError, OverflowError, TypeError, ValueError):
            self._feedback_reason = "FEEDBACK_INVALID"
            self._estimate = None
            return False
        self._estimate = Estimate(
            sequence,
            timestamp,
            until,
            msg.publish_us,
            state,
            mode,
            flags,
            *track,
        )
        self._feedback_reason = "FEEDBACK_UNHEALTHY"
        if self.telemetry is not None:
            self.observe(
                "state_estimate",
                "/state_estimate",
                timestamp,
                (
                    Quantity("state", state, STATE_UNITS, "estimated"),
                    Quantity("mode", mode, "enum", "reported"),
                    Quantity("flags", flags, "bitmask", "reported"),
                    Quantity("valid_until", until, "ns", "reported"),
                    Quantity("publish_us", msg.publish_us, "us", "reported"),
                ),
            )
        return self.feedback_at(now_ns) is not None

    def feedback_at(self, now_ns):
        e = self._estimate
        if (
            e is not None
            and window(e.stamp_ns, now_ns, e.valid_until_ns)
            and e.mode in (MODE_OK, MODE_DEGRADED)
            and not e.flags & FLAG_OFF_TRACK
        ):
            return e
        return None

    def observe_latch(self, report, now_ns):
        """Process the trusted Embedded native-latch stream, including Backup applications."""
        try:
            if report.stamp_ns <= self._last_latch_stamp:
                return False
            if (
                report.producer != self.latch_producer
                or report.clock != self.clock
                or not report.epoch
                or type(report.sequence) is not int
                or report.sequence < 0
                or report.source not in ("NOMINAL", "BACKUP", "SUPERVISOR", "EXTERNAL")
                or (
                    report.selection_stamp_ns is not None
                    and (
                        type(report.selection_stamp_ns) is not int
                        or not 0 <= report.selection_stamp_ns <= report.stamp_ns
                    )
                )
                or not window(report.stamp_ns, now_ns, report.valid_until_ns)
            ):
                raise ValueError("unconfirmed native history")
            # Preserve the actual numeric pair without coercing wire strings or booleans.
            if not all(not isinstance(value, bool) and isfinite(value) for value in report.native):
                raise ValueError("nonfinite native input")
        except (AttributeError, OverflowError, TypeError, ValueError):
            self.invalidate_latch()
            return False
        self._last_latch_stamp = report.stamp_ns
        if self._latched:
            prior = self._latched[-1]
            if report.epoch == prior.epoch and report.sequence <= prior.sequence:
                self.invalidate_latch()
                return False
            if (
                report.epoch != prior.epoch
                or report.sequence != prior.sequence + 1
                or report.stamp_ns > prior.valid_until_ns
            ):
                self._latched.clear()
        self._latched.append(report)
        self._history_reason = "NATIVE_HISTORY_GAP_OR_EXPIRED"
        if self.telemetry is not None:
            self.observe(
                "native_latch",
                report.producer,
                report.stamp_ns,
                (
                    Quantity("native_input", report.native, ("rad", "m/s^2"), "confirmed_latched"),
                    Quantity("selected_source", report.source, "enum", "reported"),
                    Quantity("selection_stamp", report.selection_stamp_ns, "ns", "reported"),
                    Quantity("latch_identity", report.identity, "identity", "reported"),
                ),
            )
        return True

    def invalidate_latch(self):
        self._latched.clear()
        self._history_reason = "NATIVE_HISTORY_UNCONFIRMED"

    def history_for(self, start_ns, now_ns):
        """Return the incumbent's required complete interval, anchored in a confirmed hold."""
        if (
            type(start_ns) is not int
            or not 0 <= start_ns <= now_ns
            or not self._latched
            or not window(self._latched[-1].stamp_ns, now_ns, self._latched[-1].valid_until_ns)
        ):
            return ()
        anchor = next((r for r in reversed(self._latched) if r.stamp_ns <= start_ns), None)
        return tuple(r for r in self._latched if r.stamp_ns >= anchor.stamp_ns) if anchor else ()

    def publication(
        self,
        now_ns,
        authority,
        proposal,
        *,
        incumbent_ready,
        preparation,
        handoff,
        reasons=(),
    ):
        e = self.feedback_at(now_ns)
        remaining = max(0, authority.expires_ns - now_ns) / NS if authority is not None else None
        reasons = list(reasons)
        usable_authority = (
            authority is not None
            and authority.valid
            and window(
                authority.start_ns,
                now_ns,
                authority.expires_ns,
            )
        )
        if not usable_authority:
            reasons.append("AUTHORITY_EXPIRED" if remaining == 0 else "AUTHORITY_UNAVAILABLE")
        if e is None:
            reasons.append(
                "FEEDBACK_EXPIRED"
                if self._estimate and now_ns >= self._estimate.valid_until_ns
                else self._feedback_reason
            )
        elif e.state[0] < self.minimum_speed:
            reasons.append("BELOW_VALID_SPEED")

        history = (
            self.history_for(proposal.history_start_ns, now_ns) if proposal is not None else ()
        )
        if not history:
            reasons.append(self._history_reason)
        elif proposal.latch_identity != history[-1].identity:
            reasons.append("NATIVE_HISTORY_MISMATCH")
        else:
            try:
                command(history[-1].native, *self.bounds)
            except (TypeError, ValueError):
                reasons.append("NATIVE_INPUT_OUTSIDE_INCUMBENT_DOMAIN")

        if proposal is None:
            reasons.append("NO_ELIGIBLE_PROPOSAL")
        else:
            if (
                not window(proposal.stamp_ns, now_ns, proposal.valid_until_ns)
                or proposal.stamp_ns <= self._last_command_stamp
                or not usable_authority
                or proposal.plan_id != authority.plan_id
                or e is None
                or proposal.estimate_key != (e.sequence, e.stamp_ns)
                or (e is not None and proposal.stamp_ns < e.stamp_ns)
                or (history and proposal.stamp_ns < history[-1].stamp_ns)
            ):
                reasons.append("PROPOSAL_PROVENANCE")
            try:
                command(proposal.command, *self.bounds)
            except (TypeError, ValueError):
                reasons.append("COMMAND_INVALID")

        self._status_seq += 1
        eligible = not reasons
        until, command_stamp, frame = now_ns, None, None
        if eligible:
            until = min(
                proposal.valid_until_ns,
                e.valid_until_ns,
                history[-1].valid_until_ns,
                authority.expires_ns,
            )
            self._last_command_stamp = command_stamp = proposal.stamp_ns
            frame = e.frame
        health = Health(
            self.controller,
            self.session,
            self._status_seq,
            now_ns,
            until,
            "VALID" if eligible else "INHIBITED",
            eligible and incumbent_ready is True and e.mode == MODE_OK,
            tuple(dict.fromkeys(reasons)),
            authority.plan_id if authority else None,
            remaining,
            preparation,
            handoff,
            e is not None,
            bool(history and not any(x.startswith("NATIVE_") for x in reasons)),
            command_stamp,
            frame,
        )
        if eligible and self.telemetry is not None:
            self.observe(
                "proposed_command",
                "/drive_proposed",
                proposal.stamp_ns,
                (
                    Quantity("native_input", proposal.command, ("rad", "m/s^2"), "proposed"),
                    Quantity("valid_until", until, "ns", "incumbent_validity"),
                    Quantity("estimate_identity", proposal.estimate_key, "identity", "estimated"),
                    Quantity(
                        "used_latch_identity",
                        proposal.latch_identity,
                        "identity",
                        "confirmed_latched",
                    ),
                ),
                plan_id=proposal.plan_id,
            )
        self._latest = Publication(health, proposal if eligible else None)
        return self._latest

    def take_publication(self, publication, now_ns):
        """Consume only the current local output, rechecking its data at transport release."""
        health, proposal = publication.health, publication.proposal
        if publication is not self._latest or health.sequence <= self._sent_sequence:
            return None
        self._sent_sequence = health.sequence
        if proposal is None:
            return publication
        estimate = self.feedback_at(now_ns)
        latest = self._latched[-1] if self._latched else None
        if (
            window(health.stamp_ns, now_ns, health.valid_until_ns)
            and estimate is not None
            and (estimate.sequence, estimate.stamp_ns) == proposal.estimate_key
            and latest is not None
            and latest.identity == proposal.latch_identity
        ):
            return publication
        return Publication(
            replace(
                health,
                stamp_ns=now_ns,
                valid_until_ns=now_ns,
                eligibility="INHIBITED",
                nominal_ready=False,
                reasons=("PUBLICATION_OUTDATED",),
                feedback_valid=estimate is not None,
                applied_history_valid=False,
                command_stamp_ns=None,
                command_frame=None,
            ),
            None,
        )

    def observe(self, kind, source, when_ns, quantities, *, plan_id=None):
        """Optional producer hook. Quantity meaning distinguishes select/translate/observe/latch."""
        if self.telemetry is not None:
            return self.telemetry.offer(
                Observation(
                    kind,
                    source,
                    self.session,
                    self.clock,
                    when_ns,
                    "ns",
                    plan_id,
                    tuple(quantities),
                )
            )
        return False
