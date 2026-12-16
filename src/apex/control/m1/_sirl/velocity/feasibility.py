"""Full-cell speed certificates on reloaded polynomials, including the periodic seam."""

import numpy as np

from .polynomial import bernstein, difference, hull, product


def certify(
    speed,
    original,
    previous,
    basis,
    weights,
    geometry,
    capability,
    *,
    expected_reduction=None,
    enforce_increment=True,
):
    config, knots = basis.config, geometry.knots
    for curve in (speed, original, previous):
        if not np.isin(curve.x, knots).all():
            raise ValueError("Certificate misses a serialized speed knot")
    tol = config.numerical_tolerance
    speed_lo, speed_hi = hull(speed, knots)
    order_original = hull(difference(speed, original, knots), knots)[1]
    order_previous = hull(difference(speed, previous, knots), knots)[1]
    z = product(speed, speed)
    z_previous = product(previous, previous)
    increment = hull(difference(z_previous, z, knots), knots)
    dz = hull(z.derivative(), knots)
    acceleration = dz[1] / (2 * geometry.q_lower)
    braking = -dz[0] / (2 * geometry.q_lower)
    lateral = hull(z, knots)[1] * geometry.curvature_abs
    rate = speed_hi * geometry.steering_slope_abs / geometry.q_lower
    combined = np.hypot(np.maximum(abs(dz[0]), abs(dz[1])) / (2 * geometry.q_lower), lateral)
    original_z = product(original, original)
    # Compare the actual squared-speed polynomial with the ideal z0-Phi*w.
    residual = bernstein(difference(z, original_z, knots), knots, 6)
    residual += bernstein(
        basis.spline(weights) if expected_reduction is None else expected_reduction, knots, 6
    )
    export_error = float(np.max(abs(residual)) / (2 * config.minimum_speed_mps))
    failures = []
    checks = {
        "minimum_speed": float(np.min(speed_lo)) >= config.minimum_speed_mps - tol,
        "original_ceiling": float(np.max(order_original)) <= tol,
        "reduction_only": float(np.max(order_previous)) <= tol,
        "increment": np.min(increment[0]) >= -tol
        and (not enforce_increment or np.max(increment[1]) <= config.increment_m2ps2 + tol),
        "acceleration": max(acceleration) <= capability.acceleration_mps2 + tol,
        "braking": max(braking) <= capability.braking_mps2 + tol,
        "lateral_demand": max(lateral) <= capability.lateral_mps2 + tol,
        "combined_planning_demand": max(combined) <= capability.combined_mps2 + tol,
        "steering_rate": max(rate) <= capability.steering_rate_radps + tol,
        "basis_export": export_error <= config.export_speed_error_mps,
    }
    for order in (0, 1):
        # PPoly periodic extrapolation would mask a seam defect; evaluate coefficients directly.
        h = np.diff(speed.x)
        from scipy.interpolate import PPoly

        unwrapped = PPoly(speed.c, speed.x, extrapolate=False)
        endpoints = [unwrapped(0.0, order), unwrapped(speed.x[-1], order)]
        internal_left = np.array(
            [np.polyval(np.polyder(speed.c[:, i], order), h[i]) for i in range(len(h) - 1)]
        )
        internal_right = unwrapped(speed.x[1:-1], order)
        checks[f"C{order}_continuity"] = bool(
            abs(endpoints[0] - endpoints[1]) <= tol
            and np.max(abs(internal_left - internal_right), initial=0) <= tol
        )
    failures.extend(name for name, passed in checks.items() if not passed)
    report = dict(
        accepted=not failures,
        reasons=failures,
        method="Whole-cell Bernstein hulls on every polynomial span; explicit C1 seams",
        cells=len(knots) - 1,
        minimum_speed_mps=float(min(speed_lo)),
        maximum_speed_mps=float(max(speed_hi)),
        maximum_increment_m2ps2=float(max(increment[1])),
        maximum_speed_increase_mps=float(max(order_previous)),
        acceleration_upper_mps2=float(max(acceleration)),
        braking_upper_mps2=float(max(braking)),
        lateral_upper_mps2=float(max(lateral)),
        combined_planning_upper_mps2=float(max(combined)),
        steering_rate_upper_radps=float(max(rate)),
        export_speed_error_bound_mps=export_error,
        numerical_tolerance=tol,
        geometry_id=geometry.identity,
        comparison_control=not enforce_increment,
        axle_force_balance_or_closed_loop_feasibility_proven=False,
    )
    if failures:
        raise ValueError("Delivered speed certificate failed: " + repr(report))
    return report
