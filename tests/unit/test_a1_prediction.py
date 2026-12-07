"""Non-driving V2 compatibility and causal packet/input algebra; no racing or solves."""

from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pytest

from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.prediction import ActuationPredictor, CommittedControlPrefix
from apex.control.trajectory.tracker import TrackerConfig
from apex.coordinates.angles import wrap_angle
from apex.physics_v2.config import load_configuration
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.simulation.prediction_capture import PredictionRelease
from experiments.a1.predictors import Candidate, PlannerAdapter, Release

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def model():
    p, tire, _, _ = load_configuration(ROOT / "configs/vehicles/physics_refinement_v2.json")
    return SymbolicBicycleV2(p, tire)


@pytest.fixture(autouse=True)
def forbid_driving(monkeypatch):
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.physics_v2 import reference
    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.simulation.asynchronous import AsyncRunner

    def forbidden(*args, **kwargs):
        pytest.fail("A1 software checks must not solve, preprocess, step a plant or drive a runner")

    for cls, name in [
        (IpoptSolver, "solve"),
        (DynamicBicycle, "step"),
        (DynamicBicycleV2, "step"),
        (AsyncRunner, "run"),
    ]:
        monkeypatch.setattr(cls, name, forbidden)
    monkeypatch.setattr(reference, "preprocess", forbidden)


def frame(
    model,
    *,
    duration=0.017,
    time=0.0,
    pending=None,
    due=None,
    error=None,
    previous=(0.0, 0.0),
    nominal=(0.1, 0.2),
    feedback=True,
):
    # Packet-protocol fixtures only. Their interpolation is not asserted to be a
    # dynamically exact reference. The A identity probe below uses a straight trim.
    times = np.arange(9) * 0.1
    states = np.zeros((9, 6))
    states[:, 0], states[:, 4] = 2.0, 1.0 + 2 * times
    packet = TrajectoryPacket(
        0,
        0,
        0,
        0,
        0,
        times,
        states,
        np.tile(nominal, (8, 1)),
        states[0],
        states[0],
        "protocol_fixture",
        0,
        0,
        np.arange(80) * 0.01,
        np.tile([1.0, 2.0, 0.1, 0.1], (80, 1)),
        np.zeros(9),
    )
    state = packet.sample(time)[0] + (np.zeros(6) if error is None else error)
    context = PredictionRelease(
        1,
        tuple(state),
        duration,
        CommittedControlPrefix(time, [0.0, 0.0], 0.0, pending, due),
        packet,
        model.parameters,
        TrackerConfig(feedback=feedback),
        (-0.4, -3.0),
        (0.4, 2.0),
    )
    return Release.capture(context, previous)


@pytest.mark.parametrize("method", ["B", "C"])
def test_nominal_nodes_and_all_six_interpolated_channels(model, straight_geometry, method):
    r = frame(model, duration=0.025)
    states = r.context.packet.states.copy()
    states[1] = [2.2, 0.03, 0.1, 0.04, 1.2, 0.02]
    r = replace(r, context=replace(r.context, packet=replace(r.context.packet, states=states)))
    x, u = Candidate(method, model, straight_geometry)(r)
    np.testing.assert_allclose(x, 0.75 * states[0] + 0.25 * states[1], rtol=0, atol=1e-12)
    assert u[0] != r.context.packet.sample(0.025)[1][0]  # Nominal is not preceding applied input.
    node = frame(model, duration=0.1)
    np.testing.assert_array_equal(
        Candidate(method, model, straight_geometry)(node)[0], node.context.packet.states[1]
    )


def test_C_retains_all_six_current_errors_and_uses_own_feedback(model, straight_geometry):
    error = np.array([0.2, 0.001, 0.002, 0.003, 0.01, 0.004])
    r = frame(model, error=error, duration=0.025)
    x, u = Candidate("C", model, straight_geometry)(r)
    expected = r.context.packet.sample(0.025)[0] + error
    expected[3] = wrap_angle(expected[3])
    np.testing.assert_allclose(x, expected, rtol=0, atol=1e-12)
    assert u[1] == pytest.approx(0.0, abs=1e-12)  # Existing speed feedback, not nominal .2.
    assert Candidate("B", model, straight_geometry)(r)[1][1] == 0.2


