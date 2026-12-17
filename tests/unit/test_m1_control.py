"""Deterministic software/retained-request checks. No optimizer or simulation campaign."""

import hashlib
import json
import subprocess
import sys
import tarfile
from dataclasses import replace
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import numpy as np
import pytest

from apex.control.m1 import profile
from apex.control.m1.factory import compose
from apex.control.m1.native import load
from apex.control.m1.nominal import Timeline, preceding_step, preview_limit
from apex.control.m1.ports import ExactNativeSimulationPort, SessionRosPort, stamp
from apex.control.m1.prepare import PreparationRequest, Prepared, steering_bounds, steering_rows
from apex.control.m1.session import ControlSession, Selection
from apex.control.trajectory.packet import TrajectoryPacket
from apex.optimization.base import SolverResult
from apex.physics_v2.plant import DynamicBicycleV2
from apex.supervision.native import NativeLatch

ROOT = Path(__file__).resolve().parents[2]
EPOCH = 1_814_000_000_000_000_000


class CapturingSolver:
    def __init__(self, problem):
        self.problem = problem
        self.calls = []

    def solve(self, request):
        self.calls.append(
            (
                request.initial.tobytes(),
                request.parameters.tobytes(),
                self.problem.ubg.copy(),
            )
        )
        return SolverResult(False, "retained_request_probe", None, {})


@pytest.fixture(scope="module")
def template():
    session = compose(
        ROOT,
        CapturingSolver,
        frame="map",
        clock="fixture",
        latch_producer="fixture-actuator",
        history_capacity=64,
        now_ns=EPOCH,
    )
    return session, session.worker._controller.solver


@pytest.fixture
def core(template):
    session, solver = template
    tracker = session._tracker.clone()
    fresh = ControlSession(
        session.worker,
        tracker,
        session._eligibility,
        session.reference,
        track_id="synthetic_grand_prix_v1",
        track_hash=profile.TRACK_HASH,
        frame="map",
        clock="fixture",
        latch_producer="fixture-actuator",
        history_capacity=64,
        now_ns=EPOCH,
    )
    fresh._reference_folder = session._reference_folder
    solver.calls.clear()
    return fresh, solver


def sample(session, t, seq, x=(3, 0, 0, 0, 0, 0), *, latency=0):
    assert session.observe_estimate(
        SimpleNamespace(
            header=SimpleNamespace(stamp=stamp(t), frame_id="map"),
            track_id="synthetic_grand_prix_v1",
            track_hash=profile.TRACK_HASH,
            sequence_id=seq,
            schema_version="apex-state-estimate/1.1",
            stamp_us=t // 1000,
            publish_us=t // 1000,
            mode=1,
            flags=0,
            valid_for_ms=100,
            **dict(zip(("vx_mps", "vy_mps", "r_radps", "e_psi_rad", "s_abs_m", "e_y_m"), x)),
        ),
        t + latency,
    )


def latch(session, t, seq, *, source="EXTERNAL", valid=600_000_000):
    event = NativeLatch(
        "fixture-actuator",
        "boot",
        seq,
        t,
        t + valid,
        "fixture",
        source,
        None,
        0.0,
        0.0,
    )
    assert session.observe_latch(event, t)
    return event


def success(request, session):
    # Use an exact straight nominal continuation only to exercise software authority.
    start = (request.stitch_ns - request.origin_ns) / 1e9
    times = start + np.arange(9) / 10
    x = np.repeat(np.array(request.anchor)[None, :], 9, axis=0)
    x[:, 4] += np.arange(9) * request.anchor[0] / 10
    packet = TrajectoryPacket(
        request.plan_id,
        (request.release_ns - request.origin_ns) / 1e9,
        (request.release_ns - request.origin_ns) / 1e9,
        start,
        (request.release_ns - request.origin_ns) / 1e9,
        times,
        x,
        np.zeros((8, 2)),
        request.source_state,
        request.anchor,
        "TEST_EVENT_PACKET",
        0,
        0,
        np.arange(start, start + 0.79, 0.01),
        np.zeros((79, 4)),
        np.zeros(9),
    )
    return Prepared(request, session.worker._dense(packet), bytes(88 * 8))


