"""Thin adapters for the accepted ROS and exact-native simulation contracts."""

import json
from types import SimpleNamespace

from apex.supervision.adapter import ESTIMATE_SCHEMA
from apex.supervision.native import NS, NativeLatch, decode_native_latch
from apex.supervision.ros_port import RosControlPort

from . import profile
from .runtime import AsyncPreparation
from .session import Selection
from .simulation_wire import SCHEMA, InterfaceError, feedback, fields, number


class SessionRosPort(RosControlPort):
    """Run callbacks on one owner and wake it when the single worker completes."""

    def __init__(self, node, session):
        self.session = session
        self._timer = None
        self._guard = node.create_guard_condition(self.service)
        self.runtime = AsyncPreparation(session, self._now, self._guard.trigger)
        super().__init__(node, session)

    def _estimate(self, msg):
        self.session.observe_estimate(msg, self._now())
        self.service(publish=True)

    def _latch(self, msg):
        now = self._now()
        try:
            report = decode_native_latch(msg.data)
        except (KeyError, TypeError, ValueError):
            self.session.invalidate_latch(now)
        else:
            self.session.observe_latch(report, now)
        if not self.session.native_available(now):
            self._publish_current()

    def _selected(self, msg):
        now = self._now()
        try:
            row = json.loads(msg.data)
            if row["schema"] != "apex.supervisor.selection/1":
                raise ValueError("Unexpected selection schema")
            selection = Selection(
                row.get("session", ""),
                row["original_stamp_ns"],
                row["selected_ns"],
                row["valid_until_ns"],
                row["driver"],
                row["frame"],
                row.get("controller", ""),
                row["state"],
            )
            self.session.observe_selection(selection, now)
        except (TypeError, KeyError, ValueError):
            self.session.invalidate_selection(now)

    def _publish_current(self):
        output = self.session.publication(self._now())
        if output is not None:
            self.publish(output)

    def _cancel_timer(self):
        if self._timer is not None:
            self._timer.cancel()
            self.node.destroy_timer(self._timer)
            self._timer = None

    def _timer_fired(self):
        self.service()
        if not self.session.active_available(self._now()):
            self._publish_current()

    def service(self, *, publish=False):
        self.runtime.service()
        self._cancel_timer()
        deadline = self.session.next_service_ns()
        if deadline is not None:
            self._timer = self.node.create_timer(
                max(1, deadline - self._now()) / NS,
                self._timer_fired,
            )
        if publish:
            self._publish_current()

    def reset(self):
        self.session.reset(self._now())
        self._cancel_timer()
        self._publish_current()

    def close(self):
        self._cancel_timer()
        self.runtime.close()
        # Closed sessions can still emit the final inhibition record.
        self._publish_current()


def stamp(ns):
    seconds, nanos = divmod(ns, NS)
    return SimpleNamespace(sec=seconds, nanosec=nanos)


class ExactNativeSimulationPort:
    """Consume SIM-READY/2 feedback and one-use exact endpoint receipts."""

    def __init__(self, session, *, clock, frame, track_id, producer, epoch, endpoint_id):
        if not all((clock, frame, track_id, producer, epoch, endpoint_id)):
            raise ValueError("Exact-native adapter requires explicit endpoint identities")
        self.session = session
        self.clock, self.frame, self.track_id = clock, frame, track_id
        self.producer, self.epoch, self.endpoint_id = producer, epoch, endpoint_id
        self._application = None
        self._last_id = 0

    def observe_feedback(self, wire, now):
        try:
            x = feedback(wire, clock=self.clock, frame=self.frame, track=self.track_id)
            ns = round(wire["valid_time"] * NS)
            if ns != now:
                raise InterfaceError("SIMULATION_FEEDBACK_TIME_MISMATCH")
        except (ValueError, TypeError, KeyError):
            self.session.invalidate_estimate(now)
            raise
        msg = SimpleNamespace(
            header=SimpleNamespace(stamp=stamp(ns), frame_id=self.frame),
            track_id=self.track_id,
            track_hash=profile.TRACK_HASH,
            sequence_id=wire["sample_id"],
            schema_version=ESTIMATE_SCHEMA,
            stamp_us=ns // 1_000,
            publish_us=ns // 1_000,
            mode=1,
            flags=0,
            valid_for_ms=10,
            **dict(zip(("vx_mps", "vy_mps", "r_radps", "e_psi_rad", "s_abs_m", "e_y_m"), x)),
        )
        return self.session.observe_estimate(msg, ns)

    def observe_external_latch(self, report, now):
        """Admit an independently confirmed startup, braking or Backup hold."""
        if (
            report.producer != self.producer
            or report.epoch != self.epoch
            or report.source not in ("EXTERNAL", "SUPERVISOR", "BACKUP")
            or not self.session.observe_latch(report, now)
        ):
            self.session.invalidate_latch(now)
            raise InterfaceError("EXTERNAL_NATIVE_LATCH_UNADMITTED")
        self._last_id = report.sequence

    def reset(self, now):
        self.session.reset(now)
        self._application = None
        self._last_id = 0

    def prepare_application(self, now):
        if self._application is not None:
            raise InterfaceError("AWAITING_APPLICATION_ACK")
        permit = self.session.check_application(now)
        native = dict(zip(("delta", "a_cmd"), permit.native))
        output = dict(
            schema=SCHEMA,
            session=self.session.session_id,
            endpoint_id=self.endpoint_id,
            application_id=self._last_id + 1,
            proposal_id=permit.proposal.stamp_ns,
            time=now / NS,
            command=native,
        )
        self._application = (permit, output.copy(), native.copy())
        return output

    def acknowledge(self, receipt, *, valid_until_ns):
        application, self._application = self._application, None
        if application is None:
            raise InterfaceError("NO_PENDING_APPLICATION")
        permit, expected, native = application
        now = permit.application_ns
        try:
            fields(
                receipt,
                (
                    "schema",
                    "session",
                    "endpoint_id",
                    "application_id",
                    "proposal_id",
                    "application_time",
                    "disposition",
                    "native_latched",
                ),
                ("prelaunch_wall_seconds", "translated_command", "physical_observation"),
            )
            fields(receipt["native_latched"], ("delta", "a_cmd"))
            for channel in ("delta", "a_cmd"):
                number(receipt["native_latched"][channel])
            if (
                type(receipt["application_id"]) is not int
                or type(receipt["proposal_id"]) is not int
                or receipt["disposition"] != "exact_native_latch"
                or receipt["application_time"] != expected["time"]
                or receipt["native_latched"] != native
                or expected["session"] != self.session.session_id
                or any(
                    receipt[k] != expected[k]
                    for k in (
                        "schema",
                        "session",
                        "endpoint_id",
                        "application_id",
                        "proposal_id",
                    )
                )
            ):
                raise InterfaceError("NATIVE_APPLICATION_RECEIPT_MISMATCH")
            if not self.session.observe_latch(
                NativeLatch(
                    self.producer,
                    self.epoch,
                    receipt["application_id"],
                    now,
                    valid_until_ns,
                    self.clock,
                    "NOMINAL",
                    permit.proposal.stamp_ns,
                    receipt["native_latched"]["delta"],
                    receipt["native_latched"]["a_cmd"],
                ),
                now,
            ):
                raise InterfaceError("ACKNOWLEDGEMENT_REJECTED")
        except (ValueError, TypeError, KeyError):
            self.session.invalidate_observation()
            raise
        self._last_id = receipt["application_id"]
