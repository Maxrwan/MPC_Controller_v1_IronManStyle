"""Offline assessment of the retained G5 run; no solver, simulation or case dispatch.

The failed original export is preserved. An owned-array DataFrame adapter lets the
unchanged historical prediction_errors function unwrap its local heading copy.
No original case file, source, threshold, packet timestamp or observation is changed.
"""
# ruff: noqa: E402
# Native SINGLE configuration must precede numerical imports.

import hashlib
import json
from pathlib import Path

from threading_study.config import configure_accelerate

native = configure_accelerate(1)
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from physics_refinement_v2.completion import assess_completion, scientific_gate
from physics_refinement_v2.execution_plan import load_plan, require_case_execution
from physics_refinement_v2.metrics import iteration_mean, tracking_rms
from physics_refinement_v2.worker import load
from task007c_resume.physics import prediction_errors

from apex.coordinates.angles import wrap_angle
from apex.state import STATE_NAMES, STATE_UNITS

ROOT = Path(__file__).resolve().parents[3]
CAMPAIGN = ROOT / "results/physics_refinement_v2/authorized_20261204_94d339a"
OUT = CAMPAIGN / "offline_analysis"
OUT.mkdir(exist_ok=False)
RAW = CAMPAIGN / "G5/raw.json"
raw_bytes = RAW.read_bytes()
raw_hash = hashlib.sha256(raw_bytes).hexdigest()
raw = json.loads(raw_bytes)
telemetry = json.loads((RAW.parent / "physics_telemetry.json").read_text())
plans = json.loads((RAW.parent / "preparation_journal.json").read_text())
p, tire, _, _, track, reference = load()
plan = load_plan()
case = next(c for c in plan["cases"] if c["id"] == "G5")
state = pd.DataFrame(raw["states"])
original_view_writeable = bool(state[list(STATE_NAMES)].to_numpy().flags.writeable)


class OwnedFrame(pd.DataFrame):
    @property
    def _constructor(self):
        return OwnedFrame

    def to_numpy(self, *args, **kwargs):
        kwargs["copy"] = True
        return super().to_numpy(*args, **kwargs)


owned = OwnedFrame(raw["states"])
assert np.array_equal(state[list(STATE_NAMES)].to_numpy(), owned[list(STATE_NAMES)].to_numpy())
assert owned[list(STATE_NAMES)].to_numpy().flags.writeable
for packet in raw["packets"]:
    assert abs(packet["timestamps"][0] - packet["intended_handoff_time"]) <= 1e-9
    assert abs(packet["timestamps"][4] - packet["timestamps"][0] - 0.4) <= 1e-9
errors = prediction_errors(owned, raw["packets"])
statuses = {h["plan_id"]: "accepted" if h["accepted"] else "rejected" for h in raw["handoffs"]}
if raw["startup_packet_accepted"]:
    statuses[0] = "accepted"
errors["packet_status"] = errors.plan_id.map(statuses).fillna("pending")
errors.to_csv(OUT / "all_horizon_prediction_errors.csv", index=False)
fourth = errors[(errors.step == 4) & (errors.packet_status == "accepted")].copy()
fourth["actual_s_abs"] = np.interp(fourth.time, state.time, state.s_abs)
fourth.to_csv(OUT / "accepted_original_fourth_step_errors.csv", index=False)
exclusions = []
for packet in raw["packets"]:
    status = statuses.get(packet["plan_id"], "pending")
    target = packet["timestamps"][4]
    if status != "accepted" or target < state.time.iloc[0] or target > state.time.iloc[-1]:
        exclusions.append(
            dict(
                plan_id=packet["plan_id"],
                packet_status=status,
                nominal_origin_time=packet["timestamps"][0],
                target_time=target,
                reason=(
                    status + "_packet"
                    if status != "accepted"
                    else "outside_recorded_truth_no_extrapolation"
                ),
            )
        )
(OUT / "excluded_predictions.json").write_text(json.dumps(exclusions, indent=2) + "\n")


