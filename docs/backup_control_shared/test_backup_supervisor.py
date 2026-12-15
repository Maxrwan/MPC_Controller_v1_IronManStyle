"""Exercise the actual patched ROS wrappers through an in-memory message bus."""

import importlib
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace as Msg

import pytest

from apex.supervision.adapter import Authority, ControlAdapter, Proposal
from apex.supervision.native import NS, decode_native_latch
from apex.supervision.vehicle_profile import load_vehicle_profile

backup_package = pytest.importorskip("apex_backup.recovery")
pytest.importorskip("apex_supervisor.core")
from apex_backup.recovery import forward_feedback  # noqa: E402
from apex_supervisor.states import State  # noqa: E402

PROFILE_PATH = (
    Path(__file__).resolve().parents[2] / "configs/vehicles/apex_shared_synthetic_v1.json"
)
PROFILE_SHA = "9da4bcb4bbbb40f4248eeee6ec3898d53c54b387eb7cc4f2b1afc1e97e47bd95"
DT = 10_000_000


def header(stamp, frame):
    sec, nanosec = divmod(stamp, NS)
    return Msg(stamp=Msg(sec=sec, nanosec=nanosec), frame_id=frame)


class Drive:
    def __init__(self):
        self.header = header(0, "")
        self.drive = Msg(
            steering_angle=0.0,
            acceleration=0.0,
            speed=0.0,
            jerk=0.0,
            steering_angle_velocity=0.0,
        )


