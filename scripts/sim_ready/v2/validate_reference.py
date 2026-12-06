"""Validate a supplied reference file and its native preview without solving or changing it."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))


def validate(path, progress=0):
    from apex.config import load_vehicle_parameters
    from apex.control.mpc.preview import make_preview
    from apex.sim_ready.reference import load_levine
    from apex.sim_ready.v2.reference import ExternalReference
    from apex.sim_ready.v2.wire import strict_loads

    track, _ = load_levine(ROOT)
    message = strict_loads(Path(path).read_bytes())
    reference = ExternalReference(message, track, frame="map")
    parameters = load_vehicle_parameters(
        ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
    )
    preview = make_preview(
        track, parameters, reference, progress, horizon=8, dt=0.1, racing_reference=reference
    )
    return {
        "schema": "apex.reference-validation/2",
        "status": "PASS_FORMAT_AND_PREVIEW_ONLY",
        "reference": reference.manifest,
        "file_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "preview_progress": preview.progress.tolist(),
        "preview_body_vx_mps": preview.values[3].tolist(),
        "velocity_modified": False,
        "dynamic_feasibility": "OWNER_EVIDENCE_REQUIRED",
        "actuator_speed_cap": "NOT_CREATED",
        "numerical_optimization": "NOT_RUN",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True)
    p.add_argument("--progress", type=float, default=0)
    p.add_argument("--report", required=True)
    a = p.parse_args()
    result = validate(a.input, a.progress)
    path = Path(a.report)
    with path.open("x") as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps(result))
