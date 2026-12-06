"""Public nominal Control API and deterministic logical coordinator."""

from copy import deepcopy
from dataclasses import asdict
from time import perf_counter

from apex.preintegration.records import Feedback, Output
from apex.sim_ready.module import ApplicationReport, ControlModule, Preparation
from apex.sim_ready.timing import GENUINE, tick

from .reference import ExternalReference
from .wire import SCHEMA, InterfaceError, fields, number
from .wire import feedback as admit_feedback


class APEXControl:
    def __init__(self, configuration, *, track, factory, evidence):
        fields(
            configuration,
            (
                "schema",
                "configuration_id",
                "endpoint_id",
                "clock_id",
                "frame_id",
                "track_id",
                "max_ticks",
            ),
        )
        if (
            configuration["schema"] != "apex.configuration/2"
            or configuration["configuration_id"] != "v1-levine-100hz-10hz-fixed100ms"
        ):
            raise InterfaceError("CONFIGURATION_NOT_QUALIFIED")
        if (
            configuration["track_id"] != track.track_id
            or configuration["frame_id"] != "map"
            or type(configuration["max_ticks"]) is not int
            or not 1 <= configuration["max_ticks"] <= 10000
        ):
            raise InterfaceError("CONFIGURATION_DOMAIN")
        from .wire import identity

        for key in ("endpoint_id", "clock_id", "frame_id", "track_id"):
            identity(configuration[key])
        self.configuration = dict(configuration)
        self.track, self.factory, self.evidence = track, factory, evidence
        self.reference, self.module = None, None
        self.enabled, self.closed, self.inhibited = False, False, None
        self.current, self.pending, self.last_tick = None, None, -1
        self.awaiting, self.startup, self.plan_references = None, False, {}
        self.reference_ids = {}
        self.epoch, self.evidence_used = 0, 0
        self.pending_rejections, self.last_completion = {}, None
        self.evidence.json("events", {"operation": "created", "configuration": self.configuration})

    def identity(self):
        return {
            "schema": SCHEMA,
            "module": "APEXControl",
            "version": "2.0.0",
            "configuration_id": self.configuration["configuration_id"],
            "session": None if self.module is None else self.module.session.session_id,
            "reference": None if self.reference is None else self.reference.manifest,
        }

    def _response(self, status, reasons=(), output=None):
        result = {
            **self.identity(),
            "status": status,
            "reasons": list(reasons),
            "output": None,
            "preparation_completion": deepcopy(self.last_completion),
        }
        if output is not None:
            result["output"] = {
                **asdict(output),
                "command": {"delta": output.command[0], "a_cmd": output.command[1]},
                "application_id": self.module._application_id + 1,
                "endpoint_id": self.configuration["endpoint_id"],
                "reference": dict(self.plan_references[output.plan_id]),
                "requires_prelaunch_report": self.startup,
            }
        return result

    def _check_result(self, result, expected):
        if not isinstance(result, Output) or result.status != expected:
            raise InterfaceError(
                "CONTROL_"
                + getattr(result, "status", "INVALID_RESULT")
                + ":"
                + str(getattr(result, "reasons", ()))
            )
        return result

    def _live(self):
        if self.closed or self.inhibited:
            raise InterfaceError("RESET_REQUIRED:" + str(self.inhibited))

    def _fail(self, error):
        self.inhibited = str(error)
        self.enabled = False
        if self.module is not None:
            self.module.close(self.inhibited)
        self.pending, self.awaiting = None, None
        try:
            self.evidence.json("events", {"operation": "inhibit", "reason": self.inhibited})
        except Exception:
            self.inhibited += ";EVIDENCE_WRITE_FAILURE"
        return self._response("INHIBITED", (self.inhibited,))

    def _feedback(self, message):
        self.evidence.received_feedback(message)
        state = admit_feedback(
            message,
            clock=self.configuration["clock_id"],
            frame=self.configuration["frame_id"],
            track=self.configuration["track_id"],
        )
        return Feedback(
            message["sample_id"], message["valid_time"], state, self.configuration["clock_id"]
        )

    def load_reference(self, message):
        # A bounded supported subset: changes require a new externally initialized epoch.
        try:
            candidate = ExternalReference(message, self.track, frame=self.configuration["frame_id"])
            if self.module is not None:
                raise InterfaceError("REFERENCE_REPLACEMENT_REQUIRES_RESET")
            if (
                candidate.reference_id in self.reference_ids
                and self.reference_ids[candidate.reference_id] != candidate.sha256
            ):
                raise InterfaceError("REFERENCE_ID_REUSED_WITH_DIFFERENT_CONTENT")
            self._live()
            if len(self.reference_ids) >= 32 and candidate.reference_id not in self.reference_ids:
                raise InterfaceError("REFERENCE_REVISION_LIMIT")
            self.reference_ids[candidate.reference_id] = candidate.sha256
            self.reference = candidate
            self.evidence.reference(candidate)
            self.evidence.json("events", {"operation": "load_reference", **candidate.manifest})
            return self._response("REFERENCE_LOADED")
        except Exception as error:
            self.evidence.json("events", {"operation": "reference_rejected", "reason": str(error)})
            return self._response("REJECTED", (str(error),))

    def withdraw_reference(self, reference_id):
        if self.reference is None or self.reference.reference_id != reference_id:
            return self._response("REJECTED", ("UNKNOWN_REFERENCE",))
        return self._fail(InterfaceError("REFERENCE_WITHDRAWN"))

    def _prepare(self, sample, *, startup=False, urgent=False):
        self.reference.valid_at(sample.time)
        self.reference.valid_at(sample.time + (0 if startup else 0.1))
        self.reference.sample(sample.state[4])
        ticket = self.module.begin_preparation(sample, sample.time, startup=startup, urgent=urgent)
        if not isinstance(ticket, Preparation):
            if isinstance(ticket, Output) and ticket.status == "MISSED_RELEASE":
                self.evidence.json(
                    "preparations",
                    {
                        "status": "MISSED_RELEASE",
                        "release_time": sample.time,
                        "reference": self.reference.manifest,
                        "reasons": ticket.reasons,
                    },
                )
                return
            raise InterfaceError("PREPARATION_NOT_STARTED:" + str(ticket))
        self.pending = ticket
        self.plan_references[ticket.plan_id] = dict(self.reference.manifest)
        native = self.module.session.pending
        diagnostic = self.module.preparations[-1]["diagnostics"]
        self.evidence.preparation(
            ticket,
            sample,
            self.module.applied,
            self.reference,
            native.packet,
            diagnostic,
            self.module.session.components.controller,
        )
        if native.packet is not None and self.reference.kind == "finite":
            try:
                for state in native.packet.states:
                    self.reference.sample(state[4])
            except ValueError as error:
                self.pending_rejections[ticket.plan_id] = (str(error),)
        # Failed/rejected outcomes remain private until their logical availability.

    def initialize(self, message, actual_input):
        try:
            self._live()
            if self.module is not None or self.reference is None:
                raise InterfaceError("REFERENCE_REQUIRED_OR_ALREADY_INITIALIZED")
            sample = self._feedback(message)
            if sample.time != 0 or sample.sample_id != 0:
                raise InterfaceError("INITIAL_EVENT_ZERO_REQUIRED")
            fields(actual_input, ("delta", "a_cmd"))
            pair = tuple(number(actual_input[k]) for k in ("delta", "a_cmd"))
            self.reference.valid_at(0)
            self.module = ControlModule(
                lambda: self.factory(self.reference),
                endpoint_id=self.configuration["endpoint_id"],
                timing_mode=GENUINE,
                clock=self.configuration["clock_id"],
                max_events=150000,
                journal=self.evidence.control_event,
            )
            self.current = sample
            self.evidence.feedback(message)
            self._check_result(
                self.module.initialize(sample, 0, actual_input=pair, actual_input_time=0),
                "INITIALIZED",
            )
            self._prepare(sample, startup=True)
            completion = self.module.complete_preparation(
                self.pending,
                sample,
                0,
                rejection_reasons=self.pending_rejections.pop(self.pending.plan_id, ()),
            )
            self.evidence.packet_disposition(
                self.pending.plan_id, completion.status, 0, completion.reasons
            )
            self._check_result(completion, "ACCEPTED")
            self.pending = None
            self.awaiting = self.module.check_startup_preposition(sample, 0)
            self._check_result(self.awaiting, "VALID_NOMINAL")
            self.startup = True
            return self._response("STARTUP_PREPOSITION_REQUIRED", output=self.awaiting)
        except Exception as error:
            return self._fail(error)

    def enable(self):
        try:
            self._live()
            if (
                self.module is None
                or self.startup
                or not self.module._prepositioned
                or self.awaiting
            ):
                raise InterfaceError("STARTUP_APPLICATION_REQUIRED")
            self.enabled = True
            self.evidence.json(
                "events",
                {
                    "operation": "external_enable",
                    "physical_permission": "EXTERNAL_OWNER_RESPONSIBILITY",
                },
            )
            return self._response("ENABLED")
        except Exception as error:
            return self._fail(error)

    def step(self, message):
        started = perf_counter()
        try:
            self._live()
            if not self.enabled or self.awaiting is not None:
                raise InterfaceError("NOT_ENABLED_OR_APPLICATION_REPORT_REQUIRED")
            sample = self._feedback(message)
            event = tick(sample.time)
            if event != self.last_tick + 1 or event >= self.configuration["max_ticks"]:
                raise InterfaceError("MISSING_DUPLICATE_OR_LIMITED_EVENT")
            self.reference.valid_at(sample.time)
            self.reference.sample(sample.state[4])
            self.current = sample
            self._check_result(
                self.module.submit_feedback(sample, sample.time), "FEEDBACK_ACCEPTED"
            )
            self.evidence.feedback(message)
            if self.pending is not None and sample.time >= self.pending.available_time - 1e-10:
                # Completion and handoff always precede tracker and a coincident release.
                result = self.module.complete_preparation(
                    self.pending,
                    sample,
                    sample.time,
                    rejection_reasons=self.pending_rejections.pop(self.pending.plan_id, ()),
                )
                self.last_completion = {
                    "plan_id": self.pending.plan_id,
                    "time": sample.time,
                    "status": result.status,
                    "reasons": list(result.reasons),
                }
                self.evidence.packet_disposition(
                    self.pending.plan_id, result.status, sample.time, result.reasons
                )
                self.pending = None
                if result.status not in ("ACCEPTED", "REJECTED"):
                    raise InterfaceError("COMPLETION_" + result.status)
            if self.module.session.waiting is not None:
                result = self.module.offer_waiting(sample, sample.time)
                if result.status == "INHIBITED":
                    raise InterfaceError("WAITING_PACKET_INHIBITED")
            tracker_start = perf_counter()
            proposal = self.module.calculate_tvlqr(sample, sample.time)
            self._check_result(proposal, "VALID_NOMINAL")
            checked = self.module.check_application(proposal, sample, sample.time)
            self._check_result(checked, "VALID_NOMINAL")
            self.awaiting, self.last_tick = checked, event
            self.evidence.command(
                checked,
                self.reference.manifest,
                self.module.session.buffer.active,
                self.module.session.last_tracker_diagnostics,
            )
            self.evidence.timing(
                sample.time, "tracker", perf_counter() - tracker_start, perf_counter() - started
            )
            return self._response("VALID_NOMINAL", output=checked)
        except Exception as error:
            return self._fail(error)

    def report_application(self, message):
        try:
            self._live()
            if isinstance(message, dict) and message.get("schema") in (
                "apex.gym.adapter-result/1",
                "apex.gym.application/1",
                "apex.gym.interval-reconstruction/1",
            ):
                self.evidence.actuator(message)
                raise InterfaceError("GYM_TRANSLATED_INPUT_HISTORY_NOT_AUTHORIZED")
            required = (
                "schema",
                "session",
                "endpoint_id",
                "application_id",
                "proposal_id",
                "application_time",
                "disposition",
                "native_latched",
            )
            fields(
                message,
                required,
                ("prelaunch_wall_seconds", "translated_command", "physical_observation"),
            )
            if message["schema"] != SCHEMA or message["disposition"] != "exact_native_latch":
                raise InterfaceError("ACTUATOR_ENDPOINT_INCOMPATIBLE")
            fields(message["native_latched"], ("delta", "a_cmd"))
            pair = tuple(number(message["native_latched"][k]) for k in ("delta", "a_cmd"))
            if self.awaiting is None:
                raise InterfaceError("DUPLICATE_OR_UNSOLICITED_APPLICATION")
            report = ApplicationReport(
                message["session"],
                message["endpoint_id"],
                message["application_id"],
                message["proposal_id"],
                message["application_time"],
                pair,
            )
            if self.startup:
                duration = number(message["prelaunch_wall_seconds"])
                result = self.module.observe_startup_preposition(
                    report, self.current, self.current.time, prelaunch_wall_seconds=duration
                )
            else:
                if "prelaunch_wall_seconds" in message:
                    raise InterfaceError("PRELAUNCH_FIELD_DURING_MOTION")
                result = self.module.observe_applied(report, self.current, self.current.time)
            self._check_result(result, "OBSERVED_BY_CALLER")
            self.evidence.application(message, prelaunch=self.startup)
            was_startup = self.startup
            self.awaiting, self.startup = None, False
            if not was_startup:
                nominal = self.last_tick > 0 and self.last_tick % 10 == 0
                urgent = (
                    not nominal
                    and self.module.diagnostics()["urgent_pending"]
                    and self.pending is None
                )
                if nominal or urgent:
                    self._prepare(self.current, urgent=urgent)
            return self._response("APPLICATION_RECORDED")
        except Exception as error:
            return self._fail(error)

    def diagnostics(self):
        execution = None if self.module is None else self.module.diagnostics()
        if execution is not None and execution["pending"] is not None:
            execution["pending"] = asdict(execution["pending"])
        return {
            **self.identity(),
            "enabled": self.enabled,
            "inhibited": self.inhibited,
            "closed": self.closed,
            "last_completion": None
            if self.last_completion is None
            else deepcopy(self.last_completion),
            "pending_reference": None
            if self.pending is None
            else dict(self.plan_references[self.pending.plan_id]),
            "execution": execution,
        }

    def inhibit(self, reason="EXTERNAL_INHIBIT"):
        return self._fail(InterfaceError(reason))

    def close(self, reason="EXTERNAL_CLOSE"):
        self.enabled, self.closed = False, True
        self.pending, self.awaiting = None, None
        if self.module is not None:
            self.module.close(reason)
        try:
            self.evidence.json(
                "events", {"operation": "close", "reason": reason, "physical_stopping": "EXTERNAL"}
            )
        except Exception:
            self.inhibited = "EVIDENCE_WRITE_FAILURE"

        return self._response("CLOSED")

    def reset(self):
        from uuid import uuid4

        from .evidence import Evidence

        if self.epoch >= 7:
            return self._fail(InterfaceError("EPOCH_LIMIT_NEW_RUN_REQUIRED"))
        self.close("EXPLICIT_RESET")
        self.evidence.finalize({"status": "RESET", "epoch": self.epoch})
        self.evidence_used += self.evidence.bytes
        self.epoch += 1
        self.evidence = Evidence(
            self.evidence.directory / "epochs" / uuid4().hex,
            {"scope": "explicit reset epoch", "epoch": self.epoch},
            max_bytes=134217728 - self.evidence_used,
        )
        self.module, self.reference, self.current = None, None, None
        self.enabled, self.closed, self.inhibited = False, False, None
        self.pending, self.awaiting, self.startup, self.last_tick = None, None, False, -1
        self.plan_references = {}
        self.pending_rejections, self.last_completion = {}, None
        self.evidence.json(
            "events",
            {
                "operation": "explicit_reset",
                "requires": "reference, initial state/input, startup report, external enable",
            },
        )
        return self._response("RESET")

    def record_truth(self, message):
        """Evaluation-only channel. Never updates feedback or execution state."""
        try:
            fields(
                message,
                ("schema", "time", "state", "clock_id", "frame_id", "track_id", "provenance"),
                ("world", "physical_observation"),
            )
            if message["schema"] != "apex.truth/2" or any(
                message[key] != self.configuration[key]
                for key in ("clock_id", "frame_id", "track_id")
            ):
                raise InterfaceError("TRUTH_IDENTITY")
            from .wire import STATES, identity

            fields(message["state"], STATES)
            identity(message["provenance"])
            self.evidence.truth(
                message["time"],
                tuple(message["state"][k] for k in STATES),
                world=message.get("world"),
                provenance=message["provenance"],
                physical_observation=message.get("physical_observation"),
            )
            return self._response("TRUTH_RECORDED")
        except Exception as error:
            return self._response("REJECTED", (str(error),))