def test_C_wraps_release_error_and_nominal_target(model, straight_geometry):
    r = frame(model, duration=0.05)
    states = r.context.packet.states.copy()
    states[:, 3] = np.deg2rad([179, -179, -177, -175, -173, -171, -169, -167, -165])
    packet = replace(r.context.packet, states=states)
    actual = packet.sample(0)[0]
    actual[3] = np.deg2rad(-179)
    r = replace(r, context=replace(r.context, packet=packet, state=tuple(actual)))
    assert Candidate("C", model, straight_geometry)(r)[0][3] == pytest.approx(np.deg2rad(-178))


@pytest.mark.parametrize("method", ["B", "C"])
@pytest.mark.parametrize(
    "target,expected",
    [
        (0.014, (0.0, 0.0)),
        (0.015, (0.015, 0.3)),
        (0.017, (0.015, 0.3)),
        (0.025, (0.02, 0.2)),
    ],
)
def test_known_pending_is_applied_before_target_and_busy_ticks_skipped(
    model, straight_geometry, method, target, expected
):
    r = frame(model, duration=target, pending=[0.2, 0.3], due=0.015)
    _, u = Candidate(method, model, straight_geometry)(r)
    # At .02 the elapsed application interval is5ms, so the next request can reach
    # only .02 (not .025). The .025 target has no additional feedback tick.
    np.testing.assert_allclose(u, expected, rtol=0, atol=1e-12)


@pytest.mark.parametrize("method", ["B", "C"])
def test_due_now_and_no_new_target_tick_feedback(model, straight_geometry, method):
    r = frame(model, duration=0, pending=[0.2, 0.3], due=0)
    np.testing.assert_array_equal(Candidate(method, model, straight_geometry)(r)[1], [0.0, 0.3])
    r = frame(model, duration=0.01)
    np.testing.assert_array_equal(Candidate(method, model, straight_geometry)(r)[1], [0.0, 0.0])


def test_A_is_exact_legacy_API_with_actual_tracker_previous(model, straight_geometry):
    r = frame(model, pending=[0.03, 0.1], due=0.005, previous=(0.03, 0.1), nominal=(0.0, 0.0))
    buffer, tracker = r.context.forecast_inputs()
    tracker.previous[:] = r.tracker_previous
    expected = ActuationPredictor(model, straight_geometry).predict(
        r.context.state, 0.0, 0.017, buffer, tracker
    )
    actual = Candidate("A", model, straight_geometry)(r)
    for a, b in zip(actual, expected):
        np.testing.assert_array_equal(a, b)
    tracker.previous[:] = r.context.prefix.applied_control
    different = ActuationPredictor(model, straight_geometry).predict(
        r.context.state, 0.0, 0.017, buffer, tracker
    )
    assert not np.array_equal(actual[0], different[0])  # Guards the accepted baseline distinction.


@pytest.mark.parametrize("method", ["A", "B", "C"])
def test_private_snapshots_repeat_without_input_mutation(model, straight_geometry, method):
    r = frame(model)
    before = asdict(r)
    engine = Candidate(method, model, straight_geometry)
    one, two = engine(r), engine(r)
    for a, b in zip(one, two):
        np.testing.assert_array_equal(a, b)
    assert r.context.state == before["context"]["state"]
    np.testing.assert_array_equal(r.context.packet.states, before["context"]["packet"]["states"])
    np.testing.assert_array_equal(
        r.context.packet.controls, before["context"]["packet"]["controls"]
    )
    assert r.tracker_previous == before["tracker_previous"]
    assert not r.context.packet.states.flags.writeable