def start(core):
    session, _ = core
    latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    token = session.service(EPOCH)
    assert token.first_bound is None and token.anchor[4] > token.source_state[4]
    assert session.service(EPOCH) is None
    sample(session, EPOCH + 110_000_000, 1, (3, 0, 0, 0, 0.33, 0))
    done = EPOCH + 118_000_000
    child = session.complete(success(token, session), done, lambda: done + 1_000)
    assert child is not None, session._preparation
    assert child.predecessor == token.plan_id
    assert child.release_ns == done + 1000
    assert child.stitch_ns - child.release_ns == round(1e9 * (profile.INITIAL_DELAY + 0.04))
    assert child.first_bound == pytest.approx(
        0.9 * ((child.stitch_ns - EPOCH) / 1e9 - child.predecessor_knot)
    )
    return token, child


def selection(session, proposal, now):
    return Selection(
        session.session_id,
        proposal.stamp_ns,
        now,
        proposal.valid_until_ns,
        "nominal",
        "map",
        profile.PROFILE,
        "NOMINAL",
    )


def test_frozen_graph_and_request_parity(core):
    session, solver = core
    c = session.worker._controller
    p = c.problem
    assert (p.nx + p.nu + p.ne, p.nlp["p"].numel(), len(p.lbg)) == (88, 123, 386)
    assert hashlib.sha256(p.evaluate.serialize().encode()).hexdigest() == profile.GRAPH
    latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    req = session.service(EPOCH)
    original = p.ubg.copy()
    assert not session.worker.prepare(req).packet
    actual = solver.calls[-1]
    with steering_bounds(p, None):
        c.compute_control(req.anchor, {"dt": 0.1, "previous_control": req.previous})
    assert actual[:2] == solver.calls[-1][:2]
    assert np.array_equal(actual[2], solver.calls[-1][2])
    rows = steering_rows(p)
    assert np.allclose(actual[2][rows], 0.09)
    with pytest.raises(RuntimeError):
        with steering_bounds(p, 0.027):
            assert p.ubg[rows[0]] == 0.027
            raise RuntimeError("worker error")
    assert np.array_equal(original, p.ubg)


def test_dense_exact_nodes_fractional_and_projection(core):
    session, _ = core
    token, _ = start(core)
    straight = replace(token, anchor=(3.0, 0.0, 0.0, 0.0, 0.0, 0.0))
    packet = success(straight, session).packet
    t = packet.timestamps[1]
    timeline = Timeline((packet,))
    assert preceding_step(timeline, t, 0.1).elapsed_s == pytest.approx(0.1)
    assert preceding_step(timeline, t + 0.041, 0.1).elapsed_s == pytest.approx(0.041)
    assert np.array_equal(packet.sample(t)[0], packet.states[1])
    x = packet.sample(t + 0.041)[0]
    assert x[4] == pytest.approx(packet.states[1, 4] + 3 * 0.041)
    np.testing.assert_array_equal(packet.sample(t + 0.041)[2], np.zeros(4))
    controls = packet.controls.copy()
    controls[1, 0] = -0.2
    modified = replace(packet, controls=controls)
    # At the first predicted transition, a conflicting negative target selects the low endpoint.
    assert (
        preview_limit(Timeline((modified,)), t - 0.01, 0.0, 0.3, session._tracker, 0.005, 0.2)
        == -0.01
    )
    with pytest.raises(ValueError):
        packet.sample(packet.horizon_end_time + 0.001)


def test_jitter_startup_application_and_backup_source_switch(core):
    session, _ = core
    token, _ = start(core)
    t = token.stitch_ns + 500_000
    sample(session, t, 2, (3, 0, 0, 0, 0.47, 0), latency=100_000)
    now = t + 100_000
    result = session.publication(now)
    assert result.health.nominal_ready and result.proposal.plan_id == token.plan_id
    assert session.take_publication(result, now) is result
    assert session.take_publication(result, now) is None
    assert session.observe_selection(selection(session, result.proposal, now), now)
    permit = session.check_application(now + 5_000_000)
    assert permit.native == result.proposal.command
    with pytest.raises(ValueError, match="APPLICATION_AUTHORITY_UNAVAILABLE"):
        session.check_application(now + 5_000_000)
    sample(session, t + 10_000_000, 3, (3, 0, 0, 0, 0.50, 0), latency=10_000)
    now = t + 10_010_000
    second = session.publication(now)
    assert second.proposal is not None
    assert session.observe_selection(selection(session, second.proposal, now), now)
    latch(session, now + 1_000_000, 1, source="BACKUP")
    with pytest.raises(ValueError):
        session.check_application(now + 5_000_000)
    sample(session, t + 20_000_000, 4, (3, 0, 0, 0, 0.53, 0))
    assert session.publication(t + 20_000_000).health.nominal_ready


