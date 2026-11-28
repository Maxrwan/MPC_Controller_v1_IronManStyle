# ruff: noqa: E402
# Scientific imports deliberately follow verified native bootstrap.
"""No-solve composition and bounded canonical scheduler checks; not a controller campaign."""

import json
import os
import runpy
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.environ["APEX_FREQUENCY_STUDY"] = "1"
from tools.apex_workbench import nmpc_weight_worker as native
from tools.apex_workbench.frequency import latency
from tools.apex_workbench.lap import config, worker

runtime = config.v1.frozen.prepare_runtime()
guard, control, environment = native.bootstrap(runtime)
import casadi


def forbidden(*args, **kwargs):
    raise AssertionError("Optimizer creation/execution forbidden in mechanics checks")


casadi.nlpsol = forbidden
from apex.config import load_vehicle_parameters
from apex.control.trajectory.tracker import TrackerConfig, TrajectoryTracker
from apex.models.tire.config import RACING_TIRE_PHYSICS
from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from apex.simulation.diagnostic_timing import DiagnosticTiming

original_runner = AsyncRunner.run
AsyncRunner.run = forbidden
if "--pi-only" in sys.argv:
    import hashlib

    raw = json.dumps(
        [
            {"plan_id": i, "startup": i == 0, "prepare_wall_s": delay}
            for i, delay in enumerate([0.9, 0.035, 0.155, 0.045])
        ]
    )
    trace = {
        "schema": latency.ROW_SCHEMA,
        "capture_id": "SOFTWARE_FIXTURE_NOT_PI_EVIDENCE",
        "hardware": "Raspberry Pi 5",
        "measurement": "complete_preparation_wall",
        "units": "s",
        "source_name": "fixture.json",
        "source_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "source_json_utf8": raw,
        "values_pointer": "",
        "skip_startup_entries": 1,
        "duration_field": "prepare_wall_s",
        "repeat_observed": True,
        "provenance": {"classification": "SOFTWARE_FIXTURE_NOT_PI_EVIDENCE"},
    }
    value = config.defaults(duration=5)
    value["experiment"].update(frequency_hz=3, latency_profile="pi5", pi5_trace=trace)
    parts = worker.resolve(value)
    assert parts[3].horizon == 8 and parts[3].dt == 0.1
    assert parts[4].planner_dt == 1 / 3 and parts[4].tracker_dt == 0.01
    assert [parts[5].planner_delay(i) for i in range(1, 10)] == [0.035, 0.155, 0.045] * 3
    assert len(parts[5].planner) == 8001
    assert parts[5].codriver_delay(0) == 0.005
    latency.validate_snapshot(value["experiment"], parts[-1])
    print(
        json.dumps(
            {
                "pi_composition": True,
                "frequency_hz": 3,
                "genuine_optimizer_calls": 0,
                "native_control": control,
                "scope": "Software fixture, not Pi observations",
            }
        )
    )
    raise SystemExit(0)
base = worker.resolve(config.defaults())
assert base[3].horizon == 8 and base[3].dt == 0.1
base_sim = asdict(base[4])
base_sim.pop("planner_dt")
for hz in (10, 5, 4, 3):
    value = config.defaults(duration=5)
    value["experiment"]["frequency_hz"] = hz
    parts = worker.resolve(value)
    assert parts[4].planner_dt == 1 / hz
    assert parts[4].tracker_dt == 0.01 and parts[4].plant_dt == 0.005
    assert asdict(parts[3]) == asdict(base[3])
    sim = asdict(parts[4])
    sim.pop("planner_dt")
    sim["duration"] = 10
    assert sim == base_sim
    assert parts[5] == base[5]
    latency.validate_snapshot(value["experiment"], parts[-1])

# The existing canonical chronology unit-test planner is an optimizer-free oracle.
# NumPy DynamicBicycle, actual TVLQR tracker, buffer and original AsyncRunner are real.
StraightPlanner = runpy.run_path(str(ROOT / "tests/unit/test_async_chronology.py"))[
    "StraightPlanner"
]
fixtures = runpy.run_path(str(ROOT / "tests/conftest.py"))
track = fixtures["straight_geometry"].__wrapped__()
p = load_vehicle_parameters(runtime / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
AsyncRunner.run = original_runner


def run(hz, mode="injected", imposed=None):
    sim = AsyncConfig(
        duration=0.8,
        laps=2,
        planner_dt=1 / hz,
        latency_mode=mode,
        injected_delay=0.025,
        codriver_delay=0.005,
    )
    return AsyncRunner(
        DynamicBicycle(p, track, tire_physics=RACING_TIRE_PHYSICS),
        StraightPlanner(),
        TrajectoryTracker(p, [-0.4, -2], [0.4, 2], TrackerConfig()),
        track,
        sim,
        timing=imposed,
    ).run([2.0, 0, 0, 0, 0, 0])


for hz in (10, 5, 4, 3):
    for mode in ("zero", "injected", "measured"):
        raw = run(hz, mode)
        assert raw["failure"] is None and raw["states"][-1]["s_abs"] > 1.5
        recurring = [r for r in raw["plans"] if r["startup"] is False]
        assert len(recurring) == sum(k / hz < 0.8 - 1e-10 for k in range(1, 9))
        for k, row in enumerate(recurring, 1):
            assert abs(row["release_time"] - k / hz) < 1e-12
        assert all(
            abs((b["time"] - a["time"]) - 0.01) < 1e-12
            for a, b in zip(raw["controls"], raw["controls"][1:])
        )
        assert all(
            0 < b["time"] - a["time"] <= 0.005 + 1e-12
            for a, b in zip(raw["states"], raw["states"][1:])
        )
        if hz == 3:
            assert any(
                abs(row["release_time"] / 0.01 - round(row["release_time"] / 0.01)) > 0.1
                for row in recurring
            )
pi = DiagnosticTiming("replay", (0.035, 0.155, 0.045), (0.005,) * 1000)
raw = run(10, imposed=pi)
assert raw["misses"] and raw["stop_reason"] == "diagnostic_trace_exhausted"
assert [r["physical_delay"] for r in raw["plans"] if r["startup"] is False] == [0.035, 0.155, 0.045]
assert all(r["planner_total_time"] == 0.017 for r in raw["plans"])
print(
    json.dumps(
        {
            "frequencies_checked": [10, 5, 4, 3],
            "latency_modes_checked": ["zero", "injected", "measured"],
            "genuine_optimizer_calls": 0,
            "three_hz_off_grid": True,
            "busy_misses_preserved": True,
            "pi_replay_exhaustion_preserved": True,
            "native_control": control,
            "environment": environment,
            "frozen_imports": guard.audit(),
            "scope": (
                "Software chronology and configuration only; no genuine NMPC "
                "solve, Pi measurement, closed-loop qualification, or frequency "
                "recommendation"
            ),
        }
    )
)
