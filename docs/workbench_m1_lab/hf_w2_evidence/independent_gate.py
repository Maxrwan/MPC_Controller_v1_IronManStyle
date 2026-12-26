"""Stdlib independent HF-W2 modal and evidence readback."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile

PARENT = "6899b5fe31c66c5f1eaa66881b475904711aac74"
SOURCE = "ba27b4d0abbbe3f09714bd4eaad28022fe143f71"


def polynomial(z):
    return math.fsum(z**i / math.factorial(i) for i in range(5))


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def match(a, b, *, tolerance=1e-8):
    assert math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance), (a, b)


def main(root, evidence):
    config = read_json(root / "configs/planning/hf_w2/experiment_a.json")
    assert config["accepted_parent"] == PARENT
    wheel = root / "tools/apex_workbench/m1_lab/assets/apex_control-1.0.1-py3-none-any.whl"
    assert file_sha(wheel) == config["frozen_wheel_sha256"]
    with ZipFile(wheel) as archive:
        profile = archive.read("apex/control/m1/profile.py").decode()
        tracker = archive.read("apex/control/trajectory/tracker.py").decode()
        assert all(k in profile for k in ("NODE_PERIOD = 0.100", "SUBSTEPS = 4", "TRACKER_PERIOD = 0.010"))
        assert "model.rk4(dt, 2)" in tracker

    p = config["v2_parameters"]
    cf, cr = p["front_cornering_stiffness"], p["rear_cornering_stiffness"]
    lf, lr = p["lf"], p["lr"]
    assert math.isclose(cf * lf, cr * lr, abs_tol=1e-14)
    coefficients = ((cf + cr) / p["mass"], (cf * lf**2 + cr * lr**2) / p["yaw_inertia"])

    qualification = read_json(evidence / "qualification.json")
    assert qualification["git_revision"] == SOURCE
    assert qualification["wheel_sha256"] == file_sha(wheel)
    ledger = read_json(evidence / "attempt_ledger.json")
    assert ledger == dict(status="BLOCKED_BEFORE_CLOSED_LOOP", smoke_attempts=0, lap_attempts=0,
                          closed_loop_worker_wall_seconds=0)
    reference = evidence / "reference"
    for filename, digest in qualification["reference_sha256"].items():
        assert file_sha(reference / filename) == digest
    historical = root / config["reference"]["historical"]
    assert file_sha(reference / "track_source.json") == file_sha(historical / "track_source.json")
    assert file_sha(historical / "planning_reference.csv") == config["reference"]["historical_csv_sha256"]
    reference_validation = read_json(reference / "planning_validation.json")
    assert reference_validation["accepted"]

    for filename, digest in qualification["parameter_matching"]["experimental_reference_sha256"].items():
        assert file_sha(evidence / "slipx_reference" / filename) == digest
    changes = [name for name, original in qualification["parameter_matching"]["source_reference_sha256"].items()
               if file_sha(evidence / "slipx_reference" / name) != original]
    assert changes == ["tyres/sponge_carpet.yaml"]
    assert qualification["parameter_matching"]["slipx_nominal_friction_axes"] == [1.05] * 4

    modal_gaps, startup = [], None
    for row in qualification["modes"]:
        speed = row["speed_mps"]
        for i, coefficient in enumerate(coefficients):
            pole = -coefficient / speed
            tracker_factor = polynomial(pole * 0.005) ** 2
            reference_factor = math.exp(pole * 0.01)
            match(row["continuous_per_s"][i], pole)
            match(row["nmpc"][i], polynomial(pole * 0.025) ** 4)
            match(row["nmpc_exact"][i], math.exp(pole * 0.1))
            match(row["tvlqr"][i], tracker_factor)
            match(row["tvlqr_half"][i], polynomial(pole * 0.0025) ** 4)
            match(row["tvlqr_exact"][i], reference_factor)
            modal_gaps.append(abs(tracker_factor - reference_factor))
        if row["s_m"] == 0.0:
            startup = row

    assert startup is not None
    match(qualification["witness"]["central_difference_yaw_multiplier"], startup["nmpc"][1], tolerance=1e-6)
    match(qualification["tvlqr_max_abs_modal_error"], max(modal_gaps))
    lo, hi = 2.5, 3.0
    for _ in range(55):
        mid = 0.5 * (lo + hi)
        if polynomial(-mid) > 1.0:
            hi = mid
        else:
            lo = mid
    stability_edge = (lo + hi) / 2
    speed_boundary = coefficients[1] * 0.025 / stability_edge
    match(qualification["nmpc_rk4_minimum_stable_yaw_probe_speed_mps"], speed_boundary)
    assert max(row["speed_mps"] for row in qualification["modes"]) < speed_boundary
    assert all(row["nmpc"][1] > 1 for row in qualification["modes"])
    assert qualification["initial"]["pass_"] and qualification["frames"]["pass_"]
    return {
        "reviewed_revision": SOURCE,
        "nmpc_block_confirmed": True,
        "decay_coefficients": list(coefficients),
        "real_negative_rk4_boundary_magnitude": stability_edge,
        "nmpc_minimum_stable_yaw_probe_speed_mps": speed_boundary,
        "startup": startup,
        "reference_csv_byte_identity": (
            file_sha(reference / "planning_reference.csv") == file_sha(historical / "planning_reference.csv")
        ),
        "worst_tvlqr_modal_gap": max(modal_gaps),
        "modal_rows_verified": len(qualification["modes"]),
        "closed_loop_attempts": ledger,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(main(args.root, args.evidence), indent=2, allow_nan=False))
