"""Assess the original G5 observations offline; never compose or execute a controller."""

import csv
import hashlib
import json
import subprocess

from threading_study.config import ROOT, configure_accelerate

ORIGINAL = "results/physics_refinement_v2/authorized_20261204_94d339a/G5"
RAW_SHA = "268f3fa9c3d6738fd802bf584a9578edecdb79a968a20db6f976c04149d96fc8"
EXECUTABLE = "223c32efc81289791639df33e0c5caf3c4a7aa29"
OUTPUT = "results/physics_refinement_v2/recovery_20261205_G5"


def recover():
    configure_accelerate(1)
    import numpy as np

    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.state import STATE_NAMES
    from physics_refinement_v2.completion import assess_completion, scientific_gate
    from physics_refinement_v2.evidence import atomic_json, reconcile
    from physics_refinement_v2.execution_plan import load_plan
    from physics_refinement_v2.metrics import iteration_mean, prediction_report, tracking_rms
    from physics_refinement_v2.worker import load

    folder, output = ROOT / ORIGINAL, ROOT / OUTPUT
    output.mkdir(exist_ok=False)

    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    assert sha(folder / "raw.json") == RAW_SHA
    provenance = json.loads((folder / "provenance.json").read_text())
    for name, expected in provenance["source_sha256"].items():
        original = subprocess.check_output(["git", "show", EXECUTABLE + ":" + name], cwd=ROOT)
        assert hashlib.sha256(original).hexdigest() == expected, name
    old_record = json.loads(
        (ROOT / "docs/physics_refinement_v2/execution_20261204/validation_record.json").read_text()
    )
    for entry in old_record["evidence_archive"]["members"]:
        assert sha(ROOT / entry["path"]) == entry["sha256"], entry["path"]
    assert (
        sha(ROOT / old_record["evidence_archive"]["path"])
        == old_record["evidence_archive"]["sha256"]
    )
    raw = json.loads((folder / "raw.json").read_text())
    journal = json.loads((folder / "preparation_journal.json").read_text())
    checked = reconcile(folder, raw)
    assert checked["passed"]
    plan = load_plan()
    case = next(c for c in plan["cases"] if c["id"] == "G5")
    parameters, tire, _, _, track, reference = load()
    plant = DynamicBicycleV2(parameters, track, tire_physics=tire)
    completion = assess_completion(
        raw, case, track.length, expected_initial=plan["common_initial"]["state"]
    )
    tracking = tracking_rms(raw["states"], reference, raw["end_time"])
    prediction = prediction_report(raw, track.length)
    iterations = iteration_mean(journal)
    previous = json.loads(
        (folder.parent / "offline_analysis/G5_offline_assessment.json").read_text()
    )
    np.testing.assert_allclose(
        tracking, previous["tracking"]["primary_time_weighted_rms_ey_epsi_vx"], rtol=0, atol=1e-14
    )
    assert iterations == previous["solver"]["iterations_mean"]
    assert completion == previous["physical_completion"]
    with (
        folder.parent / "offline_analysis/accepted_original_fourth_step_errors.csv"
    ).open() as stream:
        old_rows = {int(r["plan_id"]): r for r in csv.DictReader(stream)}
    differences = []
    for row in prediction["individual_six_channel_errors"]:
        prior = old_rows[row["plan_id"]]
        assert row["time"] == float(prior["time"]) and row["step"] == 4
        differences.extend(abs(row[k] - float(prior[k])) for k in STATE_NAMES)
    assert len(differences) == 1770 and max(differences) < 1e-12
    assert (
        prediction["accepted_packet_count"] == 297
        and prediction["eligible_fourth_step_count"] == 295
    )
    assert len(prediction["excluded_predictions"]) == 3
    assert prediction["coverage"]["eligible_counts_by_bin"] == previous["prediction"]["bin_counts"]
    # Re-evaluate the physical algebra at every recorded state/held command, without propagation.
    maxima = dict(
        utilization=0.0, force_balance_N=0.0, body_ax_balance_mps2=0.0, body_ay_balance_mps2=0.0
    )
    minimum_clearance = float("inf")
    for row in raw["states"]:
        x = np.array([row[k] for k in STATE_NAMES])
        u = np.array([row["delta"], row["a_cmd"]])
        diagnostics = plant.diagnostics(x, u)
        dx = plant.derivative(x, u)
        geometry = track.sample(x[4] % track.length)
        minimum_clearance = min(
            minimum_clearance, geometry.left_width - x[5], geometry.right_width + x[5]
        )
        maxima["utilization"] = max(
            maxima["utilization"],
            diagnostics.front_combined_utilization,
            diagnostics.rear_combined_utilization,
        )
        maxima["force_balance_N"] = max(
            maxima["force_balance_N"], abs(diagnostics.longitudinal_balance_residual)
        )
        maxima["body_ax_balance_mps2"] = max(
            maxima["body_ax_balance_mps2"], abs(dx[0] - x[2] * x[1] - row["a_cmd"])
        )
        maxima["body_ay_balance_mps2"] = max(
            maxima["body_ay_balance_mps2"],
            abs(dx[1] + x[2] * x[0] - diagnostics.total_body_y / parameters.mass),
        )
    admission_ok = all(
        p["optimizer_output_admission"]["accepted"]
        and all(
            p["optimizer_output_admission"][stage]["passed"]
            for stage in ["raw_feasibility", "restored_feasibility"]
        )
        and p["max_slack"] <= 1e-5
        for p in journal
    )
    prerequisites = dict(
        source_identity_verified=True,
        original_member_hashes_verified=True,
        checkpoint_reconciliation=checked["passed"],
        completion=completion["complete"],
        required_metrics_available=tracking is not None and iterations is not None,
        scientific_gate=scientific_gate(
            raw, completion, tracking is not None and iterations is not None
        ),
        optimizer_admission_and_slack=admission_ok,
        physical_domain=minimum_clearance >= 0 and maxima["utilization"] <= 1 + 1e-9,
        matches_previous_1770_errors=len(differences) == 1770 and max(differences) < 1e-12,
    )
    assert all(prerequisites.values()), prerequisites
    assessment = dict(
        classification="OFFLINE_RECOVERED_G5_ASSESSMENT",
        status="PASS_PENDING_INDEPENDENT_REVIEW",
        pass_gate=True,
        original_executable=EXECUTABLE,
        original_raw_sha256=RAW_SHA,
        original_worker_exit=1,
        original_export_failure_preserved=True,
        prerequisites=prerequisites,
        completion=completion,
        reconciliation=checked,
        rms_ey_epsi_vx=tracking,
        iterations_mean=iterations,
        prediction=prediction,
        rechecked_physical_maxima=maxima,
        min_center_clearance_m=minimum_clearance,
        max_comparison_difference=max(differences),
        individual_errors_checked=len(differences),
        original_files_sha256={
            str(p.relative_to(ROOT)): sha(p) for p in sorted(folder.rglob("*")) if p.is_file()
        },
        corrected_helper_sha256=sha(ROOT / "scripts/task007c_resume/physics.py"),
        no_solve_or_simulation=True,
    )
    atomic_json(output / "assessment.json", assessment)
    assert sha(folder / "raw.json") == RAW_SHA
    assert not (folder / "summary.json").exists() and not (folder / "completed.json").exists()
    print(
        json.dumps(
            dict(
                status=assessment["status"],
                prerequisites=prerequisites,
                max_comparison_difference=max(differences),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    recover()