class Bus:
    def __init__(self, monkeypatch):
        self.time = NS
        self.subs = {}
        self.outputs = []
        self.wire(monkeypatch)
        self.backup = importlib.import_module("apex_backup.follow_gap_node").FollowGapNode()
        self.supervisor = importlib.import_module("apex_supervisor.node").SupervisorNode()
        profile = self.backup.recovery.profile
        assert self.supervisor.profile.matches(profile.id, profile.sha256)
        self.control = ControlAdapter(
            controller="synthetic_fixture",
            session="nominal-session",
            clock="ros",
            track_id="track",
            track_hash="hash",
            frame="map",
            latch_producer="embedded-test",
            minimum_speed=profile.nominal["min_vx_mps"],
            bounds=(
                (-profile.steering_limit, profile.accel_bounds[0]),
                (profile.steering_limit, profile.accel_bounds[1]),
            ),
            history_capacity=8,
        )
        self.commands = []
        self.last_selection = None
        self.subs["/pre_drive"] = [self.commands.append]
        self.subs["/supervisor/selection"] = [
            lambda msg: setattr(self, "last_selection", json.loads(msg.data))
        ]

    def wire(self, monkeypatch):
        bus = self

        class Node:
            def __init__(self, name):
                self.name = name

            def get_clock(self):
                return Msg(now=lambda: Msg(nanoseconds=bus.time))

            def create_subscription(self, kind, topic, fn, depth):
                bus.subs.setdefault(topic, []).append(fn)

            def create_publisher(self, kind, topic, depth):
                return Msg(publish=lambda message: bus.publish(topic, message))

            def create_timer(self, seconds, fn):
                return seconds, fn

            def declare_parameter(self, name, default):
                values = {
                    "vehicle_profile": str(PROFILE_PATH),
                    "vehicle_profile_sha256": PROFILE_SHA,
                    "native_latch_producer": "embedded-test",
                    "scan_frame": "laser",
                    "speed_frame": "body",
                }
                return Msg(value=values.get(name, default))

            def create_service(self, *args):
                pass

            def get_logger(self):
                return Msg(info=lambda _: None, warn=lambda _: None)

        monkeypatch.delitem(sys.modules, "apex_backup.follow_gap_node", raising=False)
        monkeypatch.delitem(sys.modules, "apex_supervisor.node", raising=False)
        from apex_supervisor.config import DEFAULT_PATH

        modules = {
            "rclpy": Msg(),
            "rclpy.node": Msg(Node=Node),
            "apex_msgs.msg": Msg(StateEstimate=Msg, ObstacleArray=Msg),
            "sensor_msgs.msg": Msg(LaserScan=Msg),
            "ackermann_msgs.msg": Msg(AckermannDriveStamped=Drive),
            "ament_index_python.packages": Msg(
                get_package_share_directory=lambda _: str(DEFAULT_PATH.parent.parent)
            ),
            "apex_planning_msgs.msg": Msg(PlanningStatus=Msg),
            "std_msgs.msg": Msg(Bool=Msg, String=Msg),
            "std_srvs.srv": Msg(Trigger=Msg),
        }
        for key, module in modules.items():
            monkeypatch.setitem(sys.modules, key, module)

    def publish(self, topic, msg):
        assert topic != "/drive"
        self.outputs.append((topic, msg))
        for callback in self.subs.get(topic, ()):
            callback(msg)

    def acknowledge(self, incompatible=False):
        s = self.last_selection
        stamp = self.time - 1_000_000
        driver = (
            {"mpc": "NOMINAL", "backup": "BACKUP", "brake": "SUPERVISOR", "zero": "SUPERVISOR"}.get(
                s["driver"]
            )
            if s
            else "EXTERNAL"
        )
        select = s["original_stamp_ns"] if s else None
        delta = self.commands[-1].drive.steering_angle if s else 0.0
        force = self.commands[-1].drive.acceleration if s else 0.0
        if incompatible and select is not None:
            select -= 1
        wire = json.dumps(
            {
                "schema": "apex.embedded.native-latch/1",
                "producer": "embedded-test",
                "epoch": "test",
                "sequence": stamp,
                "stamp_ns": stamp,
                "valid_until_ns": stamp + 90_000_000,
                "clock": "ros",
                "source": driver,
                "selection_stamp_ns": select,
                "delta_rad": delta,
                "a_cmd_mps2": force,
                "confirmed_latched": True,
            }
        )
        self.publish("/embedded/native_latch", Msg(data=wire))
        assert self.control.observe_latch(decode_native_latch(wire), self.time)

    def cycle(
        self,
        *,
        mode=1,
        vx=1.4,
        nominal=True,
        ready=True,
        inhibit=False,
        scan_age=0,
        blocked=False,
        speed=True,
        incompatible_anchor=False,
        nominal_delta=0.0,
        reason=(),
    ):
        self.time += DT
        t = self.time
        self.acknowledge(incompatible_anchor)
        estimate = Msg(
            header=header(t, "map"),
            sequence_id=t // DT,
            stamp_us=t // 1_000,
            publish_us=t // 1_000,
            valid_for_ms=50,
            schema_version="apex-state-estimate/1.1",
            track_id="track",
            track_hash="hash",
            mode=mode,
            flags=0,
            vx_mps=vx,
            vy_mps=0.0,
            r_radps=0.0,
            e_psi_rad=0.0,
            s_abs_m=0.0,
            e_y_m=0.0,
        )
        self.publish("/state_estimate", estimate)
        self.control.observe_estimate(estimate, t)
        self.publish("/obstacles/fused", Msg(status=0))
        self.publish(
            "/planning/status",
            Msg(
                t6="OK",
                t6_hard_fail=False,
                t7="OK",
                track_hash="hash",
                ey_err_m=0.0,
                epsi_err_rad=0.0,
            ),
        )
        if speed:
            msg = Drive()
            msg.header = header(t, "body")
            msg.drive.speed = vx
            self.publish("/vehicle/measured", msg)
        ranges = [0.10 if blocked else 3.0] * 141
        self.publish(
            "/scan_a1",
            Msg(
                header=header(t - scan_age, "laser"),
                ranges=ranges,
                angle_min=-1.3,
                angle_increment=2.6 / 140,
                time_increment=0.0,
            ),
        )
        if nominal or inhibit:
            history = self.control.history_for(t - 1_000_000, t)
            assert history
            proposal = Proposal(
                t,
                t + 40_000_000,
                9,
                (estimate.sequence_id, t),
                t - 1_000_000,
                history[-1].identity,
                (nominal_delta, 0.3),
            )
            selected = self.control.publication(
                t,
                Authority(9, t - DT, t + 200_000_000, True),
                None if inhibit else proposal,
                incumbent_ready=ready,
                preparation="FAILED" if reason else "SOLVED",
                handoff="ACTIVE",
            )
            self.publish("/control/status", Msg(data=selected.health.encode()))
            if selected.proposal is not None:
                msg = Drive()
                msg.header = header(selected.proposal.stamp_ns, "map")
                msg.drive.steering_angle, msg.drive.acceleration = selected.proposal.command
                self.publish("/drive_proposed", msg)
        if t % (10 * DT) == 0:
            self.backup.watchdog()
        self.supervisor.tick()
        return self.supervisor.sup.state

    def arm(self):
        for _ in range(110):
            self.cycle()
        assert self.supervisor.sup.state == State.NOMINAL


