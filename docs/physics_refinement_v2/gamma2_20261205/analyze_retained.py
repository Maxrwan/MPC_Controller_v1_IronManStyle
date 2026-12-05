"""Read retained gamma-2 data only; never solve, generate a reference or propagate."""

import bisect
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path

from physics_refinement_v2.run import preflight
from threading_study.config import ROOT, configure_accelerate

OUT = ROOT / "results/physics_refinement_v2/gamma2_20261205"
DOC = ROOT / "docs/physics_refinement_v2/gamma2_20261205"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stats(values):
    a = sorted(values)
    if not a:
        return None

    def quantile(p):
        k = (len(a) - 1) * p
        i = int(k)
        return a[i] + (a[min(i + 1, len(a) - 1)] - a[i]) * (k - i)

    return dict(
        count=len(a),
        mean=sum(a) / len(a),
        median=quantile(0.5),
        p95=quantile(0.95),
        maximum=a[-1],
        minimum=a[0],
        total=sum(a),
    )


def case_result(action, source, track):
    folder = OUT / action
    raw, summary, journal, telemetry = [
        read(folder / name)
        for name in [
            "raw.json",
            "summary.json",
            "preparation_journal.json",
            "physics_telemetry.json",
        ]
    ]
    supervisor = read(OUT / (action + ".supervisor.json"))
    completed = read(folder / "completed.json")
    reconciliation = read(folder / "evidence_reconciliation.json")
    assert summary == completed["summary"]
    assert summary["pass_gate"] and all(summary["criteria"].values())
    assert reconciliation["passed"] and supervisor["returncode"] == 0
    assert supervisor["reason"] == "worker_exit"
    assert len(raw["states"]) == len(telemetry)
    assert raw["initial_state"] == plan["common_initial"]["state"]
    assert not raw["failure"] and not raw["fallbacks"]
    for name, digest in read(folder / "provenance.json")["source_sha256"].items():
        assert sha(ROOT / name) == digest, name
    recurring = [p for p in journal if not p["startup"]]
    startup = [p for p in journal if p["startup"]]
    channels = ["vx", "vy", "r", "e_psi", "s_abs", "e_y"]
    errors = summary["prediction"]["individual_six_channel_errors"]
    for channel in channels:
        rms = sqrt(sum(r[channel] ** 2 for r in errors) / len(errors))
        assert abs(rms - summary["prediction"]["rms_by_channel"][channel]) < 1e-14
    command = raw["controls"]
    rates = [
        abs(b["delta"] - a["delta"]) / (b["application_time"] - a["application_time"])
        for a, b in zip(command, command[1:])
    ]
    peak_steering_rate = max(rates)
    assert peak_steering_rate <= 1 + 1e-8
    starts = [s["start_s_m"] for s in source.manifest["sectors"]]
    names = [s["name"] for s in source.manifest["sectors"]]
    groups = {}
    min_clearance = float("inf")
    for i, (row, phys) in enumerate(zip(raw["states"], telemetry)):
        assert row["time"] == phys["time"]
        s = row["s_abs"] % track.length
        geom = track.sample(s)
        min_clearance = min(
            min_clearance, geom.left_width - row["e_y"], geom.right_width + row["e_y"]
        )
        end = raw["states"][i + 1]["time"] if i + 1 < len(telemetry) else raw["end_time"]
        weight = end - row["time"]
        if weight <= 0:
            continue
        goal = source.sample(row["s_abs"])
        sector = names[max(0, bisect.bisect_right(starts, s) - 1)]
        lap = int(row["s_abs"] // track.length) + 1
        key = lap, sector
        g = groups.setdefault(
            key,
            dict(
                lap=lap,
                sector=sector,
                samples=0,
                duration_s=0.0,
                square=[0.0, 0.0, 0.0],
                progress_min_m=row["s_abs"],
                progress_max_m=row["s_abs"],
                utilization_peak=0.0,
                beta_peak_rad=0.0,
                yaw_rate_peak_radps=0.0,
                steering_peak_rad=0.0,
            ),
        )
        e = [
            row["e_y"] - goal["e_y_ref_m"],
            row["e_psi"] - goal["e_psi_ref_rad"],
            row["vx"] - goal["v_ref_mps"],
        ]
        g["samples"] += 1
        g["duration_s"] += weight
        g["square"] = [v + weight * x * x for v, x in zip(g["square"], e)]
        g["progress_max_m"] = row["s_abs"]
        g["utilization_peak"] = max(
            g["utilization_peak"],
            phys["front_combined_utilization"],
            phys["rear_combined_utilization"],
        )
        g["beta_peak_rad"] = max(g["beta_peak_rad"], abs(phys["beta"]))
        g["yaw_rate_peak_radps"] = max(g["yaw_rate_peak_radps"], abs(row["r"]))
        g["steering_peak_rad"] = max(g["steering_peak_rad"], abs(row["delta"]))
    sectors = []
    for g in groups.values():
        g["rms_ey_epsi_vx"] = [sqrt(v / g["duration_s"]) for v in g.pop("square")]
        sectors.append(g)
    admission = [p["optimizer_output_admission"] for p in journal]
    timing_keys = [
        "solve_time",
        "prediction_time",
        "gain_time",
        "total_compute_time",
        "planner_total_time",
        "preparation_excluding_evidence_s",
        "evidence_write_time",
        "planner_cpu_time",
        "preview_time",
        "postprocessing_time",
    ]
    cadence = 0.1 if action in ("P1", "P2") else 0.2
    return dict(
        disposition="PASS",
        summary={
            k: v
            for k, v in summary.items()
            if k not in ("prediction", "forecast_matches", "timing")
        },
        counts=reconciliation["counts"],
        truth_end_s=raw["end_time"],
        pending_at_end=raw["pending_at_end"],
        pending_actuator_at_end=raw["pending_actuator_at_end"],
        prediction={
            k: v for k, v in summary["prediction"].items() if k != "individual_six_channel_errors"
        },
        six_channel_individual_error_source=action
        + "/summary.json#/prediction/individual_six_channel_errors",
        input_observations=dict(
            steering_min_rad=min(r["delta"] for r in command),
            steering_max_rad=max(r["delta"] for r in command),
            acceleration_min_mps2=min(r["a_cmd"] for r in command),
            acceleration_max_mps2=max(r["a_cmd"] for r in command),
            steering_rate_peak_radps=peak_steering_rate,
            steering_total_variation_rad=sum(
                abs(b["delta"] - a["delta"]) for a, b in zip(command, command[1:])
            ),
            acceleration_total_variation_mps2=sum(
                abs(b["a_cmd"] - a["a_cmd"]) for a, b in zip(command, command[1:])
            ),
            startup_preposition_command=[command[0]["delta"], command[0]["a_cmd"]],
        ),
        physical_observations=dict(
            beta_peak_rad=max(abs(r["beta"]) for r in telemetry),
            vy_peak_mps=max(abs(r["vy"]) for r in raw["states"]),
            yaw_rate_peak_radps=max(abs(r["r"]) for r in raw["states"]),
            minimum_boundary_clearance_m=min_clearance,
            minimum_frenet_denominator=min(r["frenet_denominator"] for r in telemetry),
            minimum_front_load_N=min(r["fzf"] for r in telemetry),
            minimum_rear_load_N=min(r["fzr"] for r in telemetry),
            front_utilization_peak=max(r["front_combined_utilization"] for r in telemetry),
            rear_utilization_peak=max(r["rear_combined_utilization"] for r in telemetry),
            utilization_stats=stats(
                [
                    max(r["front_combined_utilization"], r["rear_combined_utilization"])
                    for r in telemetry
                ]
            ),
            max_abs_longitudinal_balance_residual_N=max(
                abs(r["force_balance_x_N"]) for r in telemetry
            ),
            max_abs_lateral_balance_residual_mps2=max(
                abs(r["force_balance_y_mps2"]) for r in telemetry
            ),
        ),
        solver=dict(
            statuses=dict(Counter(p["status"] for p in journal)),
            max_slack_m=max(p["max_slack"] for p in journal),
            max_primal_infeasibility=max(p["primal_infeasibility"] for p in journal),
            raw_constraint_violation_max=max(
                a["raw_feasibility"]["constraint_violation"] for a in admission
            ),
            raw_variable_violation_max=max(
                a["raw_feasibility"]["variable_violation"] for a in admission
            ),
            restored_constraint_violation_max=max(
                a["restored_feasibility"]["constraint_violation"] for a in admission
            ),
            restored_variable_violation_max=max(
                a["restored_feasibility"]["variable_violation"] for a in admission
            ),
            restoration_count=sum(a["restoration_applied"] for a in admission),
            all_raw_feasible=all(a["raw_feasibility"]["passed"] for a in admission),
            all_restored_feasible=all(a["restored_feasibility"]["passed"] for a in admission),
            all_downstream_domain_passed=all(a["downstream_domain_passed"] for a in admission),
            iterations=stats([p["iterations"] for p in journal]),
        ),
        releases=dict(
            actual_count=len(raw["releases"]),
            actual_urgent_count=sum(r["urgent"] for r in raw["releases"]),
            triggers=raw["triggers"],
            misses=raw["misses"],
            actual_release_times_s=[r["time"] for r in raw["releases"]],
            imposed_recurring_delays_s=[p["physical_delay"] for p in recurring],
            startup_count=len(startup),
            pending_at_end=raw["pending_at_end"],
        ),
        handoffs=dict(
            rejected=sum(not h["accepted"] for h in raw["handoffs"]),
            max_abs_nominal_delta_jump_rad=max(
                abs(h["nominal_delta_jump"]) for h in raw["handoffs"]
            ),
            max_abs_nominal_acceleration_jump_mps2=max(
                abs(h["nominal_acceleration_jump"]) for h in raw["handoffs"]
            ),
            min_reserve_s=summary["min_reserve_s"],
        ),
        computation=dict(
            startup={k: stats([p[k] for p in startup]) for k in timing_keys},
            recurring={k: stats([p[k] for p in recurring]) for k in timing_keys},
            preparation_exceeds_nominal_period_count=sum(
                p["planner_total_time"] > cadence for p in recurring
            ),
            preparation_excluding_evidence_exceeds_period_count=sum(
                p["preparation_excluding_evidence_s"] > cadence for p in recurring
            ),
            codriver={
                k: stats([r[k] for r in command])
                for k in [
                    "total_time",
                    "kernel_time",
                    "command_validation_time",
                    "interpolation_time",
                    "feedback_time",
                ]
            },
            codriver_descriptive_compute_deadline_count=sum(
                r["computational_deadline_exceeded"] for r in command
            ),
            release_capture_wall_s=summary["release_capture_wall_s"],
            all_evidence_write_wall_s=summary["evidence_write_wall_s"],
            worker_resources={k: v for k, v in completed.items() if k != "summary"},
            supervisor_resources={
                k: supervisor[k]
                for k in [
                    "wall_s",
                    "wall_limit_s",
                    "minimum_observed_free_disk_bytes",
                    "aggregate_output_limit_bytes",
                    "returncode",
                    "reason",
                ]
            },
        ),
        sector_method=(
            "Native left-held time weights and original Planning named sectors; "
            "per-lap spatial endpoints retained; no favorable resampling or new gate"
        ),
        sectors=sectors,
    )


if __name__ == "__main__":
    plan = read(ROOT / "configs/physics_refinement_v2/gamma2_execution_plan.json")
    manifest = dict(
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),
        command=sys.argv,
        script_sha256=sha(Path(__file__)),
        preflight=preflight(aggregate_limit=2**30),
        native=configure_accelerate(1),
        classification="OFFLINE_RETAINED_DATA_ANALYSIS_NO_SOLVER_PREPROCESS_OR_PROPAGATION",
    )
    (OUT / "preparation/reporting_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    from physics_refinement_v2.gamma2 import inputs
    from physics_refinement_v2.metrics import relative_change

    _, _, _, _, track, source, _ = inputs()
    cases = {action: case_result(action, source, track) for action in ("P1", "P2", "P3")}
    comparisons = {}
    for base, candidate in [("P1", "P2"), ("P2", "P3")]:
        a, b = cases[base], cases[candidate]
        values = {
            "lateral_rms": (a["summary"]["rms_ey_epsi_vx"][0], b["summary"]["rms_ey_epsi_vx"][0]),
            "prediction_rms": (
                a["prediction"]["selected_prediction_rms_m"],
                b["prediction"]["selected_prediction_rms_m"],
            ),
            "iterations_mean": (a["summary"]["iterations_mean"], b["summary"]["iterations_mean"]),
            "heading_rms": (a["summary"]["rms_ey_epsi_vx"][1], b["summary"]["rms_ey_epsi_vx"][1]),
            "speed_rms": (a["summary"]["rms_ey_epsi_vx"][2], b["summary"]["rms_ey_epsi_vx"][2]),
            "preparation_count": (a["counts"]["plans"], b["counts"]["plans"]),
            "total_iterations": (
                a["solver"]["iterations"]["total"],
                b["solver"]["iterations"]["total"],
            ),
        }
        comparisons[base + "_vs_" + candidate] = {
            k: dict(baseline=v[0], candidate=v[1], relative=relative_change(*v))
            for k, v in values.items()
        }
    result = dict(
        classification=manifest["classification"],
        source_executable="2d8697ed5ccb0decc8ec02979328808ae48e1c74",
        cases=cases,
        comparisons=comparisons,
        P4=dict(
            status="NOT_RUN_INFEASIBLE",
            enrichment_adoption="INCONCLUSIVE_PREREQUISITE_UNAVAILABLE",
            cache_assessment_sha256=plan["cache_assessment_sha256"],
        ),
        limits=[
            "Single synthetic realization per configuration; no repetition/error bars",
            "Respective V1/V2 synthetic plants differ; no empirical tire-accuracy inference",
            "P2/P3 release-frequency policies differ; native packet populations are not identical",
            (
                "Imposed physical latency is separate from descriptive "
                "controller/evidence/host computation"
            ),
        ],
    )
    (DOC / "analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps({"cases": list(cases), "comparisons": comparisons, "P4": result["P4"]}, indent=2)
    )
