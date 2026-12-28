"""Exercise Lite with the existing APEX plant and simulator, in synthetic SI units."""

import json
from math import asin
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from apex.coordinates.frenet import frenet_to_global
from apex.lite.control import Finished, Limits, PurePursuit, State, Tuning
from apex.lite.control import Path as Reference
from apex.models.vehicle.kinematic import KinematicBicycle
from apex.models.vehicle.parameters import VehicleParameters
from apex.simulation.runner import RunConfig, SimulationRunner
from apex.simulation.timing import LatencyConfig
from apex.state import STATE_NAMES
from apex.track.base import TrackSample
from apex.track.closed_track import ClosedTrack
from apex.track.synthetic import circle_waypoints

SETTINGS = json.loads(
    (Path(__file__).resolve().parents[2] / "configs/apex_lite/example.json").read_text()
)
LIMITS = Limits(**SETTINGS["limits"])
TUNING = Tuning(**SETTINGS["autonomous"])


class Straight:
    length = 4.0

    def sample(self, s):
        return TrackSample(s, s, 0.0, 0.0, 0.0, 0.5, 0.5)


class Plant:
    """Convert native effort to the existing kinematic plant's derivative input."""

    def __init__(self, track):
        p = VehicleParameters(
            "synthetic Lite",
            wheelbase=TUNING.wheelbase_m, lr=TUNING.cg_to_rear_m,
            lf=TUNING.wheelbase_m - TUNING.cg_to_rear_m,
        )
        self.plant = KinematicBicycle(p, track)

    def step(self, state, native, dt):
        delta, effort = native
        return self.plant.step(state, [delta, effort + state[1] * state[2]], dt)


class TestDriver:
    __test__ = False

    def __init__(self, track, closed):
        self.track = track
        self.beta = asin(TUNING.cg_to_rear_m / 3) if closed else 0.0
        rows = []
        for s in np.linspace(0, track.length, 401):
            xy = frenet_to_global(track, s, 0, -self.beta)
            rows.append((s, xy.x, xy.y, xy.psi))
        path = Reference(rows, TUNING.cg_to_rear_m, closed)
        self.source = PurePursuit(TUNING, path, LIMITS)
        self.previous = 0.0

    def request(self, x, t, previous):
        vx, vy, r, epsi, s, ey = x
        xy = frenet_to_global(self.track, s, ey, epsi)
        state = State(xy.x, xy.y, xy.psi, s, vx, vy, r)
        return self.source.request(t, state, SimpleNamespace(delta_rad=previous))

    def compute_control(self, x, context):
        anchor = context.get("previous_control", [self.previous])[0]
        requested = self.request(x, context["time"], anchor)
        command = LIMITS.apply(requested, anchor, context["dt"])
        self.previous = command.delta
        return np.array([command.delta, command.a_cmd])


@pytest.mark.parametrize("closed", [False, True], ids=["straight", "circle-with-offset"])
def test_representative_runs(closed):
    track = (ClosedTrack.from_waypoints(circle_waypoints(3.0), left_width=.5, right_width=.5)
             if closed else Straight())
    driver = TestDriver(track, closed)
    initial = np.array([0, 0, 0, -driver.beta + 0.12 if closed else 0, 0, 0.10 if closed else 0])
    result = SimulationRunner(
        Plant(track), driver, track, RunConfig(duration=25.0 if closed else 7.0, target_laps=1),
    ).run(initial)
    last = result.states[-1]
    first_moving = next(row for row in result.states if row["vx"] >= TUNING.startup_speed_mps)
    settled = [row for row in result.states if row["time"] >= (3.0 if closed else 2.0)]
    settled_speed_error = max(abs(row["vx"] - TUNING.speed_mps) for row in settled)
    evidence = {
        "case": "circle_with_offset" if closed else "straight",
        "start_transition_speed_time_s": first_moving["time"],
        "duration_s": last["time"],
        "final_progress_m": last["s_abs"],
        "max_abs_cross_track_m": max(abs(row["e_y"]) for row in result.states),
        "settled_max_abs_cross_track_m": max(abs(row["e_y"]) for row in settled),
        "settled_max_abs_speed_error_mps": settled_speed_error,
        "proposals": len(result.controls),
    }
    print(json.dumps(evidence))
    assert result.stop_reason == "target_laps"
    with pytest.raises(Finished, match="reference_complete"):
        driver.request([last[key] for key in STATE_NAMES], last["time"], driver.previous)
    assert first_moving["time"] <= 2.0
    assert evidence["settled_max_abs_cross_track_m"] <= (0.07 if closed else 0.04)
    if closed:
        assert evidence["max_abs_cross_track_m"] <= 0.20
    assert evidence["settled_max_abs_speed_error_mps"] <= 0.10
    previous = 0
    for row in result.controls:
        assert abs(row["delta"]) <= LIMITS.steering_rad
        assert abs(row["delta"] - previous) <= LIMITS.steering_rate_radps * 0.01
        assert LIMITS.min_a_cmd_mps2 <= row["a_cmd"] <= LIMITS.max_a_cmd_mps2
        previous = row["delta"]


@pytest.mark.parametrize("mode", ["zero", "injected", "measured"])
def test_existing_simulator_timing(mode):
    track = Straight()
    driver = TestDriver(track, False)
    result = SimulationRunner(
        Plant(track), driver, track, RunConfig(duration=0.12, latency=LatencyConfig(mode, 0.025)),
    ).run(np.array([0.4, 0, 0, 0, 0, 0]))
    first = result.events[0]
    assert result.failure is None
    assert first["application_time"] is not None
    assert first["delta_s_abs"] >= 0
    if mode == "zero":
        assert first["delta_s_abs"] == 0 and first["missed_releases"] == 0
    elif mode == "injected":
        assert first["missed_releases"] == 2
        assert first["delta_s_abs"] == pytest.approx(0.01)
        assert result.timing["missed_deadlines"] > 0
        assert all(row["a_cmd"] == 0 for row in result.states if row["time"] < 0.025)
    else:
        assert first["latency"] == first["solve_time"]