def test_refused_activation_invalidates_child_and_reset_rejects_stale(core):
    session, _ = core
    token, child = start(core)
    t = token.stitch_ns
    sample(session, t, 2, (3, 0, 0, 0, 2.0, 0))
    assert session.publication(t).proposal is None
    assert not session._queued and session._seed is None
    assert session.complete(success(child, session), t, lambda: t) is None
    assert session.service(t) is None
    session.reset(t)
    assert session.complete(success(child, session), t, lambda: t) is None
    assert session.service(t) is None
    latch(session, t + 1, 1, source="BACKUP")
    sample(session, t + 1, 2)
    new = session.service(t + 1)
    assert new.epoch != child.epoch and new.warm_seed is None


def test_late_completion_retains_only_original_incumbent_lease(core):
    session, _ = core
    token, child = start(core)
    t = token.stitch_ns
    sample(session, t, 2, (3, 0, 0, 0, 0.47, 0))
    assert session.publication(t).health.nominal_ready
    near = child.stitch_ns - 3_000_000
    sample(session, near, 3, (3, 0, 0, 0, 0.82, 0))
    assert session.publication(near).proposal.valid_until_ns == child.stitch_ns
    assert session.complete(success(child, session), child.stitch_ns + 1, lambda: None) is None
    now = child.stitch_ns + 8_000_002
    sample(session, now, 4, (3, 0, 0, 0, 0.85, 0))
    p = session.publication(now)
    assert p.proposal is not None and not p.health.nominal_ready
    assert p.proposal.plan_id == token.plan_id
    assert p.health.preparation == "PREPARATION_OVERDUE"
    end = token.stitch_ns + 800_000_000
    assert session.publication(end).proposal is None
    assert session.service(end) is None


def test_commit_clock_late_even_when_visibility_on_time(core):
    session, _ = core
    latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    request = session.service(EPOCH)
    assert (
        session.complete(
            success(request, session), request.stitch_ns, lambda: request.stitch_ns + 1
        )
        is None
    )
    assert session._preparation == "COMMITMENT_OVERDUE"
    assert not session._timeline.packets


def test_lightweight_domain_with_frozen_plant_boundaries(core):
    session, _ = core
    e = session._eligibility
    plant = DynamicBicycleV2(e.parameters, e.track, tire_physics=e.tire)
    for speed in (0.5 - 2e-10, 0.5 - 0.5e-10, 0.5, 6.0, 6.0 + 0.5e-10, 6.0 + 2e-10):
        for u in ((0.0, 0.0), (-0.4, -3.0), (0.4, 2.0), (0.4 + 2e-10, 2.0), (0.0, 2.0001)):
            state = (speed, 0, 0, 0, 0, 0)
            try:
                actual = plant.diagnostics(state, u)
            except ValueError:
                with pytest.raises(ValueError):
                    e.state(state)
                    e.command(u)
            else:
                assert max(actual.front_combined_utilization, actual.rear_combined_utilization) <= 1
                e.state(state)
                e.command(u)
    with pytest.raises(ValueError, match="CORRIDOR"):
        e.state((3, 0, 0, 0, 0, e.track.sample(0.0).left_width))


