"""Demand evidence gates and reuse of actual W1-B recordings without new execution."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from experiments.sirl.config import SOURCE, TARGET
from experiments.sirl.velocity.config import VelocityBasis
from experiments.sirl.velocity.observations import ObservationContext, ObservationProvenance
from experiments.sirl.velocity.signal import DemandLap, desired_reduction, from_record


def observation(basis):
    n = len(basis.grid)
    lap = DemandLap(
        "reference",
        "plant",
        basis.grid,
        np.full(n, 0.01),
        np.full(n, 2.0),
        np.full(n, 2.0),
        np.full(n, 0.3),
        np.full(n, 0.9),
        dict(source=SOURCE, scope="controlled_offline_w1_b", synthetic_utilization=True),
    )
    return replace(
        lap,
        context=ObservationContext(
            "fixture-target",
            lap.reference_id,
            "fixture-controller",
            "fixture-nominal",
            lap.plant_id,
            "fixture-timing",
            "fixture-initial",
            "fixture-geometry",
            "fixture-grid",
        ),
        provenance=ObservationProvenance(
            "synthetic_native_fixture", "software-fixture", "software-validated", True, True, True
        ),
    )


def test_one_bounded_physical_signal():
    basis = VelocityBasis(12)
    lap = observation(basis)
    desired, report = desired_reduction(lap, lap, basis)
    np.testing.assert_allclose(desired, 0.25 * 4 * (1 - 0.8 / 0.9))
    assert report["active_stations"] == len(basis.grid)
    assert (
        report["synthetic_force_diagnostics"]
        and not report["physical_telemetry_estimator_available"]
    )


@pytest.mark.parametrize(
    "change",
    [
        "only_error",
        "only_speed_error",
        "no_error",
        "straight",
        "unrepeatable_utilization",
        "wrong_reference",
        "unrepeatable_error",
        "unsupported_scope",
    ],
)
def test_ordinary_deficiency_and_noncomparable_data_cannot_force_slowing(change):
    basis = VelocityBasis(12)
    a = observation(basis)
    b = a
    if change == "only_error":
        a = b = replace(a, utilization=np.full(len(basis.grid), 0.4))
    elif change == "only_speed_error":
        a = b = replace(a, realized_vx_mps=np.full(len(basis.grid), 1.5))
    elif change == "no_error":
        a = b = replace(a, error_m=np.zeros(len(basis.grid)))
    elif change == "straight":
        a = b = replace(a, curvature_1pm=np.zeros(len(basis.grid)))
    elif change == "unrepeatable_utilization":
        b = replace(a, utilization=np.full(len(basis.grid), 0.95))
    elif change == "wrong_reference":
        b = replace(a, reference_id="other")
    elif change == "unrepeatable_error":
        b = replace(a, error_m=a.error_m + 0.001)
    else:
        b = replace(a, provenance=replace(a.provenance, validated=False))
    if change in ("wrong_reference", "unrepeatable_error", "unsupported_scope"):
        with pytest.raises(ValueError):
            desired_reduction(a, b, basis)
    else:
        desired, _ = desired_reduction(a, b, basis)
        assert not np.any(desired)


def test_retained_gamma_one_does_not_force_speed_learning():
    root = Path(__file__).resolve().parents[3]
    folder = root / "results/sirl_w2/runtime" / TARGET
    track, _, track_id = load_track(folder / "track_source.json")
    target = PlanningReference(folder, track, track_id)
    basis = VelocityBasis(track.length)
    first = from_record(
        root / "results/sirl_w1_b/trials/C_B_mismatch_1", target, basis, target_folder=folder
    )
    second = from_record(
        root / "results/sirl_w1_b/trials/C_B_mismatch_2", target, basis, target_folder=folder
    )
    desired, report = desired_reduction(first, second, basis)
    assert report["maximum_observed_utilization"] < 0.8
    assert report["repeatability_rms_m"] == 0
    assert not np.any(desired)
