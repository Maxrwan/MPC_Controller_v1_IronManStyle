"""Synthetic native-recording adapter; all pinned source/timing/coverage authority stays here."""

import gzip
import json
from pathlib import Path

import numpy as np

from ..alignment import align, native_samples
from ..config import SOURCE, identity
from ..offline import assess_record
from ..reference import package_identity
from ..source import sha, verify
from .geometry import geometry_identity
from .observations import DemandLap, ObservationContext, ObservationProvenance


def from_record(folder, target, basis, *, target_folder):
    """Read only full native-supported, offline-eligible observations; no seam padding."""
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    folder = Path(folder)
    request = json.loads((folder / "request.json").read_text())
    comp = json.loads((folder / "composition.json").read_text())
    if comp["target_sha256"] != package_identity(target_folder):
        raise ValueError("Immutable original target identity differs from the recording")
    execution = json.loads((folder / "execution.json").read_text())
    if (
        execution.get("returncode") != 0
        or execution.get("resource_stop")
        or not execution.get("source_unchanged")
        or execution.get("request_id") != identity(request)
    ):
        raise ValueError("Recording execution/source authority failed")
    runtime = Path(request["runtime"])
    if sha(runtime / "source.json") != request["runtime_manifest_sha256"]:
        raise ValueError("Recording runtime identity failed")
    verify(runtime)
    if request["schema"] == "apex-sirl-w2a-trial/1":
        authority = json.loads((folder / "authority.json").read_text())
        if any(
            sha(folder / name) != digest for name, digest in authority["files"].items()
        ) or authority["commanded_sha256"] != package_identity(folder / "reference"):
            raise ValueError("W2 recording checksum authority failed")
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
    reference_id = identity(package_identity(folder / "reference"))
    plant_id = identity(
        dict(
            parameters=comp["plant_parameters"],
            physics=comp.get("tire_physics", "RACING_TIRE_PHYSICS@" + SOURCE),
        )
    )
    context = ObservationContext(
        identity(comp["target_sha256"]),
        reference_id,
        identity(comp["controller_configuration"]),
        identity(comp["nominal_parameters"]),
        plant_id,
        identity(
            dict(
                timing=comp["timing"],
                tracker_dt=comp["simulation"]["tracker_dt"],
                planner_dt=comp["simulation"]["planner_dt"],
            )
        ),
        identity(
            dict(
                initial=comp["initial_state"],
                simulation=comp["simulation"],
                protocol="original-target-start-full-two-laps",
            )
        ),
        geometry_identity(command),
        identity(dict(basis=basis.id, stations=basis.grid.tolist())),
    )
    provenance = ObservationProvenance(
        "synthetic_native_recording",
        identity(
            dict(
                native=sha(folder / "native.json.gz"),
                composition=sha(folder / "composition.json"),
                request=sha(folder / "request.json"),
            )
        ),
        report["assessment_scope"],
        True,
        True,
        bool(report["completed_lap"]),
    )
    return DemandLap(
        reference_id,
        plant_id,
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
        context,
        provenance,
    )
