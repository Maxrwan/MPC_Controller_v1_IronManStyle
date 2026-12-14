from dataclasses import replace

import numpy as np
import pytest

from experiments.sirl.acceleration.config import AccelerationBasis, AccelerationConfig
from experiments.sirl.acceleration.core import admit, fit, prepare
from experiments.sirl.acceleration.observations import demand
from experiments.sirl.basis import PeriodicBasis
from experiments.sirl.tests.acceleration_fixtures import envelope, observations, shadow
from experiments.sirl.velocity.config import VelocityBasis


def test_reconstruction_units_and_exact_c2_seam():
    b = AccelerationBasis(12)
    w = -0.02 * (1 + np.sin(np.arange(b.count) * 2 * np.pi / b.count))
    np.testing.assert_allclose(b.phi @ w, b.spline(w)(b.grid), atol=1e-15)
    for order in [0, 1, 2]:
        np.testing.assert_allclose(
            b.evaluate([0, b.length], order) @ w, [b.spline(w)(0, order)] * 2, atol=1e-14
        )
    assert b.spec["coefficient_units"] == "m/s^2"
    assert len({b.id, VelocityBasis(12).id, PeriodicBasis(12).id}) == 3
    assert b.id != AccelerationBasis(12, replace(AccelerationConfig(), knot_spacing_m=1)).id


def test_qp_fits_increment_with_continuous_force_and_derivative_bounds():
    b = AccelerationBasis(12)
    env = envelope(b, lower=-0.01)
    w, r = fit(b, b.zeros(), -0.2 * np.exp(-(((b.grid - 6) / 0.5) ** 2)), env)
    assert r["increment_regularized"] and min(w) < -0.001 and max(w) <= 0
    s = np.linspace(0, 12, 10001)
    curve = b.spline(w)
    assert min(curve(s)) >= -0.01 - 2e-8
    assert max(abs(curve(s, 1))) <= b.config.slope_per_s2 + 2e-8
    assert max(abs(curve(s, 2))) <= b.config.second_per_ms2 + 2e-8
    old = np.full(b.count, -0.24)
    w, _ = fit(b, old, -np.ones(len(b.grid)), envelope(b))
    assert min(w) >= -0.25 - 2e-8
    with pytest.raises(ValueError):
        admit(b, np.full(b.count, 0.01), envelope(b))
    with pytest.raises(ValueError):
        admit(b, np.full(b.count, -0.2), envelope(b), b.zeros())


@pytest.mark.parametrize("center", [6.0, 0.2])
def test_shadow_proposal_propagates_upstream_without_changing_velocity(center):
    b = AccelerationBasis(12)
    a, c = observations(b, center=center)
    s = shadow(b)
    before = s.speed.c.copy()
    p = prepare(b, b.zeros(), envelope(b), a, c, s, reference_id="reference")
    assert p.status == "PREPARED" and not p.metrics["velocity_profile_changed"]
    target = np.array(p.metrics["target_mps2"])
    rho = np.array(p.metrics["disposable_shadow_weights_m2ps2"])
    expected = np.minimum(0, -s.basis.evaluate(b.grid + b.config.upstream_m, 1) @ rho / 2)
    np.testing.assert_allclose(target, expected)
    assert np.any(target < -0.001) and max(target) == 0
    if center == 6.0:
        assert b.grid[np.argmin(target)] < center
    np.testing.assert_array_equal(s.speed.c, before)
    admit(b, p.weights, envelope(b), b.zeros())


def test_new_eligibility_accepts_overspeed_but_rejects_invalid_or_nonrepeatable_records():
    b = AccelerationBasis(12)
    a, c = observations(b)
    desired, report = demand(a, c, b)
    assert max(desired) == 0.25 and report["active_stations"] > 0
    no = replace(a, utilization=np.full(len(b.grid), 0.5))
    no2 = replace(c, utilization=no.utilization)
    assert (
        prepare(b, b.zeros(), envelope(b), no, no2, shadow(b), reference_id="reference").status
        == "NO_OP"
    )
    for changed in [
        replace(c, error_m=c.error_m + 0.001),
        replace(c, provenance=replace(c.provenance, complete_lap=False)),
        replace(c, context=replace(c.context, controller_id="changed")),
        a,
    ]:
        with pytest.raises(ValueError):
            demand(a, changed, b)
    with pytest.raises(ValueError):
        prepare(b, b.zeros(), envelope(b), a, c, shadow(b), reference_id="foreign")


def test_solver_failure_and_bad_residual_reject_parent_without_alternative_learning():
    b = AccelerationBasis(12)
    old = b.zeros()

    def fail(*args):
        raise ValueError("injected mathematical solver failure")

    with pytest.raises(ValueError, match="injected"):
        fit(b, old, -np.ones(len(b.grid)), envelope(b), solve=fail)
    np.testing.assert_array_equal(old, b.zeros())
    with pytest.raises(ValueError):
        fit(
            b, old, -np.ones(len(b.grid)), envelope(b), solve=lambda *a: (np.full(b.count, 0.2), {})
        )
