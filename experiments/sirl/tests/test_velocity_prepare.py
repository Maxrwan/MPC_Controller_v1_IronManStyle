"""Offline orchestration has no automatic execution/retention and preserves prior packages."""

import json
from dataclasses import replace

import numpy as np
import pytest

from experiments.sirl.config import SOURCE, identity
from experiments.sirl.reference import package_identity
from experiments.sirl.tests.test_velocity_reference import capability
from experiments.sirl.tests.test_velocity_reference import loaded as loaded
from experiments.sirl.velocity.observations import ObservationContext, ObservationProvenance
from experiments.sirl.velocity.prepare import prepare
from experiments.sirl.velocity.signal import DemandLap


def observations(loaded):
    folder, _, target, _, basis = loaded
    n = len(basis.grid)
    lap = DemandLap(
        identity(package_identity(folder)),
        "software_fixture_plant",
        basis.grid,
        np.full(n, 0.01),
        target.splines["v_ref_mps"](basis.grid),
        target.splines["v_ref_mps"](basis.grid),
        target.splines["kappa_ref_1pm"](basis.grid),
        np.full(n, 0.4),
        dict(source=SOURCE, scope="controlled_offline_w1_b"),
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


def invoke(output, loaded, first, second, cap):
    folder, track_id, target, lateral, velocity = loaded
    return prepare(
        folder,
        output,
        target,
        track_id,
        lateral,
        np.zeros(lateral.count),
        velocity,
        folder,
        np.zeros(velocity.count),
        cap,
        first,
        second,
    )


def test_no_demand_retains_reference_without_candidate_or_execution(tmp_path, loaded):
    lap = observations(loaded)
    before = package_identity(loaded[0])
    _, weights, record = invoke(tmp_path / "noop", loaded, lap, lap, capability())
    assert record["status"] == "NO_SPEED_DEMAND_EVIDENCE" and not np.any(weights)
    assert not (tmp_path / "noop/reference").exists()
    request = json.loads((tmp_path / "noop/request.json").read_text())
    assert not request["controller_execution_authorized"]
    assert package_identity(loaded[0]) == before


def test_incomparable_demand_and_inadmissible_parent_keep_previous(tmp_path, loaded):
    lap = observations(loaded)
    before = package_identity(loaded[0])
    with pytest.raises(ValueError, match="retained reference"):
        invoke(tmp_path / "wrong", loaded, replace(lap, reference_id="wrong"), lap, capability())
    demanded = replace(lap, utilization=np.full(len(lap.stations_m), 0.9))
    cap = replace(capability(), acceleration_mps2=0.60, braking_mps2=0.80)
    with pytest.raises(ValueError, match="certificate failed"):
        invoke(tmp_path / "parent", loaded, demanded, demanded, cap)
    assert (tmp_path / "wrong/rejected.json").exists()
    assert (tmp_path / "parent/rejected.json").exists()
    assert package_identity(loaded[0]) == before


def test_prepared_candidate_from_software_fixture_does_not_authorize_retention(tmp_path, loaded):
    lap = observations(loaded)
    s = lap.stations_m
    ideal = 0.05 * np.exp(-(((s - 40) / 2) ** 2))
    rho = 0.8 / (1 - ideal / (0.25 * lap.requested_speed_mps**2))
    fixture = replace(lap, utilization=rho)
    _, weights, record = invoke(tmp_path / "candidate", loaded, fixture, fixture, capability())
    assert record["status"] == "REFERENCE_ADMITTED_PENDING_NUMERICAL_REVIEW"
    assert np.any(weights)
    assert not record["scientific_retention_authorized"]
    assert not record["controller_execution_authorized"]
    assert (tmp_path / "candidate/proposal.json").exists()
