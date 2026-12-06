"""Static reference admission and labelled uniform comparison controls, never vehicle runs."""

import csv
import json
import shutil
from dataclasses import asdict
from pathlib import Path
from time import perf_counter, process_time

import numpy as np
from scipy.integrate import simpson
from scipy.interpolate import PPoly

from ..history import write
from ..reference import digest, package_identity
from ..velocity.feasibility import certify
from ..velocity.geometry import from_reference, geometry_identity
from ..velocity.polynomial import product
from ..velocity.reference import build
from .config import capability


def seal(
    folder,
    target_folder,
    target,
    reference,
    parent_folder,
    lateral,
    velocity,
    lateral_weights,
    velocity_weights,
    mode,
    kind,
    admission,
    **extra,
):
    packet = dict(
        target_sha256=package_identity(target_folder),
        commanded_sha256=package_identity(Path(folder) / "reference"),
        previous_reference=str(Path(parent_folder).resolve()),
        previous_sha256=package_identity(parent_folder),
        lateral_basis_id=lateral.id,
        velocity_basis_id=velocity.id,
        lateral_weights_m=np.asarray(lateral_weights).tolist(),
        velocity_weights_m2ps2=None
        if velocity_weights is None
        else np.asarray(velocity_weights).tolist(),
        geometry_id=geometry_identity(reference),
        mode=mode,
        reference_kind=kind,
        capability=asdict(capability()),
        reference_admitted=True,
        scientific_retention=False,
        admission=admission,
        **extra,
    )
    write(Path(folder) / "packet.json", packet)
    return packet


def baseline(folder, target_folder, target, track_id, lateral, velocity, lateral_weights):
    folder = Path(folder)
    wall, cpu = perf_counter(), process_time()
    mode = "disabled" if not np.any(lateral_weights) else "lateral_only"
    ref, admission = build(
        target_folder,
        folder / "reference",
        target,
        track_id,
        lateral,
        lateral_weights,
        velocity,
        np.zeros(velocity.count),
        capability(),
        mode=mode,
    )
    geometry = from_reference(
        ref, target.splines["v_ref_mps"], ref.splines["v_ref_mps"], velocity, capability()
    )
    admission["continuous_static_certificate"] = certify(
        ref.splines["v_ref_mps"],
        target.splines["v_ref_mps"],
        ref.splines["v_ref_mps"],
        velocity,
        np.zeros(velocity.count),
        geometry,
        capability(),
    )
    admission.update(
        preparation_wall_s=perf_counter() - wall, preparation_cpu_s=process_time() - cpu
    )
    return seal(
        folder,
        target_folder,
        target,
        ref,
        folder / "reference",
        lateral,
        velocity,
        lateral_weights,
        np.zeros(velocity.count),
        mode,
        "baseline",
        admission,
    )


def reference_time(reference, original_speed):
    s = reference.s
    s = np.unique(np.r_[s, (s[:-1] + s[1:]) / 2, reference.splines["v_ref_mps"].x])
    kc = np.array([reference.track.centerline.geometry(float(v))[3] for v in s])
    q = (1 - kc * reference.splines["e_y_ref_m"](s)) / np.cos(reference.splines["e_psi_ref_rad"](s))
    return float(simpson(q / reference.splines["v_ref_mps"](s), x=s)), float(
        simpson(q / original_speed(s), x=s)
    )


def uniform(
    folder,
    target_folder,
    target,
    track_id,
    lateral,
    velocity,
    parent_folder,
    targeted,
    lateral_weights,
):
    from apex.planning_reference.reference import PlanningReference

    wall, cpu = perf_counter(), process_time()
    desired_time, original_time = reference_time(targeted, target.splines["v_ref_mps"])
    alpha = original_time / desired_time
    if not 1 / 1.05 <= alpha <= 1:
        raise ValueError("Uniform matched-time reference outside declared penalty envelope")
    folder = Path(folder)
    shutil.copytree(parent_folder, folder / "reference")
    original = target.splines["v_ref_mps"]
    speed = PPoly(original.c * alpha, original.x, extrapolate="periodic")
    p = folder / "reference/planning_reference.csv"
    with p.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        row["v_ref_mps"] = repr(float(speed(float(row["s_track_m"]))))
    with p.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    write(
        folder / "reference/speed_polynomial.json",
        dict(knots_m=speed.x.tolist(), coefficients=speed.c.tolist()),
    )
    m = folder / "reference/planning_manifest.json"
    manifest = json.loads(m.read_text())
    manifest.update(
        interpolation="periodic_cubic_geometry_serialized_speed",
        reference_version="sirl-w2a-uniform-" + digest(p),
        generator_revision="sirl-w2a-uniform-comparison-only",
    )
    m.write_text(json.dumps(manifest, indent=2) + "\n")
    ref = PlanningReference(
        folder / "reference", target.track, track_id, feasibility_policy="strict"
    )
    parent = PlanningReference(parent_folder, target.track, track_id, feasibility_policy="strict")
    geom = from_reference(ref, original, parent.splines["v_ref_mps"], velocity, capability())
    z0 = product(original, original)
    reduction = PPoly(z0.c * (1 - alpha**2), z0.x, extrapolate="periodic")
    certificate = certify(
        ref.splines["v_ref_mps"],
        original,
        parent.splines["v_ref_mps"],
        velocity,
        np.zeros(velocity.count),
        geom,
        capability(),
        expected_reduction=reduction,
        enforce_increment=False,
    )
    (folder / "reference/planning_validation.json").write_text(
        json.dumps(ref.validation, indent=2) + "\n"
    )
    admission = dict(
        velocity_certificate=certificate,
        preparation_wall_s=perf_counter() - wall,
        preparation_cpu_s=process_time() - cpu,
    )
    return seal(
        folder,
        target_folder,
        target,
        ref,
        parent_folder,
        lateral,
        velocity,
        lateral_weights,
        None,
        "comparison_only",
        "uniform_control",
        admission,
        uniform_scale=alpha,
        predicted_target_time_s=desired_time,
        predicted_uniform_time_s=original_time / alpha,
    )
