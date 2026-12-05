"""Offline reporting of the five retained cases; no solve, preprocessing or propagation."""

# ruff: noqa: E402
import csv
import hashlib
import json

from threading_study.config import configure_accelerate

configure_accelerate(1)
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from physics_refinement_v2.evidence import reconcile
from physics_refinement_v2.execution_plan import ROOT, load_plan
from physics_refinement_v2.metrics import adoption_decision, relative_change, tracking_rms
from physics_refinement_v2.worker import load

from apex.state import STATE_NAMES

CAMPAIGN = ROOT / "results/physics_refinement_v2/continuation_20261205"
OUT = CAMPAIGN / "analysis"
OUT.mkdir(exist_ok=False)
BASE = ROOT / "results/physics_refinement_v2/authorized_20261204_94d339a/G5"
base = json.loads((BASE / "raw.json").read_text())
plan = load_plan()
parameters, tire, _, _, track, reference = load()
old = json.loads(
    (ROOT / "docs/physics_refinement_v2/recovery_20261205/G5_RECOVERED_ASSESSMENT.json").read_text()
)
old_details = json.loads((BASE.parent / "offline_analysis/G5_offline_assessment.json").read_text())
cache = json.loads((ROOT / "results/physics_refinement_v2/reference_final/cache.json").read_text())


def stats(values):
    values = np.asarray(list(values), dtype=float)
    if not len(values):
        return None
    return dict(
        count=len(values),
        mean=float(values.mean()),
        median=float(np.median(values)),
        p95=float(np.quantile(values, 0.95)),
        minimum=float(values.min()),
        maximum=float(values.max()),
        total=float(values.sum()),
    )


