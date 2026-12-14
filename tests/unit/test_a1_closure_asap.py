"""Short software-semantic ASAP observations with a stationary-speed V2 fixture."""

from types import SimpleNamespace

import numpy as np
import pytest

from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.tracker import TVLQR, TrajectoryTracker
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.symbolic import SymbolicBicycleV2
from experiments.a1_closure import continual
from experiments.a1_closure.persistent import Blocked
from experiments.a1_closure.stitch import Timeline


def packet(pid, starts=0, initial=None):
    initial = np.array([2.0, 0.0, 0.0, 0.0, 0.0, 0.0]) if initial is None else np.array(initial)
    samples = np.tile(initial, (9, 1))
    samples[:, 4] += np.arange(9) * 0.2
    return TrajectoryPacket(
        pid,
        0.0,
        0.0,
        starts,
        0.0,
        starts + np.arange(9) * 0.1,
        samples,
        np.zeros((8, 2)),
        initial,
        initial,
        "equilibrium_fixture",
        0.0,
        0.0,
        gain_times=starts + 0.01 * np.arange(80),
        gains=np.zeros((80, 4)),
        curvatures=np.zeros(9),
    )


def test_pending_authority_is_used_for_next_nominal_anchor():
    old = packet(0)
    schedule = Timeline((old,))
    x, u, source = schedule.anchor(0.2)
    assert source == 0
    p = packet(1, 0.2, x)
    result = schedule.commit(p, 0.15, x, 0.2)
    assert result.at(0.151).plan_id == 0
    predicted, left, source = result.anchor(0.35)
    assert source == 1 and predicted[4] == pytest.approx(0.7)
    np.testing.assert_array_equal(left, u)
    np.testing.assert_array_equal(result.packets[0].timestamps, old.timestamps)


def test_stitch_input_uses_causal_left_limit_and_wraps_heading():
    from dataclasses import replace

    p = packet(0)
    commands = p.controls.copy()
    commands[0, 0] = 0.01
    commands[1, 0] = 0.02
    p = replace(p, controls=commands)
    schedule = Timeline((p,))
    anchor, preceding, _ = schedule.anchor(0.1)
    assert preceding[0] == pytest.approx(0.01)
    anchor[3] = 2 * np.pi
    assert schedule.commit(packet(1, 0.1, anchor), 0.1, p.sample(0.1)[0], 0.1).at(0.1).plan_id == 1
    with pytest.raises(Blocked) as caught:
        schedule.commit(packet(1, 0.1, anchor), 0.101, p.sample(0.1)[0], 0.1)
    assert caught.value.record["id"] == "AC-ASAP-LATE-01"
    with pytest.raises(Blocked) as caught:
        schedule.anchor(0.81)
    assert caught.value.record["id"] == "AC-ASAP-COVERAGE-01"


@pytest.mark.parametrize("delay", [0.15, 0.2, 0.205])
def test_v2_event_order_and_commitment_before_activation(
    dynamic_vehicle, straight_geometry, monkeypatch, delay
):
    monkeypatch.setattr(continual, "DURATION", 0.61)
    monkeypatch.setattr(continual, "AVAILABILITY", delay)
    track = straight_geometry
    model = SymbolicBicycleV2(dynamic_vehicle)
    plant = DynamicBicycleV2(dynamic_vehicle, track, tire_physics=model.tire_physics)
    tracker = TrajectoryTracker(dynamic_vehicle, [-0.4, -3], [0.4, 2])
    captured = []

    class Planner:
        c = SimpleNamespace(
            problem=SimpleNamespace(model=model, config=SimpleNamespace(dt=0.1, substeps=4))
        )
        inner = SimpleNamespace(gain_builder=TVLQR(model, track))

        def prepare(self, pid, x, t, delay, buffer, local, *, startup=False):
            initial = x if startup else self.inner.predictor.predict(x, t, delay, buffer, local)[0]
            return packet(pid, t + delay, initial), {"plan_id": pid, "release_time": t}

    evidence = SimpleNamespace(append=lambda kind, payload: captured.append((kind, payload)))
    runner = continual.ContinualRunner(plant, Planner(), tracker, track, evidence)
    raw = runner.run(np.array([2.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
    if delay > 0.2:
        assert raw["failure"]["id"] == "AC-ASAP-DEADLINE-01"
        assert runner.buffer.active.plan_id == 0
        assert raw["end_time"] == pytest.approx(0.2)
    else:
        assert raw["failure"] is None and len(raw["handoffs"]) >= 2
        claims = [event for key, event in captured if key == "asap_release"]
        second = claims[1]
        assert second["time"] == pytest.approx(delay)
        assert second["anchor"]["source_plan_id"] == 1
        if delay < 0.2:
            assert second["active_id"] == 0
        else:
            assert second["active_id"] == 1
        assert all(
            row["application_time"] - row["time"] == pytest.approx(0.005) for row in raw["controls"]
        )


def test_failed_candidate_is_disposed_at_logical_availability(dynamic_vehicle, straight_geometry):
    from apex.models.errors import ModelValidationError

    model = SymbolicBicycleV2(dynamic_vehicle)
    tracker = TrajectoryTracker(dynamic_vehicle, [-0.4, -3], [0.4, 2])
    plant = DynamicBicycleV2(dynamic_vehicle, straight_geometry, tire_physics=model.tire_physics)
    captured = []

    class Planner:
        c = SimpleNamespace(
            problem=SimpleNamespace(model=model, config=SimpleNamespace(dt=0.1, substeps=4))
        )
        inner = SimpleNamespace(gain_builder=TVLQR(model, straight_geometry))

        def prepare(self, pid, x, t, delay, buffer, local, *, startup=False):
            if not startup:
                self.inner.predictor.predict(x, t, delay, buffer, local)
                raise ModelValidationError("mock optimizer rejecting candidate before publication")
            return packet(pid, 0, x), {"plan_id": 0, "release_time": 0.0}

    runner = continual.ContinualRunner(
        plant,
        Planner(),
        tracker,
        straight_geometry,
        SimpleNamespace(append=lambda k, v: captured.append((k, v))),
    )
    raw = runner.run(np.array([2.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
    assert raw["failure"]["id"] == "AC-ASAP-PREP-01"
    assert raw["end_time"] == pytest.approx(0.15)
    assert raw["failure"]["active_plan_id"] == 0
    assert not raw["handoffs"] and len(raw["controls"]) >= 10
