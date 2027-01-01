"""Single-owner Control composition with one immutable external identity."""

from dataclasses import dataclass, replace
from math import isfinite

from apex.control.m1 import profile
from apex.control.m1.session import ApplicationPermit
from apex.supervision.adapter import MODE_OK, Authority, Proposal
from apex.supervision.native import NS, window

from .dynamic import DynamicSession
from .interface import (
    AuthorityWithdrawal,
    Coverage,
    ExternalAuthority,
    HybridAdapter,
    decode_application,
    decode_authority,
    encode_status,
)

CONTROLLER = "apex.control.hybrid/1"


@dataclass(frozen=True)
class HybridConfig:
    entry_speed: float
    exit_speed: float
    steering_limit: float
    steering_rate: float
    effort_min: float
    effort_max: float
    transition_delta: float
    transition_effort: float | None  # None explicitly selects synthetic diagnostic-only mode.
    dwell_ns: int
    coverage_ns: int
    lite_progress_window_m: tuple[float, float]
    stopping_decel_mps2: float
    startup_mode: str = "LITE"
    max_start_attempts: int = 2

    def __post_init__(self):
        low, high = self.lite_progress_window_m
        values = (
            self.entry_speed,
            self.exit_speed,
            self.steering_limit,
            self.steering_rate,
            self.effort_min,
            self.effort_max,
            self.transition_delta,
            low,
            high,
            self.stopping_decel_mps2,
        )
        if (
            not all(type(value) in (int, float) and isfinite(value) for value in values)
            or not profile.MIN_SPEED <= self.exit_speed < self.entry_speed < profile.MAX_SPEED
            or not 0 < self.steering_limit <= profile.UPPER[0]
            or not 0 < self.steering_rate <= profile.PHYSICAL_RATE
            or not profile.LOWER[1] <= self.effort_min < 0 < self.effort_max <= profile.UPPER[1]
            or self.transition_delta <= 0
            or (
                self.transition_effort is not None
                and (
                    type(self.transition_effort) not in (int, float)
                    or not isfinite(self.transition_effort)
                    or self.transition_effort <= 0
                )
            )
            or type(self.dwell_ns) is not int
            or self.dwell_ns <= 0
            or type(self.coverage_ns) is not int
            or not 0 < self.coverage_ns <= profile.TRACKER_NS
            or type(self.max_start_attempts) is not int
            or self.max_start_attempts < 1
            or not 0 < self.stopping_decel_mps2 <= -self.effort_min
            or not 0 <= low < high
            or self.startup_mode not in ("LITE", "DYNAMIC")
        ):
            raise ValueError("INVALID_HYBRID_CONFIGURATION")


