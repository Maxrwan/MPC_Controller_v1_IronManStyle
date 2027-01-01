"""Optimizer-free tests of the Lite law and its qualified eligibility inputs."""

from dataclasses import replace
from math import atan, cos, pi, sin
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from apex.control.hybrid.lite import LiteConfig, LiteTracker
from apex.control.m1 import profile
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from apex.track.base import TrackSample


class CircleReference:
    """Constant-angle fixture with a distinct CG racing line inside the centerline."""

    radius = 3.0
    length = 2 * pi * radius
    s = np.linspace(0.0, length, 129)

    def __init__(self, *, target_speed=1.2, offset=0.1):
        self.track = SimpleNamespace(sample=self.sample_track)
        self.target_speed = target_speed
        self.offset = offset

    def sample(self, _progress):
        return {
            "v_ref_mps": self.target_speed,
            "e_y_ref_m": self.offset,
            "e_psi_ref_rad": 0.0,
            "kappa_ref_1pm": 1 / (self.radius - self.offset),
        }

    def sample_track(self, progress):
        station = progress % self.length
        angle = station / self.radius
        return TrackSample(
            station,
            self.radius * cos(angle),
            self.radius * sin(angle),
            angle + pi / 2,
            1 / self.radius,
            0.4,
            0.4,
        )


@pytest.fixture
def config():
    return LiteConfig(
        wheelbase_m=0.3,
        cg_to_rear_m=0.15,
        lookahead_m=0.4,
        kp_per_s=1.5,
        min_speed_mps=0.25,
        max_speed_mps=1.0,
        max_target_speed_mps=0.8,
        max_abs_lateral_error_m=0.2,
        max_abs_heading_error_rad=0.6,
        max_abs_curvature_1pm=3.0,
        max_lateral_demand_mps2=2.0,
    )


@pytest.fixture
def reference():
    return CircleReference()


def test_pursuit_targets_rear_arc_and_requests_native_effort(config, reference):
    radius = reference.radius - reference.offset
    rear = config.cg_to_rear_m
    dtheta = reference.s[1] / reference.radius
    chord = 2 * np.hypot(radius, rear) * sin(dtheta / 2)
    tracker = LiteTracker(reference, replace(config, lookahead_m=chord))
    state = [0.7, 0.03, 0.4, 0.0, 0.0, reference.offset]
    result = tracker.evaluate(state)

    # At one rear-axle arc segment, the target is the second sampled point.
    dx = radius * cos(dtheta) + rear * sin(dtheta) - radius
    dy = radius * sin(dtheta) - rear * cos(dtheta) + rear
    expected_curvature = 2 * -dx / (dx**2 + dy**2)
    assert result.lookahead_progress_m == pytest.approx(reference.s[1])
    assert result.target_speed_mps == 0.8
    np.testing.assert_allclose(
        result.command,
        [
            atan(config.wheelbase_m * expected_curvature),
            config.kp_per_s * (0.8 - state[0]) - state[2] * state[1],
        ],
    )


def test_lower_planning_target_and_external_cap_are_respected(config, reference):
    reference.target_speed = 0.5
    tracker = LiteTracker(reference, config)
    state = [0.7, 0.0, 0.0, 0.0, 0.0, reference.offset]
    ordinary = tracker.evaluate(state)
    restricted = tracker.evaluate(state, speed_limit_mps=0.2)
    assert ordinary.target_speed_mps == 0.5
    assert restricted.target_speed_mps == 0.2
    assert restricted.command[0] == ordinary.command[0]
    assert restricted.command[1] == pytest.approx(config.kp_per_s * (0.2 - state[0]))


def test_seam_lookup_keeps_output_progress_unwrapped(config, reference):
    tracker = LiteTracker(reference, config)
    station = reference.length - 0.02
    state = [0.7, 0.0, 0.0, 0.0, station, reference.offset]
    first = tracker.evaluate(state)
    state[4] += reference.length
    second = tracker.evaluate(state)
    assert first.lookahead_progress_m > reference.length
    assert second.lookahead_progress_m - first.lookahead_progress_m == pytest.approx(
        reference.length
    )
    np.testing.assert_allclose(first.command, second.command)


@pytest.mark.parametrize(
    ("channel", "value"),
    [(0, -0.1), (0, 1.01), (0, np.nan), (3, 1.0), (4, -0.01), (5, 0.4), (5, -0.3)],
)
def test_current_estimate_must_be_in_lite_envelope(config, reference, channel, value):
    state = [0.7, 0.0, 0.0, 0.0, 0.0, reference.offset]
    state[channel] = value
    assert LiteTracker(reference, config).evaluate(state) is None


def test_excessive_curvature_demand_and_behind_target_are_ineligible(config, reference):
    state = [0.7, 0.0, 0.0, 0.0, 0.0, reference.offset]
    assert (
        LiteTracker(reference, replace(config, max_abs_curvature_1pm=0.2)).evaluate(state) is None
    )
    assert (
        LiteTracker(reference, replace(config, max_lateral_demand_mps2=0.02)).evaluate(state)
        is None
    )
    state[3] = pi
    assert (
        LiteTracker(reference, replace(config, max_abs_heading_error_rad=pi)).evaluate(state)
        is None
    )


@pytest.mark.parametrize(
    "change",
    [{"cg_to_rear_m": 0.3}, {"max_target_speed_mps": 1.1}, {"kp_per_s": np.inf}],
)
def test_config_rejects_invalid_geometry_or_limits(config, change):
    with pytest.raises(ValueError, match="Lite"):
        replace(config, **change)


def test_uses_admitted_m1_planning_reference(config):
    folder = Path(__file__).resolve().parents[2] / profile.REFERENCE
    track, _, identity = load_track(folder / "track_source.json")
    reference = PlanningReference(folder, track, identity, feasibility_policy="advisory")
    tracker = LiteTracker(reference, config)
    station = reference.length - 0.01
    desired = reference.sample(station)
    result = tracker.evaluate(
        [0.6, 0.0, 0.0, desired["e_psi_ref_rad"], station, desired["e_y_ref_m"]]
    )
    assert result is not None
    assert result.lookahead_progress_m > reference.length
    assert result.target_speed_mps == min(desired["v_ref_mps"], config.max_target_speed_mps)
