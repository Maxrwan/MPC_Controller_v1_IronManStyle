import json
import os
import subprocess
import sys
from dataclasses import asdict
from types import SimpleNamespace as Obj

import pytest

from apex.lite import wire
from apex.lite.control import Command, Finished, Limits, Path, PurePursuit, State, Tuning
from apex.lite.export_sid import export
from apex.lite.manual import Manual
from apex.lite.runtime import NEUTRAL, Record, Session, check_transmission, exclusive
from apex.lite.sid import SHAPES, Sequence, desired

NS = 1_000_000_000
IDENTITY = ("course", "6" * 16, "map")
PRODUCER = "apex_esp_bridge"
DIGEST = "0" * 64
LIMITS = Limits(.25, 1.5, -.6, .7)
TUNING = Tuning(.30, .15, .45, 2.5, 1, .5, .2, 2, .015)


def header(stamp):
    return Obj(stamp=Obj(sec=stamp // NS, nanosec=stamp % NS), frame_id="map")


def estimate(stamp, **changes):
    fields = {name: 0.0 for name in (*wire.STATE_FIELDS, *wire.OBSERVATIONS)}
    fields.update(schema_version=wire.SCHEMA, header=header(stamp), stamp_us=stamp // 1000,
                  publish_us=stamp // 1000, valid_for_ms=50, flags=0, mode=1,
                  sequence_id=stamp // 1000, track_id=IDENTITY[0], track_hash=IDENTITY[1])
    return Obj(**(fields | changes))


def status(stamp, ready=True, **changes):
    fields = dict(schema="apex.embedded.actuator-status/1", stamp_ns=stamp,
                  valid_until_ns=stamp + 150_000_000, producer=PRODUCER, clock="ros",
                  profile_sha256=DIGEST, ready=ready, estop_clear=True, expiry_ready=True)
    return json.dumps(fields | changes)


def latch(stamp, **changes):
    fields = dict(schema="apex.embedded.native-latch/1", stamp_ns=stamp,
                  valid_until_ns=stamp + 80_000_000, producer=PRODUCER, clock="ros",
                  epoch="boot-1", sequence=stamp // 1000, source="EXTERNAL",
                  selection_stamp_ns=None, confirmed_latched=True, delta_rad=0, a_cmd_mps2=0)
    return json.dumps(fields | changes)


def straight():
    return Path([(0, 0, 0, 0), (2, 2, 0, 0), (4, 4, 0, 0)], .15, False)


def test_pure_pursuit_cg_and_native_command():
    p = PurePursuit(TUNING, straight(), LIMITS)
    state = State(0, -.10, 0, 0, 0, 0, 0)
    target = p.steering(state)
    assert target > 0
    assert p.steering(State(0, .1, 0, 0, 0, 0, 0)) == pytest.approx(-target)
    assert p.request(0, state, Obj(delta_rad=0)) == Command(target, 0)
    with pytest.raises(Finished, match="lookahead_target_not_forward"):
        p.steering(State(0, 0, 3.141592653589793, 0, 0, 0, 0))
    assert p.request(0.3, state, Obj(delta_rad=LIMITS.steering_rad)).a_cmd == .5
    cruise = p.request(.7, State(1, 0, 0, 1, .8, .17, .5), Obj(delta_rad=target))
    assert cruise.delta == 0
    assert cruise.a_cmd == pytest.approx(2.5 * (.2) - .17 * .5)
    with pytest.raises(Finished, match="reference_complete"):
        p.request(4.2, State(4, 0, 0, 4, .8, 0, 0), Obj(delta_rad=0))
    p = PurePursuit(TUNING, straight(), LIMITS)
    with pytest.raises(Finished, match="startup_timeout"):
        p.request(2, state, Obj(delta_rad=0))


def test_command_float_limits_and_wire_fields():
    cmd = LIMITS.apply(Command(40, 20), 0, .2)
    assert 0 < cmd.delta <= .015 and 0 < cmd.a_cmd <= .7
    reverse = LIMITS.apply(Command(-40, -20), cmd.delta, .01)
    assert cmd.delta - reverse.delta <= .015 and -.6 <= reverse.a_cmd < 0
    msg = Obj(header=header(0), drive=Obj(speed=0.0, jerk=0.0))
    wire.drive_message(msg, reverse, NS + 20, "map")
    assert wire.stamp_ns(msg.header) == NS + 20
    assert msg.drive.acceleration == reverse.a_cmd
    assert msg.drive.speed == msg.drive.jerk == 0


def test_closed_progress_nonzero_start():
    path = Path([(0, 0, 0, 0), (1, 1, 0, 0), (2, 1, 1, 0),
                 (3, 0, 1, 0), (4, 0, 0, 0)], .15, True)
    assert path.target(3.9, .45) == pytest.approx(path.target(7.9, .45))
    p = PurePursuit(TUNING, path, LIMITS)
    p.request(0, State(0, 1, -1.5707963267948966, 3, 0, 0, 0), Obj(delta_rad=0))
    assert p.start_s == 3
    with pytest.raises(Finished, match="reference_complete"):
        p.request(9, State(0, 1, 0, 7, .8, 0, 0), Obj(delta_rad=0))


@pytest.mark.parametrize("updates", [
    {"schema_version": "apex-state-estimate/1.1"}, {"mode": 2}, {"flags": 4096},
    {"vx_mps": float("nan")}, {"track_hash": "wrong"}, {"publish_us": NS},
])
def test_invalid_feedback(updates):
    with pytest.raises(ValueError):
        wire.estimate(estimate(NS, **updates), NS, IDENTITY)


def test_feedback_and_status_expiry_half_open():
    msg = estimate(NS)
    state = wire.estimate(msg, NS + 49_999_999, IDENTITY)
    assert state.row["stamp_ns"] == NS
    with pytest.raises(ValueError):
        wire.estimate(msg, NS + 50_000_000, IDENTITY)
    with pytest.raises(ValueError):
        wire.actuator(status(NS), NS + 150_000_000, PRODUCER, DIGEST)
    with pytest.raises(ValueError):
        wire.latch(latch(NS), NS + 80_000_000, PRODUCER)


def new_session(source, handle, timeout=.5):
    return Session(source, LIMITS, IDENTITY, PRODUCER, DIGEST, timeout, Record(handle))


def feed(session, stamp, *, ready=True, **status_fields):
    session.on_estimate(estimate(stamp), stamp)
    session.on_status(status(stamp, ready, **status_fields), stamp)
    if ready:
        session.on_latch(latch(stamp), stamp)


def test_sid_session_and_recording(tmp_path):
    sequence = Sequence({"duration_s": .045, "commands": [[0, .05, .3], [.02, -.05, -.1]]})
    file = tmp_path / "sid.jsonl"
    calls = []

    def send(command, stamp):
        calls.append((stamp, command))
        return command

    with file.open("w") as handle:
        session = new_session(sequence, handle)
        session.tick(0, NS, True, True, send)
        assert not calls
        feed(session, NS, ready=False, estop_clear=False)
        session.tick(.01, NS, True, True, send)
        assert not calls
        t = NS + 20_000_000
        feed(session, t, ready=False)
        session.tick(.02, t, True, True, send)
        assert calls[-1] == (t, NEUTRAL)
        for i in range(3, 8):
            t = NS + i * 10_000_000
            feed(session, t)
            session.tick(i / 100, t, True, True, send)
        t += 10_000_000
        feed(session, t)
        with pytest.raises(Finished, match="sid_complete"):
            session.tick(.081, t, True, True, send)
        assert len(calls) == 6
    rows = [json.loads(line) for line in file.read_text().splitlines()]
    assert any(row["event"] == "acknowledged_native" and row["selection_stamp_ns"] is None
               for row in rows)
    requested = [row["command"] for row in rows if row["event"] == "requested"]
    assert asdict(Command(.05, .3)) in requested and asdict(Command(-.05, -.1)) in requested
    assert len([row for row in rows if row["event"] == "transmitted"]) == len(calls)


@pytest.mark.parametrize("fault", ["stale", "invalid", "endpoint", "publisher", "interlock"])
def test_session_stops_before_another_proposal(tmp_path, fault):
    sent = []

    def send(command, stamp):
        sent.append(stamp)
        return command

    with (tmp_path / "log").open("w") as file:
        session = new_session(Sequence({"shape": "straight", "duration_s": 2,
                                        "steering_rad": 0, "a_cmd_mps2": .5}), file)
        feed(session, NS, ready=False)
        session.tick(0, NS, True, True, send)
        t = NS + 10_000_000
        feed(session, t)
        session.tick(.01, t, True, True, send)
        if fault == "stale":
            t += 50_000_000
        else:
            t += 10_000_000
            if fault == "invalid":
                session.on_estimate(estimate(t, flags=8192), t)
            elif fault == "interlock":
                session.on_status(status(t, estop_clear=False), t)
        with pytest.raises(Finished):
            session.tick(.02, t, fault != "endpoint", fault != "publisher", send)
        assert len(sent) == 2


def test_readiness_timeout_and_already_armed(tmp_path):
    def unexpected(*_):
        pytest.fail("unexpected publication")

    with (tmp_path / "log").open("w") as file:
        session = new_session(None, file, .10)
        session.tick(0, NS, False, True, unexpected)
        with pytest.raises(Finished, match="readiness_timeout"):
            session.tick(.10, NS, False, True, unexpected)
        feed(session, NS)
        with pytest.raises(Finished, match="bridge_already_armed"):
            session.tick(.05, NS, True, True, unexpected)


def test_all_sid_shapes_and_manual_expiry():
    assert all(isinstance(desired(kind, .3, .1, .5), Command) for kind in SHAPES)
    assert desired("straight", .2, .1, .5) == Command(0, .5)
    assert desired("straight", .7, .1, .5) == Command(0, -.5)
    assert desired("doublet", .5, .1, .5) == Command(-.1, 0)
    reader, writer = os.pipe()
    try:
        source = Manual(reader, .2, 1.0)
        os.write(writer, b".03 .4\n")
        assert source.request(0, None, None) == Command(.03, .4)
        assert source.request(.19, None, None) == Command(.03, .4)
        with pytest.raises(Finished, match="manual_command_expired"):
            source.request(.2, None, None)
        os.write(writer, b".04 NaN\n")
        with pytest.raises(Finished, match="invalid_manual_input"):
            source.request(.21, None, None)
    finally:
        os.close(reader)
        os.close(writer)


def test_process_lock(tmp_path):
    path = tmp_path / "lock"
    code = ("from apex.lite.runtime import exclusive; "
            f"lock = exclusive({str(path)!r}); lock.__enter__()")
    with exclusive(path):
        blocked = subprocess.run([sys.executable, "-c", code], capture_output=True)
        assert blocked.returncode != 0 and b"local_command_source_already_running" in blocked.stderr
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


def test_sid_export_requires_actual_inputs():
    ev = dict(event="state_estimate", valid=True, stamp_ns=NS, flags=0,
              vx_mps=.7, vy_mps=0, r_radps=0, e_psi_rad=0, s_abs_m=3, e_y_m=0)
    args = NS, NS + 4, "straight", "training", "calibrated force and angle", "fixture"
    with pytest.raises(ValueError, match="both window endpoints"):
        export([ev, {"event": "acknowledged_native"}], [], *args)
    actual = [
        dict(timestamp=NS, delta=0, a_cmd=.1),
        dict(timestamp=NS + 4, delta=.2, a_cmd=.2),
    ]
    meta, rows = export([ev], actual, *args)
    assert meta["initial_state"]["vx"] == .7
    assert rows[0]["vy"] == 0.0 and rows[1]["vx"] is None
    with pytest.raises(ValueError, match="complete rolling initial state"):
        export([ev | {"flags": 16}], actual, *args)
    calibrated, samples = export([ev | {"flags": 16}], actual, *args, initial_vy=.015)
    assert calibrated["initial_state"]["vy"] == .015 and samples[0]["vy"] is None
    assert rows[1]["delta"] == .2


def test_recheck_after_control_or_logging_delay(tmp_path):
    with (tmp_path / "log").open("w") as file:
        session = new_session(None, file)
        feed(session, NS)
        session.active_at = 0.0
        check_transmission(session, NS, NS, .009, True, True)
        with pytest.raises(Finished, match="control_deadline_missed_before_publish"):
            check_transmission(session, NS, NS + 10_000_000, .01, True, True)
        with pytest.raises(Finished, match="feedback_unavailable"):
            check_transmission(session, NS + 45_000_000, NS + 50_000_000, .005, True, True)


def test_slew_uses_previous_dds_publication_time(tmp_path):
    sent = []
    samples = iter([.008, .010, .011])

    def send(command, stamp):
        sent.append(command)
        return command

    with (tmp_path / "log").open("w") as file:
        sequence = Sequence({"duration_s": .1, "commands": [[0, .2, .1]]})
        session = Session(sequence, LIMITS, IDENTITY, PRODUCER, DIGEST, .5, Record(file),
                          clock=lambda: next(samples))
        feed(session, NS, ready=False)
        session.tick(0, NS, True, True, send)
        t = NS + 10_000_000
        feed(session, t)
        session.tick(.01, t, True, True, send)
        assert 0 < sent[-1].delta <= LIMITS.steering_rate_radps * (.010 - .008)
