"""Compose W2 speed through the existing serialized-polynomial loader; W1 stays untouched."""

import csv
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from ..reference import build_reference, digest, package_identity
from .feasibility import certify
from .geometry import from_reference, geometry_identity
from .polynomial import bernstein, difference, partition, product


def kinematics(z, derivative, q):
    z, derivative, q = np.broadcast_arrays(z, derivative, q)
    if not np.isfinite([z, derivative, q]).all() or np.any(z <= 0) or np.any(q <= 0):
        raise ValueError("Squared speed and path metric must be finite and positive")
    return np.sqrt(z), derivative / (2 * q)


def speed_polynomial(original, basis, weights):
    """C1 periodic Hermite approximation, with a whole-interval squared-residual bound."""
    weights = basis.weights(weights)
    z0 = product(original, original)
    centers = np.arange(basis.count + 1) * basis.h
    near = np.clip(np.searchsorted(original.x, centers), 1, len(original.x) - 1)
    separation = np.minimum(abs(centers - original.x[near]), abs(centers - original.x[near - 1]))
    export_centers = centers[separation > basis.config.export_min_knot_separation_m]
    knots = partition(
        basis.length, original.x, export_centers, spacing=basis.config.certificate_spacing_m
    )
    for refinement in range(8):
        reduction = basis.evaluate(knots) @ weights
        z = original(knots) ** 2 - reduction
        dz = 2 * original(knots) * original(knots, 1) - basis.evaluate(knots, 1) @ weights
        v, _ = kinematics(z, dz, np.ones(len(z)))
        slope = dz / (2 * v)
        if abs(v[-1] - v[0]) > 1e-10 or abs(slope[-1] - slope[0]) > 1e-10:
            raise ValueError("Nonperiodic original speed or squared-speed reconstruction")
        v[-1], slope[-1] = v[0], slope[0]
        polynomial = CubicHermiteSpline(knots, v, slope, extrapolate="periodic")
        certificate_knots = partition(
            basis.length, knots, centers, original.x, spacing=basis.config.certificate_spacing_m
        )
        residual = bernstein(
            difference(product(polynomial, polynomial), z0, certificate_knots), certificate_knots, 6
        )
        residual += bernstein(basis.spline(weights), certificate_knots, 6)
        error_cells = np.max(abs(residual), axis=1) / (2 * basis.config.minimum_speed_mps)
        error = float(np.max(error_cells))
        derivative_error = bernstein(
            difference(
                product(polynomial, polynomial).derivative(), z0.derivative(), certificate_knots
            ),
            certificate_knots,
            5,
        ) + bernstein(basis.spline(weights).derivative(), certificate_knots, 5)
        derivative_cells = np.max(abs(derivative_error), axis=1)
        derivative_error = float(np.max(derivative_cells))
        if (
            error <= basis.config.export_speed_error_mps
            and derivative_error <= basis.config.export_z_derivative_error_mps2
        ):
            return polynomial, dict(
                refinement=refinement,
                export_error_bound_mps=error,
                z_derivative_error_bound_mps2=derivative_error,
                export_knots=len(knots),
                refinement_policy="Local bisection; every true breakpoint remains in certification",
            )
        bad = (error_cells > basis.config.export_speed_error_mps) | (
            derivative_cells > basis.config.export_z_derivative_error_mps2
        )
        mid = (certificate_knots[:-1] + certificate_knots[1:]) / 2
        parents = np.unique(
            np.clip(np.searchsorted(knots, mid[bad], side="right") - 1, 0, len(knots) - 2)
        )
        knots = np.unique(np.r_[knots, (knots[parents] + knots[parents + 1]) / 2])
    raise ValueError(
        f"Serialized velocity export failed: speed bound {error}; "
        f"squared-speed derivative bound {derivative_error}"
    )


def validate_mode(mode, lateral_weights, velocity_weights):
    if mode not in ("disabled", "lateral_only", "velocity_only", "combined"):
        raise ValueError("Unknown reference-learning mode")
    if (mode in ("disabled", "velocity_only") and np.any(lateral_weights)) or (
        mode in ("disabled", "lateral_only") and np.any(velocity_weights)
    ):
        raise ValueError("Weights conflict with the explicit learning mode")