def test_exact_simulation_application_aliases_and_one_use(core):
    session, _ = core
    token, _ = start(core)
    port = ExactNativeSimulationPort(
        session,
        clock="fixture",
        frame="map",
        track_id="synthetic_grand_prix_v1",
        producer="fixture-actuator",
        epoch="boot",
        endpoint_id="exact-test",
    )
    t = token.stitch_ns
    sample(session, t, 2, (3, 0, 0, 0, 0.47, 0))
    p = session.publication(t).proposal
    assert session.observe_selection(selection(session, p, t), t)
    out = port.prepare_application(t + 5_000_000)
    ack = {k: out[k] for k in ("schema", "session", "endpoint_id", "application_id", "proposal_id")}
    ack.update(
        application_time=out["time"],
        disposition="exact_native_latch",
        native_latched=dict(out["command"]),
    )
    port.acknowledge(ack, valid_until_ns=t + 100_000_000)
    with pytest.raises(ValueError, match="NO_PENDING_APPLICATION"):
        port.acknowledge(ack, valid_until_ns=t + 100_000_000)


def test_disabled_sirl_nominal_object_request_and_command_parity(core, tmp_path):
    from apex.control.m1._sirl.acceleration.config import AccelerationBasis
    from apex.control.m1._sirl.basis import PeriodicBasis
    from apex.control.m1._sirl.velocity.config import VelocityBasis

    session, solver = core
    original = session.reference
    length = original.length
    bases = dict(
        lateral=PeriodicBasis(length),
        velocity=VelocityBasis(length),
        acceleration=AccelerationBasis(length),
    )
    token, _ = start(core)
    before = session.worker.prepare(token)
    request_before = solver.calls[-1][:2]
    channels = session.advisory_channels(bases, None)
    after = session.worker.prepare(token)
    assert before.reason == after.reason and request_before == solver.calls[-1][:2]
    assert channels.references()[1] is original is session.reference
    assert not any(channels.state()["enabled"].values())
    assert channels._provider is None

    def never_fit(*args, **kwargs):
        pytest.fail("disabled channel attempted preparation")

    assert channels.bind_channel_interfaces(
        lateral_admission=never_fit,
        velocity_preparation=never_fit,
    ) == ("lateral", "velocity", "acceleration")
    checkpoint = tmp_path / "disabled.json"
    channels.save_checkpoint(checkpoint)
    channels.restore_checkpoint(checkpoint)
    channels.rollback()
    for name, basis in bases.items():
        with pytest.raises(ValueError, match="disabled"):
            channels.prepare_update(name, object())
        provider = channels.provider()
        assert (
            channels.export(
                name,
                np.zeros(basis.count),
                provider_id=provider.id,
                basis_id=basis.id,
            )
            is original
        )
        with pytest.raises(ValueError, match="identity"):
            channels.export(name, np.zeros(basis.count), provider_id="wrong", basis_id=basis.id)
    t = token.stitch_ns
    sample(session, t, 2, (3, 0, 0, 0, 0.47, 0))
    assumed = session.publication(t).proposal
    assert assumed.command == (0.0, 0.0)
    session.reset(t)
    assert channels.references()[1] is original and not any(channels.state()["enabled"].values())
    assert channels._provider is None
    record = json.loads(checkpoint.read_text())
    record["state"]["enabled"]["velocity"] = True
    checkpoint.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="disabled nominal checkpoints"):
        channels.restore_checkpoint(checkpoint)


def test_import_boundary_and_no_wrong_host_native_load(core, monkeypatch, tmp_path):
    session, solver = core
    monkeypatch.setattr("apex.control.m1.native.platform.system", lambda: "Darwin")
    with pytest.raises(RuntimeError, match="Linux ARM64 ABI"):
        load(solver.problem, tmp_path, profile.PI_SEAL)
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import apex.control.m1.factory; import apex.control.m1.ports; "
            "assert not any(m.startswith(('experiments', 'apex.control.m1._sirl', 'matplotlib', "
            "'apex.simulation', 'apex.physics_v2.plant')) for m in sys.modules)",
        ],
        check=True,
    )


