"""Replay the historical gamma-1 geometry and velocity generator in a new package."""

from hashlib import sha256
import json
from pathlib import Path
import shutil

import numpy as np

from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from scripts.task007a.generate import generate


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def load_reference(folder):
    track, _, identity = load_track(folder / "track_source.json")
    return PlanningReference(folder, track, identity, feasibility_policy="strict")


def regenerate(root, config, output):
    settings = config["reference"]
    original = root / settings["historical"]
    historic_hash = digest(original / "planning_reference.csv")
    track_hash = digest(original / "track_source.json")
    if (historic_hash, track_hash, settings["gamma"]) != (
        settings["historical_csv_sha256"], settings["track_sha256"], 1.0
    ):
        raise ValueError("Historical gamma-1 reference identity mismatch")
    output.mkdir()
    shutil.copyfile(original / "track_source.json", output / "track_source.json")
    generate(output)
    manifest_path = output / "planning_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest.update(
        reference_version="hf-w2-slipx-reference-gamma-1",
        aggression_factor=1.0,
        aggression_policy="scale_base_speed_then_global_cap",
        base_reference_sha256=historic_hash,
        source_generator_sha256=digest(root / settings["generator"]),
        experimental_vehicle=config["v2_parameters"],
        vehicle_dependency_in_generation="none",
    )
    dump(manifest_path, manifest)
    reference = load_reference(output)
    dump(output / "planning_validation.json", reference.validation)
    return reference


def compare_geometry(reference, original, wheelbase):
    # Same gamma-1 interpolation and geometry with a corrected steering check:
    # the historical loader's advisory design check uses a hardcoded 0.30 m.
    s = np.sort(np.r_[reference.s, (reference.s[:-1] + reference.s[1:]) / 2])
    geometry = np.array([reference.track.centerline.geometry(x) for x in s])
    ey = reference.splines["e_y_ref_m"](s)
    xy = geometry[:, :2] + ey[:, None] * np.column_stack((-np.sin(geometry[:, 2]), np.cos(geometry[:, 2])))
    v = reference.splines["v_ref_mps"](s)
    metric = np.linalg.norm(np.gradient(xy, s, axis=0), axis=1)
    steer = np.arctan(wheelbase * reference.splines["kappa_ref_1pm"](s))
    rate = np.gradient(steer, s) * v / metric
    return {
        "maximum_delta_rad_at_approved_wheelbase": float(np.max(abs(steer))),
        "maximum_delta_rate_rad_s_at_approved_wheelbase": float(np.max(abs(rate))),
        "maximum_channel_difference": {
            key: float(np.max(abs(spline(s) - original.splines[key](s))))
            for key, spline in reference.splines.items()
        },
    }
