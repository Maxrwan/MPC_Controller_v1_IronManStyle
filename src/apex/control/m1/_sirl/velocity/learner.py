"""One fixed-geometry regularized QP; propagation is enforced in this update, not later laps."""

import numpy as np
import osqp
from scipy import sparse

from .feasibility import certify
from .polynomial import basis_bernstein, bernstein, product


def propose(
    basis, original_speed, previous_speed, current, desired_reduction, geometry, capability
):
    current = basis.weights(current)
    if np.any(current < 0):
        raise ValueError("W2 v1 starts at zero and uses nonnegative coefficient increments")
    certify(previous_speed, original_speed, previous_speed, basis, current, geometry, capability)
    desired = np.asarray(desired_reduction, dtype=float)
    if (
        desired.shape != basis.grid.shape
        or not np.isfinite(desired).all()
        or min(desired) < 0
        or max(desired) > basis.config.increment_m2ps2
    ):
        raise ValueError("Finite bounded nonnegative desired squared-speed reductions required")
    if not np.any(desired):
        return current.copy(), dict(status="NO_SPEED_DEMAND_EVIDENCE", changed=False)
    knots = geometry.knots
    if abs(knots[-1] - basis.length) > 1e-10:
        raise ValueError("Geometry/basis period mismatch")
    acceleration = capability.acceleration_mps2 - basis.config.export_acceleration_reserve_mps2
    braking = capability.braking_mps2 - basis.config.export_acceleration_reserve_mps2
    if min(acceleration, braking) <= 0:
        raise ValueError("Prescribed capability is below the serialization reserve")
    z0 = product(original_speed, original_speed)
    b = basis_bernstein(basis, knots, 6).reshape(-1, basis.count)
    db = basis_bernstein(basis, knots, 5, derivative=True).reshape(-1, basis.count)
    remaining = bernstein(z0, knots, 6).ravel() - b @ current
    derivative = bernstein(z0.derivative(), knots, 5).ravel() - db @ current
    # Fixed conservative combined envelope leaves reserve for either acceleration sign.
    ay = min(
        capability.lateral_mps2,
        np.sqrt(
            capability.combined_mps2**2
            - max(capability.acceleration_mps2, capability.braking_mps2) ** 2
        ),
    )
    curvature_cap = np.divide(
        ay,
        geometry.curvature_abs,
        out=np.full(len(knots) - 1, np.inf),
        where=geometry.curvature_abs > 0,
    )
    rate_cap = (
        np.divide(
            capability.steering_rate_radps * geometry.q_lower,
            geometry.steering_slope_abs,
            out=np.full(len(knots) - 1, np.inf),
            where=geometry.steering_slope_abs > 0,
        )
        ** 2
    )
    ceiling = np.repeat(np.minimum(curvature_cap, rate_cap), 7)
    matrix = sparse.vstack(
        [sparse.eye(basis.count, format="csc"), sparse.csc_matrix(b), sparse.csc_matrix(db)],
        format="csc",
    )
    lower = np.r_[
        np.zeros(basis.count),
        remaining - ceiling,
        derivative - np.repeat(2 * geometry.q_lower * acceleration, 6),
    ]
    upper = np.r_[
        np.full(basis.count, basis.config.increment_m2ps2 - basis.config.export_reserve_m2ps2),
        remaining - basis.config.minimum_speed_mps**2,
        derivative + np.repeat(2 * geometry.q_lower * braking, 6),
    ]
    gram = basis.phi.T @ basis.phi / len(basis.grid)
    regularization = basis.config.eta * np.trace(gram) / basis.count
    solver = osqp.OSQP()
    solver.setup(
        P=sparse.csc_matrix(2 * (gram + regularization * np.eye(basis.count))),
        q=-2 * basis.phi.T @ desired / len(desired),
        A=matrix,
        l=lower,
        u=upper,
        verbose=False,
        eps_abs=2e-9,
        eps_rel=2e-9,
        max_iter=20000,
        polishing=True,
    )
    result = solver.solve(raise_error=False)
    if result.info.status_val != 1 or result.x is None or not np.isfinite(result.x).all():
        raise ValueError("Velocity QP rejected: " + result.info.status)
    # Cleanup only solver roundoff at the nonnegative boundary, then recheck all constraints.
    delta = np.maximum(result.x, 0.0)
    projection = float(np.max(abs(delta - result.x)))
    if projection > basis.config.numerical_tolerance:
        raise ValueError("Nonnegative coefficient constraint failed")
    actual = matrix @ delta
    violation = float(max(np.max(lower - actual), np.max(actual - upper), 0))
    if violation > basis.config.numerical_tolerance:
        raise ValueError("Velocity QP constraint residual exceeds admission tolerance")
    return current + delta, dict(
        status=result.info.status,
        changed=True,
        regularization=regularization,
        coefficient_units="m^2/s^2",
        iterations=result.info.iter,
        solver_run_time_s=result.info.run_time,
        maximum_constraint_violation=violation,
        roundoff_projection_m2ps2=projection,
        ordering=(
            "Nonnegative increments and partition of unity imply reconstructed order; "
            "delivered order separately certified"
        ),
        constraints=len(lower),
        coupled_vehicle_dynamics_convex=False,
    )
