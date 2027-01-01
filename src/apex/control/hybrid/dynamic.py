"""Condition first dynamic authority without changing ordinary M1 renewal."""

from dataclasses import dataclass, replace

import numpy as np

from apex.control.m1 import profile
from apex.control.m1.nominal import STITCH_TOL, Timeline, preview_limit
from apex.control.m1.prepare import PreparationRequest
from apex.control.m1.session import ControlSession
from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.prediction import RollingDelay
from apex.coordinates.angles import wrap_angle
from apex.supervision.adapter import MODE_OK, Estimate
from apex.supervision.native import NS, NativeLatch


@dataclass(frozen=True)
class StartupAssessment:
    request: PreparationRequest
    packet: TrajectoryPacket
    now_ns: int
    estimate: Estimate
    latch: NativeLatch
    nominal: tuple[float, float]
    desired: tuple[float, float]
    proposed: tuple[float, float]
    application_ns: int
    application_native: tuple[float, float]


class DynamicSession(ControlSession):
    """Stage a cold preparation under a private generation in the shared session."""

    def reset(self, now):
        super().reset(now)
        self._generation = getattr(self, "_generation", 0) + 1
        self._pending_generation = None
        self._staged_startup = None
        self._startup_enabled = False

    def enable_startup(self):
        """Allow one cold preparation when the owner admits a startup attempt."""
        if self._closed or self._halted or self._active is not None:
            return False
        self._startup_enabled = True
        return True

    def retire_dynamic(self, now, reason, *, reset_delay=False):
        """Revoke trajectory authority; retain timing across internal Hybrid switches."""
        self._clock(now)
        self._generation += 1
        self._startup_enabled = False
        self._staged_startup = None
        self._queued = ()
        self._timeline = Timeline(())
        self._active = None
        self._seed = None
        if reset_delay:
            self._delay = RollingDelay(
                profile.INITIAL_DELAY, profile.DELAY_WINDOW, profile.DELAY_CAP
            )
        self._halted = False
        self._offered = None
        self._selected = None
        self._preparation, self._handoff = "RETIRED", reason
        # An old exact worker token is still drained by complete() before reuse.

    @property
    def startup_stitch_ns(self):
        if self._staged_startup is not None:
            return self._staged_startup.request.stitch_ns
        if (
            self._pending is not None
            and self._pending.predecessor is None
            and self._pending_generation == self._generation
            and not self._halted
        ):
            return self._pending.stitch_ns
        return None

    def stage_cold_transfer(self):
        return True

    def startup_gate(self, assessment):
        """The owning selector admits the current assessment before authority changes."""
        return False

    def startup_activated(self, now):
        """Notify the owning selector within the same serialized activation event."""

    def cold_stitch_ns(self, nominal_ns):
        """Choose the original cold stitch before forecasting the activation state."""
        return nominal_ns

    def startup_slack_ns(self, request):
        """Permit a bounded cold activation service lag without retiming the packet."""
        return 0

    def next_service_ns(self):
        if self._staged_startup is not None:
            return self._staged_startup.request.stitch_ns
        if self._pending is not None and self._pending_generation != self._generation:
            return None
        return super().next_service_ns()

    def service(self, now):
        self._clock(now)
        if self._staged_startup is not None:
            self._activate(now)
        if self._active is None and not self._startup_enabled:
            return None
        if self._staged_startup is not None:
            return None
        if self._pending is not None and self._pending_generation != self._generation:
            return None
        if not self._timeline.packets and self._pending is None:
            request = self._release_startup(now)
        else:
            request = super().service(now)
        if request is not None:
            self._pending_generation = self._generation
        return request

    def _release_startup(self, now):
        if self._closed or self._halted:
            return None
        try:
            estimate, latch = self._observations(now)
            if estimate.mode != MODE_OK:
                return None
            # A cold solve keeps its original lead; recurring samples describe renewals.
            nominal_stitch = now + round(NS * (profile.INITIAL_DELAY + profile.MARGIN))
            stitch = self.cold_stitch_ns(nominal_stitch)
            if type(stitch) is not int or stitch < nominal_stitch:
                raise ValueError("INVALID_COLD_STITCH")
            history = self._io.history_for(estimate.stamp_ns, now)
            anchor = self.worker.startup_anchor(estimate, history, stitch)
            self._eligibility.state(anchor)
        except (ValueError, RuntimeError, ArithmeticError) as error:
            self._preparation = str(error)
            return None
        self._pending = PreparationRequest(
            epoch=self.session_id,
            plan_id=self._next_id,
            origin_ns=self._origin_ns,
            release_ns=now,
            stitch_ns=stitch,
            estimate_key=(estimate.sequence, estimate.stamp_ns),
            source_state=estimate.state,
            anchor=tuple(anchor),
            previous=latch.native,
            history_start_ns=estimate.stamp_ns,
            first_bound=None,
            predecessor=None,
            predecessor_knot=None,
            warm_seed=None,
        )
        self._next_id += 1
        self._preparation = "IN_FLIGHT"
        return self._pending

    def complete(self, prepared, visible_ns, clock):
        self._clock(visible_ns)
        request = prepared.request
        if self._pending is None or request is not self._pending:
            return None
        if self._pending_generation != self._generation:
            self._pending = None
            self._pending_generation = None
            return None
        self._pending_generation = None
        if request.predecessor is not None or not self.stage_cold_transfer():
            return super().complete(prepared, visible_ns, clock)
        self._pending = None
        if request.epoch != self.session_id or self._closed or self._halted:
            return None
        try:
            if not request.release_ns <= visible_ns <= request.stitch_ns:
                raise ValueError("PREPARATION_OVERDUE")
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
            if (
                abs(packet.timestamps[0] - start) > 1e-10
                or packet.horizon_end_time - start < profile.HANDOFF_RESERVE
            ):
                raise ValueError("PREPARATION_INVALID_COVERAGE")
            error = packet.states[0] - request.anchor
            error[3] = wrap_angle(error[3])
            if np.max(np.abs(error)) > STITCH_TOL:
                raise ValueError("STARTUP_ANCHOR_MISMATCH")
            staged_ns = clock()
            self._clock(staged_ns)
            if staged_ns > request.stitch_ns:
                raise ValueError("COMMITMENT_OVERDUE")
        except ValueError as error:
            self._startup_enabled = False
            self._halted = True
            self._preparation = str(error)
            return None
        packet = replace(packet, actual_completion_time=self._seconds(visible_ns))
        self._staged_startup = replace(prepared, packet=packet)
        self._startup_enabled = False
        self._preparation = "STAGED"
        return self.service(staged_ns)

    def _activate(self, now):
        staged = self._staged_startup
        if staged is None:
            super()._activate(now)
            return
        request, packet = staged.request, staged.packet
        if now < request.stitch_ns:
            return
        self._staged_startup = None
        try:
            slack = self.startup_slack_ns(request)
            if type(slack) is not int or slack < 0:
                raise ValueError("INVALID_STARTUP_SLACK")
            if now - request.stitch_ns > slack:
                raise ValueError("STARTUP_STITCH_MISSED")
            assessment = self._assess_startup(request, packet, now)
            if not self.startup_gate(assessment):
                raise ValueError("HYBRID_STARTUP_GATE_REFUSED")
        except ValueError as error:
            self._discard_suffix(str(error))
            return
        self._active = packet
        self._timeline = Timeline((packet,))
        self._seed = staged.warm_seed
        self._offered = None
        self._selected = None
        self._preparation, self._handoff = "COMMITTED", "ACTIVE"
        self.startup_activated(now)

    def _assess_startup(self, request, packet, now):
        estimate, latch = self._observations(now, request.history_start_ns)
        if estimate.mode != MODE_OK:
            raise ValueError("ACTIVATION_FEEDBACK_NOT_OK")
        time = self._seconds(now)
        if packet.horizon_end_time - time < profile.HANDOFF_RESERVE:
            raise ValueError("INSUFFICIENT_ACTIVATION_RESERVE")
        reference, nominal, gain = packet.sample(time)
        self._eligibility.state(reference)
        self._eligibility.command(nominal)
        error = np.asarray(estimate.state) - reference
        error[3] = wrap_angle(error[3])
        if np.any(np.abs(error) > profile.CONTINUITY):
            raise ValueError("ACTIVATION_STATE_MISMATCH")

        tracker = self._tracker.clone()
        tracker.previous = np.asarray(latch.native)
        proposal, _, _, desired = tracker.command(estimate.state, reference, nominal, gain)
        proposal[0] = preview_limit(
            Timeline((packet,)),
            time,
            latch.delta_rad,
            desired[0],
            tracker,
            profile.APPLICATION_DELAY,
            profile.PREVIEW,
        )
        self._eligibility.command(proposal)
        application_ns = now + round(NS * profile.APPLICATION_DELAY)
        elapsed = (application_ns - latch.stamp_ns) / NS
        reach = profile.PHYSICAL_RATE * elapsed
        delta = min(latch.delta_rad + reach, max(latch.delta_rad - reach, proposal[0]))
        native = float(delta), float(proposal[1])
        self._eligibility.command(native)
        return StartupAssessment(
            request,
            packet,
            now,
            estimate,
            latch,
            tuple(map(float, nominal)),
            tuple(map(float, desired)),
            tuple(map(float, proposal)),
            application_ns,
            native,
        )
