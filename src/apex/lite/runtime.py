"""One synchronous ROS publisher, one command source, and append-only acquisition."""

import fcntl
import hashlib
import json
import os
import signal
from contextlib import contextmanager
from dataclasses import asdict
from math import isfinite
from pathlib import Path
from time import monotonic

from apex.supervision import native
from apex.supervision.native import stamp_ns, window

from . import wire
from .control import PERIOD_S, Command, Finished, Limits

COMMAND_TOPIC = "/pre_drive"
LOCK = "/tmp/apex-lite-pre-drive.lock"
NEUTRAL = Command(0.0, 0.0)
BENIGN_END = {"reference_complete", "sid_complete", "operator_stop", "manual_input_closed"}
WIRE_ERRORS = (AttributeError, KeyError, TypeError, ValueError, OverflowError)


@contextmanager
def exclusive(path=LOCK):
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Finished("local_command_source_already_running") from exc
        yield
    finally:
        os.close(fd)


def safe_json(value):
    if isinstance(value, float) and not isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: safe_json(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [safe_json(item) for item in value]
    return value


class Record:
    def __init__(self, file):
        self.file = file

    def __call__(self, event, **fields):
        self.file.write(json.dumps(safe_json({"event": event, **fields}), allow_nan=False) + "\n")


class Session:
    """Latest valid observations and the active source for one process."""

    def __init__(self, source, limits, identity, producer, digest, ready_timeout, log,
                 clock=None):
        self.source, self.limits, self.identity = source, limits, identity
        self.producer, self.digest, self.ready_timeout = producer, digest, ready_timeout
        self.log, self.clock = log, clock
        self.feedback = self.status = self.latch = None
        self.active_at = self.previous = self.last_sent_at = self.last_command_stamp = None
        self.first_tick = None
        self.fault = None
        self.sent_neutral = False

    def _invalid(self, stream, now, error, raw):
        setattr(self, stream, None)
        self.log("invalid_observation", stream=stream, received_ns=now, reason=str(error), raw=raw)
        if self.active_at is not None:
            self.fault = f"invalid_{stream}"

    def on_estimate(self, msg, now):
        raw = {key: getattr(msg, key, None) for key in (
            *wire.STATE_FIELDS, *wire.OBSERVATIONS, "schema_version", "stamp_us", "publish_us",
            "sequence_id", "mode", "flags", "valid_for_ms", "track_id", "track_hash",
        )}
        try:
            raw.update(stamp_ns=stamp_ns(msg.header), frame=msg.header.frame_id)
            entry = wire.estimate(msg, now, self.identity)
            old = self.feedback
            if old is not None and entry.stamp <= old.stamp:
                if entry.row == old.row:
                    return
                raise ValueError("estimate stamp regressed or conflicted")
            if old is not None and not 0 < (entry.sequence - old.sequence) % 2**32 < 2**31:
                raise ValueError("estimate sequence regressed")
        except WIRE_ERRORS as exc:
            self._invalid("feedback", now, exc, raw)
            return
        self.feedback = entry
        self.log("state_estimate", received_ns=now, valid=True, **entry.row)

    def on_status(self, data, now):
        try:
            row = wire.actuator(data, now, self.producer, self.digest)
            old = self.status
            if old is not None and row["stamp_ns"] <= old["stamp_ns"]:
                if row == old:
                    return
                raise ValueError("actuator status stamp regressed or conflicted")
        except WIRE_ERRORS as exc:
            self._invalid("status", now, exc, data)
            return
        self.status = row
        if self.active_at is not None and not all(
            row[key] for key in ("ready", "estop_clear", "expiry_ready")
        ):
            self.fault = "actuator_inhibited"
        self.log("actuator_status", received_ns=now, **row)

    def on_latch(self, data, now):
        try:
            row = wire.latch(data, now, self.producer)
            old = self.latch
            if old is not None and row.stamp_ns <= old.stamp_ns:
                if row == old:
                    return
                raise ValueError("latch stamp regressed or conflicted")
            if self.active_at is not None and old is not None and (
                row.epoch != old.epoch or not 0 < (row.sequence - old.sequence) % 2**32 < 2**31
            ):
                raise ValueError("latch epoch changed or sequence regressed")
        except WIRE_ERRORS as exc:
            self._invalid("latch", now, exc, data)
            return
        self.latch = row
        self.log("acknowledged_native", received_ns=now, **asdict(row))

    def readiness(self, now, endpoint):
        if self.fault is not None:
            return self.fault
        e, a, latch = self.feedback, self.status, self.latch
        if not endpoint:
            return "bridge_unavailable"
        if e is None or not window(e.stamp, now, e.until):
            return "feedback_unavailable"
        if a is None or not window(a["stamp_ns"], now, a["valid_until_ns"]):
            return "actuator_status_unavailable"
        if not a["estop_clear"] or not a["expiry_ready"]:
            return "actuator_interlock_unavailable"
        if not a["ready"]:
            return "waiting_for_esp_arm"
        if latch is None or not window(latch.stamp_ns, now, latch.valid_until_ns):
            return "native_latch_unavailable"
        return None

    def tick(self, wall, now, endpoint, sole_publisher, publish, poll_wait=None):
        if self.first_tick is None:
            self.first_tick = wall
        if not sole_publisher:
            raise Finished("conflicting_ros_command_publisher")
        reason = self.readiness(now, endpoint)
        if self.last_command_stamp is not None and now <= self.last_command_stamp:
            raise Finished("ros_command_clock_not_increasing")
        if self.active_at is None:
            if poll_wait is not None:
                poll_wait(0.0, False)
            if wall - self.first_tick >= self.ready_timeout:
                raise Finished(f"readiness_timeout:{reason or 'no_authorized_neutral_latch'}")
            # The bridge requires a current neutral stream before /esp/arm. A
            # neutral latch after our first proposal anchors the initial steering.
            latch_current = self.latch is not None and window(
                self.latch.stamp_ns, now, self.latch.valid_until_ns,
            )
            if not self.sent_neutral and (latch_current or reason in (
                None, "native_latch_unavailable",
            )):
                raise Finished("bridge_already_armed")
            if reason in (None, "waiting_for_esp_arm", "native_latch_unavailable") and (
                abs(self.feedback.state.vx) >= 0.05
            ):
                raise Finished("arming_requires_standstill")
            if reason is None and self.latch.stamp_ns >= self.neutral_stamp:
                if abs(self.latch.delta_rad) > 1e-6 or abs(self.latch.a_cmd_mps2) > 1e-6:
                    raise Finished("initial_latch_not_neutral")
                self.active_at = wall
                self.previous = self.latch.delta_rad
                self.log("armed", stamp_ns=now, latch_stamp_ns=self.latch.stamp_ns)
            else:
                if reason in (None, "waiting_for_esp_arm", "native_latch_unavailable"):
                    self._publish(now, NEUTRAL, publish, "arm_hold", wall)
                    if not self.sent_neutral:
                        self.sent_neutral, self.neutral_stamp = True, now
                return
        if reason is not None:
            raise Finished(reason)
        request = self.source.request(wall - self.active_at, self.feedback.state, self.latch)
        self._publish(now, request, publish, "active", wall)

    def _publish(self, now, requested, publish, phase, wall):
        fields = {"stamp_ns": now, "phase": phase, "state_stamp_ns": self.feedback.stamp}
        limited = NEUTRAL
        if phase == "active":
            commit_wall = self.clock() if self.clock is not None else wall
            limited = self.limits.apply(requested, self.previous, commit_wall - self.last_sent_at)
        try:
            published = publish(limited, now)
            self.last_command_stamp = now
            self.last_sent_at = self.clock() if self.clock is not None else wall
            self.previous = published.delta
        finally:
            self.log("requested", command=asdict(requested), **fields)
            self.log("limited", command=asdict(limited), **fields)
        self.log("transmitted", command=asdict(published), **fields)


def common_arguments(parser):
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--log", required=True, type=Path, help="new JSON Lines file")
    parser.add_argument("--authorize-motion", required=True, action="store_true")
    parser.add_argument("--ready-timeout", type=float, required=True, help="arm timeout in seconds")


def validate_config(config, timeout):
    identity = tuple(config[key] for key in ("track_id", "track_hash", "frame"))
    digest, producer = config["bridge_profile_sha256"], config["bridge_producer"]
    if not (
        all(isinstance(value, str) and value for value in (*identity, producer))
        and len(digest) == 64 and all(ch in "0123456789abcdef" for ch in digest)
        and isfinite(timeout) and timeout > 0
        and config["qualification"] in ("software_example", "commissioning_approved")
    ):
        raise ValueError("invalid track identity, bridge identity, qualification or wait timeout")
    return Limits(**config["limits"]), identity, producer, digest


def check_transmission(session, stamp, current_ns, deadline_age, endpoint, sole_publisher):
    if not sole_publisher:
        raise Finished("conflicting_ros_command_publisher")
    if deadline_age >= PERIOD_S:
        raise Finished("control_deadline_missed_before_publish")
    if current_ns < stamp:
        raise Finished("ros_command_clock_not_increasing")
    reason = session.readiness(current_ns, endpoint)
    if reason is None or session.active_at is None and reason in (
        "waiting_for_esp_arm", "native_latch_unavailable",
    ):
        return
    raise Finished(reason)


def wait_for_deadline(executor, deadline):
    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            return
        executor.spin_once(timeout_sec=remaining)


def run(args, source, metadata, poll_wait=None, config_bytes=None):
    if not args.authorize_motion:
        raise ValueError("explicit operator authorization is required")
    if config_bytes is None:
        config_bytes = args.config.read_bytes()
    config = json.loads(config_bytes)
    limits, identity, producer, digest = validate_config(config, args.ready_timeout)
    if config["qualification"] != "commissioning_approved":
        raise ValueError("software example settings cannot publish to the ESP bridge")

    try:
        with exclusive(), args.log.open("x", buffering=65_536) as handle:
            log = Record(handle)
            module_hashes = {
                file.name: hashlib.sha256(file.read_bytes()).hexdigest()
                for file in sorted(Path(__file__).parent.glob("*.py"))
            }
            module_hashes["apex.supervision.native"] = hashlib.sha256(
                Path(native.__file__).read_bytes()
            ).hexdigest()
            log("configuration", config=config, **metadata, period_s=PERIOD_S,
                config_sha256=hashlib.sha256(config_bytes).hexdigest(), module_sha256=module_hashes,
                operator_authorized=True, source=type(source).__name__)
            return _ros_loop(Session(source, limits, identity, producer, digest,
                                     args.ready_timeout, log, monotonic), poll_wait)
    except Finished as exc:
        print(f"APEX Lite: {exc}", flush=True)
        return 1


def _ros_loop(session, poll_wait):
    import rclpy
    from ackermann_msgs.msg import AckermannDriveStamped
    from apex_msgs.msg import StateEstimate
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.signals import SignalHandlerOptions
    from sensor_msgs.msg import Imu
    from std_msgs.msg import String
    from std_srvs.srv import Trigger

    rclpy.init(args=[], signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("apex_lite")
    executor = SingleThreadedExecutor()
    executor.add_node(node)

    def now():
        return node.get_clock().now().nanoseconds

    stop_client = node.create_client(Trigger, "/esp/disarm")
    output = node.create_publisher(AckermannDriveStamped, COMMAND_TOPIC, 1)
    node.create_subscription(StateEstimate, "/state_estimate",
                             lambda msg: session.on_estimate(msg, now()), 10)
    node.create_subscription(String, "/embedded/actuator_status",
                             lambda msg: session.on_status(msg.data, now()), 10)
    node.create_subscription(String, "/embedded/native_latch",
                             lambda msg: session.on_latch(msg.data, now()), 10)

    def wheel(msg):
        session.log("wheel_sample", stamp_ns=stamp_ns(msg.header), frame=msg.header.frame_id,
                    speed_mps=msg.drive.speed, steering_target_rad=msg.drive.steering_angle)

    def imu(msg):
        session.log("imu_sample", stamp_ns=stamp_ns(msg.header), frame=msg.header.frame_id,
                    gyro_radps=[getattr(msg.angular_velocity, axis) for axis in "xyz"],
                    acceleration_mps2=[getattr(msg.linear_acceleration, axis) for axis in "xyz"])

    node.create_subscription(AckermannDriveStamped, "/vehicle/measured", wheel, 10)
    node.create_subscription(Imu, "/imu/data", imu, 10)

    def endpoint():
        bridges = [sub for sub in node.get_subscriptions_info_by_topic(COMMAND_TOPIC)
                   if sub.node_name == "esp_bridge"]
        return len(bridges) == 1 and stop_client.service_is_ready()

    def publish(command, stamp):
        msg = wire.drive_message(AckermannDriveStamped(), command, stamp, session.identity[2])
        has_endpoint = endpoint()
        publisher_count = node.count_publishers(COMMAND_TOPIC)
        check_transmission(session, stamp, now(), monotonic() - deadline,
                           has_endpoint, publisher_count == 1)
        output.publish(msg)
        return command

    def on_term(_signal, _frame):
        raise KeyboardInterrupt

    previous_sigterm = signal.signal(signal.SIGTERM, on_term)
    deadline = monotonic()
    reason = "ros_shutdown"
    try:
        while rclpy.ok():
            wait_for_deadline(executor, deadline)
            wall = monotonic()
            if wall - deadline >= PERIOD_S:
                skipped = int((wall - deadline) / PERIOD_S)
                session.log("missed_deadline", stamp_ns=now(), skipped=skipped)
                if session.active_at is not None:
                    raise Finished("control_deadline_missed")
                deadline += skipped * PERIOD_S
            publishers = node.count_publishers(COMMAND_TOPIC)
            session.tick(wall, now(), publishers == 1 and endpoint(), publishers <= 1,
                         publish, poll_wait)
            deadline += PERIOD_S
    except KeyboardInterrupt:
        reason = "operator_stop"
    except Finished as exc:
        reason = str(exc)
    except Exception as exc:
        reason = f"runtime_error:{type(exc).__name__}:{exc}"
    finally:
        signal.signal(signal.SIGTERM, previous_sigterm)
        # This is a request to the existing braking/disarm owner. Its response
        # acknowledges the service only. Silence also leaves the bridge watchdog active.
        try:
            reply = None
            requested = False
            try:
                requested = session.sent_neutral and stop_client.service_is_ready()
                if requested:
                    future = stop_client.call_async(Trigger.Request())
                    executor.spin_until_future_complete(future, timeout_sec=0.3)
                    if future.done() and future.result() is not None:
                        result = future.result()
                        reply = {"success": result.success, "message": result.message}
            except Exception as exc:
                reply = {"error": f"{type(exc).__name__}: {exc}"}
            session.log("termination", reason=reason, disarm_requested=requested,
                        service_reply=reply)
        finally:
            executor.shutdown()
            node.destroy_node()
            rclpy.try_shutdown()
    print(f"APEX Lite: {reason}", flush=True)
    return 0 if reason in BENIGN_END else 1