@pytest.fixture
def bus(monkeypatch):
    return Bus(monkeypatch)


def test_actual_backup_handles_mpc_only_failure_and_readiness_gates_return(bus):
    bus.arm()
    assert bus.last_selection["driver"] == "mpc"
    assert bus.cycle(nominal=False, inhibit=True) == State.RECOVERY
    assert bus.last_selection["driver"] == "backup"
    latest = bus.backup.recovery.latest
    assert latest.status.speed_valid and latest.status.lidar_valid
    assert bus.commands[-1].drive.speed == 0
    assert (
        bus.commands[-1].drive.steering_angle,
        bus.commands[-1].drive.acceleration,
    ) == latest.pair
    assert bus.last_selection["original_stamp_ns"] == latest.status.command_stamp_ns
    assert bus.last_selection["valid_until_ns"] == latest.status.valid_until_ns
    for _ in range(105):
        assert bus.cycle(ready=False) == State.RECOVERY
        assert bus.last_selection["driver"] == "backup"
    actual = bus.control.history_for(bus.time - 1_000_000, bus.time)[-1]
    assert actual.source == "BACKUP"
    assert actual.native[1] == latest.pair[1]
    # An incompatible nominal proposal must not take authority even after the dwell.
    for _ in range(105):
        assert bus.cycle(ready=True, nominal_delta=0.2) == State.RECOVERY
    for _ in range(4):
        bus.cycle(ready=True, nominal_delta=bus.commands[-1].drive.steering_angle)
    assert bus.supervisor.sup.state == State.NOMINAL


def test_localization_loss_with_independent_data_and_blocked_gap_braking(bus):
    bus.arm()
    assert bus.cycle(mode=3) == State.RECOVERY
    assert bus.last_selection["driver"] == "backup"
    assert bus.cycle(mode=3, blocked=True) == State.SAFE_STOP
    assert bus.backup.recovery.latest.status.reason in ("NO_GAP", "OBSTACLE_TOO_CLOSE")
    assert bus.backup.recovery.latest.pair is None
    assert bus.last_selection["driver"] == "brake"
    assert bus.commands[-1].drive.acceleration == -bus.supervisor.cfg.brake_decel_mps2


def test_unacknowledged_prior_selection_cannot_switch_to_backup(bus):
    bus.arm()
    assert bus.cycle(nominal=False, inhibit=True, incompatible_anchor=True) == State.SAFE_STOP
    assert bus.backup.recovery.latest.pair is not None
    assert bus.last_selection["driver"] == "brake"


