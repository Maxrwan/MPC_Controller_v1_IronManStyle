from dataclasses import replace
from types import SimpleNamespace as Obj

from apex.supervision.adapter import Authority, ControlAdapter, NativeLatch, Proposal
from apex.supervision.diagnostics import Telemetry

T = 2_000_000_123
STEP = 10_000_000


def estimate(t=T, *, speed=1.25, mode=1, track="bound", seq=4):
    return Obj(
        header=Obj(stamp=Obj(sec=t // 10**9, nanosec=t % 10**9), frame_id="map"),
        sequence_id=seq,
        stamp_us=t // 1000,
        publish_us=t // 1000,
        valid_for_ms=50,
        schema_version="apex-state-estimate/1.1",
        track_id="track",
        track_hash=track,
        mode=mode,
        flags=0,
        vx_mps=speed,
        vy_mps=0.1,
        r_radps=0.2,
        e_psi_rad=0.3,
        s_abs_m=43.2,
        e_y_m=-0.1,
    )


def latch(t=T, seq=1, source="BACKUP"):
    return NativeLatch(
        "embedded", "boot-1", seq, t, t + 30_000_000, "ros", source, t - 1, 0.04, -0.36
    )


def adapter(telemetry=None):
    return ControlAdapter(
        controller="test",
        session="experiment",
        clock="ros",
        track_id="track",
        track_hash="bound",
        frame="map",
        latch_producer="embedded",
        minimum_speed=0.5,
        bounds=((-0.4, -3.0), (0.4, 2.0)),
        history_capacity=4,
        telemetry=telemetry,
    )


def proposal(t=T, edge=None, history_start=T):
    edge = latch() if edge is None else edge
    return Proposal(t, t + 20_000_000, 2, (4, T), history_start, edge.identity, (0.15, 0.3))


def publish(a, p, *, current=T, ready=True, prep="FAILED", auth=None, reasons=()):
    return a.publication(
        current,
        Authority(2, T, T + 50_000_000, True) if auth is None else auth,
        p,
        incumbent_ready=ready,
        preparation=prep,
        handoff="PREVIOUS_ACCEPTED",
        reasons=reasons,
    )


def test_failed_preparation_preserves_authority_and_status_separates_stages():
    a = adapter()
    assert a.observe_estimate(estimate(), T)
    assert a.observe_latch(latch(), T)
    result = publish(a, proposal(), ready=False)
    assert result.health.eligibility == "VALID"
    assert result.health.nominal_ready is False
    assert result.health.preparation == "FAILED"
    assert result.health.command_stamp_ns == T
    assert result.proposal.command != a.history_for(T, T)[-1].native


def test_authority_expiry_and_startup_speed_do_not_generate_nominal_commands():
    a = adapter()
    assert a.observe_estimate(estimate(speed=0.49), T)
    assert a.observe_latch(latch(), T)
    result = publish(a, proposal())
    assert result.proposal is None
    assert "BELOW_VALID_SPEED" in result.health.reasons
    expired = publish(a, proposal(), current=T + 50_000_000)
    assert expired.proposal is None
    assert "AUTHORITY_EXPIRED" in expired.health.reasons


def test_feedback_geometry_and_measurement_time_remain_original():
    a = adapter()
    assert a.observe_estimate(estimate(), T + STEP)
    e = a.feedback_at(T + STEP)
    assert e.stamp_ns == T and e.publish_us == T // 1000 and e.state[4] == 43.2
    assert a.feedback_at(T + STEP * 5) is None
    assert not a.observe_estimate(estimate(T + STEP, track="unbound"), T + STEP)
    assert a.feedback_at(T + STEP) is None


def test_degraded_estimate_allows_incumbent_limited_output_but_never_ready():
    a = adapter()
    assert a.observe_estimate(estimate(mode=2), T)
    assert a.observe_latch(latch(), T)
    result = publish(a, proposal())
    assert result.proposal and not result.health.nominal_ready


def test_missing_or_proposed_input_cannot_claim_history():
    a = adapter()
    a.observe_estimate(estimate(), T)
    assert not publish(a, proposal()).health.applied_history_valid
    a.observe_latch(latch(), T)
    mistaken = replace(proposal(), latch_identity=("controller", "proposal", 1, T))
    result = publish(a, mistaken)
    assert result.proposal is None and "NATIVE_HISTORY_MISMATCH" in result.health.reasons


def test_gap_blocks_old_input_interval_and_allows_new_confirmed_interval():
    a = adapter()
    a.observe_estimate(estimate(), T)
    a.observe_latch(latch(), T)
    later = latch(T + STEP, seq=3)
    assert a.observe_latch(later, T + STEP)
    assert not a.history_for(T, T + STEP)
    assert a.history_for(T + STEP, T + STEP) == (later,)
    earlier_window = publish(a, proposal(T + STEP, later), current=T + STEP)
    assert earlier_window.proposal is None
    confirmed = publish(a, proposal(T + STEP, later, T + STEP), current=T + STEP)
    assert confirmed.health.nominal_ready
    assert confirmed.health.valid_until_ns == T + 30_000_000


def test_optional_queue_reports_drops_and_does_not_gate_commands():
    telemetry = Telemetry(capacity=1)
    a = adapter(telemetry)
    a.observe_estimate(estimate(), T)
    a.observe_latch(latch(), T)
    assert publish(a, proposal()).proposal
    assert telemetry.dropped == 2
    assert [row.kind for row in telemetry.drain(4)] == ["state_estimate"]
    assert telemetry.dropped == 2


def test_ros_port_only_publishes_a_bound_original_command(monkeypatch):
    import sys

    from apex.supervision.ros_port import RosControlPort

    output = []

    class Drive:
        def __init__(self):
            self.header = Obj(stamp=Obj(), frame_id="")
            self.drive = Obj()

    class Node:
        def create_subscription(self, kind, topic, fn, qos):
            return topic

        def get_clock(self):
            return Obj(now=lambda: Obj(nanoseconds=T))

        def create_publisher(self, kind, topic, qos):
            return Obj(publish=lambda item: output.append((topic, item)))

    for name, msg in (
        ("ackermann_msgs.msg", Obj(AckermannDriveStamped=Drive)),
        ("apex_msgs.msg", Obj(StateEstimate=Obj)),
        ("std_msgs.msg", Obj(String=Obj)),
    ):
        monkeypatch.setitem(sys.modules, name, msg)

    a = adapter()
    port = RosControlPort(Node(), a)
    port.publish(publish(a, None))
    assert [topic for topic, _ in output] == ["/control/status"]
    a.observe_estimate(estimate(), T)
    a.observe_latch(latch(), T)
    port.publish(publish(a, proposal()))
    assert [topic for topic, _ in output] == [
        "/control/status",
        "/control/status",
        "/drive_proposed",
    ]
    msg = output[-1][1]
    assert (msg.header.stamp.sec, msg.header.stamp.nanosec) == divmod(T, 10**9)
    assert msg.header.frame_id == "map"
    assert (msg.drive.steering_angle, msg.drive.acceleration) == (0.15, 0.3)



def test_ros_estimate_callback_keeps_each_original_100hz_sample():
    from apex.supervision.ros_port import RosControlPort

    a = adapter()
    now = T
    port = Obj(adapter=a, _now=lambda: now)
    for sequence in range(100):
        now = T + sequence * STEP
        RosControlPort._estimate(port, estimate(now, seq=sequence))
        used = a.feedback_at(now)
        assert (used.sequence, used.stamp_ns) == (sequence, now)


def test_port_gate_blocks_valid_proposal_after_expiry_or_after_new_data_invalidated():
    a = adapter()
    a.observe_estimate(estimate(), T)
    a.observe_latch(latch(), T)
    publication = publish(a, proposal())
    expired = a.take_publication(publication, T + 20_000_000)
    assert expired.proposal is None and expired.health.reasons == ("PUBLICATION_OUTDATED",)
    assert a.take_publication(publication, T) is None

    later = latch(T + STEP, seq=2)
    a.observe_latch(later, T + STEP)
    pending = publish(a, proposal(T + STEP, later), current=T + STEP)
    assert pending.proposal is not None
    a.invalidate_latch()
    assert a.take_publication(pending, T + STEP).proposal is None


def test_external_observation_is_separate_from_confirmed_native_history():
    from apex.supervision.observations import external_actuation

    observation = external_actuation(
        "embedded_translated",
        source="embedded",
        session="boot",
        clock="ros",
        stamp_ns=T,
        channels=(("throttle", 24, "%"), ("wheel_angle", 0.1, "rad")),
    )
    assert observation.kind == "embedded_translated" and observation.quantities[0].units == "%"
    assert not adapter().history_for(T, T)


def test_steering_saturation_distinguishes_native_amplitude_and_rate():
    from apex.supervision.observations import steering_saturation

    names = ("steering_amplitude_saturated", "steering_rate_saturated")
    assert steering_saturation(0.6, 0.4, -0.4, 0.4) == tuple(zip(names, (True, False)))
    assert steering_saturation(-0.3, -0.1, -0.4, 0.4) == tuple(zip(names, (False, True)))


def test_acknowledgement_cannot_coerce_native_input_from_wire_strings():
    a = adapter()
    assert not a.observe_latch(replace(latch(), a_cmd_mps2="0.2"), T)
    assert not a.history_for(T, T)
