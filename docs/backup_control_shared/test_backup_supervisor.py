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
PROFILE_SHA = "40a75496b1f112cca0c5ef07575c0eb680e47d552edcdc581c9dc81e9996793a"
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
        self.x = 0.0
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
                    "enable_standstill_launch": True,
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
        vy=0.0,
        nominal=True,
        ready=True,
        inhibit=False,
        actuator=True,
        kill=False,
        align=0.0,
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
        self.publish("/apex/kill_switch", Msg(data=kill))
        if actuator:
            self.publish(
                "/embedded/actuator_status",
                Msg(
                    data=json.dumps(
                        {
                            "schema": "apex.embedded.actuator-status/1",
                            "producer": "embedded-test",
                            "clock": "ros",
                            "profile_sha256": PROFILE_SHA,
                            "stamp_ns": t,
                            "valid_until_ns": t + 40_000_000,
                            "ready": True,
                            "estop_clear": not kill,
                            "expiry_ready": True,
                        }
                    )
                ),
            )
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
            vy_mps=vy,
            r_radps=0.0,
            e_psi_rad=0.0,
            s_abs_m=self.x,
            e_y_m=0.0,
            x_m=self.x,
            y_m=0.0,
        )
        self.publish("/state_estimate", estimate)
        self.control.observe_estimate(estimate, t)
        self.publish("/obstacles/fused", Msg(status=0))
        self.publish(
            "/planning/status",
            Msg(
                header=header(t, "map"),
                t6="OK",
                t6_hard_fail=False,
                t7="OK",
                track_hash="hash",
                ey_err_m=align,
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
        # These are steady recovery tests with an already-established incumbent.
        self.supervisor.sup.machine.state = State.NOMINAL
        self.cycle()
        assert self.supervisor.sup.state == State.NOMINAL

    def start(self):
        return self.supervisor.on_start(None, Msg())

    def launch_step(self, v, *, ready=True, delta=None):
        state = self.cycle(
            vx=v,
            ready=ready,
            nominal_delta=(self.commands[-1].drive.steering_angle if delta is None else delta),
        )
        a = self.commands[-1].drive.acceleration
        new_v = v + a * DT / NS
        self.x += 0.5 * (v + new_v) * DT / NS
        return new_v, state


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
    for _ in range(20):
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


def test_standby_requires_authorization_and_observations(bus):
    assert not bus.start().success
    for _ in range(120):
        assert bus.cycle(vx=0.0) == State.STANDBY
        assert bus.last_selection["driver"] == "zero"
    # Steady valid nominal messages also cannot silently leave unauthorized STANDBY.
    for _ in range(110):
        assert bus.cycle(vx=0.65) == State.STANDBY
        assert bus.last_selection["driver"] == "zero"
    bus.cycle(vx=0.0, align=0.4)
    assert bus.start().message == "LAUNCH_ALIGNMENT"


@pytest.mark.parametrize("missing", ["speed", "actuator", "latch", "localization", "invalid_state"])
def test_start_denied_without_authentic_inputs(bus, missing):
    bus.cycle(
        vx=0,
        speed=missing != "speed",
        actuator=missing != "actuator",
        vy=float("nan") if missing == "invalid_state" else 0.0,
        mode=3 if missing == "localization" else 1,
    )
    if missing == "latch":
        bus.supervisor.latch.report = None
    reply = bus.start()
    assert not reply.success
    assert bus.supervisor.startup.grant is None
    assert bus.last_selection["driver"] == "zero"


def test_authorized_standstill_launch_reaches_steady_nominal(bus):
    bus.cycle(vx=0.0)
    assert bus.start().success
    assert not bus.start().success
    grant = bus.supervisor.startup.grant
    minimum = bus.supervisor.profile.nominal["min_vx_mps"]
    entered = None
    v = 0.0
    for _ in range(300):
        previously_measured = v
        v, state = bus.launch_step(v)
        if previously_measured >= minimum and entered is None:
            entered = bus.time
        if state == State.NOMINAL:
            break
        assert state == State.STANDBY
        assert bus.last_selection["driver"] == "backup"
        assert bus.last_selection["launch_id"] == grant.launch_id
        assert bus.last_selection["valid_until_ns"] <= grant.expires_ns
        assert bus.last_selection["valid_until_ns"] <= bus.supervisor.startup.actuator_until
        assert bus.backup.recovery.latest.status.reference_speed_mps <= 0.8
        assert -(2.0) <= bus.commands[-1].drive.acceleration <= 0.75
        assert 0 <= v <= 0.8
    assert state == State.NOMINAL and bus.last_selection["driver"] == "mpc"
    assert minimum <= v < 0.8
    assert 1.0 <= (bus.time - entered) / NS
    assert bus.time < grant.expires_ns
    assert 0 < bus.supervisor.startup.distance < 2.5
    assert bus.supervisor.startup.grant is None
    assert bus.backup.recovery.launch is None
    print(
        f"synthetic launch: minimum {(entered - grant.issued_ns) / NS:.2f} s, "
        f"takeover {(bus.time - grant.issued_ns) / NS:.2f} s, "
        f"distance {bus.supervisor.startup.distance:.3f} m"
    )


def test_launch_reentry_steering_check_applies_after_incumbent_readiness(bus):
    bus.cycle(vx=0)
    assert bus.start().success
    v = 0.0
    for _ in range(115):
        v, state = bus.launch_step(v, ready=False)
        assert state == State.STANDBY
    assert v > 0.5
    for _ in range(110):
        v, state = bus.launch_step(v, ready=True, delta=-0.35)
        assert state == State.STANDBY
        assert bus.last_selection["driver"] == "backup"
    for _ in range(5):
        v, state = bus.launch_step(v)
        if state == State.NOMINAL:
            break
    assert state == State.NOMINAL


def test_timeout_revokes_grant_and_brakes(bus):
    bus.cycle(vx=0)
    assert bus.start().success
    expires = bus.supervisor.startup.grant.expires_ns
    while bus.time + DT < expires:
        assert bus.cycle(vx=0, ready=False) == State.STANDBY
    assert bus.cycle(vx=0, ready=False) == State.SAFE_STOP
    assert bus.supervisor.sup.machine.reason == "LAUNCH_TIMEOUT"
    assert bus.last_selection["driver"] == "brake"
    assert bus.backup.recovery.launch is None


def test_travel_limit_preempts_nominal_readiness(bus):
    bus.cycle(vx=0)
    assert bus.start().success
    expires = bus.supervisor.startup.grant.expires_ns
    while bus.x < 2.5:
        bus.x += 0.007
        state = bus.cycle(vx=0.7, ready=False)
    assert bus.time < expires and state == State.SAFE_STOP
    assert bus.supervisor.sup.machine.reason == "LAUNCH_TRAVEL_LIMIT"


def test_launch_cannot_select_an_ordinary_untagged_backup_proposal(bus):
    bus.cycle(vx=0)
    bus.subs["/supervisor/startup"].clear()  # model missing grant delivery
    assert bus.start().success
    for _ in range(24):
        assert bus.cycle(vx=0) == State.STANDBY
        assert bus.last_selection["driver"] == "zero"
    assert bus.cycle(vx=0) == State.SAFE_STOP
    assert bus.supervisor.sup.machine.reason == "LAUNCH_BACKUP_GRANT_UNAVAILABLE"


@pytest.mark.parametrize("fault", ["blocked", "localization", "actuator", "kill"])
def test_launch_faults_revoke_and_rearm_does_not_launch(bus, fault):
    bus.cycle(vx=0)
    assert bus.start().success
    assert bus.cycle(vx=0) == State.STANDBY
    assert bus.last_selection["driver"] == "backup"
    if fault == "actuator":
        bus.time += 4 * DT
        assert bus.cycle(vx=0, actuator=False) == State.SAFE_STOP
    else:
        expected = State.ESTOP if fault == "kill" else State.SAFE_STOP
        assert (
            bus.cycle(
                vx=0,
                mode=3 if fault == "localization" else 1,
                blocked=fault == "blocked",
                kill=fault == "kill",
            )
            == expected
        )
    assert bus.supervisor.startup.grant is None
    assert bus.backup.recovery.launch is None
    for _ in range(60):
        bus.cycle(vx=0)
    assert bus.supervisor.sup.state in (State.STOPPED, State.ESTOP)
    assert bus.supervisor.on_rearm(None, Msg()).success
    for _ in range(120):
        assert bus.cycle(vx=0) == State.STANDBY
        assert bus.last_selection["driver"] == "zero"


def test_conflicting_actuator_status_revokes_launch_immediately(bus):
    bus.cycle(vx=0)
    assert bus.start().success
    bus.cycle(vx=0)
    row = dict(bus.supervisor.startup.actuator_row, ready=False)
    bus.publish("/embedded/actuator_status", Msg(data=json.dumps(row)))
    assert bus.supervisor.sup.state == State.SAFE_STOP
    assert bus.last_selection["driver"] == "brake"