class HybridSession(DynamicSession):
    """Own the observation history, outgoing command slot and conditioned switch."""

    def __init__(self, *args, lite, config, reference_identity=profile.REFERENCE_HASH, **kwargs):
        if not isinstance(reference_identity, str) or not reference_identity:
            raise ValueError("INVALID_REFERENCE_IDENTITY")
        self.reference_identity = reference_identity
        self.lite, self.config = lite, config
        super().__init__(*args, **kwargs)

    def reset(self, now):
        super().reset(now)
        self._transport.update(
            controller=CONTROLLER,
            minimum_speed=self.lite.config.min_speed_mps,
            bounds=(
                (-self.config.steering_limit, self.config.effort_min),
                (self.config.steering_limit, self.config.effort_max),
            ),
        )
        self._io = HybridAdapter(session=self.session_id, **self._transport)
        self.mode = self.config.startup_mode
        self.authority = None
        self._authority_floor = -1
        self._authority_sequence = -1
        self._issue_end = now
        self._issued = {}
        self._coverage = None
        self._switch_ns = now
        self._entry_since = None
        self._attempts = 0
        self._retry_after = now
        self._first = None
        self._first_targets = ()
        self._first_key = None
        self._first_anchor = None
        self._lite_id = 0
        self._authority_status = "EXTERNAL_AUTHORITY_UNAVAILABLE"
        self.transition = "RESET"
        self.last_handoff = None

    def _withdraw(self, now, reason):
        if self.authority is not None:
            self._authority_floor = max(self._authority_floor, now)
            self.retire_dynamic(now, reason, reset_delay=True)
            self._issued.clear()
            self.mode = self.config.startup_mode
            self._switch_ns = now
        self.authority = None
        self._coverage = None
        self._first = None
        self._first_targets = ()
        self._first_key = None
        self._first_anchor = None
        self._entry_since = None
        self._attempts = 0
        self._retry_after = now
        self._authority_status = reason

    def _authority_at(self, now):
        self._clock(now)
        lease = self.authority
        if self._first is not None and now >= self._switch_ns + profile.TRACKER_NS:
            self._withdraw(now, "FIRST_APPLICATION_CONFIRMATION_TIMEOUT")
        elif lease is not None and not window(lease.start_ns, now, lease.until_ns):
            self._withdraw(now, "EXTERNAL_AUTHORITY_EXPIRED")
        return self.authority

    def set_authority(self, lease, now):
        """Consume the current externally authenticated authority snapshot."""
        prior = self._authority_at(now)
        if lease is None:
            self._withdraw(now, "EXTERNAL_AUTHORITY_WITHDRAWN")
            return True
        if self._closed or not isinstance(lease, (ExternalAuthority, AuthorityWithdrawal)):
            return False
        if lease.sequence <= self._authority_sequence:
            return lease == prior
        if isinstance(lease, AuthorityWithdrawal):
            self._authority_sequence = lease.sequence
            self._authority_floor = max(self._authority_floor, now)
            self._withdraw(now, "EXTERNAL_AUTHORITY_WITHDRAWN")
            return True
        if not window(lease.start_ns, now, lease.until_ns):
            return False
        if prior is None:
            if lease.start_ns <= self._authority_floor:
                return False
        elif lease.epoch != prior.epoch:
            if lease.start_ns <= prior.start_ns:
                return False
            self._withdraw(now, "EXTERNAL_AUTHORITY_REPLACED")
        elif lease.start_ns != prior.start_ns or (prior.selected and not lease.selected):
            self._authority_sequence = lease.sequence
            self._withdraw(now, "EXTERNAL_AUTHORITY_WITHDRAWN")
            return False
        self._authority_sequence = lease.sequence
        self.authority = lease
        return True

    def receive_authority(self, data, now):
        self._authority_at(now)
        lease = decode_authority(
            data, controller=CONTROLLER, session=self.session_id, clock=self._transport["clock"]
        )
        return self.set_authority(lease, now)

    def receive_application(self, data, now):
        self._authority_at(now)
        return self.observe_application(decode_application(data), now)

    def _lite_observation(self, now):
        estimate = self._io.feedback_at(now)
        if estimate is None or estimate.mode != MODE_OK:
            return None
        history = self._io.history_for(estimate.stamp_ns, now)
        if not history or not self._within_box(history[-1].native):
            return None
        return estimate, history[-1]

    def _lite_at(self, now):
        observed = self._lite_observation(now)
        if observed is None:
            return None
        estimate, latch = observed
        low, high = self.config.lite_progress_window_m
        progress_end = estimate.state[4] + (
            self.lite.config.max_speed_mps * self.config.coverage_ns / NS
        )
        result = self.lite.evaluate(estimate.state)
        speed = estimate.state[0]
        stopping_end = estimate.state[4] + (
            speed * (profile.TRACKER_PERIOD + profile.APPLICATION_DELAY)
            + speed**2 / (2 * self.config.stopping_decel_mps2)
        )
        if (
            result is None
            or not low <= estimate.state[4]
            or max(progress_end, stopping_end, result.lookahead_progress_m) >= high
        ):
            return None
        return estimate, latch, result

    def _within_box(self, native):
        delta, effort = native
        return (
            abs(delta) <= self.config.steering_limit
            and self.config.effort_min <= effort <= self.config.effort_max
        )

    def _reachable(self, native, latch, now, *, limit_effort):
        delta, effort = native
        step = self.config.steering_rate * (now - latch.stamp_ns) / NS
        low = max(-self.config.steering_limit, latch.delta_rad - step)
        high = min(self.config.steering_limit, latch.delta_rad + step)
        if low > high:
            raise ValueError("STEERING_NOT_REACHABLE")
        if limit_effort:
            effort = min(self.config.effort_max, max(self.config.effort_min, effort))
        result = float(min(high, max(low, delta))), float(effort)
        if not self._within_box(result):
            raise ValueError("COMMAND_OUTSIDE_COMMON_LIMITS")
        return result

    def _conditioned(self, desired, native, anchor):
        effort_limit = self.config.transition_effort
        return (
            self._within_box(native)
            and abs(native[0] - anchor[0]) <= self.config.transition_delta
            and abs(native[0] - desired[0]) <= self.config.transition_delta
            and (
                effort_limit is None
                or (
                    abs(native[1] - anchor[1]) <= effort_limit
                    and abs(native[1] - desired[1]) <= effort_limit
                )
            )
        )

    def _unused_slot(self, estimate):
        return (estimate.stamp_ns - self._origin_ns) // profile.TRACKER_NS > self._last_sample_slot

    def cold_stitch_ns(self, nominal_ns):
        if self.mode == "DYNAMIC":
            return nominal_ns
        elapsed = nominal_ns - self._origin_ns
        ticks = (elapsed + profile.TRACKER_NS - 1) // profile.TRACKER_NS
        return self._origin_ns + ticks * profile.TRACKER_NS

    def startup_gate(self, assessment):
        now, native = assessment.now_ns, assessment.application_native
        lease = self.authority
        if lease is None or assessment.application_ns >= lease.until_ns:
            raise ValueError("STARTUP_EXTERNAL_AUTHORITY_UNAVAILABLE")
        if not self._within_box(assessment.proposed):
            raise ValueError("STARTUP_COMMON_COMMAND_LIMIT")
        if self.mode == "DYNAMIC":
            return True
        if (
            not lease.selected
            or self._issue_end > now
            or self._lite_at(now) is None
            or assessment.estimate.state[0] < self.config.entry_speed
            or not self._unused_slot(assessment.estimate)
            or assessment.application_ns
            >= min(assessment.estimate.valid_until_ns, assessment.latch.valid_until_ns)
        ):
            raise ValueError("LITE_TO_DYNAMIC_INELIGIBLE_AT_STITCH")
        native = self._reachable(
            native, assessment.latch, assessment.application_ns, limit_effort=False
        )
        if not all(
            self._conditioned(item, native, assessment.latch.native)
            for item in (assessment.nominal, assessment.desired)
        ):
            raise ValueError("LITE_TO_DYNAMIC_FIRST_COMMAND_INCOMPATIBLE")
        self._first_key = (assessment.estimate.sequence, assessment.estimate.stamp_ns)
        self._first_targets = (assessment.nominal, assessment.desired)
        self._first_anchor = assessment.latch.identity
        self.last_handoff = {
            "direction": "LITE_TO_DYNAMIC",
            "previous": assessment.latch.native,
            "nominal": assessment.nominal,
            "desired": assessment.desired,
            "proposed": assessment.proposed,
            "reachable": native,
        }
        return True

    def startup_activated(self, now):
        if self.mode == "LITE":
            self._issued.clear()
            self.mode = "DYNAMIC"
            self._switch_ns = now
            self._first = "DYNAMIC"
            self.transition = "LITE_TO_DYNAMIC"

    def _exit_dynamic(self, now, candidate):
        estimate, latch, evaluation = candidate
        application_ns = now + round(profile.APPLICATION_DELAY * NS)
        if (
            not self.authority.selected
            or estimate.state[0] > self.config.exit_speed
            or now - self._switch_ns < self.config.dwell_ns
            or self._issue_end > now
            or not self._unused_slot(estimate)
            or application_ns
            >= min(
                self.authority.until_ns,
                estimate.valid_until_ns,
                latch.valid_until_ns,
                now + self.config.coverage_ns,
            )
        ):
            return
        offered = self._reachable(evaluation.command, latch, now, limit_effort=True)
        if not self._conditioned(evaluation.command, offered, latch.native):
            self.transition = "DYNAMIC_TO_LITE_FIRST_COMMAND_INCOMPATIBLE"
            return
        self.retire_dynamic(now, "DYNAMIC_TO_LITE")
        self._issued.clear()
        self.mode = "LITE"
        self._switch_ns = now
        self._first = "LITE"
        self._first_key = estimate.sequence, estimate.stamp_ns
        self._first_targets = (tuple(evaluation.command),)
        self._first_anchor = latch.identity
        self.last_handoff = {
            "direction": "DYNAMIC_TO_LITE",
            "previous": latch.native,
            "nominal": None,
            "desired": tuple(map(float, evaluation.command)),
            "proposed": offered,
            "reachable": offered,
        }
        self._entry_since = None
        self._attempts = 0
        self.transition = "DYNAMIC_TO_LITE"

    def _prepare_shadow(self, now, candidate):
        if candidate is None or not self.authority.selected:
            self._entry_since = None
            if self.startup_stitch_ns is not None:
                self.retire_dynamic(now, "SHADOW_OUTSIDE_OVERLAP")
            return None
        speed = candidate[0].state[0]
        if speed < self.config.entry_speed:
            self._entry_since = None
            if self.startup_stitch_ns is not None:
                self.retire_dynamic(now, "SHADOW_OUTSIDE_OVERLAP")
            if speed <= self.config.exit_speed:
                self._attempts = 0
            return None
        if self._entry_since is None:
            self._entry_since = now
        if self.startup_stitch_ns is not None:
            return super().service(now)
        if (
            self._pending is not None
            or self._attempts >= self.config.max_start_attempts
            or now
            < max(
                self._retry_after,
                self._entry_since + self.config.dwell_ns,
                self._switch_ns + self.config.dwell_ns,
            )
        ):
            return None
        if self._halted:
            failure = self._handoff if self._preparation == "STAGED" else self._preparation
            self.transition = failure
            self.retire_dynamic(now, failure)
        self.enable_startup()
        request = super().service(now)
        if request is not None:
            self._attempts += 1
            self._retry_after = request.stitch_ns + self.config.dwell_ns
        return request

    def service(self, now):
        if self._closed or self._authority_at(now) is None:
            return None
        if self.mode == "DYNAMIC":
            estimate = self._io.feedback_at(now)
            if (
                self._active is not None
                and estimate is not None
                and estimate.state[0] <= self.config.exit_speed
            ):
                candidate = self._lite_at(now)
                if candidate is not None:
                    self._exit_dynamic(now, candidate)
            if self.mode == "DYNAMIC":
                if self._active is None:
                    self.enable_startup()
                return super().service(now)
        return self._prepare_shadow(now, self._lite_at(now))

    def complete(self, prepared, visible_ns, clock):
        self._authority_at(visible_ns)
        return super().complete(prepared, visible_ns, clock)

    def next_service_ns(self):
        deadline = super().next_service_ns()
        deadlines = [deadline] if deadline is not None else []
        if self.authority is not None and not self._closed:
            deadlines.append(self.authority.until_ns)
        if self._first is not None:
            deadlines.append(self._switch_ns + profile.TRACKER_NS)
        return min(deadlines, default=None)

    def _inhibit(self, now, reason):
        self._offered = None
        self._selected = None
        self._coverage = None
        self._issued.clear()
        return self._io.publication(
            now,
            None,
            None,
            incumbent_ready=False,
            preparation=self._preparation,
            handoff=self._handoff,
            reasons=(reason,),
        )

    def _lite_publication(self, now):
        candidate = self._lite_at(now)
        if candidate is None:
            return self._inhibit(now, "LITE_TRACKING_UNAVAILABLE")
        estimate, latch, result = candidate
        if not self._unused_slot(estimate):
            return None
        expiry = min(
            now + self.config.coverage_ns,
            estimate.valid_until_ns,
            latch.valid_until_ns,
            self.authority.until_ns,
        )
        stitch = self.startup_stitch_ns
        if stitch is not None and stitch > now:
            expiry = min(expiry, stitch)
        command = self._reachable(result.command, latch, now, limit_effort=True)
        if self._first == "LITE" and (
            now != self._switch_ns
            or latch.identity != self._first_anchor
            or (estimate.sequence, estimate.stamp_ns) != self._first_key
            or not self._conditioned(result.command, command, latch.native)
        ):
            return self._inhibit(now, "LITE_FIRST_PROPOSAL_INCOMPATIBLE")
        self._lite_id += 1
        self._last_sample_slot = (estimate.stamp_ns - self._origin_ns) // profile.TRACKER_NS
        self._sample_key = estimate.sequence, estimate.stamp_ns
        authority = Authority(self._lite_id, now, expiry, True)
        proposal = Proposal(
            now,
            expiry,
            authority.plan_id,
            self._sample_key,
            estimate.stamp_ns,
            latch.identity,
            command,
        )
        output = self._io.publication(
            now,
            authority,
            proposal,
            incumbent_ready=True,
            preparation=self._preparation,
            handoff=self._handoff,
        )
        self._offered, self._selected = output.proposal, None
        self._coverage = (
            Coverage(
                "lite_tracking",
                authority.plan_id,
                self.reference_identity,
                now,
                expiry,
                self.config.lite_progress_window_m,
            )
            if output.proposal is not None
            else None
        )
        return output

    def publication(self, now):
        if self._authority_at(now) is None or self._closed:
            return self._inhibit(now, self._authority_status)
        self._activate(now)
        if self.mode == "LITE":
            return self._lite_publication(now)
        output = super().publication(now)
        if output is None or output.proposal is None:
            if output is not None:
                self._coverage = None
            return output
        proposal = output.proposal
        if not self._within_box(proposal.command):
            return self._inhibit(now, "DYNAMIC_COMMAND_OUTSIDE_COMMON_LIMITS")
        if self._first == "DYNAMIC":
            estimate, latch = self._observations(now, proposal.history_start_ns)
            target = now + round(NS * profile.APPLICATION_DELAY)
            native = self._reachable(proposal.command, latch, target, limit_effort=False)
            if (
                target >= min(proposal.valid_until_ns, self.authority.until_ns)
                or now != self._switch_ns
                or latch.identity != self._first_anchor
                or proposal.estimate_key != self._first_key
                or not all(
                    self._conditioned(target, native, latch.native)
                    for target in self._first_targets
                )
                or estimate.mode != MODE_OK
            ):
                return self._inhibit(now, "DYNAMIC_FIRST_PROPOSAL_INCOMPATIBLE")
        until = min(proposal.valid_until_ns, self.authority.until_ns)
        if until < proposal.valid_until_ns:
            proposal = replace(proposal, valid_until_ns=until)
            output = replace(
                output, proposal=proposal, health=replace(output.health, valid_until_ns=until)
            )
            self._offered = proposal
            self._io._latest = output
        self._coverage = Coverage(
            "nmpc_packet",
            proposal.plan_id,
            self.reference_identity,
            self._origin_ns + round(self._active.timestamps[0] * NS),
            self._origin_ns + round(self._active.horizon_end_time * NS),
        )
        return output

    def stage_cold_transfer(self):
        return self.mode == "LITE"

    def status(self, publication):
        """Encode only the current eligible release or inhibition."""
        if publication.proposal is not None and publication.proposal is not self._offered:
            raise ValueError("PUBLICATION_SUPERSEDED")
        return encode_status(publication, self._coverage if publication.proposal else None)

    def take_publication(self, publication, now):
        lease = self._authority_at(now)
        if publication.proposal is not None and (
            lease is None or publication.proposal.valid_until_ns > lease.until_ns
        ):
            return None
        release = super().take_publication(publication, now)
        if release is not None and release.proposal is not None:
            proposal = release.proposal
            self._issue_end = max(self._issue_end, proposal.valid_until_ns)
            self._issued[proposal.stamp_ns] = (proposal, None)
            while len(self._issued) > self._transport["history_capacity"]:
                del self._issued[next(iter(self._issued))]
        return release

    def _matches_selection(self, selection):
        proposal = self._offered
        lease = self.authority
        return (
            proposal is not None
            and proposal.stamp_ns in self._issued
            and lease is not None
            and lease.selected
            and selection.driver in ("nominal", "mpc")
            and selection.session == self.session_id
            and selection.controller == CONTROLLER
            and selection.state in ("NOMINAL", "LIMITED")
            and type(selection.original_stamp_ns) is int
            and selection.original_stamp_ns == proposal.stamp_ns
            and selection.frame == self._transport["frame"]
            and proposal.stamp_ns <= selection.selected_ns < proposal.valid_until_ns
            and selection.valid_until_ns <= min(proposal.valid_until_ns, lease.until_ns)
        )

    def observe_selection(self, selection, now):
        self._authority_at(now)
        accepted = super().observe_selection(selection, now)
        if accepted:
            self._issued[selection.original_stamp_ns] = self._offered, selection
        return accepted

    def check_application(self, now):
        lease = self._authority_at(now)
        self._activate(now)
        selection, proposal = self._selected, self._offered
        self._offered = None
        # Validate against the exact offered object saved before one-use consumption.
        if (
            self._closed
            or lease is None
            or not lease.selected
            or selection is None
            or proposal is None
            or self._issued.get(proposal.stamp_ns) != (proposal, selection)
            or not window(
                selection.selected_ns,
                now,
                min(selection.valid_until_ns, proposal.valid_until_ns, lease.until_ns),
            )
            or (
                self.mode == "DYNAMIC"
                and (not self.active_available(now) or self._active.plan_id != proposal.plan_id)
            )
        ):
            raise ValueError("APPLICATION_AUTHORITY_UNAVAILABLE")
        if self.mode == "DYNAMIC":
            estimate, latch = self._observations(now, proposal.history_start_ns)
        else:
            observed = self._lite_at(now)
            if observed is None:
                raise ValueError("LITE_APPLICATION_UNAVAILABLE")
            estimate, latch, _ = observed
        if selection.state == "NOMINAL" and estimate.mode != MODE_OK:
            raise ValueError("APPLICATION_NOMINAL_FEEDBACK_NOT_OK")
        if (estimate.sequence, estimate.stamp_ns) != proposal.estimate_key:
            raise ValueError("APPLICATION_STATE_CHANGED")
        if latch.identity != proposal.latch_identity:
            raise ValueError("APPLICATION_NATIVE_HISTORY_CHANGED")
        native = self._reachable(proposal.command, latch, now, limit_effort=False)
        if self._first is not None and not all(
            self._conditioned(target, native, latch.native) for target in self._first_targets
        ):
            raise ValueError("FIRST_APPLICATION_INCOMPATIBLE")
        return ApplicationPermit(proposal, selection, now, native)

    def observe_latch(self, latch, now):
        self._authority_at(now)
        if latch.stamp_ns <= self._last_latch_stamp:
            return False
        if latch.source == "NOMINAL":
            pair = self._issued.get(latch.selection_stamp_ns)
            if pair is None or pair[1] is None:
                self.invalidate_latch(now)
                return False
            proposal, selection = pair
            history = self._io.history_for(proposal.history_start_ns, latch.stamp_ns)
            anchor = next(
                (item for item in history if item.identity == proposal.latch_identity), None
            )
            if (
                self.authority is None
                or not self.authority.selected
                or anchor is None
                or history[-1] is not anchor
                or not window(
                    selection.selected_ns,
                    latch.stamp_ns,
                    min(selection.valid_until_ns, self.authority.until_ns),
                )
                or latch.native
                != self._reachable(proposal.command, anchor, latch.stamp_ns, limit_effort=False)
                or (
                    self._first is not None
                    and (
                        proposal.stamp_ns != self._switch_ns
                        or not all(
                            self._conditioned(target, latch.native, anchor.native)
                            for target in self._first_targets
                        )
                    )
                )
            ):
                self.invalidate_latch(now)
                return False
        accepted = super().observe_latch(latch, now)
        if accepted and latch.source == "NOMINAL":
            self._first = None
            self._first_targets = ()
            self._first_key = None
            self._first_anchor = None
            del self._issued[latch.selection_stamp_ns]
        return accepted

    def observe_application(self, feedback, now):
        self._authority_at(now)
        if (
            feedback.producer != self._transport["latch_producer"]
            or feedback.session != self.session_id
            or feedback.clock != self._transport["clock"]
            or feedback.application_ns > now
        ):
            return False
        if feedback.status != "APPLIED":
            self._issued.pop(feedback.proposal_id, None)
            if self._offered is not None and self._offered.stamp_ns == feedback.proposal_id:
                self.invalidate_selection(now)
            return False
        return self.observe_latch(feedback.latch(), now)
