"""Unchanged real Planning loader/preview and experimental reference/lineage contracts."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.interpolate import PPoly

from apex.config import load_vehicle_parameters
from apex.control.mpc.preview import make_preview
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from experiments.sirl.basis import PeriodicBasis
from experiments.sirl.config import TARGET
from experiments.sirl.reference import build_reference, package_identity
from experiments.sirl.velocity.config import Capability, VelocityBasis, VelocityConfig
from experiments.sirl.velocity.feasibility import certify
from experiments.sirl.velocity.geometry import from_reference, geometry_identity
from experiments.sirl.velocity.history import SequentialHistory
from experiments.sirl.velocity.learner import propose
from experiments.sirl.velocity.reference import build, validate_mode

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def loaded():
    folder = ROOT / "results/sirl_w2/runtime" / TARGET
    track, _, track_id = load_track(folder / "track_source.json")
    target = PlanningReference(folder, track, track_id)
    return folder, track_id, target, PeriodicBasis(track.length), VelocityBasis(track.length)


def capability(mu=1.0):
    # Explicit synthetic Planning envelopes, below the unchanged strict loader's limits.
    return Capability(0.65, 0.85, 1.90, 0.8 * mu * 9.81, 0.30, 0.4, 1.0)


@pytest.mark.parametrize("mode", ["disabled", "lateral_only", "velocity_only", "combined"])
def test_zero_velocity_equivalence_in_all_modes(tmp_path, loaded, mode):
    folder, track_id, target, lateral, velocity = loaded
    lat = np.zeros(lateral.count)
    if mode in ("lateral_only", "combined"):
        lat = 0.002 * np.sin(np.arange(lateral.count) * 2 * np.pi / lateral.count)
    original = package_identity(folder)
    legacy, _ = build_reference(folder, tmp_path / "legacy", target, track_id, lateral, lat)
    result, report = build(
        folder,
        tmp_path / "w2",
        target,
        track_id,
        lateral,
        lat,
        velocity,
        np.zeros(velocity.count),
        capability(),
        mode=mode,
    )
    assert package_identity(tmp_path / "legacy") == package_identity(tmp_path / "w2")
    assert np.array_equal(legacy.splines["v_ref_mps"].c, result.splines["v_ref_mps"].c)
    assert not report["velocity_changed"] and package_identity(folder) == original
    assert result.sample(17)["a_ref_mps2"] == 0


def test_retained_w1_three_update_reference_exact(tmp_path, loaded):
    folder, track_id, target, lateral, velocity = loaded
    retained = ROOT / "results/sirl_w1_b/trials/C_learning_3"
    weights = json.loads((retained / "request.json").read_text())["weights_m"]
    result, report = build(
        folder,
        tmp_path / "retained",
        target,
        track_id,
        lateral,
        weights,
        velocity,
        np.zeros(velocity.count),
        capability(),
        mode="combined",
    )
    assert report["package_sha256"] == package_identity(retained / "reference")
    assert np.array_equal(result.splines["v_ref_mps"].c, target.splines["v_ref_mps"].c)


def test_fixed_and_corrected_geometry_metrics_and_static_scenario(loaded, tmp_path):
    folder, track_id, target, lateral, velocity = loaded
    base_geometry = from_reference(
        target, target.splines["v_ref_mps"], target.splines["v_ref_mps"], velocity, capability()
    )
    reference, _ = build_reference(
        folder,
        tmp_path / "lat",
        target,
        track_id,
        lateral,
        0.002 * np.sin(np.arange(lateral.count) * 2 * np.pi / lateral.count),
    )
    corrected = from_reference(
        reference, target.splines["v_ref_mps"], target.splines["v_ref_mps"], velocity, capability()
    )
    assert corrected.identity != base_geometry.identity
    assert np.max(abs(corrected.q_lower - 1)) > 0.01
    # Strict static feasibility of the proposed lower-grip case; no closed-loop claim.
    speed = target.splines["v_ref_mps"]
    cert = certify(
        speed, speed, speed, velocity, np.zeros(velocity.count), base_geometry, capability(0.25)
    )
    assert cert["accepted"] and cert["combined_planning_upper_mps2"] < 0.8 * 0.25 * 9.81


def test_serialized_velocity_admission_and_real_preview(tmp_path, loaded):
    folder, track_id, target, lateral, velocity = loaded
    lat = np.zeros(lateral.count)
    speed = target.splines["v_ref_mps"]
    geometry = from_reference(target, speed, speed, velocity, capability())
    desired = 0.10 * np.exp(
        -((((velocity.grid - 40 + target.length / 2) % target.length - target.length / 2) / 3) ** 2)
    )
    w, qp = propose(
        velocity, speed, speed, np.zeros(velocity.count), desired, geometry, capability()
    )
    result, report = build(
        folder,
        tmp_path / "v",
        target,
        track_id,
        lateral,
        lat,
        velocity,
        w,
        capability(),
        mode="velocity_only",
    )
    assert qp["changed"] and report["velocity_certificate"]["accepted"]
    assert result.manifest["speed_semantics"] == "body_longitudinal_mps"
    assert result.manifest["acceleration_semantics"] == "omitted"
    assert "a_ref_mps2" not in result.frame
    assert geometry_identity(result) == geometry_identity(target)
    p = load_vehicle_parameters(ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
    preview = make_preview(target.track, p, result, 38, horizon=4, dt=0.05, racing_reference=result)
    assert np.all(preview.values[4] == 0) and np.all(preview.values[10] == 0)
    np.testing.assert_allclose(preview.values[5], preview.values[3] * preview.values[9])
    for i in range(4):
        s = preview.progress[i]
        r = result.sample(s)
        g = target.track.sample(s)
        expected = (
            0.05 * r["v_ref_mps"] * np.cos(r["e_psi_ref_rad"]) / (1 - g.curvature * r["e_y_ref_m"])
        )
        assert preview.progress[i + 1] - s == pytest.approx(expected)
    assert max(result.splines["v_ref_mps"](velocity.grid) - speed(velocity.grid)) < 2e-8


def test_velocity_cannot_reinterpret_lateral_geometry_or_reset(tmp_path, loaded):
    folder, track_id, target, lateral, velocity = loaded
    lat = 0.002 * np.sin(np.arange(lateral.count) * 2 * np.pi / lateral.count)
    with pytest.raises(ValueError, match="Freeze lateral geometry"):
        build(
            folder,
            tmp_path / "bad",
            target,
            track_id,
            lateral,
            lat,
            velocity,
            np.full(velocity.count, 0.01),
            capability(),
            previous=target,
            mode="combined",
        )
    with pytest.raises(ValueError, match="rollback"):
        build(
            folder,
            tmp_path / "reset",
            target,
            track_id,
            lateral,
            np.zeros(lateral.count),
            velocity,
            np.zeros(velocity.count),
            capability(),
            previous_weights=np.full(velocity.count, 0.01),
        )
    lower = PPoly(
        target.splines["v_ref_mps"].c * 0.99, target.splines["v_ref_mps"].x, extrapolate="periodic"
    )
    with pytest.raises(ValueError, match="absent coefficient metadata"):
        build(
            folder,
            tmp_path / "missing_metadata",
            target,
            track_id,
            lateral,
            np.zeros(lateral.count),
            velocity,
            np.zeros(velocity.count),
            capability(),
            previous=SimpleNamespace(splines={"v_ref_mps": lower}),
        )


def test_mode_sequential_lineage_rejection_and_basis_reset(tmp_path, loaded):
    folder, _, _, lateral, velocity = loaded
    history = SequentialHistory(tmp_path / "history", lateral, velocity, package_identity(folder))
    lateral_weights = np.zeros(lateral.count)
    v = np.zeros(velocity.count)
    history.record("baseline", lateral_weights, v, None, "retained", "disabled", {})
    history.record(
        "rejected",
        lateral_weights,
        v + 0.01,
        "baseline",
        "rejected",
        "velocity_only",
        {"reason": "test"},
    )
    assert history.current == "baseline" and not np.any(history.weights[1])
    with pytest.raises(ValueError, match="simultaneous"):
        history.record(
            "coupled",
            lateral_weights + 0.001,
            v + 0.01,
            "baseline",
            "retained",
            "combined",
            {"offline_scientific_eligible": True},
        )
    new_basis = VelocityBasis(velocity.length, replace(VelocityConfig(), knot_spacing_m=1))
    with pytest.raises(ValueError, match="zero reset"):
        history.record(
            "reinterpret",
            lateral_weights,
            v,
            "baseline",
            "retained",
            "disabled",
            {},
            velocity_basis_id=new_basis.id,
        )
    with pytest.raises(ValueError, match="admission alone"):
        history.record(
            "not_science",
            lateral_weights,
            v + 0.01,
            "baseline",
            "retained",
            "velocity_only",
            {"reference_admitted": True},
        )
    assert not (tmp_path / "history/not_science.json").exists()
    stored = json.loads((tmp_path / "history/rejected.json").read_text())
    assert "velocity_weights_m2ps2" in stored and "lateral_weights_m" in stored
    with pytest.raises(ValueError):
        validate_mode("lateral_only", lateral_weights, v + 0.01)
