"""Recipient-side pinned geometry, projection, width and state-domain checks."""

import json
import math
import shutil
from pathlib import Path

import numpy as np
import pytest

from apex.config import load_vehicle_parameters
from apex.models.tire.config import RACING_TIRE_PHYSICS
from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
from apex.sim_ready.reference import admit_resources, load_levine, validate_initial_state

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def levine():
    return load_levine(ROOT)


def test_pinned_resource_identity_and_no_imported_gamma2(levine):
    track, reference = levine
    assert len(admit_resources(ROOT)) == 49
    assert track.length == pytest.approx(62.77379646790066, abs=1e-10)
    assert track.track_hash == "a44e46d238cf50c2" and track.boundary_hash == "4b4ba85fac93f3ba"
    assert len(reference.table) == 1255
    assert not reference.validation["driving_approved"]
    assert not reference.validation["physical_safety_approved"]
    assert np.all(reference.table[:, 4] == 1)


@pytest.mark.parametrize("s", [0, 0.025, 1.5, 20.4, 43.9, 49.35, 62.77])
def test_geometry_frenet_sign_and_wrapped_unwrapped_parity(levine, s):
    from copy import copy

    track, reference = levine
    native = track._track
    x, y, theta, curvature = track.geometry(s)
    np.testing.assert_allclose(
        track.geometry(s + 2 * track.length), (x, y, theta, curvature), atol=1e-10
    )
    assert reference.sample(s + track.length) == pytest.approx(reference.sample(s), abs=1e-10)
    lateral, angle_error = 0.03, 0.04
    X, Y = x - math.sin(theta) * lateral, y + math.cos(theta) * lateral
    query = copy(native)
    query.reset()
    _, wrapped, ey, epsi, _ = query.project(X, Y, theta + angle_error)
    assert ey == pytest.approx(lateral, abs=2e-5)
    assert epsi == pytest.approx(angle_error, abs=3e-3)
    assert abs((wrapped - s + track.length / 2) % track.length - track.length / 2) < 0.005
    assert -math.sin(theta) * (X - x) + math.cos(theta) * (Y - y) == pytest.approx(lateral)


def test_seam_progress_is_not_reset_and_widths_preserve_clipping(levine):
    from copy import copy

    track, reference = levine
    native = copy(track._track)
    native.reset()
    values = []
    for s in [track.length - 0.1, track.length - 0.02, track.length + 0.02]:
        x, y, heading, _ = track.geometry(s)
        values.append(native.project(x, y, heading)[0])
    assert values[-1] > track.length and np.all(np.diff(values) > 0)
    assert reference.sample(track.length - 1e-7) == pytest.approx(reference.sample(0), abs=1e-5)
    assert np.count_nonzero(track._track.left_virtual) == 0
    assert np.count_nonzero(track._track.right_virtual) == 83
    clipped = 0
    for s in track._track.s0:
        left, right = track.raw_widths(s)
        clipped_left, clipped_right = track.left_width(s), track.right_width(s)
        k = track.geometry(s)[3]
        expected_left = min(left, 0.9 / abs(k)) if k > 0 else left
        expected_right = min(right, 0.9 / abs(k)) if k < 0 else right
        assert clipped_left == pytest.approx(expected_left)
        assert clipped_right == pytest.approx(expected_right)
        clipped += clipped_left < left or clipped_right < right
    assert clipped == 36


def test_modified_geometry_or_manifest_rejected(tmp_path):
    target = tmp_path / "resources/sim_ready_v1"
    shutil.copytree(ROOT / "resources/sim_ready_v1", target)
    (tmp_path / "configs/sim_ready").mkdir(parents=True)
    shutil.copyfile(
        ROOT / "configs/sim_ready/resources.json", tmp_path / "configs/sim_ready/resources.json"
    )
    geometry = target / "LEVINE_DATA_EXPORT/track/centerline.csv"
    geometry.write_bytes(geometry.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="resource changed"):
        admit_resources(tmp_path)


def test_initial_candidate_and_invalid_model_states(levine):
    track, reference = levine
    p = load_vehicle_parameters(ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
    validator = DynamicBicycle(p, track, tire_physics=RACING_TIRE_PHYSICS).diagnostics
    state = json.loads((ROOT / "configs/sim_ready/levine_local.json").read_text())["initial_state"]
    assert validate_initial_state(state, track, reference, validator, (0, 0)) == tuple(state)
    for index, value in [(0, 0.3), (0, 6.1), (4, -0.1), (5, 1.8), (3, 1.0)]:
        wrong = state.copy()
        wrong[index] = value
        with pytest.raises(ValueError):
            validate_initial_state(wrong, track, reference, validator, (0, 0))


def test_reference_speed_and_native_force_over_mass_target(levine):
    _, reference = levine
    for s in [0, 0.05, 30, reference.length, 2 * reference.length + 0.01]:
        sample = reference.sample(s)
        assert sample["v_ref_mps"] == 1 and sample["a_ref_mps2"] == 0
    assert reference.manifest["semantics"]["acceleration"] == (
        "omitted_total_longitudinal_force_over_mass_target_zero"
    )