def stats(values):
    values = np.asarray(list(values), dtype=float)
    if not len(values):
        return None
    return dict(
        count=len(values),
        min=float(values.min()),
        mean=float(values.mean()),
        median=float(np.median(values)),
        p95=float(np.quantile(values, 0.95)),
        max=float(values.max()),
        rms=float(np.sqrt(np.mean(values**2))),
    )


completion = assess_completion(
    raw, case, track.length, expected_initial=plan["common_initial"]["state"]
)
rms = tracking_rms(raw["states"], reference, raw["end_time"])
iterations = iteration_mean(plans)
clearance, tracking = [], []
for row in raw["states"]:
    g = track.sample(row["s_abs"] % track.length)
    goal = reference.sample(row["s_abs"])
    clearance.append(min(g.left_width - row["e_y"], g.right_width + row["e_y"]))
    tracking.append(
        dict(
            time=row["time"],
            s_abs=row["s_abs"],
            lateral=row["e_y"] - goal["e_y_ref_m"],
            heading=wrap_angle(row["e_psi"] - goal["e_psi_ref_rad"]),
            velocity=row["vx"] - goal["v_ref_mps"],
        )
    )
tracking = pd.DataFrame(tracking)
tracking.to_csv(OUT / "tracking_errors.csv", index=False)
controls = pd.DataFrame(raw["controls"])
steering_rates = np.diff(controls.delta) / np.diff(controls.application_time)
accepted_packets = [
    packet for packet in raw["packets"] if statuses.get(packet["plan_id"]) == "accepted"
]
coverage = [
    int(
        (
            (fourth.actual_s_abs % track.length >= i * track.length / 8)
            & (fourth.actual_s_abs % track.length < (i + 1) * track.length / 8)
        ).sum()
    )
    for i in range(8)
]
admissions = [event["optimizer_output_admission"] for event in plans]
remaining = {}
for case_id in ["E5", "G10", "D5", "M5"]:
    auth = json.loads(
        (
            ROOT / "configs/physics_refinement_v2/conservative_execution_authorization.json"
        ).read_text()
    )
    try:
        require_case_execution(
            case_id=case_id, output=ROOT / auth["outputs"][case_id], phase="supervisor"
        )
    except PermissionError as error:
        remaining[case_id] = dict(
            disposition="CENSORED_NOT_RUN",
            reason="G5 worker/export predecessor failure",
            gate_reason=str(error),
            physical_coverage=None,
        )
    else:
        raise AssertionError("A downstream case unexpectedly became admissible")