results, series = {}, {}
for case_id in ["G5", "E5", "G10", "D5", "M5"]:
    folder = BASE if case_id == "G5" else CAMPAIGN / case_id
    raw = base if case_id == "G5" else json.loads((folder / "raw.json").read_text())
    telemetry = json.loads((folder / "physics_telemetry.json").read_text())
    journal = json.loads((folder / "preparation_journal.json").read_text())
    assert raw["initial_state"] == plan["common_initial"]["state"]
    checked = reconcile(folder, raw)
    assert checked["passed"]
    if case_id == "G5":
        prediction = old["prediction"]
        rms, iterations = old["rms_ey_epsi_vx"], old["iterations_mean"]
        summary = dict(pass_gate=True, completion=old["completion"], observed_process_threads=None)
        worker = json.loads((folder / "failure.json").read_text())
    else:
        summary = json.loads((folder / "summary.json").read_text())
        prediction = json.loads((folder / "prediction_metrics.json").read_text())
        rms, iterations = summary["rms_ey_epsi_vx"], summary["iterations_mean"]
        worker = json.loads((folder / "completed.json").read_text())
        assert summary["pass_gate"] is True and worker["summary"]["pass_gate"] is True
    supervisor = json.loads(folder.with_name(case_id + ".supervisor.json").read_text())
    assert supervisor["reason"] == "worker_exit" and supervisor["returncode"] == (
        1 if case_id == "G5" else 0
    )
    identity = json.loads((folder / "execution.jsonl").open().readline())["payload"]
    assert identity["common_initial"] == plan["common_initial"]
    assert identity["cache_identity"] == (cache["sha256"] if case_id == "E5" else None)
    provenance = json.loads((folder / "provenance.json").read_text())
    assert provenance["native"]["mode_name"] == "single"
    if case_id != "G5":
        assert summary["observed_process_threads"] == [1]
        assert json.loads(folder.with_name(case_id + ".preflight.json").read_text())["passed"]
    control = raw["controls"]
    rate = [
        abs(b["delta"] - a["delta"]) / (b["application_time"] - a["application_time"])
        for a, b in zip(control, control[1:])
    ]
    clearance = []
    for row in raw["states"]:
        g = track.sample(row["s_abs"] % track.length)
        clearance.append(min(g.left_width - row["e_y"], g.right_width + row["e_y"]))
    assert min(clearance) >= 0 and not any(row["boundary_violation"] for row in raw["states"])
    assert all(p["success"] and p["max_slack"] <= 1e-5 for p in journal)
    assert all(p["optimizer_output_admission"]["accepted"] for p in journal)
    cf = parameters.front_cornering_stiffness * (1.1 if case_id == "M5" else 1)
    cr = parameters.rear_cornering_stiffness * (0.9 if case_id == "M5" else 1)
    assert all(t["cf"] == cf and t["cr"] == cr for t in telemetry)
    assert (
        max(max(t["front_combined_utilization"], t["rear_combined_utilization"]) for t in telemetry)
        <= 1 + 1e-9
    )
    with (OUT / (case_id + "_fourth_step_errors.csv")).open("w") as stream:
        rows = prediction["individual_six_channel_errors"]
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    series[case_id] = dict(
        time=np.array([r["time"] for r in raw["states"]]),
        progress=np.array([r["s_abs"] for r in raw["states"]]),
        state=np.array([[r[k] for k in STATE_NAMES] for r in raw["states"]]),
    )
    numerical = dict(
        disposition="PASS_RECOVERED_ASSESSMENT_ORIGINAL_EXPORT_FAILED"
        if case_id == "G5"
        else "PASS",
        original_worker_returncode=supervisor["returncode"],
        completion=summary["completion"],
        end_time_s=raw["end_time"],
        lap_times_s=raw["lap_times"],
        terminal_progress_m=raw["terminal_state"]["state"][4],
        recorded_states=len(raw["states"]),
        initial_state=raw["initial_state"],
        rms_ey_epsi_vx=rms,
        iterations_mean=iterations,
        prediction=prediction,
        preparations=len(journal),
        successful_preparations=sum(p["success"] for p in journal),
        pending_plan_ids=[p["plan_id"] for p in journal if p.get("completed") is False],
        solver_status_counts={
            status: sum(p["status"] == status for p in journal)
            for status in sorted({p["status"] for p in journal})
        },
        iteration_stats=stats(p["iterations"] for p in journal),
        max_slack_m=max(p["max_slack"] for p in journal),
        max_primal_infeasibility=max(p["primal_infeasibility"] for p in journal),
        min_center_clearance_m=min(clearance),
        max_front_utilization=max(t["front_combined_utilization"] for t in telemetry),
        max_rear_utilization=max(t["rear_combined_utilization"] for t in telemetry),
        min_front_load_N=min(t["fzf"] for t in telemetry),
        min_rear_load_N=min(t["fzr"] for t in telemetry),
        max_abs_force_balance_N=max(abs(t["longitudinal_balance_residual"]) for t in telemetry),
        max_abs_ax_command_balance_mps2=max(abs(t["body_ax"] - t["a_cmd"]) for t in telemetry),
        max_abs_ay_force_balance_mps2=max(
            abs(t["body_ay"] - t["total_body_y"] / parameters.mass) for t in telemetry
        ),
        max_abs_beta_rad=max(abs(t["beta"]) for t in telemetry),
        steering=stats(c["delta"] for c in control),
        acceleration=stats(c["a_cmd"] for c in control),
        max_abs_steering_rate_radps=max(rate),
        min_speed_mps=min(row["vx"] for row in raw["states"]),
        max_speed_mps=max(row["vx"] for row in raw["states"]),
        min_reserve_s=min(row["reserve"] for row in raw["reserves"]),
        planner_misses=len(raw["misses"]),
        codriver_misses=len(raw["codriver_misses"]),
        fallbacks=len(raw["fallbacks"]),
        handoffs_accepted=sum(h["accepted"] for h in raw["handoffs"]),
        handoffs_rejected=sum(not h["accepted"] for h in raw["handoffs"]),
        max_abs_feedback_heading_error_rad=max(abs(c["error_e_psi"]) for c in control),
        triggers=raw["triggers"],
        prepositioned_control=journal[0]["prepositioned_control"],
        preparation_over_60ms=sum(p["planner_total_time"] > 0.06 for p in journal),
        preparation_over_100ms=sum(p["planner_total_time"] > 0.1 for p in journal),
        preparation_over_200ms=sum(p["planner_total_time"] > 0.2 for p in journal),
        tracker_computational_overruns=sum(c["computational_deadline_exceeded"] for c in control),
        preparation_timing={
            k: stats(p[k] for p in journal)
            for k in [
                "planner_total_time",
                "planner_cpu_time",
                "prediction_time",
                "preview_geometry_time",
                "reference_generation_time",
                "preview_time",
                "warm_start_preparation_time",
                "parameter_update_time",
                "solver_adapter_time",
                "solve_time",
                "postprocessing_time",
                "total_compute_time",
                "gain_time",
                "evidence_write_time",
                "preparation_excluding_evidence_s",
            ]
        },
        tracker_timing={
            k: stats(c[k] for c in control)
            for k in [
                "interpolation_time",
                "feedback_time",
                "command_validation_time",
                "kernel_time",
                "cpu_time",
                "total_time",
            ]
        },
        startup_preparation_s=journal[0]["planner_total_time"],
        observed_process_threads=summary["observed_process_threads"],
        evidence_status=json.loads((folder / "evidence_status.json").read_text()),
        reconciliation=checked,
        supervisor=supervisor,
        worker_resources={k: worker.get(k) for k in ["wall_s", "cpu_s", "peak_rss_bytes"]},
        raw_sha256=hashlib.sha256((folder / "raw.json").read_bytes()).hexdigest(),
    )
    results[case_id] = numerical

