"""Source-independent demand mathematics; callers supply explicitly validated complete laps."""

from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class ObservationContext:
    target_id: str
    reference_id: str
    controller_id: str
    nominal_model_id: str
    plant_id: str
    timing_id: str
    initial_protocol_id: str
    geometry_id: str
    grid_id: str


@dataclass(frozen=True)
class ObservationProvenance:
    kind: str
    record_id: str
    eligibility_scope: str
    validated: bool
    eligible: bool
    complete_lap: bool


@dataclass(frozen=True)
class DemandLap:
    reference_id: str
    plant_id: str
    stations_m: np.ndarray
    error_m: np.ndarray
    requested_speed_mps: np.ndarray
    realized_vx_mps: np.ndarray
    curvature_1pm: np.ndarray
    utilization: np.ndarray
    diagnostics: dict
    context: ObservationContext | None = None
    provenance: ObservationProvenance | None = None


def validate_pair(first, second, basis):
    for lap in (first, second):
        if not isinstance(lap.context, ObservationContext) or not isinstance(
            lap.provenance, ObservationProvenance
        ):
            raise ValueError("Validated observation context and provenance required")
        if not all(isinstance(v, str) and v for v in asdict(lap.context).values()):
            raise ValueError("Incomplete comparable configuration identity")
        p = lap.provenance
        if not (
            p.validated is True
            and p.eligible is True
            and p.complete_lap is True
            and p.kind
            and p.record_id
            and p.eligibility_scope
        ):
            raise ValueError("Eligible validated complete-lap observations required")
        if lap.reference_id != lap.context.reference_id or lap.plant_id != lap.context.plant_id:
            raise ValueError("Observation identity does not match its validated context")
    if first.context != second.context:
        raise ValueError(
            "Reference/controller/plant/timing/initial protocol observations are not comparable"
        )


def desired_reduction(first, second, basis, *, utilization_target=0.8):
    if not 0 < utilization_target < 1:
        raise ValueError("Utilization target must lie inside the diagnostic envelope")
    if first.reference_id != second.reference_id or first.plant_id != second.plant_id:
        raise ValueError("Repeatability requires identical reference and plant composition")
    validate_pair(first, second, basis)
    for lap in (first, second):
        arrays = (
            lap.stations_m,
            lap.error_m,
            lap.requested_speed_mps,
            lap.realized_vx_mps,
            lap.curvature_1pm,
            lap.utilization,
        )
        if any(np.shape(a) != basis.grid.shape or not np.isfinite(a).all() for a in arrays):
            raise ValueError("Complete finite supported demand observations required")
        if not np.array_equal(lap.stations_m, basis.grid):
            raise ValueError("Demand observation grid changed")
        if (
            min(lap.requested_speed_mps) <= 0
            or min(lap.utilization) < 0
            or max(lap.utilization) > 1 + 1e-8
        ):
            raise ValueError("Invalid speed/utilization diagnostic")
    scatter = float(np.sqrt(np.mean((first.error_m - second.error_m) ** 2)))
    if scatter > 0.0001:
        raise ValueError("Demand repeatability exceeds the proposed 0.1 mm envelope")
    repeated_error = (first.error_m * second.error_m > 0) & (
        np.minimum(abs(first.error_m), abs(second.error_m)) > max(0.002, 5 * scatter)
    )
    speed_tracks = np.ones(len(basis.grid), dtype=bool)
    curved_demand = np.ones(len(basis.grid), dtype=bool)
    for lap in (first, second):
        speed_tracks &= abs(lap.realized_vx_mps / lap.requested_speed_mps - 1) <= 0.05
        curved_demand &= lap.requested_speed_mps**2 * abs(lap.curvature_1pm) >= 0.5
    rho = np.minimum(first.utilization, second.utilization)
    repeatable_demand = abs(first.utilization - second.utilization) <= 0.03
    gate = (
        repeated_error
        & speed_tracks
        & curved_demand
        & repeatable_demand
        & (rho > utilization_target)
    )
    desired = np.minimum(
        basis.config.increment_m2ps2,
        basis.config.gain
        * np.minimum(first.requested_speed_mps, second.requested_speed_mps) ** 2
        * np.maximum(0, 1 - utilization_target / np.maximum(rho, 1e-12)),
    )
    desired[~gate] = 0
    return desired, dict(
        signal="repeatable_combined_utilization_excess_with_lateral_error_and_speed_tracking",
        active_stations=int(sum(gate)),
        repeatability_rms_m=scatter,
        utilization_target=utilization_target,
        maximum_observed_utilization=float(max(rho)),
        synthetic_force_diagnostics=all(
            lap.provenance.kind.startswith("synthetic_native") for lap in (first, second)
        ),
        observation_provenance=[asdict(lap.provenance) for lap in (first, second)],
        comparable_configuration=asdict(first.context),
        baseline_trigger_mask=gate.tolist(),
        physical_telemetry_estimator_available=False,
        gain=basis.config.gain,
        units="m^2/s^2",
    )
