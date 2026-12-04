"""Mathematical behavior only; no fictional vehicle dynamics."""

from dataclasses import replace

import numpy as np
import pytest

from experiments.sirl.basis import PeriodicBasis
from experiments.sirl.config import LearningConfig


@pytest.fixture(scope="module")
def basis():
    return PeriodicBasis(12.0)


def test_partition_periodicity_order_and_derivatives(basis):
    s = np.linspace(-0.17, 12.32, 200)
    phi = basis.evaluate(s)
    np.testing.assert_allclose(phi.sum(axis=1), 1, atol=2e-15)
    assert phi.min() >= 0
    assert np.all((phi > 0).sum(axis=1) <= 4)
    for d in (0, 1, 2):
        np.testing.assert_allclose(basis.evaluate(s, d), basis.evaluate(s + 12, d), atol=1e-12)
    epsilon = 1e-5
    for d in (0, 1):
        numeric = (basis.evaluate(s + epsilon, d) - basis.evaluate(s - epsilon, d)) / (2 * epsilon)
        np.testing.assert_allclose(numeric, basis.evaluate(s, d + 1), atol=3e-9)
    centered = basis.evaluate(np.arange(basis.count) * basis.h)
    assert np.all(centered.argmax(axis=1) == np.arange(basis.count))


def test_normal_equations_and_positive_reference_response(basis):
    error = 0.02 * np.sin(2 * np.pi * basis.grid / basis.length)
    dw = basis.increment(error)
    gram = basis.phi.T @ basis.phi / len(error)
    np.testing.assert_allclose(
        (gram + basis.regularization * np.eye(basis.count)) @ dw,
        -basis.config.gain * basis.phi.T @ error / len(error),
        atol=1e-17,
    )
    assert np.linalg.norm(error + basis.phi @ dw) < np.linalg.norm(error)
    assert basis.diagnostics["rank"] == basis.count
    # Uniform cubic Gram symbol has extrema 1 and 17/315 in the continuous limit.
    assert basis.diagnostics["weighted_design_condition"] < np.sqrt(315 / 17) * 1.01


def test_convergence_divergence_and_unreachable_residual(basis):
    d = 0.02 * np.ones(len(basis.grid))
    weights = np.zeros(basis.count)
    norms = []
    for _ in range(12):
        error = 0.8 * basis.phi @ weights + d
        norms.append(np.linalg.norm(error))
        weights += basis.increment(error)
    assert np.all(np.diff(norms) < 0)
    negative_response = d - 0.8 * basis.phi @ basis.increment(d)
    assert np.linalg.norm(negative_response) > np.linalg.norm(d)
    q, _ = np.linalg.qr(basis.phi, mode="complete")
    unreachable = q[:, -1] * 0.02
    np.testing.assert_allclose(basis.increment(unreachable), 0, atol=1e-17)
    assert np.linalg.norm(unreachable) > 0


def test_continuous_bounds_and_smooth_backtracking(basis):
    increment = np.zeros(basis.count)
    increment[5] = 2.0
    current = np.zeros(basis.count)
    candidates = list(basis.bounded_steps(current, increment))
    assert candidates
    for weights, _ in candidates:
        extrema = basis.extrema(weights)
        assert max(abs(weights)) <= 0.01 + 1e-12
        assert extrema["correction_m"] <= 0.01 + 1e-12
        assert extrema["slope"] <= 0.05 + 1e-12
        assert extrema["second_derivative_1pm"] <= 0.10 + 1e-12
        spline = basis.spline(weights)
        s = np.linspace(0, 12, 1001)
        for d in (0, 1, 2):
            np.testing.assert_allclose(spline(s, d), basis.evaluate(s, d) @ weights, atol=2e-15)


@pytest.mark.parametrize("field,value", [("gain", 0.3), ("eta", 0), ("knot_spacing_m", np.nan)])
def test_invalid_settings(field, value):
    with pytest.raises(ValueError):
        replace(LearningConfig(), **{field: value})


def test_basis_change_has_distinct_identity(basis):
    other = PeriodicBasis(12, replace(LearningConfig(), knot_spacing_m=0.6))
    assert basis.id != other.id and basis.count != other.count
    with pytest.raises(ValueError):
        other.weights(np.zeros(basis.count))


def test_missing_errors_rejected(basis):
    with pytest.raises(ValueError):
        basis.increment(np.zeros(3))
    error = np.zeros(len(basis.grid))
    error[1] = np.nan
    with pytest.raises(ValueError):
        basis.increment(error)
