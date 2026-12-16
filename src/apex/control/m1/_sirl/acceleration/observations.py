"""Source-independent acceleration eligibility. Historical velocity eligibility is unchanged."""

from dataclasses import asdict

import numpy as np

from ..velocity.observations import validate_pair


def demand(first, second, basis, shadow_limit=0.25):
    validate_pair(first, second, basis)
    c = basis.config
    for lap in (first, second):
        for a in (
            lap.stations_m,
            lap.error_m,
            lap.requested_speed_mps,
            lap.realized_vx_mps,
            lap.curvature_1pm,
            lap.utilization,
        ):
            if np.shape(a) != basis.grid.shape or not np.isfinite(a).all():
                raise ValueError("Complete finite acceleration observations required")
        if not np.array_equal(lap.stations_m, basis.grid):
            raise ValueError("Observation grid changed")
        if (
            min(lap.requested_speed_mps) <= 0
            or min(lap.utilization) < 0
            or max(lap.utilization) > 1 + c.tolerance
        ):
            raise ValueError("Invalid speed or utilization")
    if first.provenance.record_id == second.provenance.record_id:
        raise ValueError("Two independently recorded laps required")
    scatter = float(np.sqrt(np.mean((first.error_m - second.error_m) ** 2)))
    speed_scatter = float(np.sqrt(np.mean((first.realized_vx_mps - second.realized_vx_mps) ** 2)))
    if scatter > c.repeatability_m:
        raise ValueError("Acceleration observation repeatability failed")
    if not np.array_equal(first.requested_speed_mps, second.requested_speed_mps):
        raise ValueError("Comparable nominal velocity contour required")
    error = (first.error_m * second.error_m > 0) & (
        np.minimum(abs(first.error_m), abs(second.error_m)) > max(c.error_floor_m, 5 * scatter)
    )
    excess = np.minimum(first.realized_vx_mps, second.realized_vx_mps) - first.requested_speed_mps
    mask = (
        error
        & (excess > max(c.speed_floor_mps, 5 * speed_scatter))
        & (np.minimum(first.utilization, second.utilization) > c.utilization_trigger)
        & (abs(first.utilization - second.utilization) <= c.utilization_repeatability)
    )
    desired = np.minimum(
        shadow_limit,
        np.maximum(
            0,
            np.minimum(first.realized_vx_mps**2, second.realized_vx_mps**2)
            - first.requested_speed_mps**2,
        ),
    )
    desired[~mask] = 0
    return desired, dict(
        mask=mask.tolist(),
        active_stations=int(mask.sum()),
        error_scatter_m=scatter,
        speed_scatter_mps=speed_scatter,
        units="m^2/s^2",
        eligibility="acceleration_B0_positive_overspeed; not historical W2 eligibility",
        context=asdict(first.context),
        provenance=[asdict(lap.provenance) for lap in (first, second)],
    )
