"""Check actual incumbent V2 force calculations and nominal-only NLP tightening."""

import numpy as np
import pytest

from apex.physics_v2.plant import DynamicBicycleV2
from experiments.a1.runtime import constraint_labels
from experiments.a1_closure.persistent import Blocked
from experiments.a1_closure.reserve import Reserve, ReservedProblem, axle_margin
from experiments.a1_pi.preparation import controller


@pytest.mark.parametrize("value", [0, 1.01, np.nan, True])
def test_invalid_reserve_fractions(value):
    with pytest.raises(Blocked):
        Reserve(utilization=value)


def test_nominal_actuator_and_stage_coverage_preserve_production_problem():
    c, _, _ = controller("G2G10")
    base = c.problem
    original_lbx, original_ubx = base.lbx.copy(), base.ubx.copy()
    profile = Reserve()
    r = ReservedProblem(base, profile)
    assert r.nlp["f"] is base.nlp["f"]
    assert r.equality_count == base.equality_count
    assert r.inequality_count - base.inequality_count == 8 * 17 * 2
    np.testing.assert_array_equal(base.lbx, original_lbx)
    np.testing.assert_array_equal(base.ubx, original_ubx)
    scale = np.tile([profile.steering, profile.longitudinal], 8)
    np.testing.assert_allclose(
        r.lbx[base.nx : base.nx + base.nu], base.lbx[base.nx : base.nx + base.nu] * scale
    )
    np.testing.assert_allclose(
        r.ubx[base.nx : base.nx + base.nu], base.ubx[base.nx : base.nx + base.nu] * scale
    )
    adjusted = [
        i for i, name in enumerate(constraint_labels(base)) if name.endswith(".steering_increment")
    ]
    assert len(adjusted) == 8
    np.testing.assert_allclose(r.ubg[adjusted], base.ubg[adjusted] * profile.steering_rate)
    assert np.all(r.ubg[len(base.ubg) :] == 0)


@pytest.mark.parametrize(
    "command", [np.array([0.0, 0.0]), np.array([0.10, -1.2]), np.array([-0.1, 1.9])]
)
def test_constrained_force_margin_matches_independent_plant(command):
    c, track, initial = controller("G2G10")
    plant = DynamicBicycleV2(c.parameters, track, tire_physics=c.problem.model.tire_physics)
    payload = plant.diagnostics(initial, command)
    expected = np.array([payload.front_combined_utilization, payload.rear_combined_utilization])
    capacities = np.array([payload.front_friction_capacity, payload.rear_friction_capacity])
    calculated = axle_margin(c.problem.model, initial, command, 0.80)
    np.testing.assert_allclose(
        np.asarray(calculated).ravel(),
        capacities**2 * (expected**2 - 0.8**2),
        rtol=1e-10,
        atol=1e-10,
    )
