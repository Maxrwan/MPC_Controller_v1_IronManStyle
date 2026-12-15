"""Optional ROS 2 wiring for an already constructed integration node and Control adapter."""

import json

from .adapter import LATCH_SCHEMA, NS, NativeLatch
from .diagnostics import Quantity


class RosControlPort:
    def __init__(self, node, adapter):
        from ackermann_msgs.msg import AckermannDriveStamped
        from apex_msgs.msg import StateEstimate
        from std_msgs.msg import String

        self.node, self.adapter = node, adapter
        self.Drive, self.String = AckermannDriveStamped, String
        self.health = node.create_publisher(String, "/control/status", 10)
        self.drive = node.create_publisher(AckermannDriveStamped, "/drive_proposed", 10)
        self.feedback = node.create_subscription(
            StateEstimate, "/state_estimate", self._estimate, 10
        )
        self.latches = node.create_subscription(String, "/embedded/native_latch", self._latch, 10)
        self.selected = node.create_subscription(
            String, "/supervisor/selection", self._selected, 10
        )

    def _now(self):
        return self.node.get_clock().now().nanoseconds

    def _estimate(self, msg):
        self.adapter.observe_estimate(msg, self._now())

    def _latch(self, msg):
        try:
            wire = json.loads(msg.data)
            if wire.pop("schema") != LATCH_SCHEMA or wire.pop("confirmed_latched") is not True:
                raise ValueError("report is not an exact confirmed native latch")
            self.adapter.observe_latch(NativeLatch(**wire), self._now())
        except (KeyError, TypeError, ValueError):
            self.adapter.invalidate_latch()

    def _selected(self, msg):
        if self.adapter.telemetry is None:
            return
        try:
            row = json.loads(msg.data)
            when = row["selected_ns"]
            if row["schema"] != "apex.supervisor.selection/1" or not 0 <= when <= self._now():
                return
            self.adapter.observe(
                "supervisor_selection",
                "/supervisor/selection",
                when,
                (
                    Quantity("supervisor_state", row["state"], "enum", "reported"),
                    Quantity("selected_source", row["driver"], "enum", "reported"),
                    Quantity("original_command_stamp", row["original_stamp_ns"], "ns", "selected"),
                    Quantity("valid_until", row["valid_until_ns"], "ns", "reported"),
                ),
            )
        except (KeyError, TypeError, ValueError):
            return

    def publish(self, publication):
        publication = self.adapter.take_publication(publication, self._now())
        if publication is None:
            return
        self.health.publish(self.String(data=publication.health.encode()))
        proposal = publication.proposal
        if proposal is None:
            return
        msg = self.Drive()
        msg.header.stamp.sec, msg.header.stamp.nanosec = divmod(proposal.stamp_ns, NS)
        msg.header.frame_id = publication.health.command_frame
        # APEX transport convention. Translation/validation remain the Embedded adapter's job.
        msg.drive.steering_angle, msg.drive.acceleration = proposal.command
        self.drive.publish(msg)
