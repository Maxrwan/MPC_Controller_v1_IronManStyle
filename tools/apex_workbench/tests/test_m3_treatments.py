"""Optimizer-free checks of configuration routes and native treatment boundaries."""

from types import SimpleNamespace

import numpy as np
import pytest

from tools.apex_workbench.m1_lab import robustness, treatments
from tools.apex_workbench.m1_lab.weights import baseline, parse


def test_physics_variations_route_independently():
    effective = []
    for mode in treatments.PHYSICS_MODES:
        prediction, plant, _ = treatments.vehicle_pair({"mode": mode, "values": {"mass": 2.4}})
        effective.append((prediction.mass, plant.mass))
    assert effective == [(2.4, 2.4), (2.0, 2.4), (2.4, 2.0)]
    with pytest.raises(ValueError, match="Unknown"):
        treatments.vehicle_pair({"mode": treatments.PHYSICS_MODES[0], "values": {"wheelbase": 0.6}})
    with pytest.raises(ValueError, match="Exact frozen M1"):
        parse(baseline() | {"treatments": treatments.defaults()})


def test_off_grid_kick_is_queued_once_and_changes_only_its_channel():
    truth = np.array([4.0, 0.0, 0.1, -0.03, 2.0, -0.1])
    kick = treatments.Disturbance(dict(
        mode="Direct plant-state kick", channel="e_y", magnitude=0.05, trigger="time", at=0.703,
    ))
    assert kick.boundary(700_000_000) == 703_000_000
    assert kick.apply(702_999_999, truth, observation=False)[1] is None
    assert kick.apply(703_000_000, truth, observation=True)[1] is None
    updated, event = kick.apply(703_000_000, truth, observation=False)
    np.testing.assert_allclose(updated-truth, [0, 0, 0, 0, 0, 0.05])
    assert event["before"] == truth.tolist()
    assert kick.apply(703_000_001, updated, observation=False)[1] is None


def test_progress_bias_is_one_shot_feedback_and_noise_is_reproducible():
    truth = np.array([4.0, 0.0, 0.1, -0.03, 2.0, -0.1])
    bias = treatments.Disturbance(dict(
        mode="Observation bias", channel="r", magnitude=0.2, trigger="progress", at=2.0,
    ))
    assert bias.apply(0, truth, observation=False)[1] is None
    result, event = bias.apply(10_000_000, truth, observation=True)
    assert event["first"]
    assert result[2] == pytest.approx(0.3)
    assert truth[2] == 0.1
    assert bias.apply(20_000_000, truth, observation=True)[1] is None
    config = dict(mode="Seeded observation noise", channel="vy", magnitude=0.01, seed=42,
                  trigger="time", at=0, duration_s=0.02)
    first, second = [treatments.Disturbance(config) for _ in range(2)]
    for time in (0, 10_000_000):
        a = first.apply(time, truth, observation=True)[1]
        b = second.apply(time, truth, observation=True)[1]
        assert a == b
        assert abs(a["magnitude"]) <= 0.03
    assert first.apply(20_000_000, truth, observation=True)[1] is None


def test_logical_timing_continues_order_and_keeps_nominal_and_pi_startup():
    ordered = treatments.availability({"mode": "Ordered duration sequence", "ms": [143, 310, 135]})
    assert [ordered(i == 0) for i in range(5)] == [143_000_000, 310_000_000, 135_000_000,
                                                  143_000_000, 310_000_000]
    nominal = treatments.availability({"mode": "Frozen M1 nominal"})
    assert [nominal(i == 0) for i in range(4)] == [143_000_000, 143_000_000, 164_000_000, 136_000_000]
    source = treatments.pi_source()
    pi = treatments.availability({"mode": "Retained Pi replay"})
    assert len(source["ms"]) == 260
    assert pi(True) == 143_000_000
    assert pi(False) == round(source["ms"][0]*1e6)


def test_recovery_requires_dwell_without_missing_samples():
    states = [{"time": i/200, "error_y": 0.08 if i < 20 else 0.01} for i in range(81)]
    record = SimpleNamespace(states=states, initial=None, disturbances=[{"first": True, "time": 0.05}])
    assert robustness.recovery(record) == (pytest.approx(0.05), "Dwell observed")
    record.states = states[:50]
    assert robustness.recovery(record)[0] is None