summary = dict(
    classification="OFFLINE_RETAINED_RUN_ASSESSMENT_NOT_A_REPLACEMENT_EXECUTION",
    case="G5",
    executable_delivery_disposition="FAIL_EXPORT",
    supervisor_returncode=1,
    physical_completion=completion,
    observed_scientific_checks_without_export=scientific_gate(
        raw, completion, rms is not None and iterations is not None
    ),
    authoritative_original_failure=(
        "G5/failure.json; no summary/completed receipt replaced or manufactured"
    ),
    raw_sha256=raw_hash,
    native_analysis=native,
    analysis_ownership_adapter=dict(
        original_numpy_view_writeable=original_view_writeable,
        adapter_returns_owned_copy=True,
        math_function_unchanged=True,
        helper_sha256=hashlib.sha256(
            (ROOT / "scripts/task007c_resume/physics.py").read_bytes()
        ).hexdigest(),
        purpose="Safe local heading unwrapping; original data/timestamps unchanged",
    ),
    physical_coverage=dict(
        track_length_m=track.length,
        terminal_progress_m=raw["terminal_state"]["state"][4],
        full_laps=len(raw["lap_times"]),
        lap_times_s=raw["lap_times"],
        recorded_window_s=[state.time.iloc[0], state.time.iloc[-1]],
        confirmed_end_s=raw["end_time"],
        recorded_states=len(state),
        applied_controls=len(controls),
    ),
    tracking=dict(
        primary_time_weighted_rms_ey_epsi_vx=rms,
        absolute_error_stats={
            k: stats(abs(tracking[k])) for k in ["lateral", "heading", "velocity"]
        },
    ),
    prediction=dict(
        definition=(
            "Accepted original node 4, nominal origin+0.4 s, "
            "gated startup included, realized closed-loop"
        ),
        accepted_packet_count=len(accepted_packets),
        eligible_fourth_step_count=len(fourth),
        excluded_or_censored=exclusions,
        bin_counts=coverage,
        eligible_actual_progress_range_m=[
            float(fourth.actual_s_abs.min()),
            float(fourth.actual_s_abs.max()),
        ],
        rms_by_channel={name: float(np.sqrt(np.mean(fourth[name] ** 2))) for name in STATE_NAMES},
        channel_units=dict(zip(STATE_NAMES, STATE_UNITS)),
        signed_error_stats={name: stats(fourth[name]) for name in STATE_NAMES},
        all_six_individual_errors="accepted_original_fourth_step_errors.csv",
        no_extrapolation=True,
        no_terminal_endpoint_truth_substitution=True,
    ),
    solver=dict(
        preparations=len(plans),
        startup_preparations=sum(bool(e.get("startup")) for e in plans),
        solver_status_counts=pd.Series([e["status"] for e in plans]).value_counts().to_dict(),
        successful_preparations=sum(e["success"] for e in plans),
        iterations_mean=iterations,
        iteration_distribution=stats(e["iterations"] for e in plans),
        pending_at_end=raw["pending_at_end"],
        pending_plan_ids=[e["plan_id"] for e in plans if e.get("completed") is False],
        max_primal_infeasibility=max(e["primal_infeasibility"] for e in plans),
        max_slack_m=max(e["max_slack"] for e in plans),
        admissions_accepted=sum(a["accepted"] for a in admissions),
        progress_restorations=sum(a["restoration_applied"] for a in admissions),
        startup_original_progress=admissions[0]["original_initial_progress"],
        startup_restored_progress=raw["packets"][0]["states"][0][4],
        max_raw_constraint_violation=max(
            a["raw_feasibility"]["constraint_violation"] for a in admissions
        ),
        max_restored_constraint_violation=max(
            a["restored_feasibility"]["constraint_violation"] for a in admissions
        ),
    ),
    physical=dict(
        min_recorded_center_clearance_m=min(clearance),
        min_vx_mps=float(state.vx.min()),
        max_vx_mps=float(state.vx.max()),
        max_front_utilization=max(d["front_combined_utilization"] for d in telemetry),
        max_rear_utilization=max(d["rear_combined_utilization"] for d in telemetry),
        min_front_normal_load_N=min(d["fzf"] for d in telemetry),
        min_rear_normal_load_N=min(d["fzr"] for d in telemetry),
        max_abs_longitudinal_balance_residual_N=max(
            abs(d["longitudinal_balance_residual"]) for d in telemetry
        ),
        max_abs_body_ax_minus_command_mps2=max(abs(d["body_ax"] - d["a_cmd"]) for d in telemetry),
        max_abs_body_ay_balance_residual_mps2=max(
            abs(d["body_ay"] - d["total_body_y"] / p.mass) for d in telemetry
        ),
        max_abs_beta_rad=max(abs(d["beta"]) for d in telemetry),
        note=(
            "Recorded samples and checked runner termination; "
            "center clearance is not swept-body safety"
        ),
    ),
    inputs=dict(
        steering_rad=stats(controls.delta),
        acceleration_command_mps2=stats(controls.a_cmd),
        max_abs_physical_steering_rate_radps=float(abs(steering_rates).max()),
        startup_preposition=plans[0]["prepositioned_control"],
        startup_preposition_is_unmodelled_prelaunch=True,
    ),
    chronology=dict(
        planner_misses=len(raw["misses"]),
        codriver_misses=len(raw["codriver_misses"]),
        fallback_events=len(raw["fallbacks"]),
        handoff_acceptances=sum(h["accepted"] for h in raw["handoffs"]),
        handoff_rejections=sum(not h["accepted"] for h in raw["handoffs"]),
        minimum_reserve_s=min(r["reserve"] for r in raw["reserves"]),
        pending_actuator_at_end=raw["pending_actuator_at_end"],
        imposed_preparation_availability_s=0.06,
        imposed_tracker_latency_s=0,
    ),
    timing=dict(
        full_recorded_preparation_s=stats(e["planner_total_time"] for e in plans),
        preparation_excluding_identified_append_cost_s=stats(
            e["preparation_excluding_evidence_s"] for e in plans
        ),
        solver_only_s=stats(e["solve_time"] for e in plans),
        tracker_s=stats(c["total_time"] for c in raw["controls"]),
        identified_preparation_evidence_writes_s=stats(e["evidence_write_time"] for e in plans),
        preparation_over_100ms=sum(e["planner_total_time"] > 0.1 for e in plans),
        preparation_over_200ms=sum(e["planner_total_time"] > 0.2 for e in plans),
        startup_preparation_s=plans[0]["planner_total_time"],
        process_threads_observed_after_prepare=None,
        process_threads_unavailable_reason=(
            "Samples existed only in process memory; export failed before final summary"
        ),
        evidence_status=json.loads((RAW.parent / "evidence_status.json").read_text()),
        failure_resources=json.loads((RAW.parent / "failure.json").read_text()),
        supervisor=json.loads((CAMPAIGN / "G5.supervisor.json").read_text()),
        caveat=(
            "Host timing is descriptive and instrumented; initial preparation_started "
            "write is outside "
            "per-attempt timer. Imposed 60 ms is not host completion or Pi qualification."
        ),
    ),
    remaining_cases=remaining,
    adoption=dict(
        disposition="INCONCLUSIVE_RETAIN_GEOMETRIC_PENDING_MATCHED_E5",
        thresholds_unchanged=True,
        reason="No E5 observation; no matched 10%/10% comparison can be made",
    ),
    frequency_comparison=dict(disposition="INCONCLUSIVE", reason="G10 not run"),
    disturbance_and_mismatch=dict(
        disposition="NOT_TESTED", reason="D5/M5 not run", recovery_time_s=None
    ),
    gamma2_readiness=dict(
        disposition="NOT_READY_FOR_EXECUTION_AUTHORIZATION",
        reason="Conservative program stopped at G5 export failure; E5/G10/D5/M5 pending",
        matrix_unchanged=["P1", "P2", "P3", "P4 conditional on E5 adoption"],
    ),
)
(OUT / "G5_offline_assessment.json").write_text(
    json.dumps(summary, indent=2, allow_nan=False) + "\n"
)
fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout="constrained")
for ax, name, unit in zip(axes, ["lateral", "heading", "velocity"], ["m", "rad", "m/s"]):
    ax.plot(tracking.s_abs, tracking[name], linewidth=0.7)
    ax.set_ylabel(name + " error [" + unit + "]")
    ax.grid(alpha=0.25)
