"""Single-owner ASAP Preview event coordinator. Call through one serialized event loop."""

from dataclasses import dataclass, replace
from uuid import uuid4

import numpy as np

from apex.control.trajectory.prediction import RollingDelay
from apex.coordinates.angles import wrap_angle
from apex.supervision.adapter import MODE_OK, Authority, ControlAdapter, Proposal
from apex.supervision.diagnostics import Telemetry
from apex.supervision.native import NS, window

from . import profile
from .nominal import STITCH_TOL, Timeline, preceding_step, preview_limit
from .prepare import PreparationRequest


@dataclass(frozen=True)
class Selection:
    session: str
    original_stamp_ns: int
    selected_ns: int
    valid_until_ns: int
    driver: str
    frame: str
    controller: str
    state: str


@dataclass(frozen=True)
class ApplicationPermit:
    proposal: Proposal
    selection: Selection
    application_ns: int
    native: tuple


class ControlSession:
    """Own the accepted observations, seed, timeline, and all nominal eligibility."""

    def __init__(
        self,
        worker,
        tracker,
        eligibility,
        reference,
        *,
        track_id,
        track_hash,
        frame,
        clock,
        latch_producer,
        history_capacity,
        now_ns,
        telemetry=None,
    ):
        if telemetry is not None and type(telemetry) is not Telemetry:
            raise ValueError("Optional telemetry must use the bounded Control queue")
        self.worker, self._tracker, self._eligibility = worker, tracker, eligibility
        self._reference = reference
        self._transport = dict(
            controller=profile.PROFILE,
            clock=clock,
            track_id=track_id,
            track_hash=track_hash,
            frame=frame,
            latch_producer=latch_producer,
            history_capacity=history_capacity,
            minimum_speed=profile.MIN_SPEED,
            bounds=(profile.LOWER, profile.UPPER),
            telemetry=telemetry,
        )
        self._pending = None
        self._last_ns = -1
        self._last_estimate_stamp = -1
        self._last_latch_stamp = -1
        self._closed = False
        self._learning = None
        self.reset(now_ns)

    @property
    def reference(self):
        """The admitted nominal object. Advisory exporters cannot replace it."""
        return self._reference

    def advisory_channels(self, bases, geometry_capability):
        """Create the optional disabled channel boundary without changing nominal Control."""
        from .sirl import AdvisoryChannels

        if self._closed or self._learning is not None:
            raise RuntimeError("Advisory integration already created or session closed")
        self._learning = AdvisoryChannels(
            self.reference,
            self._reference_folder,
            bases,
            geometry_capability,
        )
        return self._learning

    @property
    def session_id(self):
        return self._io.session

    def _clock(self, now):
        if type(now) is not int or now < 0 or now < self._last_ns:
            self._offered = None
            self._selected = None
            raise ValueError("CONTROL_CLOCK_REGRESSION")
        self._last_ns = now

    def _seconds(self, ns):
        return (ns - self._origin_ns) / NS

    def reset(self, now):
        self._clock(now)
        if self._closed:
            raise RuntimeError("CONTROL_CLOSED")
        # A stale worker may finish, but its exact token must be drained before another release.
        self._io = ControlAdapter(session=uuid4().hex, **self._transport)
        self._origin_ns = now
        self._estate_seq = -1
        self._timeline = Timeline(())
        self._active = None
        self._seed = None
        self._delay = RollingDelay(profile.INITIAL_DELAY, profile.DELAY_WINDOW, profile.DELAY_CAP)
        self._next_id = 1
        self._queued = ()
        self._halted = False
        self._sample_key = None
        self._last_sample_slot = -1
        self._offered = None
        self._selected = None
        self._last_selection_ns = -1
        self._preparation, self._handoff = "RESET", "WAITING"
        if self._learning is not None:
            self._learning.reset()

    def close(self, now):
        if self._closed:
            self._clock(now)
            return
        self.reset(now)
        self._closed = True

    def observe_estimate(self, message, now):
        from apex.supervision.native import stamp_ns

        self._clock(now)
        if self._closed:
            return False
        try:
            original = stamp_ns(message.header)
            if original < self._origin_ns or original <= self._last_estimate_stamp:
                return False
            if type(message.sequence_id) is int and message.sequence_id <= self._estate_seq:
                return False
        except (AttributeError, ValueError, TypeError):
            pass  # The pinned adapter records malformed input as unavailable.
        accepted = self._io.observe_estimate(message, now)
        if accepted:
            self._estate_seq = message.sequence_id
            self._last_estimate_stamp = stamp_ns(message.header)
        return accepted

    def observe_latch(self, latch, now):
        self._clock(now)
        if self._closed:
            return False
        try:
            if latch.stamp_ns < self._origin_ns or latch.stamp_ns <= self._last_latch_stamp:
                return False
            self._eligibility.command(latch.native)
        except (AttributeError, TypeError, ValueError):
            self.invalidate_latch(now)
            return False
        accepted = self._io.observe_latch(latch, now)
        if accepted:
            self._last_latch_stamp = latch.stamp_ns
            self._offered = None
        return accepted

    def invalidate_estimate(self, now):
        self._clock(now)
        self._io.invalidate_estimate()
        self._offered = None

    def invalidate_latch(self, now):
        self._clock(now)
        self._io.invalidate_latch()
        self._offered = None

    def invalidate_selection(self, now):
        self._clock(now)
        self._selected = None
        self._offered = None

    def observe_selection(self, selection, now):
        self._clock(now)
        if not window(selection.selected_ns, now, selection.valid_until_ns):
            self._offered = None
            self._selected = None
            return False
        if selection.selected_ns < self._last_selection_ns:
            return False
        if selection.selected_ns == self._last_selection_ns and selection != self._selected:
            self._offered = None
            self._selected = None
            return False
        self._last_selection_ns = selection.selected_ns
        self._selected = selection
        if not self._matches_selection(selection):
            self._offered = None
            return False
        return True

    def _observations(self, now, start=None):
        estimate = self._io.feedback_at(now)
        if estimate is None:
            raise ValueError("FEEDBACK_UNAVAILABLE")
        self._eligibility.state(estimate.state)
        history = self._io.history_for(estimate.stamp_ns if start is None else start, now)
        if not history:
            raise ValueError("NATIVE_HISTORY_UNAVAILABLE")
        self._eligibility.command(history[-1].native)
        return estimate, history[-1]

    def _discard_suffix(self, reason):
        self._queued = ()
        self._timeline = Timeline((self._active,)) if self._active is not None else Timeline(())
        self._offered = None
        self._seed = None
        self._halted = True
        self._handoff = reason

    def _activate(self, now):
        if not self._queued or now < self._queued[0][0].stitch_ns:
            return
        request, packet = self._queued[0]
        if len(self._queued) > 1 and now >= self._queued[1][0].stitch_ns:
            self._discard_suffix("UNSERVICED_ACTIVATION_SEQUENCE")
            return
        try:
            if request.predecessor is not None and not self.active_available(now):
                raise ValueError("INCUMBENT_EXPIRED_BEFORE_ACTIVATION")
            estimate, _ = self._observations(now, request.history_start_ns)
            if estimate.mode != MODE_OK:
                raise ValueError("ACTIVATION_FEEDBACK_NOT_OK")
            t = self._seconds(now)
            if packet.horizon_end_time - t < profile.HANDOFF_RESERVE:
                raise ValueError("INSUFFICIENT_ACTIVATION_RESERVE")
            ref, u, _ = packet.sample(t)
            self._eligibility.state(ref)
            self._eligibility.command(u)
            error = np.asarray(estimate.state) - ref
            error[3] = wrap_angle(error[3])
            if np.any(np.abs(error) > profile.CONTINUITY):
                raise ValueError("ACTIVATION_STATE_MISMATCH")
        except ValueError as error:
            self._discard_suffix(str(error))
            return
        self._queued = self._queued[1:]
        self._active = packet
        self._timeline = self._timeline.prune(packet.plan_id)
        self._offered = None
        self._handoff = "ACTIVE"

    def native_available(self, now):
        estimate = self._io.feedback_at(now)
        return bool(self._io.history_for(estimate.stamp_ns if estimate else now, now))

    def active_available(self, now):
        return self._active is not None and (
            self._active.horizon_end_time - self._seconds(now) > 1e-10
        )

    def next_service_ns(self):
        """Next original activation/deadline instant or None. Worker wakeups are separate."""
        if self._closed:
            return None
        next_times = []
        if self._queued:
            next_times.append(self._queued[0][0].stitch_ns)
        if self._active is not None:
            expiry = self._origin_ns + round(self._active.horizon_end_time * NS)
            if expiry > self._last_ns:
                next_times.append(expiry)
        if (
            self._pending is not None
            and self._pending.epoch == self.session_id
            and not self._halted
        ):
            next_times.append(self._pending.stitch_ns + 1)
        return min(next_times, default=None)

    def service(self, now):
        """Process deadlines/handoffs and return at most one new dispatch token."""
        self._clock(now)
        if self._closed:
            return None
        if self._pending is not None and self._pending.epoch == self.session_id:
            if now > self._pending.stitch_ns and not self._halted:
                self._halted = True
                self._preparation = "PREPARATION_OVERDUE"
        self._activate(now)
        if self._halted or self._pending is not None:
            return None
        startup = not self._timeline.packets
        try:
            estimate, latch = self._observations(now)
            if estimate.mode != MODE_OK and startup:
                return None
            stitch = now + round(NS * (self._delay.estimate() + profile.MARGIN))
            if startup:
                history = self._io.history_for(estimate.stamp_ns, now)
                anchor = self.worker.startup_anchor(estimate, history, stitch)
                self._eligibility.state(anchor)
                bound = None
            else:
                t = self._seconds(stitch)
                prior = preceding_step(self._timeline, t, profile.NODE_PERIOD)
                anchor, previous, _ = self._timeline.anchor(t)
                if not np.array_equal(previous, prior.previous):
                    raise ValueError("STITCH_NOMINAL_INPUT_PROVENANCE")
                bound = profile.NOMINAL_RATE * prior.elapsed_s
                self._eligibility.state(anchor)
            token = PreparationRequest(
                self.session_id,
                self._next_id,
                self._origin_ns,
                now,
                stitch,
                (estimate.sequence, estimate.stamp_ns),
                tuple(estimate.state),
                tuple(anchor),
                tuple(latch.native if startup else prior.previous),
                estimate.stamp_ns,
                bound,
                None if startup else prior.packet_id,
                None if startup else prior.knot_s,
                self._seed,
            )
        except (ValueError, RuntimeError, ArithmeticError) as error:
            if not startup and self._io.feedback_at(now) is not None:
                # Missing feedback/history can recover within existing valid coverage.
                # Missing prospective nominal coverage terminates renewal in this epoch.
                if str(error) != "NATIVE_HISTORY_UNAVAILABLE":
                    self._halted = True
            self._preparation = str(error)
            return None
        self._pending = token
        self._next_id += 1
        self._preparation = "IN_FLIGHT"
        return token

    def complete(self, prepared, visible_ns, clock):
        """Accept only this session's in-flight result; dispatch next after atomic commit."""
        self._clock(visible_ns)
        request = prepared.request
        if self._pending is None or request is not self._pending:
            return None
        self._pending = None
        if request.epoch != self.session_id or self._closed or self._halted:
            return None
        if visible_ns < request.release_ns or visible_ns > request.stitch_ns:
            self._preparation = "PREPARATION_OVERDUE"
            self._halted = True
            return None
        try:
            packet = prepared.packet
            if packet is None:
                raise ValueError(prepared.reason or "PREPARATION_FAILED")
            if (
                not packet.valid
                or not len(packet.gains)
                or packet.plan_id != request.plan_id
                or type(prepared.warm_seed) is not bytes
                or len(prepared.warm_seed) != 88 * 8
            ):
                raise ValueError("PREPARATION_INVALID")
            start = self._seconds(request.stitch_ns)
            packet = replace(packet, actual_completion_time=self._seconds(visible_ns))
            if (
                abs(packet.timestamps[0] - start) > 1e-10
                or packet.horizon_end_time - start < profile.HANDOFF_RESERVE
            ):
                raise ValueError("PREPARATION_INVALID_COVERAGE")
            if self._timeline.packets:
                proposed = self._timeline.commit(
                    packet,
                    self._seconds(visible_ns),
                    request.anchor,
                    start,
                    profile.HANDOFF_RESERVE,
                )
            else:
                error = packet.states[0] - request.anchor
                error[3] = wrap_angle(error[3])
                if np.max(np.abs(error)) > STITCH_TOL:
                    raise ValueError("STARTUP_ANCHOR_MISMATCH")
                proposed = Timeline((packet,))
            committed = clock()
            self._clock(committed)
            if committed > request.stitch_ns:
                raise ValueError("COMMITMENT_OVERDUE")
        except ValueError as error:
            self._halted = True
            self._preparation = str(error)
            return None
        self._timeline = proposed
        self._queued += ((request, packet),)
        self._seed = prepared.warm_seed
        if request.predecessor is not None:
            self._delay.observe((committed - request.release_ns) / NS)
        self._preparation = "COMMITTED"
        return self.service(committed)

    def publication(self, now):
        """Sample at most once per authentic estimate and once per nominal 10 ms slot."""
        self._clock(now)
        if not self._closed:
            self._activate(now)
        authority, proposal, reasons = None, None, ()
        t = self._seconds(now)
        if self._active is not None:
            packet = self._active
            authority = Authority(
                packet.plan_id,
                self._origin_ns + round(packet.timestamps[0] * NS),
                self._origin_ns + round(packet.horizon_end_time * NS),
                packet.valid,
            )
        try:
            if (
                authority is None
                or self._closed
                or not window(authority.start_ns, now, authority.expires_ns)
                or packet.horizon_end_time - t <= 1e-10
            ):
                raise ValueError("NO_ACTIVE_TRAJECTORY")
            estimate, latch = self._observations(now)
            key = estimate.sequence, estimate.stamp_ns
            slot = (estimate.stamp_ns - self._origin_ns) // profile.TRACKER_NS
            if key == self._sample_key or slot <= self._last_sample_slot:
                return None
            self._sample_key, self._last_sample_slot = key, slot
            ref, nominal, gain = packet.sample(t)
            self._eligibility.state(ref)
            self._eligibility.command(nominal)
            self._tracker.previous = np.asarray(latch.native)
            command, _, _, desired = self._tracker.command(estimate.state, ref, nominal, gain)
            command[0] = preview_limit(
                self._timeline,
                t,
                latch.delta_rad,
                desired[0],
                self._tracker,
                profile.APPLICATION_DELAY,
                profile.PREVIEW,
            )
            self._eligibility.command(command)
            cuts = [
                now + profile.TRACKER_NS,
                authority.expires_ns,
                estimate.valid_until_ns,
                latch.valid_until_ns,
            ]
            # Embed the prospective handoff in already-published wire leases. A remote
            # endpoint cannot infer internal plan IDs from AckermannDriveStamped.
            if self._queued:
                cuts.append(self._queued[0][0].stitch_ns)
            if (
                self._pending is not None
                and self._pending.epoch == self.session_id
                and self._pending.stitch_ns > now
            ):
                cuts.append(self._pending.stitch_ns)
            proposal = Proposal(
                now,
                min(cuts),
                packet.plan_id,
                key,
                estimate.stamp_ns,
                latch.identity,
                tuple(map(float, command)),
            )
        except ValueError as error:
            reasons = (str(error),)
        output = self._io.publication(
            now,
            authority,
            proposal,
            incumbent_ready=not self._halted,
            preparation=self._preparation,
            handoff=self._handoff,
            reasons=reasons,
        )
        self._offered = output.proposal
        self._selected = None
        return output

    def take_publication(self, publication, now):
        self._clock(now)
        if not self._closed:
            self._activate(now)
        if publication.proposal is not None and (
            self._closed or publication.proposal is not self._offered
        ):
            return None
        return self._io.take_publication(publication, now)

    def _matches_selection(self, selection):
        proposal = self._offered
        return (
            proposal is not None
            and selection.driver in ("nominal", "mpc")
            and selection.session == self.session_id
            and selection.controller == profile.PROFILE
            and selection.state in ("NOMINAL", "LIMITED")
            and type(selection.original_stamp_ns) is int
            and selection.original_stamp_ns == proposal.stamp_ns
            and selection.frame == self._transport["frame"]
            and proposal.stamp_ns <= selection.selected_ns < proposal.valid_until_ns
            and selection.valid_until_ns <= proposal.valid_until_ns
        )

    def invalidate_observation(self):
        """Drop inputs after an incompatible endpoint receipt without rolling time back."""
        self.invalidate_latch(self._last_ns)

    def check_application(self, now):
        """One-use eligibility check for an exact-native endpoint, never an acknowledgement."""
        self._clock(now)
        self._activate(now)
        selection, proposal = self._selected, self._offered
        matches = selection is not None and self._matches_selection(selection)
        self._offered = None
        if (
            not matches
            or self._closed
            or self._active is None
            or self._active.plan_id != proposal.plan_id
            or not window(selection.selected_ns, now, selection.valid_until_ns)
        ):
            raise ValueError("APPLICATION_AUTHORITY_UNAVAILABLE")
        estimate, latch = self._observations(now, proposal.history_start_ns)
        if selection.state == "NOMINAL" and estimate.mode != MODE_OK:
            raise ValueError("APPLICATION_NOMINAL_FEEDBACK_NOT_OK")
        if (estimate.sequence, estimate.stamp_ns) != proposal.estimate_key:
            raise ValueError("APPLICATION_STATE_CHANGED")
        if latch.identity != proposal.latch_identity:
            raise ValueError("APPLICATION_NATIVE_HISTORY_CHANGED")
        elapsed = (now - latch.stamp_ns) / NS
        step = profile.PHYSICAL_RATE * elapsed
        delta = min(latch.delta_rad + step, max(latch.delta_rad - step, proposal.command[0]))
        native = float(delta), float(proposal.command[1])
        self._eligibility.command(native)
        return ApplicationPermit(proposal, selection, now, native)