def test_speed_and_scan_expiry_cannot_renew_backup_authority(bus):
    bus.arm()
    assert bus.cycle(mode=3) == State.RECOVERY
    first = bus.backup.recovery.latest.status
    for _ in range(12):
        bus.cycle(mode=3, scan_age=250_000_000, speed=False)
    assert bus.supervisor.sup.state == State.SAFE_STOP
    assert bus.backup.recovery.latest.status.valid_until_ns <= bus.time
    assert bus.backup.recovery.latest.pair is None
    assert first.scan_stamp_ns == first.command_stamp_ns


def test_forward_feedback_uses_native_force_mass_and_stops_in_simple_hold():
    profile = load_vehicle_profile(PROFILE_PATH, PROFILE_SHA)
    settings = profile.backup
    assert forward_feedback(2.0, 0.5, settings) == (1.5, 2.25, 0.75)
    assert forward_feedback(1.0, 3.0, settings) == (-2.0, -3.0, -2.0)
    assert forward_feedback(0.0, 0.0, settings) == (0.0, 0.0, 0.0)
    speed = 2.0
    dt = settings["max_proposal_hold_s"]
    for _ in range(100):
        _, _, accel = forward_feedback(0.0, speed, settings)
        next_speed = speed + accel * dt
        assert 0 <= next_speed <= speed
        speed = next_speed
    assert speed < 1e-5


def test_backup_restraints_reject_stale_scan_and_reverse_speed(bus):
    t = bus.time
    bus.acknowledge()
    speed = Drive()
    speed.header = header(t, "body")
    speed.drive.speed = -0.2
    assert not bus.backup.recovery.read_speed(speed, t)
    msg = Msg(
        header=header(t - 250_000_000, "laser"),
        ranges=[3.0] * 141,
        angle_min=-1.3,
        angle_increment=2.6 / 140,
        time_increment=0.0,
    )
    result = bus.backup.recovery.scan(msg, t)
    assert result.status.reason == "LIDAR_INVALID" and result.pair is None
    msg.header = header(t, "laser")
    result = bus.backup.recovery.scan(msg, t)
    assert result.status.reason == "SPEED_UNAVAILABLE" and result.pair is None


def test_shared_profile_identity_and_wire_rounding():
    with pytest.raises(ValueError, match="digest"):
        load_vehicle_profile(PROFILE_PATH, "0" * 64)
    profile = load_vehicle_profile(PROFILE_PATH, PROFILE_SHA)
    with pytest.raises(ValueError, match="actuator limits"):
        profile.check_actuator_limits(0.5, -3.0, 2.0)
    result = backup_package.wire_steering(0.4, (0, 0.4))
    assert 0 < result <= 0.4 and math.isclose(result, 0.4, rel_tol=1e-6)


def test_conflicting_backup_profile_cannot_continue_backup_authority(bus):
    bus.arm()
    assert bus.cycle(mode=3) == State.RECOVERY
    wire = json.loads(bus.backup.recovery.latest.status.encode())
    wire["profile_sha256"] = "0" * 64
    bus.publish("/apex/backup/status", Msg(data=json.dumps(wire)))
    assert bus.supervisor.sup.state == State.SAFE_STOP
    assert bus.last_selection["driver"] == "brake"


def test_supervisor_rejects_backup_force_outside_its_shared_envelope(bus):
    bus.arm()
    assert bus.cycle(mode=3) == State.RECOVERY
    wire = json.loads(bus.backup.recovery.latest.status.encode())
    bus.time += DT
    bus.acknowledge()
    wire.update(
        stamp_ns=bus.time,
        sequence=wire["sequence"] + 1,
        command_stamp_ns=bus.time,
    )
    command = Drive()
    command.header = header(bus.time, "map")
    command.drive.steering_angle = bus.commands[-1].drive.steering_angle
    command.drive.acceleration = 1.5
    bus.publish("/apex/backup/status", Msg(data=json.dumps(wire)))
    bus.publish("/apex/backup/drive", command)
    assert bus.supervisor.sup.state == State.SAFE_STOP
    assert bus.last_selection["driver"] == "brake"
    assert command not in bus.commands