axes[-1].set_xlabel("Actual centerline progress [m]")
fig.suptitle("Retained G5 one-lap data — original export failed; no new simulation")
fig.savefig(OUT / "tracking_errors.png", dpi=150)
plt.close(fig)
fig, axes = plt.subplots(3, 2, figsize=(11, 8), sharex=True, layout="constrained")
for ax, name, unit in zip(axes.flat, STATE_NAMES, STATE_UNITS):
    ax.plot(fourth.actual_s_abs, fourth[name], linewidth=0.8)
    ax.set_ylabel(name + " error [" + unit + "]")
    ax.grid(alpha=0.25)
for ax in axes[-1]:
    ax.set_xlabel("Actual target progress [m]")
fig.suptitle(
    "Accepted original fourth-step realized errors — retained G5, owned-copy offline export"
)
fig.savefig(OUT / "prediction_errors.png", dpi=150)
plt.close(fig)
assert hashlib.sha256(RAW.read_bytes()).hexdigest() == raw_hash
assert not (RAW.parent / "summary.json").exists() and not (RAW.parent / "completed.json").exists()
print(
    json.dumps(
        {
            k: summary[k]
            for k in [
                "physical_coverage",
                "tracking",
                "prediction",
                "solver",
                "physical",
                "chronology",
            ]
        },
        indent=2,
    )
)
