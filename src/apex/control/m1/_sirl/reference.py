"""Offline geometry regeneration through the unchanged accepted Planning loader."""

import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def package_identity(folder):
    return {p.name: digest(p) for p in sorted(Path(folder).iterdir()) if p.is_file()}


def offset_geometry(track, stations, offset):
    from apex.coordinates.angles import wrap_angle

    geometry = np.array([track.centerline.geometry(float(s)) for s in stations])
    xy = geometry[:, :2] + offset[:, None] * np.c_[-np.sin(geometry[:, 2]), np.cos(geometry[:, 2])]
    xy[-1] = xy[0]
    curve = CubicSpline(stations, xy, bc_type="periodic")
    first, second = curve(stations, 1), curve(stations, 2)
    metric = np.linalg.norm(first, axis=1)
    if not np.isfinite(metric).all() or min(metric) <= 0.1:
        raise ValueError("Irregular offset geometry")
    heading = np.unwrap(np.arctan2(first[:, 1], first[:, 0]))
    return dict(
        x_ref_m=xy[:, 0],
        y_ref_m=xy[:, 1],
        psi_ref_rad=heading,
        e_y_ref_m=offset,
        e_psi_ref_rad=np.array([wrap_angle(a - b) for a, b in zip(heading, geometry[:, 2])]),
        kappa_ref_1pm=(first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]) / metric**3,
    )


def build_reference(target_folder, output, target, track_identity, basis, weights):
    from apex.planning_reference.reference import PlanningReference

    output = Path(output)
    weights = basis.weights(weights)
    shutil.copytree(target_folder, output)
    if np.any(weights):
        offset = target.frame.e_y_ref_m.to_numpy() + basis.evaluate(target.s) @ weights
        offset[-1] = offset[0]
        geometry = offset_geometry(target.track, target.s, offset)
        path = output / "planning_reference.csv"
        with path.open(newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        # Preserve the literal original speed and station fields: identical parsing/interpolant.
        for key, values in geometry.items():
            if key not in fields:
                fields.append(key)
            for row, value in zip(rows, values, strict=True):
                row[key] = repr(float(value))
        for key in ("e_y_ref_m", "e_psi_ref_rad", "kappa_ref_1pm"):
            rows[-1][key] = rows[0][key]
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        path = output / "planning_manifest.json"
        manifest = json.loads(path.read_text())
        manifest.update(
            reference_version="sirl-" + digest(output / "planning_reference.csv"),
            generator_revision="sirl-w1-periodic-cubic-v1",
        )
        path.write_text(json.dumps(manifest, indent=2) + "\n")
    ref = PlanningReference(output, target.track, track_identity, feasibility_policy="strict")
    for key in ("x", "c"):
        if not np.array_equal(
            getattr(ref.splines["v_ref_mps"], key), getattr(target.splines["v_ref_mps"], key)
        ):
            raise ValueError("Original velocity interpolant changed")
    dense = np.linspace(0, basis.length, 8 * basis.count + 1)
    correction = ref.splines["e_y_ref_m"](dense) - target.splines["e_y_ref_m"](dense)
    error = float(max(abs(correction - basis.evaluate(dense) @ weights)))
    curvature_change = float(
        max(abs(ref.splines["kappa_ref_1pm"](dense) - target.splines["kappa_ref_1pm"](dense)))
    )
    if error > basis.config.export_error_m:
        raise ValueError("Serialized correction no longer represents the basis")
    if curvature_change > basis.config.curvature_change_1pm:
        raise ValueError("Reference curvature change exceeds the research bound")
    for order, limit in (
        (0, basis.config.correction_m),
        (1, basis.config.slope),
        (2, basis.config.second_derivative_1pm),
    ):
        delivered = ref.splines["e_y_ref_m"](dense, order)
        delivered -= target.splines["e_y_ref_m"](dense, order)
        if max(abs(delivered)) > limit + 1e-8:
            raise ValueError("Delivered reconstructed correction bound failed")
    if np.any(weights):
        # A changed package must not carry the original geometry's validation sidecar.
        (output / "planning_validation.json").write_text(
            json.dumps(ref.validation, indent=2) + "\n"
        )
    return ref, dict(
        validation=ref.validation,
        export_error_m=error,
        curvature_change_1pm=curvature_change,
        package_sha256=package_identity(output),
    )
