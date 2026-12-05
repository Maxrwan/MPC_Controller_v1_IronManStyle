"""One conservative utilization-excess signal; synthetic force diagnostics are explicit."""

import gzip
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..alignment import align, native_samples
from ..config import SOURCE, identity
from ..offline import assess_record
from ..reference import package_identity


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


def from_record(folder, target, basis, *, target_folder):
    """Read only full native-supported, offline-eligible observations; no seam padding."""
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    folder = Path(folder)
    request = json.loads((folder / "request.json").read_text())
    comp = json.loads((folder / "composition.json").read_text())
    if comp["target_sha256"] != package_identity(target_folder):
        raise ValueError("Immutable original target identity differs from the recording")
    report = assess_record(folder)
    if request["kind"] != "full" or comp["source"] != SOURCE or not report["eligible"]:
        raise ValueError("Eligible pinned full-lap native evidence required")
    with gzip.open(folder / "native.json.gz", "rt") as stream:
        native = json.load(stream)
    raw, segments = native["raw"], native["segments"]
    _, states = native_samples(segments)
    aligned = align(segments, target.length + basis.grid)
    align(segments, np.array([target.length, 2 * target.length]))
    low, high = aligned["support_low"], aligned["support_high"]
    fraction = (aligned["stations_m"] - states[low, 4]) / (states[high, 4] - states[low, 4])
    state = states[low] + fraction[:, None] * (states[high] - states[low])
    _, _, track_id = load_track(folder / "reference/track_source.json")
    command = PlanningReference(folder / "reference", target.track, track_id)
    t = aligned["time_s"]
    rows = raw["controls"]
    applied = np.array([r["application_time"] for r in rows])
    indices = np.searchsorted(applied, t, side="right") - 1
    if min(indices) < 1:
        raise ValueError("Missing prior command application support")
    selected = [rows[i] for i in indices]
    rate = np.array(
        [(rows[i]["delta"] - rows[i - 1]["delta"]) / (applied[i] - applied[i - 1]) for i in indices]
    )
    utilization = np.array(
        [max(segments[i]["front_utilization"], segments[i]["rear_utilization"]) for i in low]
    )
    return DemandLap(
        identity(package_identity(folder / "reference")),
        identity(comp["plant_parameters"]),
        basis.grid.copy(),
        state[:, 5] - target.splines["e_y_ref_m"](basis.grid),
        command.splines["v_ref_mps"](basis.grid),
        state[:, 0],
        command.splines["kappa_ref_1pm"](basis.grid),
        utilization,
        dict(
            source=SOURCE,
            scope=report["assessment_scope"],
            synthetic_utilization=True,
            yaw_rate_radps=state[:, 2].tolist(),
            body_lateral_velocity_mps=state[:, 1].tolist(),
            requested_steering_rad=[r["requested_delta"] for r in selected],
            applied_steering_rad=[r["delta"] for r in selected],
            applied_rate_radps=rate.tolist(),
            body_lateral_force_acceleration_mps2=[
                sum(segments[i]["forces_N"][2:]) / comp["plant_parameters"]["mass"] for i in low
            ],
            actual_a_cmd_mps2=[r["a_cmd"] for r in selected],
        ),
    )


def desired_reduction(first, second, basis, *, utilization_target=0.8):
    if not 0 < utilization_target < 1:
        raise ValueError("Utilization target must lie inside the diagnostic envelope")
    if first.reference_id != second.reference_id or first.plant_id != second.plant_id:
        raise ValueError("Repeatability requires identical reference and plant composition")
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
        if (
            not np.array_equal(lap.stations_m, basis.grid)
            or lap.diagnostics.get("scope") != "controlled_offline_w1_b"
            or lap.diagnostics.get("source") != SOURCE
        ):
            raise ValueError("Demand observation authority or grid changed")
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
        synthetic_force_diagnostics=True,
        physical_telemetry_estimator_available=False,
        gain=basis.config.gain,
        units="m^2/s^2",
    )
