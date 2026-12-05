"""Analytical spatial mechanics and constrained polynomial behavior; no vehicle simulation."""

from dataclasses import replace

import numpy as np
import pytest
from scipy.interpolate import CubicSpline, PPoly

from experiments.sirl.basis import PeriodicBasis
from experiments.sirl.config import LearningConfig
from experiments.sirl.velocity.config import Capability, VelocityBasis, VelocityConfig
from experiments.sirl.velocity.feasibility import certify
from experiments.sirl.velocity.geometry import Geometry
from experiments.sirl.velocity.learner import propose
from experiments.sirl.velocity.polynomial import basis_bernstein, bernstein, partition
from experiments.sirl.velocity.reference import kinematics, speed_polynomial


def constant_speed(length=20.0, speed=2.0):
    return CubicSpline([0, length / 2, length], [speed] * 3, bc_type="periodic")


def straight(basis, speed):
    knots = partition(basis.length, speed.x, np.arange(basis.count + 1) * basis.h, spacing=0.1)
    n = len(knots) - 1
    return Geometry(knots, np.ones(n), np.ones(n), np.zeros(n), np.zeros(n), "analytic_straight")


def limits(acceleration=0.03, braking=0.09):
    return Capability(acceleration, braking, 1.9, 7.8, 0.3, 0.4, 1.0)


@pytest.mark.parametrize("q,a", [(1, 0.6), (1, -0.8), (0.8, 0.6), (1.2, -0.8)])
def test_analytical_constant_acceleration_with_path_metric(q, a):
    s = np.linspace(0, 0.5, 21)
    z = 4 + 2 * q * a * s
    speed, actual = kinematics(z, np.full(len(s), 2 * q * a), np.full(len(s), q))
    np.testing.assert_allclose(speed**2, z)
    np.testing.assert_allclose(actual, a)
    dz = 0.25
    distance = dz / (2 * q * abs(a))
    assert 2 * q * abs(a) * distance == pytest.approx(dz)


def test_units_and_distinct_basis_identity():
    v = VelocityBasis(20)
    lateral = PeriodicBasis(20, LearningConfig())
    assert v.count == lateral.count and v.id != lateral.id
    assert v.spec["coefficient_units"] == "m^2/s^2"
    w = np.full(v.count, 0.2)
    np.testing.assert_allclose(v.phi @ w, 0.2)
    assert np.sqrt(4 - (v.phi @ w)[0]) == pytest.approx(np.sqrt(3.8))
    assert VelocityBasis(20, replace(VelocityConfig(), knot_spacing_m=1)).id != v.id


def test_bernstein_basis_and_derivative_match_continuous_spline():
    basis = VelocityBasis(12)
    knots = partition(12, np.arange(basis.count + 1) * basis.h, spacing=0.13)
    w = 0.1 * np.cos(np.arange(basis.count) * 2 * np.pi / basis.count)
    for order, degree in [(0, 6), (1, 5)]:
        controls = basis_bernstein(basis, knots, degree, derivative=bool(order)) @ w
        expected = bernstein(basis.spline(w).derivative(order), knots, degree)
        np.testing.assert_allclose(controls, expected, atol=2e-12)


def test_asymmetric_propagation_and_periodic_seam():
    basis = VelocityBasis(20)
    speed = constant_speed()
    s = basis.grid
    distance = (s - 0.1 + 10) % 20 - 10
    desired = 0.24 * np.exp(-((distance / 0.45) ** 2))
    w, report = propose(
        basis, speed, speed, np.zeros(basis.count), desired, straight(basis, speed), limits()
    )
    correction = basis.phi @ w
    assert report["changed"] and report["maximum_constraint_violation"] < 2e-8
    assert min(correction) > -2e-8 and max(correction) <= 0.25
    # The seam crossing correction extends to both sides and recovers more slowly downstream.
    assert correction[-3] > 0.005 and correction[3] > 0.005
    assert correction[(s > 1) & (s < 3)].sum() > correction[(s > 17) & (s < 19)].sum()
    polynomial, _ = speed_polynomial(speed, basis, w)
    geometry = straight(basis, polynomial)
    cert = certify(polynomial, speed, speed, basis, w, geometry, limits())
    assert cert["accepted"] and cert["acceleration_upper_mps2"] <= 0.03 + 2e-8
    assert cert["braking_upper_mps2"] <= 0.09 + 2e-8


def test_overlapping_supports_and_reduction_only_second_increment():
    basis = VelocityBasis(12)
    speed = constant_speed(12)
    s = basis.grid
    desired = 0.1 * np.exp(-(((s - 5) / 1.5) ** 2)) + 0.1 * np.exp(-(((s - 6) / 1.5) ** 2))
    geometry = straight(basis, speed)
    cap = limits(0.6, 0.8)
    w, _ = propose(basis, speed, speed, np.zeros(basis.count), desired, geometry, cap)
    previous, _ = speed_polynomial(speed, basis, w)
    w2, _ = propose(basis, speed, previous, w, desired, straight(basis, previous), cap)
    delivered, _ = speed_polynomial(speed, basis, w2)
    cert = certify(delivered, speed, previous, basis, w2, straight(basis, delivered), cap)
    assert cert["accepted"]
    assert max(delivered(s) - previous(s)) <= 2e-8


