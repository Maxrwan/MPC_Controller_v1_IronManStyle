import io
import json
import os
import subprocess
import tarfile
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from apex.config import load_vehicle_parameters
from apex.control.mpc.cost import CostScales, stage_components
from apex.control.mpc.preview import make_preview
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from experiments.sirl.acceleration.adapters import (
    NominalProvider,
    compose_with_reference,
    fingerprint,
)
from experiments.sirl.acceleration.config import AccelerationBasis
from experiments.sirl.acceleration.reference import overlay
from experiments.sirl.tests.acceleration_fixtures import FlatReference
from experiments.sirl.w2a.config import capability


def test_zero_omitted_and_explicit_behavior_immutable_overlay():
    for value in [None, 0.2]:
        ref = FlatReference(value)
        provider = NominalProvider(ref, "legacy", (-3, 2), "legacy_pin")
        b = AccelerationBasis(ref.length)
        before = fingerprint(ref)
        assert overlay(provider, b, b.zeros()) is ref
        w = np.full(b.count, -0.02)
        changed = overlay(provider, b, w)
        w[:] = 1
        assert changed(2) == ref(2)
        for s in [0.0, 2.0, 12.0]:
            actual = changed.sample(s)
            expected = ref.sample(s)
            assert actual["a_ref_mps2"] == pytest.approx(expected["a_ref_mps2"] - 0.02)
            assert {k: v for k, v in actual.items() if k != "a_ref_mps2"} == {
                k: v for k, v in expected.items() if k != "a_ref_mps2"
            }
        assert fingerprint(ref) == before and "enrichment" not in changed.manifest
        assert changed.manifest["physical_consistency"] == "NOT_CERTIFIED"
        with pytest.raises(TypeError):
            changed.manifest["physical_consistency"] = "PASS"
        controller = SimpleNamespace(racing_reference=ref, speed_reference=ref, config=object())
        result = compose_with_reference(lambda parent: controller, provider, changed, b)
        assert result.racing_reference is changed and result.speed_reference is ref
        ref.splines["a_ref_mps2"] = ref.splines["v_ref_mps"]
        with pytest.raises(ValueError, match="mutated"):
            provider.validate()


@pytest.fixture(scope="module")
def real_reference():
    root = Path(os.environ["SIRL_TEST_RUNTIME"])
    folder = root / "configs/planning/task007b/gamma_1p000"
    track, _, key = load_track(folder / "track_source.json")
    return PlanningReference(folder, track, key), load_vehicle_parameters(
        root / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
    )


def test_geometric_provider_and_actual_frozen_preview_consume_only_acceleration(real_reference):
    ref, parameters = real_reference
    provider = NominalProvider(
        ref,
        "v2_geometric" if os.environ["SIRL_TEST_PIN"] == "v2" else "geometric",
        (-3, 2),
        "source_pin",
        parameters=parameters,
        geometry_capability=capability(),
    )
    b = AccelerationBasis(ref.length)
    base = provider.nominal
    assert overlay(provider, b, b.zeros()) is base
    changed = overlay(provider, b, np.full(b.count, -0.01))
    a = make_preview(ref.track, parameters, base, 20.0, horizon=8, dt=0.1, racing_reference=base)
    c = make_preview(ref.track, parameters, base, 20.0, horizon=8, dt=0.1, racing_reference=changed)
    np.testing.assert_array_equal(a.progress, c.progress)
    np.testing.assert_array_equal(a.values[:10], c.values[:10])
    np.testing.assert_allclose(c.values[10] - a.values[10], -0.01)
    s = 21.0
    v = ref.splines["v_ref_mps"](s)
    r = ref.sample(s)
    k = ref.track.sample(s).curvature
    expected = (
        v * ref.splines["v_ref_mps"](s, 1) * np.cos(r["e_psi_ref_rad"]) / (1 - k * r["e_y_ref_m"])
    )
    assert base.sample(s)["a_ref_mps2"] == pytest.approx(expected)
    import casadi as ca

    x = ca.DM([2, 0, 0, 0, 0, 0])
    u = ca.DM([0.1, -0.2])
    previous = ca.DM([0, 0])
    components = stage_components(x, u, previous, ca.DM(a.values[:, 0]), CostScales())
    other = stage_components(x, u, previous, ca.DM(c.values[:, 0]), CostScales())
    ar = a.values[10, 0]
    delta = -0.01
    assert float(other[1] - components[1]) == pytest.approx(-2 * delta * (-0.2 - ar) + delta**2)