def test_worker_success_uses_real_admission_and_gains(core, monkeypatch):
    session, solver = core
    p = solver.problem

    def feasible_result(request):
        preview = request.parameters[8:107].reshape(11, 9, order="F")
        x = [request.parameters[:6]]
        u = np.zeros((2, 8))
        for k in range(8):
            state, _ = p.transition(x[-1], u[:, k], preview[0, k])
            x.append(np.asarray(state).ravel())
        x = np.asarray(x).T
        # This raw feasible residual is allowed only within the unchanged bound tolerance.
        x[4, 0] -= 1e-10
        assert np.allclose(p.ubg[steering_rows(p)], 0.09)
        return SolverResult(True, "Feasible_fixture", p.pack(x, u, np.zeros((2, 9))), {})

    monkeypatch.setattr(solver, "solve", feasible_result)
    latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    request = session.service(EPOCH)
    bounds = p.ubg.copy()
    result = session.worker.prepare(request)
    assert result.packet is not None, result.reason
    assert result.packet.states[0, 4] == request.anchor[4] > 0
    assert result.packet.gains.shape == (80, 4)
    assert np.array_equal(p.ubg, bounds)
    assert session.worker._controller.solution is None
    assert session._seed is None


def test_exact_simulation_provenance_ingress(core):
    from apex.control.m1.simulation_wire import SCHEMA, STATES

    session, _ = core
    port = ExactNativeSimulationPort(
        session,
        clock="fixture",
        frame="map",
        track_id="synthetic_grand_prix_v1",
        producer="fixture-actuator",
        epoch="boot",
        endpoint_id="fixture",
    )
    external = NativeLatch(
        "fixture-actuator",
        "boot",
        4,
        EPOCH,
        EPOCH + 50_000_000,
        "fixture",
        "BACKUP",
        None,
        0.01,
        -0.05,
    )
    port.observe_external_latch(external, EPOCH)
    wire = dict(
        schema=SCHEMA,
        sample_id=0,
        valid_time=EPOCH / 1e9,
        event_time=EPOCH / 1e9,
        arrival_time=EPOCH / 1e9,
        clock_id="fixture",
        frame_id="map",
        track_id="synthetic_grand_prix_v1",
        state=dict(zip(STATES, (3, 0, 0, 0, 0, 0))),
        health=dict(valid=True, status="healthy"),
    )
    assert port.observe_feedback(wire, EPOCH)
    assert session.service(EPOCH).previous == external.native
    wire["clock_id"] = "translated_gym"
    with pytest.raises(ValueError, match="FEEDBACK_IDENTITY_MISMATCH"):
        port.observe_feedback(wire, EPOCH)
    assert session._io.feedback_at(EPOCH) is None


def test_async_worker_ros_wake_timer_and_inhibition(core, monkeypatch):
    session, _ = core

    class Message:
        def __init__(self, data=None):
            self.data = data
            self.header = SimpleNamespace(stamp=stamp(0), frame_id="")
            self.drive = SimpleNamespace()

    for module, name in (
        ("std_msgs.msg", "String"),
        ("apex_msgs.msg", "StateEstimate"),
        ("ackermann_msgs.msg", "AckermannDriveStamped"),
    ):
        monkeypatch.setitem(sys.modules, module, SimpleNamespace(**{name: Message}))

    class Node:
        def __init__(self):
            self.stamp = EPOCH
            self.wake = Event()
            self.timers = []
            self.messages = {}

        def get_clock(self):
            return SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=self.stamp))

        def create_publisher(self, _, topic, depth):
            assert depth == 10
            self.messages[topic] = []
            return SimpleNamespace(publish=self.messages[topic].append)

        def create_subscription(self, *args):
            return args

        def create_guard_condition(self, owner):
            self.on_wake = owner
            return SimpleNamespace(trigger=self.wake.set)

        def create_timer(self, interval, callback):
            timer = SimpleNamespace(interval=interval, callback=callback, cancel=lambda: None)
            self.timers.append(timer)
            return timer

        def destroy_timer(self, timer):
            self.timers.remove(timer)

    def work(token):
        assert resume.wait(3)
        return success(token, session)

    node, resume = Node(), Event()
    monkeypatch.setattr(session.worker, "prepare", work)
    port = SessionRosPort(node, session)
    try:
        latch(session, EPOCH, 0)
        sample(session, EPOCH, 0)
        port.service(publish=True)
        assert session._pending is not None and node.timers
        assert not node.wake.is_set()
        # The world advances while the worker is in flight.
        node.stamp += 117_000_000
        sample(session, node.stamp, 1, (3, 0, 0, 0, 0.35, 0))
        resume.set()
        assert node.wake.wait(3)
        node.on_wake()
        first = session._queued[0][0]
        assert session._pending.plan_id == 2
        node.stamp = first.stitch_ns
        sample(session, node.stamp, 2, (3, 0, 0, 0, 0.48, 0))
        port.service(publish=True)
        assert node.messages["/drive_proposed"][-1].header.frame_id == "map"
        node.stamp += 1
        port._latch(Message(data="{}"))
        health = json.loads(node.messages["/control/status"][-1].data)
        assert health["eligibility"] == "INHIBITED"
    finally:
        resume.set()
        port.close()


