"""Optimizer-free checks of the Experiment C sampled endpoint."""

import numpy as np
import pytest

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.physics_v2.config import load_configuration

from ..cases import StraightChart
from ..plant import FORCE_TOL_N, PlantFailure
from .plant import DiscreteSlipX, parameter_register


def fixture():
    p, *_ = load_configuration(installed_assets() / profile.VEHICLE)
    events = []
    plant = DiscreteSlipX(p, StraightChart(), lambda name, **data: events.append((name, data)))
    return plant, events


def test_effective_nominal_tire_slope_and_load():
    plant, _ = fixture()
    info = parameter_register(plant.parameters)
    assert info["axle_slope_n_rad"] == (45, 45)
    assert info["drive_layout"] == "AllWheelDrive"
    assert info["nominal_contact_load_n"] == (4.903325, 4.903325)
    samples = []
    for slip_angle in (-1e-7, 1e-7):
        state = plant.reset((3, 3 * np.tan(slip_angle), 0, 0, 10, 0))
        result = plant.diagnostics(state, (0, 0))
        samples.append(np.array([result.fyf, result.fyr]))
    assert -(samples[1] - samples[0]) / 2e-7 == pytest.approx([45, 45], abs=1e-7)


def test_exact_latch_and_all_stages_hold_admitted_steering():
    plant, events = fixture()
    x = plant.reset((3, 0, 0, 0, 10, 0))
    x = plant.step(x, (0, 0), 0.005)
    candidate = plant.prepare_latch((0.004, 0.5), 5_000_000)
    assert plant.held == (0, 0)
    plant.commit_latch(candidate)
    assert plant.held == (0.004, 0.5)
    x = plant.step(x, plant.held, 0.003000137)
    result = events[-1][1]
    assert result["end_ns"] == 8_000_137
    assert result["max_residual_n"] <= FORCE_TOL_N
    assert all(q["steer"] == 0.004 for s in result["substeps"] for q in s["stages"])
    assert plant.diagnostics(x, plant.held).front_combined_utilization > 0


def test_rejected_latch_preserves_previous_hold_and_truth():
    plant, _ = fixture()
    x = plant.reset((3, 0, 0, 0, 10, 0))
    x = plant.step(x, (0, 0), 0.001)
    with pytest.raises(PlantFailure, match="sampled"):
        plant.latch((0.004, 0.5), 1_000_000)
    assert plant.held == (0, 0) and plant.truth == tuple(x) and plant.time_ns == 1_000_000