@pytest.mark.skipif(os.environ.get("SIRL_TEST_PIN") != "v2", reason="Exact V2 runtime only")
def test_v2_real_parent_cache_validated_without_regeneration_or_certificate_transfer(monkeypatch):
    import apex.physics_v2.composition as composition
    import apex.physics_v2.reference as module
    from apex.physics_v2.config import load_configuration

    root = Path(os.environ["SIRL_TEST_RUNTIME"])
    params, tire, _, _ = load_configuration(root / "configs/vehicles/physics_refinement_v2.json")
    folder = root / "configs/planning/synthetic_grand_prix_v1"
    track, _, key = load_track(folder / "track_source.json")
    source = PlanningReference(folder, track, key)
    blob = subprocess.check_output(
        [
            "git",
            "show",
            "2d8697ed5ccb0decc8ec02979328808ae48e1c74:docs/physics_refinement_v2/retained_evidence.tar.gz",
        ]
    )
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as stream:
        payload = json.load(stream.extractfile("physics_refinement_v2/reference_final/cache.json"))
    expected = module.binding(source, params, tire, payload["binding"]["configuration"])
    parent = module.EnrichedReference(source, payload, expected)
    before = fingerprint(parent)
    original = deepcopy(payload)
    provider = NominalProvider(
        parent,
        "v2_enriched",
        (-3, 2),
        "2d8697ed5ccb0decc8ec02979328808ae48e1c74",
        v2_module=module,
        parameters=params,
        tire=tire,
    )
    b = AccelerationBasis(parent.length)
    assert overlay(provider, b, b.zeros()) is parent
    changed = overlay(provider, b, np.full(b.count, -0.01))
    assert not isinstance(changed, module.EnrichedReference)
    for s in [0, 12, 24, parent.length]:
        a, c = parent.sample(s), changed.sample(s)
        assert c["a_ref_mps2"] == pytest.approx(a["a_ref_mps2"] - 0.01)
        assert {k: v for k, v in c.items() if k != "a_ref_mps2"} == {
            k: v for k, v in a.items() if k != "a_ref_mps2"
        }
    # Run the actual unchanged composition factory with constructor spies; no NMPC or plant.
    seen = []
    monkeypatch.setattr(composition, "SymbolicBicycleV2", lambda *a: object())
    monkeypatch.setattr(
        composition, "MPCProblem", lambda *a, **k: SimpleNamespace(nx=2, lbx=[0] * 4, ubx=[1] * 4)
    )
    monkeypatch.setattr(composition, "IpoptSolver", lambda *a: object())

    def controller(*args, **kwargs):
        seen.append(args[4])
        return SimpleNamespace(
            speed_reference=args[4], racing_reference=kwargs["racing_reference"], problem=args[3]
        )

    monkeypatch.setattr(composition, "MPCController", controller)
    monkeypatch.setattr(composition, "TrajectoryTracker", lambda *a: object())
    monkeypatch.setattr(composition, "TrajectoryPlanner", lambda *a: object())
    monkeypatch.setattr(composition, "DynamicBicycleV2", lambda *a, **k: object())
    built = compose_with_reference(
        lambda nominal: composition.compose(params, tire, track, nominal), provider, changed, b
    )
    assert (
        seen == [parent]
        and built[0].racing_reference is changed
        and built[0].speed_reference is parent
    )
    env = provider.envelope(b)
    sample = parent.sample(float(b.grid[20]))
    curvature = parent.track.sample(float(b.grid[20])).curvature
    sigma = (
        sample["v_ref_mps"] * np.cos(sample["e_psi_ref_rad"])
        - sample["vy_ref_mps"] * np.sin(sample["e_psi_ref_rad"])
    ) / (1 - curvature * sample["e_y_ref_m"])
    assert env.q_x[20] == pytest.approx(sample["v_ref_mps"] / sigma)
    assert original == payload and fingerprint(parent) == before
    # A hash-valid cache with a failed original mathematical gate is still rejected.
    bad = deepcopy(original)
    bad["mathematical_gate_pass"] = False
    from apex.physics_v2.config import identity

    bad["sha256"] = identity({k: v for k, v in bad.items() if k != "sha256"})
    failed_parent = module.EnrichedReference(source, bad, expected)
    with pytest.raises(ValueError, match="admission"):
        NominalProvider(
            failed_parent,
            "v2_enriched",
            (-3, 2),
            "v2_pin",
            v2_module=module,
            parameters=params,
            tire=tire,
        )
    parent.payload["mathematical_gate_pass"] = False
    with pytest.raises(ValueError):
        compose_with_reference(
            lambda p: pytest.fail("Factory reached invalid cache"), provider, changed, b
        )


def test_nominal_admission_configuration_cannot_change_under_existing_weights():
    provider = NominalProvider(FlatReference(), "legacy", (-3, 2), "source")
    provider.force_bounds = (-4.0, 3.0)
    with pytest.raises(ValueError, match="configuration"):
        provider.validate()
