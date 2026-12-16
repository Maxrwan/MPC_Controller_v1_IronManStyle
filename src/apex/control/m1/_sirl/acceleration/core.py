"""Acceleration fitting and continuous admission: arrays/polynomials, no controller or plant."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np

from ..velocity.learner import propose as shadow_qp
from ..velocity.polynomial import basis_bernstein, hull
from .observations import demand
from .qp import solve_qp


@dataclass(frozen=True)
class Envelope:
    knots: tuple
    base_lower: tuple
    base_upper: tuple
    q_x: tuple
    force_lower: float
    force_upper: float
    provider_id: str

    def validate(self, basis):
        k = np.asarray(self.knots)
        lo, hi = np.asarray(self.base_lower), np.asarray(self.base_upper)
        q = np.asarray(self.q_x)
        if (
            not self.provider_id
            or k.ndim != 1
            or len(k) < 2
            or k[0] != 0
            or abs(k[-1] - basis.length) > 1e-10
            or np.any(np.diff(k) <= 0)
            or lo.shape != (len(k) - 1,)
            or hi.shape != lo.shape
            or q.shape != basis.grid.shape
            or not np.isfinite(np.r_[k, lo, hi, q, self.force_lower, self.force_upper]).all()
            or np.any(lo > hi)
            or min(q) <= 0
            or self.force_lower >= self.force_upper
        ):
            raise ValueError("Invalid nominal force/progress envelope")
        if not np.isin(np.arange(basis.count + 1) * basis.h, k).all():
            raise ValueError("Envelope must split at every acceleration basis knot")


@dataclass(frozen=True)
class ShadowProblem:
    basis: object
    speed: object
    geometry: object
    capability: object
    scope: str = "geometric_planning_proxy_only_not_V2_force_certificate"


@dataclass(frozen=True)
class Proposal:
    basis_id: str
    provider_id: str
    previous: tuple
    weights: tuple
    status: str
    metrics: dict
    mask: tuple = ()
    diagnostic_only: bool = False


def admit(basis, weights, envelope, previous=None, *, diagnostic=False):
    envelope.validate(basis)
    w = basis.weights(weights)
    c = basis.config
    tol = c.tolerance
    old = basis.zeros() if previous is None else basis.weights(previous)
    if np.max(abs(w)) > c.correction_mps2 + tol or (not diagnostic and max(w) > tol):
        raise ValueError("Acceleration coefficient retention policy failed")
    delta = w - old
    if np.max(abs(delta)) > c.increment_mps2 + tol or (not diagnostic and max(delta) > tol):
        raise ValueError("Acceleration coefficient increment failed")
    curve = basis.spline(w)
    step = basis.spline(delta)
    k = np.asarray(envelope.knots)
    bounds = {}
    for order, limit in [(0, c.correction_mps2), (1, c.slope_per_s2), (2, c.second_per_ms2)]:
        lo, hi = hull(curve.derivative(order), k)
        bounds[str(order)] = float(max(max(abs(lo)), max(abs(hi))))
        if bounds[str(order)] > limit + tol:
            raise ValueError("Reconstructed acceleration derivative bound failed")
    lo, hi = hull(curve, k)
    d_lo, d_hi = hull(step, k)
    if max(max(abs(d_lo)), max(abs(d_hi))) > c.increment_mps2 + tol:
        raise ValueError("Reconstructed iteration increment failed")
    if (
        min(np.asarray(envelope.base_lower) + lo) < envelope.force_lower - tol
        or max(np.asarray(envelope.base_upper) + hi) > envelope.force_upper + tol
    ):
        raise ValueError("Nominal plus acceleration correction exceeds force-reference bounds")
    if not diagnostic and (max(hi) > tol or max(d_hi) > tol):
        raise ValueError("Positive learned acceleration correction rejected")
    return dict(
        reference_admitted=True,
        scientific_retention=False,
        diagnostic_only=diagnostic,
        coefficient_units="m/s^2",
        continuous_bounds=bounds,
        physical_consistency_certified=False,
        provider_id=envelope.provider_id,
        basis_id=basis.id,
    )


def fit(basis, current, target, envelope, *, solve=solve_qp):
    envelope.validate(basis)
    c = basis.config
    old = basis.weights(current)
    target = np.asarray(target, float)
    if (
        target.shape != basis.grid.shape
        or not np.isfinite(target).all()
        or max(target) > c.tolerance
    ):
        raise ValueError("Finite nonpositive acceleration proposal required")
    # A retained parent is checked before solving. No implicit reset.
    admit(basis, old, envelope, old)
    k = np.asarray(envelope.knots)
    b = basis_bernstein(basis, k, 3).reshape(-1, basis.count)
    db = basis_bernstein(basis, k, 2, derivative=True).reshape(-1, basis.count)
    ddb = np.stack([basis.evaluate(k[:-1], 2), basis.evaluate(k[1:], 2)], axis=1).reshape(
        -1, basis.count
    )
    a = np.vstack([np.eye(basis.count), b, db, ddb])
    base_lo = np.repeat(envelope.base_lower, 4)
    base_hi = np.repeat(envelope.base_upper, 4)
    lower = np.r_[
        np.maximum(-c.increment_mps2, -c.correction_mps2 - old),
        np.maximum(-c.correction_mps2, envelope.force_lower - base_lo) - b @ old,
        -c.slope_per_s2 - db @ old,
        -c.second_per_ms2 - ddb @ old,
    ]
    upper = np.r_[
        np.minimum(0, -old),
        np.minimum(0, envelope.force_upper - base_hi) - b @ old,
        c.slope_per_s2 - db @ old,
        c.second_per_ms2 - ddb @ old,
    ]
    gram = basis.phi.T @ basis.phi / len(basis.grid)
    regularization = c.eta * np.trace(gram) / basis.count
    delta, report = solve(
        2 * (gram + regularization * np.eye(basis.count)),
        -2 * basis.phi.T @ (c.gain * target) / len(target),
        a,
        lower,
        upper,
    )
    delta = np.asarray(delta, float)
    if delta.shape != old.shape or not np.isfinite(delta).all():
        raise ValueError("Invalid acceleration QP output")
    projected = np.minimum(delta, 0)
    if max(abs(projected - delta)) > c.tolerance:
        raise ValueError("Acceleration QP positive increment")
    delta = projected
    residual = float(max(np.max(lower - a @ delta), np.max(a @ delta - upper), 0))
    if residual > c.tolerance:
        raise ValueError("Acceleration QP constraint residual failed")
    # Backtrack only numerical/reference admission, before a vehicle experiment.
    for scale in (1.0, 0.5, 0.25, 0.125):
        try:
            weights = old + scale * delta
            admission = admit(basis, weights, envelope, old)
            return weights, dict(
                **report,
                regularization=regularization,
                increment_regularized=True,
                scale=scale,
                maximum_constraint_violation=residual,
                admission=admission,
            )
        except ValueError:
            continue
    raise ValueError("Acceleration reference admission failed; retain parent")


def prepare(basis, current, envelope, first, second, shadow, *, reference_id, solve=solve_qp):
    start = perf_counter()
    old = basis.weights(current)
    admit(basis, old, envelope, old)
    if first.reference_id != reference_id or second.reference_id != reference_id:
        raise ValueError("Observation reference identity differs")
    if not np.allclose(first.requested_speed_mps, shadow.speed(basis.grid), rtol=0, atol=1e-12):
        raise ValueError("Shadow nominal velocity differs from observations")
    desired, signal = demand(first, second, basis, shadow.basis.config.increment_m2ps2)
    if not np.any(desired):
        return Proposal(
            basis.id,
            envelope.provider_id,
            tuple(old),
            tuple(old),
            "NO_OP",
            dict(signal=signal, preparation_wall_s=perf_counter() - start),
            tuple(signal["mask"]),
        )
    if not np.array_equal(shadow.basis.grid, basis.grid):
        raise ValueError("Shadow/acceleration grids differ")
    rho, report = shadow_qp(
        shadow.basis,
        shadow.speed,
        shadow.speed,
        np.zeros(shadow.basis.count),
        desired,
        shadow.geometry,
        shadow.capability,
    )
    target = np.minimum(
        0,
        -shadow.basis.evaluate(basis.grid + basis.config.upstream_m, 1)
        @ rho
        / (2 * np.asarray(envelope.q_x)),
    )
    if not np.any(abs(target) > basis.config.tolerance):
        weights, fit_report = old, dict(status="CONSTRAINED_NO_OP")
    else:
        weights, fit_report = fit(basis, old, target, envelope, solve=solve)
    changed = max(abs(weights - old)) > basis.config.tolerance
    return Proposal(
        basis.id,
        envelope.provider_id,
        tuple(old),
        tuple(weights),
        "PREPARED" if changed else "NO_OP",
        dict(
            signal=signal,
            shadow=report,
            shadow_scope=shadow.scope,
            disposable_shadow_weights_m2ps2=rho.tolist(),
            target_mps2=target.tolist(),
            fit=fit_report,
            preparation_wall_s=perf_counter() - start,
            velocity_profile_changed=False,
        ),
        tuple(signal["mask"]),
    )