def build(
    target_folder,
    output,
    target,
    track_id,
    lateral_basis,
    lateral_weights,
    velocity_basis,
    velocity_weights,
    capability,
    *,
    previous=None,
    previous_weights=None,
    mode="combined",
):
    from apex.planning_reference.reference import PlanningReference

    lateral_weights = lateral_basis.weights(lateral_weights)
    velocity_weights = velocity_basis.weights(velocity_weights)
    if (
        abs(velocity_basis.length - target.length) > 1e-10
        or abs(lateral_basis.length - target.length) > 1e-10
    ):
        raise ValueError("Reference and basis periods must agree")
    validate_mode(mode, lateral_weights, velocity_weights)
    target_identity = package_identity(target_folder)
    if not np.any(velocity_weights) and previous is not None:
        if any(
            not np.array_equal(
                getattr(previous.splines["v_ref_mps"], key),
                getattr(target.splines["v_ref_mps"], key),
            )
            for key in ("x", "c")
        ):
            raise ValueError(
                "Velocity reset requires explicit rollback, including absent coefficient metadata"
            )
    reference, admission = build_reference(
        target_folder, output, target, track_id, lateral_basis, lateral_weights
    )
    if not np.any(velocity_weights):
        if previous_weights is not None and np.any(previous_weights):
            raise ValueError("Velocity reset is explicit rollback, not a reduction-only update")
        return reference, dict(**admission, velocity_changed=False, mode=mode)
    if "a_ref_mps2" in target.frame and np.any(target.frame.a_ref_mps2.to_numpy()):
        raise ValueError("Nonzero acceleration pseudo-reference requires separate review")
    previous = reference if previous is None else previous
    previous_weights = (
        np.zeros(velocity_basis.count)
        if previous_weights is None
        else velocity_basis.weights(previous_weights)
    )
    if geometry_identity(previous) != geometry_identity(reference):
        raise ValueError("Freeze lateral geometry for a velocity update; recertification required")
    original_speed, parent_speed = target.splines["v_ref_mps"], previous.splines["v_ref_mps"]
    parent_geometry = from_reference(
        reference, original_speed, parent_speed, velocity_basis, capability
    )
    certify(
        parent_speed,
        original_speed,
        parent_speed,
        velocity_basis,
        previous_weights,
        parent_geometry,
        capability,
    )
    speed, export = speed_polynomial(original_speed, velocity_basis, velocity_weights)
    output = Path(output)
    with (output / "planning_reference.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    for row in rows:
        row["v_ref_mps"] = repr(float(speed(float(row["s_track_m"]))))
    with (output / "planning_reference.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    (output / "speed_polynomial.json").write_text(
        json.dumps(dict(knots_m=speed.x.tolist(), coefficients=speed.c.tolist()), indent=2) + "\n"
    )
    path = output / "planning_manifest.json"
    manifest = json.loads(path.read_text())
    manifest.update(
        interpolation="periodic_cubic_geometry_serialized_speed",
        reference_version="sirl-w2-" + digest(output / "planning_reference.csv"),
        generator_revision="sirl-w2-squared-speed-v1",
    )
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    delivered = PlanningReference(output, target.track, track_id, feasibility_policy="strict")
    geometry = from_reference(delivered, original_speed, parent_speed, velocity_basis, capability)
    certificate = certify(
        delivered.splines["v_ref_mps"],
        original_speed,
        parent_speed,
        velocity_basis,
        velocity_weights,
        geometry,
        capability,
    )
    if package_identity(target_folder) != target_identity:
        raise ValueError("Immutable target changed")
    (output / "planning_validation.json").write_text(
        json.dumps(delivered.validation, indent=2) + "\n"
    )
    return delivered, dict(
        validation=delivered.validation,
        velocity_certificate=certificate,
        export=export,
        velocity_changed=True,
        velocity_basis_id=velocity_basis.id,
        mode=mode,
        target_sha256=target_identity,
        package_sha256=package_identity(output),
        acceleration_pseudo_reference="unchanged; omitted channel still samples zero",
    )
