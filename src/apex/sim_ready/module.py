"""Portable W1 facade. Simulation owns every clock event, latch and physics step."""

from dataclasses import dataclass
from time import perf_counter, process_time

from apex.preintegration import validation as v
from apex.preintegration.records import Output, Prepared

from .startup import StartupPreposition
from .timing import GENUINE, STRICT, SimulationSession, tick


@dataclass(frozen=True)
class Preparation:
    session: str
    plan_id: int
    release_time: float
    available_time: float
    sample_id: int
    wall_seconds: float
    cpu_seconds: float


@dataclass(frozen=True)
class ApplicationReport:
    """Endpoint-owned assertion of exact native-pair latch; no physical ack claim."""

    session: str
    endpoint_id: str
    application_id: int
    proposal_id: int
    application_time: float
    command: tuple

    def __post_init__(self):
        object.__setattr__(self, "command", tuple(self.command))


class ControlModule(StartupPreposition):
    """Initialize → gated startup → external callbacks → close/reset.

    No thread, process, simulator scheduler, transport, engine conversion or plant
    is created. Native preparation runs synchronously, but only complete_preparation
    at/after the declared availability can offer its genuine result to W1.
    """

    def __init__(
        self,
        factory,
        *,
        endpoint_id,
        timing_mode=STRICT,
        clock="local-simulation",
        max_events=20000,
        journal=None,
    ):
        if type(endpoint_id) is not str or not endpoint_id:
            raise ValueError("Explicit reporting endpoint identity required")
        if type(max_events) is not int or max_events < 1:
            raise ValueError("Finite event limit required")
        self.endpoint_id, self.max_events = endpoint_id, max_events
        self.journal, self.event_count = journal, 0
        self.session = SimulationSession(
            factory,
            timing_mode=timing_mode,
            clock=clock,
            journal=self._journal,
        )
        self._clear()

    def _journal(self, event):
        self.event_count += 1
        if self.event_count > self.max_events:
            raise v.BoundaryError("EVENT_LIMIT")
        if self.journal is not None:
            self.journal(event)

    def _clear(self):
        self.applied, self.last_application = None, None
        self._pending, self._checked = None, None
        self._plan_id, self._release_tick, self._proposal_tick = 0, -1, -1
        self._application_id = 0
        self._prepositioned, self._prelaunch_checked = False, None
        self.terminal_reason = None
        self.preparations = []

    def _live(self):
        if self.terminal_reason or self.session.closed or self.session.inhibited:
            raise v.BoundaryError("MODULE_TERMINAL")
        if self.applied is None:
            raise v.BoundaryError("INITIAL_APPLIED_INPUT_REQUIRED")

    def _fail(self, operation, now, error):
        if self.terminal_reason is not None:
            return Output("INHIBITED", self.session.session_id, None, ("MODULE_TERMINAL",))
        self.terminal_reason = str(error)
        return self.session._failure(operation, now, error)

    def _require_preposition(self):
        if not self._prepositioned:
            raise v.BoundaryError("STARTUP_PREPOSITION_REPORT_REQUIRED")

    def _genuine_event(self, now):
        event = tick(now)
        return self.session.timing_mode == GENUINE or event % 2 == 0

    def _validate_report(self, report, checked, feedback, now):
        if not isinstance(report, ApplicationReport) or checked is None:
            raise v.BoundaryError("APPLICATION_REPORT_IDENTITY")
        v.identity(report.application_id, "APPLICATION_ID")
        v.identity(report.proposal_id, "PROPOSAL_ID")
        v.number(report.application_time, "APPLICATION_TIME")
        if (
            report.session != self.session.session_id
            or report.endpoint_id != self.endpoint_id
            or report.application_id != self._application_id + 1
            or report.proposal_id != checked.proposal_id
            or report.application_time != checked.time
            or now != report.application_time
            or feedback.time != now
            or any(isinstance(value, bool) for value in report.command)
            or report.command != checked.command
        ):
            raise v.BoundaryError("APPLICATION_REPORT_MISMATCH")

    def _adopt_report(self, report):
        self.applied, self.last_application = report.command, report.application_time
        self._application_id = report.application_id
        tracker = self.session.components.tracker
        tracker.previous = v.command(self.applied, tracker.lower, tracker.upper)

    def initialize(self, feedback, now, *, actual_input, actual_input_time):
        """Caller declares the actual initial held pair; never inferred from a solve."""
        try:
            if self.applied is not None or tick(now) != 0 or actual_input_time != now:
                raise v.BoundaryError("INITIAL_INPUT_CONTEXT")
            tracker = self.session.components.tracker
            pair = v.command(actual_input, tracker.lower, tracker.upper)
            self.session.components.validator(feedback.state, pair)
            if self.session.components.snapshot.get("reference_scope") == "OFFLINE_UNAPPROVED":
                from .reference import validate_initial_state

                validate_initial_state(
                    feedback.state,
                    self.session.components.track,
                    self.session.components.controller.racing_reference,
                    self.session.components.validator,
                    pair,
                )
            tracker.previous = pair.copy()
            self.session._check(feedback, now)
            self.applied, self.last_application = tuple(pair), float(actual_input_time)
            self.session._event("initial_input", now, "DECLARED_BY_CALLER", command=self.applied)
            return Output("INITIALIZED", self.session.session_id, now)
        except Exception as error:
            return self._fail("initialize", now, error)

    def submit_feedback(self, feedback, now):
        try:
            self._live()
            result = self.session.submit_feedback(feedback, now)
            if result.status == "INHIBITED":
                self.terminal_reason = ";".join(result.reasons)
            return result
        except Exception as error:
            return self._fail("feedback", now, error)

    def begin_preparation(self, feedback, now, *, startup=False, urgent=False):
        try:
            self._live()
            event = tick(now)
            nominal = event % 10 == 0
            if not startup:
                self._require_preposition()
            if (
                feedback.time != now
                or not self._genuine_event(now)
                or (startup and event != 0)
                or (not startup and event == 0)
                or type(urgent) is not bool
            ):
                raise v.BoundaryError("GENUINE_RELEASE_EVENT_REQUIRED")
            if not nominal and (not urgent or not self.session.components.urgent.pending):
                raise v.BoundaryError("RELEASE_NOT_ELIGIBLE")
            self.session._check(feedback, now)
            if event <= self._release_tick:
                raise v.BoundaryError("DUPLICATE_RELEASE")
            self._release_tick = event
            if self._pending is not None:
                if not nominal:
                    return Output(
                        "NOT_READY",
                        self.session.session_id,
                        now,
                        ("URGENT_DEMAND_LATCHED_WHILE_BUSY",),
                    )
                self.session._event("release", now, "MISSED_RELEASE", ("PREPARATION_BUSY",))
                return Output("MISSED_RELEASE", self.session.session_id, now, ("PREPARATION_BUSY",))
            if self._checked is not None:
                raise v.BoundaryError("APPLICATION_REPORT_REQUIRED")
            estimate = 0.0 if startup else 0.1
            wall, cpu = perf_counter(), process_time()
            prepared, diagnostics = self.session.prepare(
                feedback,
                now,
                estimate,
                plan_id=self._plan_id,
                applied=self.applied,
                startup=startup,
            )
            wall, cpu = perf_counter() - wall, process_time() - cpu
            if not isinstance(prepared, Prepared):
                self.terminal_reason = "PREPARATION_INHIBITED"
                return prepared
            ticket = Preparation(
                self.session.session_id,
                self._plan_id,
                float(now),
                now + estimate,
                feedback.sample_id,
                wall,
                cpu,
            )
            packet = prepared.packet
            if packet is not None:
                import numpy as np

                if (
                    diagnostics.get("success") is not True
                    or packet.plan_id != ticket.plan_id
                    or packet.planner_release_time != now
                    or packet.planner_sample_time != feedback.time
                    or abs(packet.intended_handoff_time - ticket.available_time) > 1e-10
                    or abs(packet.timestamps[0] - ticket.available_time) > 1e-10
                    or not np.array_equal(packet.source_sampled_state, feedback.state)
                ):
                    raise v.BoundaryError("PREPARATION_SOURCE_MISMATCH")
            self._pending = (ticket, prepared)
            self.session.components.urgent.consume()
            self._plan_id += 1
            self.preparations.append({"ticket": ticket, "diagnostics": diagnostics})
            self.session._event(
                "availability_scheduled",
                now,
                "PENDING",
                available_time=ticket.available_time,
                host_wall_seconds=wall,
                host_cpu_seconds=cpu,
                capture_time=feedback.time,
                sample_id=feedback.sample_id,
                urgent=not nominal,
            )
            return ticket
        except Exception as error:
            return self._fail("begin_preparation", now, error)

    def complete_preparation(self, ticket, feedback, now, *, rejection_reasons=()):
        try:
            self._live()
            if self._pending is None or ticket is not self._pending[0]:
                raise v.BoundaryError("PREPARATION_IDENTITY")
            if feedback.time != now or not self._genuine_event(now):
                raise v.BoundaryError("GENUINE_COMPLETION_EVENT_REQUIRED")
            self.session._check(feedback, now)
            if now < ticket.available_time - 1e-10:
                return Output(
                    "NOT_READY", self.session.session_id, now, ("SIMULATED_AVAILABILITY_PENDING",)
                )
            prepared = self._pending[1]
            if rejection_reasons:
                self.session.observe_completion(prepared, now)
                self._pending = None
                self.session._event(
                    "offer", now, "REJECTED", tuple(rejection_reasons), plan_id=ticket.plan_id
                )
                return Output("REJECTED", self.session.session_id, now, tuple(rejection_reasons))
            if prepared.packet is not None:
                import numpy as np

                packet = prepared.packet
                expected = np.arange(packet.timestamps[0], packet.horizon_end_time - 1e-9, 0.01)
                if (
                    packet.gains.shape != (len(expected), 4)
                    or packet.gain_times.shape != expected.shape
                    or not np.allclose(packet.gain_times, expected, rtol=0, atol=1e-10)
                ):
                    self.session.observe_completion(prepared, now)
                    self._pending = None
                    self.session._event(
                        "offer", now, "REJECTED", ("GAINS_INVALID",), plan_id=packet.plan_id
                    )
                    return Output("REJECTED", self.session.session_id, now, ("GAINS_INVALID",))
            result = self.session.complete(prepared, feedback, now)
            self._pending = None
            if result.status == "INHIBITED":
                self.terminal_reason = ";".join(result.reasons)
            return result
        except Exception as error:
            return self._fail("complete_preparation", now, error)

    def offer_waiting(self, feedback, now):
        try:
            self._live()
            return self.session.offer_waiting(feedback, now)
        except Exception as error:
            return self._fail("offer_waiting", now, error)

    def calculate_tvlqr(self, feedback, now):
        try:
            self._live()
            self._require_preposition()
            event = tick(now)
            if event <= self._proposal_tick:
                raise v.BoundaryError("DUPLICATE_TVLQR_EVENT")
            if self._checked is not None:
                raise v.BoundaryError("APPLICATION_REPORT_REQUIRED")
            self._proposal_tick = event
            # Discard unselected proposals at the next event; retain no growing queue.
            self.session.issued.clear()
            self.session.consumed.clear()
            self.session.checked.clear()
            self.session.observed.clear()
            result = self.session.propose(feedback, now, self.applied)
            if result.status == "INHIBITED":
                self.terminal_reason = ";".join(result.reasons)
            elif self.session.components.urgent.observe(
                self.session.last_tracker_diagnostics["error"]
            ):
                self.session._event(
                    "urgent_replan", now, "DEMAND_LATCHED", busy=self._pending is not None
                )
            return result
        except Exception as error:
            return self._fail("calculate_tvlqr", now, error)

    def check_application(self, proposal, feedback, now):
        try:
            self._live()
            self._require_preposition()
            if not self._genuine_event(now) or feedback.time != now or proposal.time != now:
                raise v.BoundaryError("GENUINE_APPLICATION_EVENT_REQUIRED")
            if self._checked is not None:
                raise v.BoundaryError("APPLICATION_REPORT_REQUIRED")
            result = self.session.check_application(
                proposal,
                feedback,
                now,
                self.applied,
                self.last_application,
            )
            if result.command is not None:
                self._checked = result
            else:
                self.terminal_reason = ";".join(result.reasons)
            return result
        except Exception as error:
            return self._fail("check_application", now, error)

    def observe_applied(self, report, feedback, now):
        try:
            self._live()
            checked = self._checked
            self._validate_report(report, checked, feedback, now)
            result = self.session.observe_applied(checked, feedback, now)
            if result.status != "OBSERVED_BY_CALLER":
                self.terminal_reason = ";".join(result.reasons)
                return result
            self._adopt_report(report)
            self._checked = None
            self.session._event(
                "model_application_report",
                now,
                "OBSERVED_BY_CALLER",
                endpoint_id=report.endpoint_id,
                application_id=report.application_id,
                command=report.command,
            )
            return result
        except Exception as error:
            return self._fail("observe_applied", now, error)

    def reset(self):
        self.event_count = 0
        self.session.events.clear()
        result = self.session.reset()
        self._clear()
        return result

    def close(self, reason="CALLER_CLOSED"):
        self.terminal_reason = reason
        self._pending, self._checked = None, None
        self._prelaunch_checked = None
        self.session.buffer.active = None
        return self.session.close()

    def diagnostics(self):
        return {
            "session": self.session.session_id,
            "terminal_reason": self.terminal_reason,
            "timing_mode": self.session.timing_mode,
            "applied": self.applied,
            "last_application_time": self.last_application,
            "last_application_id": self._application_id,
            "startup_preposition_observed": self._prepositioned,
            "urgent_pending": self.session.components.urgent.pending,
            "active_plan_id": self.session.buffer.active_plan_id,
            "pending": None if self._pending is None else self._pending[0],
            "endpoint_observation": "CALLER_MODEL_REPORT_ONLY",
            "physics_cessation": "SIMULATION_OWNER_MUST_CONFIRM",
        }
