"""Build a velocity envelope on the delivered Levine reference grid, offline only."""

import numpy as np

from scripts.task007a.generate import periodic_speed_sweep


def geometry(track, closed, subdivisions):
    """Sample both the offset-curve and zero-sideslip SDK distance metrics."""
    s, ey, heading, curvature, _ = closed.T
    ds = np.diff(s)[:, None]
    fraction = np.linspace(0, 1, subdivisions + 1)
    progress = s[:-1, None] + ds * fraction
    center_k = np.array([track.geometry(x)[3] for x in progress.ravel()]).reshape(progress.shape)
    ey_slope, k_slope = np.diff(ey)[:, None] / ds, np.diff(curvature)[:, None] / ds
    offset = ey[:-1, None] + ey_slope * ds * fraction
    heading = np.unwrap(heading)
    psi = heading[:-1, None] + np.diff(heading)[:, None] * fraction
    kappa = curvature[:-1, None] + k_slope * ds * fraction
    denominator = 1 - center_k * offset
    q_sdk = denominator / np.cos(psi)
    q_path = np.hypot(denominator, ey_slope)
    return progress, q_sdk, q_path, kappa, k_slope


def design(track, reference, vehicle):
    limits, nominal = vehicle["physical"], vehicle["nominal"]
    floor, ceiling = nominal["min_vx_mps"], limits["maximum_speed"]
    reserves = nominal["ASAP_R_reserves"]
    wheelbase = limits["wheelbase"]
    drive = limits["maximum_acceleration"] * reserves["longitudinal"]
    brake = limits["maximum_braking_deceleration"] * reserves["longitudinal"]
    grip = 9.81 * limits["tire_road_friction_coefficient"]
    combined_budget = grip * reserves["utilization"]
    rate_budget = limits["maximum_steering_rate"] * reserves["steering_rate"]

    closed = np.vstack([reference.table, reference.table[0]])
    closed[-1, 0] = reference.length
    _, q_sdk, q_path, kappa, k_slope = geometry(track, closed, 8)
    q_min = np.minimum(q_sdk, q_path).min(axis=1)
    ds = np.diff(closed[:, 0]) * q_min
    k_max = np.max(abs(kappa), axis=1)
    if np.max(np.arctan(wheelbase * k_max)) > limits["maximum_steering_angle"]:
        raise ValueError("Fixed racing line exceeds the SDK geometric steering-angle limit")
    # Use the smallest |kappa| in each linear cell to bound |d atan(L*kappa)/ds|.
    k_left, k_right = kappa[:, 0], kappa[:, -1]
    k_min = np.where(k_left * k_right <= 0, 0.0, np.minimum(abs(k_left), abs(k_right)))
    slope_bound = wheelbase * abs(k_slope[:, 0]) / (1 + (wheelbase * k_min) ** 2)
    lateral_budget = np.sqrt(combined_budget**2 - max(drive, brake) ** 2)
    with np.errstate(divide="ignore"):
        cell_cap = np.minimum.reduce(
            [
                np.full_like(ds, ceiling),
                np.sqrt(lateral_budget / k_max),
                rate_budget * q_min / slope_bound,
            ]
        )
    speed_cap = np.minimum(cell_cap, np.roll(cell_cap, 1))
    if speed_cap.min() < floor:
        raise ValueError("A geometry-derived speed cap lies below the native V2 domain")
    # The delivered loader interpolates v, not v². Bound its peak cell acceleration
    # relative to the squared-speed sweep's cell-average using the native speed floor.
    factor = (1 + floor / np.sqrt(floor**2 + 2 * max(drive, brake) * ds)) / 2
    speed = periodic_speed_sweep(speed_cap, ds * factor, acceleration=drive, braking=brake)
    # The native loader wraps a linear segment. A flat seam cell on each side
    # gives identical one-sided speed derivatives even with its asymmetric grid.
    seam = [len(speed) - 1, 0, 1]
    speed[seam] = speed[seam].min()
    return periodic_speed_sweep(speed, ds * factor, acceleration=drive, braking=brake)


def validate(track, reference, vehicle):
    """Evaluate reloaded piecewise-linear channels, including both sides of knots."""
    limits, nominal = vehicle["physical"], vehicle["nominal"]
    wheelbase, lr = limits["wheelbase"], limits["lr"]
    closed = np.vstack([reference.table, reference.table[0]])
    closed[-1, 0] = reference.length
    progress, q_sdk, q_path, kappa, k_slope = geometry(track, closed, 32)
    ds = np.diff(closed[:, 0])[:, None]
    v = closed[:, 4]
    dv_ds = np.diff(v)[:, None] / ds
    speed = v[:-1, None] + dv_ds * (progress - progress[:, :1])
    finite = all(np.isfinite(a).all() for a in (speed, q_sdk, q_path, kappa))
    if not finite or min(q_sdk.min(), q_path.min()) <= 0:
        raise ValueError("Invalid reloaded reference geometry")
    acceleration = speed * dv_ds / q_sdk
    path_acceleration = speed * dv_ds / q_path
    lateral = speed**2 * abs(kappa)
    steering = abs(np.arctan(wheelbase * kappa))
    rate = (
        speed
        * wheelbase
        * abs(k_slope)
        / (np.minimum(q_sdk, q_path) * (1 + (wheelbase * kappa) ** 2))
    )
    combined = np.hypot(np.maximum(abs(acceleration), abs(path_acceleration)), lateral)
    # A separate diagnostic for the actual CG of the rear-no-slip bicycle.
    cg_steering = np.arctan(wheelbase * abs(kappa) / np.sqrt(1 - (lr * kappa) ** 2))
    peak = np.unravel_index(cg_steering.argmax(), cg_steering.shape)
    if not (
        nominal["min_vx_mps"] <= v.min() < v.max() <= limits["maximum_speed"]
        and steering.max() <= limits["maximum_steering_angle"]
        and rate.max() <= limits["maximum_steering_rate"]
        and max(acceleration.max(), path_acceleration.max()) <= limits["maximum_acceleration"]
        and min(acceleration.min(), path_acceleration.min())
        >= -limits["maximum_braking_deceleration"]
        and combined.max() <= 9.81 * limits["tire_road_friction_coefficient"]
        and acceleration[-1, -1] == acceleration[0, 0] == 0.0
    ):
        raise ValueError("Reloaded profile violates native bounds or the periodic seam")
    return dict(
        velocity_mps=[float(v.min()), float(v.max())],
        spatial_acceleration_mps2=[float(acceleration.min()), float(acceleration.max())],
        offset_curve_acceleration_mps2=[
            float(path_acceleration.min()),
            float(path_acceleration.max()),
        ],
        nominal_lap_s=float(np.trapezoid(q_sdk / speed, x=progress, axis=1).sum()),
        baseline_nominal_lap_s=float(np.trapezoid(q_sdk, x=progress, axis=1).sum()),
        lateral_mps2=float(lateral.max()),
        combined_mps2=float(combined.max()),
        steering_rad=float(steering.max()),
        steering_rate_radps=float(rate.max()),
        cg_no_slip_steering_rad=float(cg_steering[peak]),
        cg_no_slip_peak_progress_m=float(progress[peak]),
        cg_no_slip_peak_speed_mps=float(speed[peak]),
        yaw_rate_range_radps=[float((speed * kappa).min()), float((speed * kappa).max())],
        seam_speed_mps=float(v[0]),
    )