def test_retained_preview_request_and_packet_correspondence(core, monkeypatch):
    """Consume two already-run raw outputs and original requests without rerunning solves."""
    session, solver = core
    p = solver.problem
    path = (
        ROOT / "docs/computation/architecture_closure/tracking_recovery" / "screens_and_laps.tar.gz"
    )
    rows = {}
    with tarfile.open(path) as archive:
        for line in archive.extractfile("lap/execution.jsonl"):
            row = json.loads(line)
            fields = row["payload"]
            if row["kind"] in (
                "original_backend",
                "optimizer_output",
                "original_candidate",
                "asap_release",
            ):
                rows[row["kind"], fields["plan_id"]] = fields
            if ("asap_release", 1) in rows:
                break
    release = rows["asap_release", 1]
    seed = None
    for number in (0, 1):
        backend = rows["original_backend", number]
        historical = rows["original_candidate", number]
        reference = backend["request"]

        def admitted_fixture(request):
            for actual, key in ((request.initial, "x0"), (request.parameters, "p")):
                np.testing.assert_allclose(actual, reference[key], rtol=1e-13, atol=1e-12)
            for key in ("lbx", "ubx", "lbg", "ubg"):
                old = [float(v["nonfinite"]) if isinstance(v, dict) else v for v in reference[key]]
                np.testing.assert_allclose(getattr(p, key), old, rtol=0, atol=1e-14)
            return SolverResult(True, "Solve_Succeeded", backend["answer"]["x"], {})

        monkeypatch.setattr(solver, "solve", admitted_fixture)
        request = PreparationRequest(
            session.session_id,
            number,
            EPOCH,
            EPOCH + round(historical["planner_release_time"] * 1e9),
            EPOCH + round(historical["intended_handoff_time"] * 1e9),
            (0, EPOCH),
            tuple(historical["source_sampled_state"]),
            tuple(reference["p"][:6]),
            tuple(reference["p"][6:8]),
            EPOCH,
            release["first_steering_bound_rad"] if number else None,
            0 if number else None,
            release["previous_nominal_knot_s"] if number else None,
            seed,
        )
        result = session.worker.prepare(request)
        assert result.packet is not None, result.reason
        np.testing.assert_allclose(result.packet.states, historical["states"], atol=1e-12)
        np.testing.assert_allclose(result.packet.controls, historical["controls"], atol=1e-12)
        np.testing.assert_allclose(result.packet.gains, historical["gains"], rtol=1e-7, atol=1e-5)
        seed = result.warm_seed


def test_startup_forecast_uses_original_estimate_and_piecewise_native_history(core):
    session, solver = core
    first = latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    change = EPOCH + 7_000_000
    second = replace(first, sequence=1, stamp_ns=change, delta_rad=0.005)
    assert session.observe_latch(second, change)
    token = session.service(change + 3_000_000)
    assert token.source_state == (3, 0, 0, 0, 0, 0)
    assert token.history_start_ns == EPOCH and token.previous == second.native
    assert token.predecessor is None and token.warm_seed is None
    x = np.asarray(token.source_state)
    t = EPOCH
    for end, hold in ((change, first), (token.stitch_ns, second)):
        while t < end:
            h = min(5_000_000, end - t)
            k = session.reference.track.sample(x[4]).curvature
            x = np.asarray(session.worker._anchor.step(x, hold.native, k, h / 1e9)[0]).ravel()
            t += h
    np.testing.assert_array_equal(token.anchor, x)
    assert not solver.calls and session._io.history_for(EPOCH, change) == (first, second)
