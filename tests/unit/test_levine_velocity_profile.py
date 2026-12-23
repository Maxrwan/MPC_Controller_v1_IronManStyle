"""Offline reference mathematics on the existing Levine SDK assets."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from scripts.levine_velocity_profile.profile import design, validate
from tools.m1_simulation_sdk._apex_sdk._vendor.planning_adapter.reference import MPCReferenceAdapter
from tools.m1_simulation_sdk._apex_sdk._vendor.planning_adapter.track import ApexTrackAdapter


def test_levine_profile_obeys_linear_loader_bounds_and_periodic_seam():
    assets = Path(__file__).resolve().parents[2] / "tools/m1_simulation_sdk/_apex_sdk/assets"
    track = ApexTrackAdapter.from_yaml(assets / "levine/track.yaml")
    reference = MPCReferenceAdapter(assets / "reference", track)
    shared = json.loads((assets / "shared_vehicle.json").read_text())
    table = reference.table
    table[:, 4] = design(track, reference, shared)
    candidate = SimpleNamespace(table=table, length=reference.length)
    report = validate(track, candidate, shared)
    assert report["velocity_mps"][0] > 1.0
    assert report["velocity_mps"][1] > report["velocity_mps"][0]
    assert report["nominal_lap_s"] < report["baseline_nominal_lap_s"]
    assert np.array_equal(table[-1:, 4], table[:1, 4])
    assert table[0, 4] == table[1, 4]
    assert report["cg_no_slip_steering_rad"] > shared["physical"]["maximum_steering_angle"]
    candidate.table[-1, 4] -= 0.001
    with pytest.raises(ValueError, match="periodic seam"):
        validate(track, candidate, shared)