# Compare complete native first-lap populations; no favorable matched subset.
g, e, ten = results["G5"], results["E5"], results["G10"]
comparable = all(
    results[k]["completion"]["complete"]
    and results[k]["prediction"]["coverage"]["all_bins_observed"]
    for k in ["G5", "E5"]
)


def metrics(v):
    return dict(
        lateral_rms=v["rms_ey_epsi_vx"][0],
        prediction_rms=v["prediction"]["selected_prediction_rms_m"],
        iterations_mean=v["iterations_mean"],
    )


adoption = adoption_decision(metrics(g), metrics(e), comparable_coverage=comparable)
assert cache["mathematical_gate_pass"] and all(
    results[k]["completion"]["complete"] for k in results
)
adoption["cache_mathematical_prerequisite"] = cache["mathematical_gate_pass"]
adoption["recommendation"] = (
    "ADOPT_ENRICHED_FOR_VALIDATED_CONSERVATIVE_SCOPE"
    if adoption["status"] == "ADOPTION_METRICS_PASS_PENDING_SCIENTIFIC_GATES"
    else "RETAIN_GEOMETRIC"
)
adoption["coverage_assessment"] = (
    "Both complete first laps, exact common origin/reference geometry/body-speed source, "
    "same 5 Hz/60 ms policy, all native eligible samples and all eight sectors; "
    "295 versus 296 targets, two accepted tail targets censored in each; "
    "no material coverage difference identified."
)
frequency = {k: relative_change(metrics(g)[k], metrics(ten)[k]) for k in metrics(g)}