def test_infeasible_candidate_rejected_and_zero_signal_is_noop():
    basis = VelocityBasis(12)
    speed = constant_speed(12, 0.5)
    desired = np.full(len(basis.grid), 0.2)
    # No speed headroom: QP may return the unchanged minimum profile, never reduce below it.
    w, _ = propose(
        basis, speed, speed, np.zeros(basis.count), desired, straight(basis, speed), limits()
    )
    assert max(abs(w)) < 2e-8
    bad = np.full(basis.count, 1.0)
    with pytest.raises(ValueError):
        polynomial, _ = speed_polynomial(speed, basis, bad)
        certify(polynomial, speed, speed, basis, bad, straight(basis, polynomial), limits())
    unchanged, r = propose(
        basis,
        speed,
        speed,
        np.zeros(basis.count),
        np.zeros(len(basis.grid)),
        straight(basis, speed),
        limits(),
    )
    assert not np.any(unchanged) and r["status"] == "NO_SPEED_DEMAND_EVIDENCE"


def test_continuous_overshoot_and_seam_defect_rejected():
    basis = VelocityBasis(12)
    original = constant_speed(12)
    # Endpoints both 2 m/s; an interior cubic excursion exceeds the original ceiling.
    bad = PPoly(np.array([[0], [-0.01], [0.12], [2.0]]), [0, 12], extrapolate="periodic")
    with pytest.raises(ValueError, match="original_ceiling"):
        certify(
            bad,
            original,
            original,
            basis,
            np.zeros(basis.count),
            straight(basis, bad),
            limits(1, 1),
        )
    bad = PPoly(np.array([[0], [0], [0], [1.9]]), [0, 12], extrapolate="periodic")
    # Constant underspeed is not representable by zero weights; enforce basis export as well.
    with pytest.raises(ValueError, match="basis_export"):
        certify(
            bad, original, original, basis, np.zeros(basis.count), straight(basis, bad), limits()
        )


def test_reduction_only_and_explicit_seam_failures():
    basis = VelocityBasis(12)
    original = constant_speed(12)
    previous, _ = speed_polynomial(original, basis, np.full(basis.count, 0.2))
    faster, _ = speed_polynomial(original, basis, np.full(basis.count, 0.1))
    with pytest.raises(ValueError, match="reduction_only"):
        certify(
            faster,
            original,
            previous,
            basis,
            np.full(basis.count, 0.1),
            straight(basis, faster),
            limits(),
        )
    discontinuous = PPoly(np.array([[0], [0], [0.001], [1.98]]), [0, 12], extrapolate="periodic")
    with pytest.raises(ValueError, match="C0_continuity"):
        certify(
            discontinuous,
            original,
            original,
            basis,
            np.zeros(basis.count),
            straight(basis, discontinuous),
            limits(),
        )
    kink = PPoly(np.array([[0], [-0.0001], [0.0012], [1.98]]), [0, 12], extrapolate="periodic")
    with pytest.raises(ValueError, match="C1_continuity"):
        certify(
            kink, original, original, basis, np.zeros(basis.count), straight(basis, kink), limits()
        )


def test_infeasible_qp_constraints_and_invalid_parent_stop_before_solve():
    basis = VelocityBasis(12)
    speed = constant_speed(12)
    geometry = straight(basis, speed)
    impossible = replace(geometry, curvature_abs=np.full(len(geometry.knots) - 1, 100.0))
    with pytest.raises(ValueError, match="certificate failed"):
        propose(
            basis,
            speed,
            speed,
            np.zeros(basis.count),
            np.full(len(basis.grid), 0.2),
            impossible,
            limits(),
        )


def test_qp_infeasibility_from_insufficient_update_headroom():
    # Analytic circle: parent combined demand is feasible, but the deliberately conservative
    # longitudinal-reserve envelope cannot be reached within one bounded increment.
    length = 5 * np.pi
    basis = VelocityBasis(length)
    speed = constant_speed(length)
    geometry = straight(basis, speed)
    geometry = replace(geometry, curvature_abs=np.full(len(geometry.knots) - 1, 0.4))
    cap = Capability(1.3, 1.3, 1.9, 1.7, 0.3, 0.4, 1.0)
    with pytest.raises(ValueError, match="Velocity QP rejected"):
        propose(
            basis, speed, speed, np.zeros(basis.count), np.full(len(basis.grid), 0.2), geometry, cap
        )


def test_nearly_coincident_export_knots_do_not_create_derivative_spikes():
    basis = VelocityBasis(12)
    original = CubicSpline([0, 0.5 + 1e-12, 6, 12], [2.0] * 4, bc_type="periodic")
    w = 0.02 * np.exp(-(((np.arange(basis.count) * basis.h - 1.0) / 0.6) ** 2))
    speed, metadata = speed_polynomial(original, basis, w)
    assert np.min(np.diff(speed.x)) > 1e-8
    assert metadata["z_derivative_error_bound_mps2"] <= basis.config.export_z_derivative_error_mps2
    assert certify(speed, original, original, basis, w, straight(basis, speed), limits(0.6, 0.8))[
        "accepted"
    ]
