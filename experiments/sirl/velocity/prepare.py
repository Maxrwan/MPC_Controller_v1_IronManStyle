"""Reviewable offline candidate preparation; no retention or numerical execution authority."""

from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from ..config import identity
from ..history import write
from ..reference import package_identity
from .geometry import from_reference
from .learner import propose
from .reference import build, validate_mode
from .signal import desired_reduction


def prepare(
    target_folder,
    output,
    target,
    track_id,
    lateral_basis,
    lateral_weights,
    velocity_basis,
    previous_folder,
    previous_weights,
    capability,
    first,
    second,
    *,
    mode="velocity_only",
):
    from apex.planning_reference.reference import PlanningReference

    validate_mode(mode, lateral_weights, previous_weights)
    if mode not in ("velocity_only", "combined"):
        raise ValueError("Disabled/lateral-only packages use build with zero velocity weights")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    previous_identity = package_identity(previous_folder)
    write(
        output / "request.json",
        dict(
            mode=mode,
            immutable_target=package_identity(target_folder),
            previous_package=previous_identity,
            lateral_basis_id=lateral_basis.id,
            velocity_basis_id=velocity_basis.id,
            lateral_weights_m=lateral_weights,
            previous_velocity_weights_m2ps2=previous_weights,
            controller_execution_authorized=False,
        ),
    )
    weights = velocity_basis.weights(previous_weights).copy()
    try:
        if first.reference_id != identity(previous_identity) or second.reference_id != identity(
            previous_identity
        ):
            raise ValueError("Demand recordings do not belong to the retained reference")
        previous = PlanningReference(
            previous_folder, target.track, track_id, feasibility_policy="strict"
        )
        desired, signal = desired_reduction(first, second, velocity_basis)
        np.savez_compressed(
            output / "desired_reduction.npz",
            stations_m=velocity_basis.grid,
            desired_reduction_m2ps2=desired,
        )
        geometry = from_reference(
            previous,
            target.splines["v_ref_mps"],
            previous.splines["v_ref_mps"],
            velocity_basis,
            capability,
        )
        qp_wall, qp_cpu = perf_counter(), process_time()
        weights, qp = propose(
            velocity_basis,
            target.splines["v_ref_mps"],
            previous.splines["v_ref_mps"],
            weights,
            desired,
            geometry,
            capability,
        )
        qp["weight_update_wall_s_including_parent_check_and_assembly"] = perf_counter() - qp_wall
        qp["weight_update_cpu_s_including_parent_check_and_assembly"] = process_time() - qp_cpu
        if not qp["changed"]:
            record = dict(
                status="NO_SPEED_DEMAND_EVIDENCE",
                signal=signal,
                qp=qp,
                retained_package=previous_identity,
            )
            write(output / "no_update.json", record)
            return previous, weights, record
        reference_wall, reference_cpu = perf_counter(), process_time()
        reference, admission = build(
            target_folder,
            output / "reference",
            target,
            track_id,
            lateral_basis,
            lateral_weights,
            velocity_basis,
            weights,
            capability,
            previous=previous,
            previous_weights=previous_weights,
            mode=mode,
        )
        admission["reference_preparation_wall_s"] = perf_counter() - reference_wall
        admission["reference_preparation_cpu_s"] = process_time() - reference_cpu
        record = dict(
            status="REFERENCE_ADMITTED_PENDING_NUMERICAL_REVIEW",
            signal=signal,
            qp=qp,
            admission=admission,
            proposed_velocity_weights_m2ps2=weights,
            scientific_retention_authorized=False,
            controller_execution_authorized=False,
        )
        write(output / "proposal.json", record)
        return reference, weights, record
    except ValueError as error:
        write(
            output / "rejected.json",
            dict(
                reason=str(error),
                retained_package=previous_identity,
                proposed_velocity_weights_m2ps2=weights,
                scientific_retention_authorized=False,
            ),
        )
        raise
    finally:
        if package_identity(previous_folder) != previous_identity:
            raise RuntimeError("Retained reference changed during candidate preparation")