@pytest.mark.parametrize("method", ["A", "B", "C"])
def test_fail_closed_on_missing_future_or_exhausted_packet(model, straight_geometry, method):
    engine = Candidate(method, model, straight_geometry)
    r = frame(model)
    for context in [
        replace(r.context, packet=None),
        replace(r.context, estimated_delay=0.801),
        replace(r.context, estimated_delay=-0.01),
        replace(r.context, packet=replace(r.context.packet, actual_completion_time=0.01)),
        replace(r.context, packet=replace(r.context.packet, valid=False)),
    ]:
        with pytest.raises(ValueError):
            engine(replace(r, context=context))


@pytest.mark.parametrize("method", ["A", "B", "C"])
def test_domain_and_parameter_mismatch_are_rejected_without_repair(
    model, straight_geometry, method
):
    r = frame(model)
    engine = Candidate(method, model, straight_geometry)
    bad = list(r.context.state)
    bad[0] = 6.1
    with pytest.raises(ValueError, match="domain"):
        engine(replace(r, context=replace(r.context, state=tuple(bad))))
    with pytest.raises(ValueError, match="parameters differ"):
        engine(replace(r, context=replace(r.context, parameters=replace(model.parameters, mass=3))))
    with pytest.raises(ValueError, match="actuator bounds"):
        engine(replace(r, tracker_previous=(0.5, 0.0)))


def test_adapter_consumes_one_actual_release_and_reports_failure_timing(model, straight_geometry):
    r = frame(model)
    buffer, tracker = r.context.forecast_inputs()
    adapter = PlannerAdapter(Candidate("B", model, straight_geometry))
    adapter.bind(r.context, tracker.previous)
    adapter.predict(r.context.state, 0.0, 0.017, buffer, tracker)
    assert all(v >= 0 for v in adapter.last_timing.values())
    assert all(v >= 0 for v in adapter.capture_timing.values())
    with pytest.raises(ValueError, match="bound release"):
        adapter.predict(r.context.state, 0.0, 0.017, buffer, tracker)
    assert adapter.last_timing is not None
    adapter.bind(r.context, tracker.previous)
    with pytest.raises(ValueError, match="disagrees"):
        adapter.predict(r.context.state, 0.0, 0.02, buffer, tracker)
    assert adapter.release is None and adapter.last_timing is not None


def test_adapter_cannot_silently_enable_prefix_mode(model, straight_geometry):
    r = frame(model)
    buffer, tracker = r.context.forecast_inputs()
    adapter = PlannerAdapter(Candidate("A", model, straight_geometry))
    adapter.bind(r.context, tracker.previous)
    with pytest.raises(ValueError, match="legacy planner call"):
        adapter.predict(
            r.context.state, 0.0, 0.017, buffer, tracker, committed_prefix=r.context.prefix
        )


def test_failed_capture_cannot_reuse_a_previous_release(model, straight_geometry):
    r = frame(model)
    adapter = PlannerAdapter(Candidate("C", model, straight_geometry))
    adapter.bind(r.context, r.tracker_previous)
    with pytest.raises(ValueError, match="nonnegative"):
        adapter.bind(replace(r.context, state=(2.0, 0.0, 0.0, 0.0, -1.0, 0.0)), r.tracker_previous)
    assert adapter.release is None and adapter.capture_timing is not None


def test_B_rejects_reversed_progress_while_C_retains_release_error(model, straight_geometry):
    r = frame(model, error=np.array([0.0, 0.0, 0.0, 0.0, 1.0, 0.0]))
    with pytest.raises(ValueError, match="reverses"):
        Candidate("B", model, straight_geometry)(r)
    assert Candidate("C", model, straight_geometry)(r)[0][4] > r.context.state[4]


@pytest.mark.parametrize("method", ["B", "C"])
def test_target_at_exact_packet_end_is_not_extrapolated(model, straight_geometry, method):
    r = frame(model, duration=0.8)
    np.testing.assert_array_equal(
        Candidate(method, model, straight_geometry)(r)[0], r.context.packet.states[-1]
    )