# Diagnostics compare the matching G5 time prefix, never a new baseline run.
baseline = series["G5"]
robustness = {}
for case_id in ["D5", "M5"]:
    item = series[case_id]
    aligned = np.column_stack(
        [np.interp(item["time"], baseline["time"], baseline["state"][:, j]) for j in range(6)]
    )
    difference = item["state"] - aligned
    difference[:, 3] = (difference[:, 3] + np.pi) % (2 * np.pi) - np.pi
    raw = json.loads((CAMPAIGN / case_id / "raw.json").read_text())
    terminal = np.array(raw["terminal_state"]["state"])
    matching = np.array(
        [np.interp(raw["end_time"], baseline["time"], baseline["state"][:, j]) for j in range(6)]
    )
    end_difference = terminal - matching
    end_difference[3] = (end_difference[3] + np.pi) % (2 * np.pi) - np.pi
    robustness[case_id] = dict(
        baseline="retained G5 same physical time prefix",
        baseline_prefix_tracking_rms=tracking_rms(
            [r for r in base["states"] if r["time"] < raw["end_time"]],
            reference,
            raw["end_time"],
        ),
        observed_window_s=results[case_id]["end_time_s"],
        rms_difference_by_channel={
            k: float(np.sqrt(np.mean(difference[:, j] ** 2))) for j, k in enumerate(STATE_NAMES)
        },
        maximum_abs_difference_by_channel={
            k: float(abs(difference[:, j]).max()) for j, k in enumerate(STATE_NAMES)
        },
        terminal_difference_by_channel=dict(zip(STATE_NAMES, end_difference.tolist())),
        recovery_time_s=None,
        recovery_disposition=(
            "UNQUANTIFIED_WITHIN_BOUNDED_WINDOW_NO_PREDEFINED_SETTLING_BAND"
            if case_id == "D5"
            else "NOT_APPLICABLE_CONTINUOUS_MISMATCH"
        ),
        caveat=(
            "No new settling-time threshold; finite residual and only five "
            "post-disturbance seconds cannot establish asymptotic recovery."
            if case_id == "D5"
            else "Sustained mismatch over six seconds; no discrete recovery event is defined."
        ),
    )

report = dict(
    classification="OFFLINE_REPORT_NO_SCIENTIFIC_EXECUTION",
    status="WORK_COMPLETE_PENDING_REVIEW",
    cases=results,
    adoption=adoption,
    frequency_comparison=frequency,
    robustness=robustness,
    cache_historical_diagnostics={
        k: cache[k]
        for k in [
            "mathematical_gate_pass",
            "defect_ratio",
            "diagnostics",
            "geometric_diagnostics",
            "sha256",
        ]
    },
    gamma2=dict(
        P1_P2_P3="RECOMMEND_SEPARATE_BOUNDED_AUTHORIZATION",
        P4="CONDITIONALLY_ELIGIBLE_REQUIRES_OWN_GAMMA2_OFFLINE_FEASIBILITY",
        executed=False,
    ),
    no_G5_rerun=True,
    no_automatic_retry=True,
)
(OUT / "analysis.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout="constrained")
for case_id in ["G5", "E5", "G10"]:
    rows = results[case_id]["prediction"]["individual_six_channel_errors"]
    for ax, key in zip(axes, ["e_y", "e_psi", "r"]):
        ax.plot(
            [r["actual_s_abs"] for r in rows], [r[key] for r in rows], linewidth=0.7, label=case_id
        )
for ax, key, unit in zip(axes, ["e_y", "e_psi", "r"], ["m", "rad", "rad/s"]):
    ax.set_ylabel(key + " error [" + unit + "]")
    ax.grid(alpha=0.25)
    ax.legend()
axes[-1].set_xlabel("Actual target progress [m]")
fig.suptitle("Original fourth-step realized closed-loop errors — complete native populations")
fig.savefig(OUT / "lap_prediction_errors.png", dpi=150)
plt.close(fig)
fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True, layout="constrained")
for case_id in ["D5", "M5"]:
    item = series[case_id]
    for ax, j in zip(axes, [5, 3]):
        error = item["state"][:, j] - np.interp(
            item["time"], baseline["time"], baseline["state"][:, j]
        )
        ax.plot(item["time"], error, label=case_id, linewidth=0.9)
for ax, label in zip(axes, ["Lateral difference [m]", "Heading difference [rad]"]):
    ax.set_ylabel(label)
    ax.axvline(1, color="grey", linestyle=":")
    ax.grid(alpha=0.25)
    ax.legend()
axes[-1].set_xlabel("Physical time [s]")
fig.suptitle("Diagnostic differences from retained G5 prefix; D5 perturbation at 1 s")
fig.savefig(OUT / "robustness.png", dpi=150)
plt.close(fig)
print(json.dumps(dict(adoption=adoption, frequency=frequency, robustness=robustness), indent=2))
