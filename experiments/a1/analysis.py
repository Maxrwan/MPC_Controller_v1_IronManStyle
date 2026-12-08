"""One complete causal paired pass, retained native metrics and prospective decisions."""

import json
import os
import tarfile
from dataclasses import asdict
from time import perf_counter, process_time

import numpy as np
import pandas as pd
from physics_refinement_v2.evidence import atomic_json, inspect_journal
from physics_refinement_v2.gamma2_metrics import window_tracking
from physics_refinement_v2.metrics import prediction_report
from task007c_resume.physics import prediction_errors
from task007d.forensics import packet_from_record

from apex.control.trajectory.prediction import CommittedControlPrefix
from apex.control.trajectory.tracker import TrackerConfig
from apex.coordinates.angles import wrap_angle
from apex.models.vehicle.parameters import VehicleParameters
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.simulation.prediction_capture import PredictionRelease
from apex.state import STATE_NAMES
from experiments.a1.campaign import OUTPUT, digest
from experiments.a1.metrics import Truth, criterion, distribution, summarize_pairs
from experiments.a1.predictors import Candidate, PlannerAdapter
from experiments.a1.runtime import inputs


def decode(record):
    c = record["context"]
    return PredictionRelease(
        c["plan_id"],
        tuple(c["state"]),
        c["estimated_delay"],
        CommittedControlPrefix(**c["prefix"]),
        None if c["packet"] is None else packet_from_record(c["packet"]),
        VehicleParameters(**c["parameters"]),
        TrackerConfig(**c["tracker_config"]),
        tuple(c["lower"]),
        tuple(c["upper"]),
    )


def paired(raw, releases, preps, model, track, stream, counter):
    truth = Truth(raw)
    engines = {m: Candidate(m, model, track) for m in "ABC"}
    rows = []
    for index, record in enumerate(releases):
        prototype = decode(record)
        t = prototype.prefix.release_time
        target = t + prototype.estimated_delay
        pid = prototype.plan_id
        for method in "ABC"[index % 3 :] + "ABC"[: index % 3]:
            if counter[0] >= 36000:
                raise ValueError("A1 paired forecast cap")
            buffer, tracker = prototype.forecast_inputs()
            tracker.previous[:] = record["tracker_previous"]
            adapter = PlannerAdapter(engines[method])
            row = dict(
                plan_id=pid,
                release_time=t,
                target=target,
                estimated_delay=prototype.estimated_delay,
                method=method,
                forecast_success=False,
                error=None,
                eligible=False,
                target_kind="node"
                if prototype.packet is not None
                and np.any(abs(prototype.packet.timestamps - target) <= 1e-10)
                else "interior",
            )
            # Offline JSON/packet decoding is not controller-required work. Recreate
            # both actual capture layers inside the timer; never time truth access.
            wall, cpu = perf_counter(), process_time()
            x = u = None
            try:
                prefix = CommittedControlPrefix(**asdict(prototype.prefix))
                context = PredictionRelease.capture(
                    pid, prototype.state, prototype.estimated_delay, prefix, buffer, tracker
                )
                adapter.bind(context, tracker.previous)
                x, u = adapter.predict(context.state, t, context.estimated_delay, buffer, tracker)
                row["forecast_success"] = True
            except (ValueError, np.linalg.LinAlgError) as error:
                row.update(
                    error=dict(type=type(error).__name__, reason=str(error)),
                    reason="forecast_invalid",
                )
            finally:
                row.update(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)
                counter[0] += 1
            if x is not None:
                row.update(forecast_state=x.tolist(), forecast_input=u.tolist())
                observation = truth.at(target, prototype)
                row.update({k: v for k, v in observation.items() if k not in ("state", "control")})
                if observation["eligible"]:
                    error = x - observation["state"]
                    error[3] = wrap_angle(error[3])
                    row.update(zip(STATE_NAMES, error.tolist()))
                    row.update(
                        delta=float(u[0] - observation["control"][0]),
                        a_cmd=float(u[1] - observation["control"][1]),
                    )
                    row.update(
                        actual_state=observation["state"].tolist(),
                        actual_input=observation["control"].tolist(),
                    )
            expected = preps.get(pid, {}).get("event")
            row["A_exact_identity"] = None
            if method == "A" and preps.get(pid, {}).get("method") == "A" and expected:
                row["A_exact_identity"] = (
                    bool(
                        row["forecast_success"]
                        and np.array_equal(x, expected["predicted_state"])
                        and np.array_equal(u, expected["predicted_previous_control"])
                    )
                    if expected.get("predicted_previous_control") is not None
                    else not row["forecast_success"]
                )
            stream.write(json.dumps(row, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
            rows.append(row)
            if row["A_exact_identity"] is False:
                raise RuntimeError("A replay differs from original recorded forecast")
    return rows


def native(raw, preps, reference, track, summary):
    prediction = prediction_report(raw, track.length)
    accepted_ids = {h["plan_id"] for h in raw["handoffs"] if h["accepted"]}
    if raw["startup_packet_accepted"]:
        accepted_ids.add(0)
    packets = [p for p in raw["packets"] if p["plan_id"] in accepted_ids]
    future = (
        prediction_errors(pd.DataFrame(raw["states"]), packets)
        if raw["states"] and packets
        else pd.DataFrame()
    )
    crossings = summary["completion"]["reconciled_crossing_times_s"]
    windows = {"whole": (0, raw["end_time"])}
    if len(crossings) == 2:
        windows.update(lap1=(0, crossings[0]), lap2=(crossings[0], crossings[1]))
    reports = {}
    for name, (start, end) in windows.items():
        selected = [p for p in preps if start <= p["release_time"] < end]
        stats = []
        missing_iterations = 0
        for p in selected:
            event = p.get("event") or {}
            if event.get("solver_attempted"):
                value = event.get("original_solver_statistics", {}).get("iterations")
                if isinstance(value, (int, float)) and np.isfinite(value):
                    stats.append(value)
                else:
                    missing_iterations += 1
        errors = [
            r for r in prediction["individual_six_channel_errors"] if start <= r["time"] < end
        ]
        bins = [0] * 8
        for row in errors:
            bins[min(7, int((row["actual_s_abs"] % track.length) / track.length * 8))] += 1
        accepted = (
            len(packets)
            if name == "whole"
            else sum(start <= p["timestamps"][4] < end for p in packets)
        )
        states = [r for r in raw["states"] if start <= r["time"] < end]
        reserves = [r["reserve"] for r in raw["reserves"] if start <= r["time"] < end]
        clearances = []
        for row in states:
            g = track.sample(row["s_abs"] % track.length)
            clearances.append(min(g.left_width - row["e_y"], g.right_width + row["e_y"]))
        urgent = [r for r in raw["releases"] if start <= r["time"] < end and r["urgent"]]
        busy = [
            r
            for r in raw["triggers"]
            if start <= r["time"] < end and r.get("kind") == "urgent_replan" and r.get("busy")
        ]
        deferred = 0
        for release in urgent:
            preceding = [
                r
                for r in raw["triggers"]
                if r.get("kind") == "urgent_replan" and r["time"] <= release["time"] + 1e-10
            ]
            deferred += bool(preceding and preceding[-1].get("busy"))
        reports[name] = dict(
            time_range=[start, end],
            tracking=window_tracking(raw, reference, start, end),
            complete={
                clock: distribution(p["cost"]["complete_" + clock + "_s"] for p in selected)
                for clock in ("wall", "cpu")
            },
            native_predictor={
                clock: distribution(
                    p["cost"]["predictor_" + clock + "_s"] for p in selected if not p["startup"]
                )
                for clock in ("wall", "cpu")
            },
            iterations=distribution(stats)
            if not missing_iterations
            else dict(count=len(stats), mean=None, missing=missing_iterations),
            min_clearance=min(clearances) if clearances else None,
            min_reserve=min(reserves) if reserves else None,
            reserve=distribution(reserves),
            clearance=distribution(clearances),
            prediction_rms={
                k: float(np.sqrt(np.mean([r[k] ** 2 for r in errors]))) if errors else None
                for k in STATE_NAMES
            },
            prediction_accepted=accepted,
            prediction_eligible=len(errors),
            prediction_fraction=len(errors) / accepted if accepted else None,
            bins=bins,
            urgent=len(urgent),
            urgent_immediate=len(urgent) - deferred,
            urgent_deferred=deferred,
            busy=len(busy),
            rejections=sum(not h["accepted"] and start <= h["time"] < end for h in raw["handoffs"]),
            misses=sum(start <= r["time"] < end for r in raw["misses"]),
            codriver_misses=sum(start <= r["time"] < end for r in raw["codriver_misses"]),
            fallbacks=sum(start <= r["time"] < end for r in raw["fallbacks"]),
        )
    return dict(
        windows=reports,
        prediction=prediction,
        lap_times=raw["lap_times"],
        pass_gate=summary["pass_gate"],
        failure=summary["failure"],
        attempts=len(preps),
        failed_attempts=sum(p.get("error") is not None for p in preps),
    ), future


def physical_report(raw, p, tire, track, source, reference, folder, name):
    """Algebraic diagnostics on recorded states; no plant step or new trajectory."""
    from apex.physics_v2.plant import DynamicBicycleV2

    plant = DynamicBicycleV2(p, track, tire_physics=tire)
    packets = {r["plan_id"]: packet_from_record(r) for r in raw["packets"]}
    rows = []
    for i, row in enumerate(raw["states"]):
        x = np.array([row[k] for k in STATE_NAMES])
        d = asdict(plant.diagnostics(x, [row["delta"], row["a_cmd"]]))
        nominal = packets[row["plan_id"]].sample(row["time"])[0]
        error = x - nominal
        error[3] = wrap_angle(error[3])
        goal = source.sample(row["s_abs"])
        selected = reference.sample(row["s_abs"])
        sector = next(
            s["name"]
            for s in reversed(source.manifest["sectors"])
            if s["start_s_m"] <= row["s_abs"] % track.length
        )
        right = raw["states"][i + 1]["time"] if i + 1 < len(raw["states"]) else raw["end_time"]
        rows.append(
            dict(
                time=row["time"],
                s_abs=row["s_abs"],
                delta=row["delta"],
                sector=sector,
                dt=right - row["time"],
                **d,
                **{"active_error_" + k: float(v) for k, v in zip(STATE_NAMES, error)},
                tracking_ey=row["e_y"] - selected["e_y_ref_m"],
                tracking_heading=wrap_angle(row["e_psi"] - selected["e_psi_ref_rad"]),
                tracking_vx=row["vx"] - selected["v_ref_mps"],
                geometric_heading_error=wrap_angle(row["e_psi"] - goal["e_psi_ref_rad"]),
            )
        )
    pd.DataFrame(rows).to_csv(folder / (name + "_derived_physical.csv"), index=False)
    sectors = {}
    for sector in source.manifest["sectors"]:
        group = [r for r in rows if r["sector"] == sector["name"]]
        weight = sum(r["dt"] for r in group)
        sectors[sector["name"]] = dict(
            count=len(group),
            time_s=weight,
            active_packet_rms={
                k: float(
                    np.sqrt(sum(r["dt"] * r["active_error_" + k] ** 2 for r in group) / weight)
                )
                if weight
                else None
                for k in STATE_NAMES
            },
            selected_tracking_rms={
                k: float(np.sqrt(sum(r["dt"] * r["tracking_" + k] ** 2 for r in group) / weight))
                if weight
                else None
                for k in ("ey", "heading", "vx")
            },
            front_utilization=distribution(r["front_combined_utilization"] for r in group),
            rear_utilization=distribution(r["rear_combined_utilization"] for r in group),
        )
    return dict(
        sectors=sectors,
        minimum_axle_load_N=min((min(r["fzf"], r["fzr"]) for r in rows), default=None),
        minimum_frenet_denominator=min((r["frenet_denominator"] for r in rows), default=None),
        max_abs_longitudinal_balance_residual_N=max(
            (abs(r["longitudinal_balance_residual"]) for r in rows), default=None
        ),
        derivation=(
            "Existing V2 diagnostics on retained physical samples; no evolution; "
            "full force/input channels in CSV"
        ),
    )


def compare(point, method, cases, pairs):
    base, candidate = cases.get(point + "-A"), cases.get(point + "-" + method)
    if not base or not candidate or not candidate["pass_gate"]:
        return dict(disposition="HARD_SCIENTIFIC_REJECTION_OR_NOT_RUN", criteria={})
    criteria = {}
    for window in ("whole", "lap2"):
        a, b = base["windows"].get(window), candidate["windows"].get(window)
        if a is None or b is None:
            criteria[window + ".complete_coverage"] = dict(status="INCONCLUSIVE")
            continue
        for clock in ("wall", "cpu"):
            criteria[f"{window}.complete_{clock}_mean"] = criterion(
                a["complete"][clock]["mean"], b["complete"][clock]["mean"], improvement=0.05
            )
            criteria[f"{window}.complete_{clock}_p95"] = criterion(
                a["complete"][clock]["p95"], b["complete"][clock]["p95"], degradation=0.10
            )
        for j, key in enumerate(("ey", "heading", "vx")):
            criteria[f"{window}.tracking_{key}"] = criterion(
                None if a["tracking"] is None else a["tracking"][j],
                None if b["tracking"] is None else b["tracking"][j],
                degradation=0.10,
            )
        criteria[window + ".step4_lateral_rms"] = criterion(
            a["prediction_rms"]["e_y"], b["prediction_rms"]["e_y"], degradation=0.10
        )
        criteria[window + ".iterations_mean"] = criterion(
            a["iterations"]["mean"], b["iterations"]["mean"], degradation=0.10
        )
        for key in ("min_clearance", "min_reserve"):
            criteria[window + "." + key] = criterion(a[key], b[key], margin=True)
        for key in ("urgent", "busy", "rejections", "codriver_misses", "fallbacks"):
            criteria[window + "." + key] = dict(
                status="PASS" if b[key] <= a[key] else "FAIL", baseline=a[key], candidate=b[key]
            )
        coverage = (
            a["prediction_fraction"] is not None
            and b["prediction_fraction"] is not None
            and all(a["bins"])
            and all(b["bins"])
        )
        coverage = bool(
            coverage
            and abs(a["prediction_fraction"] - b["prediction_fraction"]) <= 0.05
            and max(
                abs(x / sum(a["bins"]) - y / sum(b["bins"])) for x, y in zip(a["bins"], b["bins"])
            )
            <= 0.05
        )
        criteria[window + ".prediction_coverage"] = dict(
            status="PASS" if coverage else "INCONCLUSIVE"
        )
    for source, rows in pairs.items():
        if not source.startswith(point + "-"):
            continue
        if not cases[source]["pass_gate"]:
            continue  # Partial failed source contexts stay visible as supplementary evidence.
        for phase in ("whole", "lap2"):
            threshold = cases[source]["windows"].get("lap2", {}).get("time_range", [None])[0]
            selection = (
                rows
                if phase == "whole"
                else [r for r in rows if threshold is not None and r["release_time"] >= threshold]
            )
            a, b = [
                summarize_pairs(r for r in selection if r["method"] == m) for m in ("A", method)
            ]
            label = source + ".paired." + phase
            for clock in ("wall", "cpu"):
                criteria[label + "." + clock + "_mean"] = criterion(
                    a[clock]["mean"], b[clock]["mean"], improvement=0.25
                )
                criteria[label + "." + clock + "_p95"] = criterion(
                    a[clock]["p95"], b[clock]["p95"], degradation=0.10
                )
            for key in (*STATE_NAMES, "delta", "a_cmd"):
                criteria[label + ".rms_" + key] = criterion(
                    a["errors"][key], b["errors"][key], degradation=0.10
                )
            for m, v in (("A", a), (method, b)):
                criteria[label + "." + m + "_truth_coverage"] = dict(
                    status="PASS"
                    if v["eligible_fraction"] is not None and v["eligible_fraction"] >= 0.99
                    else "INCONCLUSIVE"
                )
                criteria[label + "." + m + "_valid_forecasts"] = dict(
                    status="PASS" if v["count"] and v["forecast_failures"] == 0 else "FAIL"
                )
    statuses = [v["status"] for v in criteria.values()]
    disposition = (
        "SCIENTIFICALLY_VALID_ADOPTION_CRITERIA_FAILED"
        if "FAIL" in statuses
        else "INCONCLUSIVE"
        if "INCONCLUSIVE" in statuses
        else "QUALIFIED_AT_POINT"
    )
    return dict(disposition=disposition, criteria=criteria)


def analyze(plan, native_mode):
    folder = OUTPUT / "analysis"
    folder.mkdir(exist_ok=False)
    cases, pairs, raw_cases = {}, {}, {}
    counter = [0]
    with (folder / "paired.jsonl").open("x") as stream:
        for case in plan["cases"]:
            name, point = case["id"], case["point"]
            raw_path = OUTPUT / name / "raw.json"
            if not raw_path.exists():
                continue
            raw = json.loads(raw_path.read_text())
            summary = json.loads((OUTPUT / name / "summary.json").read_text())
            records = inspect_journal(OUTPUT / name)["records"]
            releases = [r["payload"] for r in records if r["kind"] == "release_context"]
            preps = [r["payload"] for r in records if r["kind"] == "a1_preparation"]
            p, tire, track, source, reference, initial = inputs(
                point, cache_path=OUTPUT / "retained_cache.json"
            )
            model = SymbolicBicycleV2(p, tire)
            pairs[name] = paired(
                raw, releases, {p["plan_id"]: p for p in preps}, model, track, stream, counter
            )
            cases[name], future = native(raw, preps, reference, track, summary)
            cases[name]["physical"] = physical_report(
                raw, p, tire, track, source, reference, folder, name
            )
            cases[name]["observed_threads"] = sorted({p["observed_threads"] for p in preps})
            cases[name]["native"] = summary["native"]
            cases[name]["constraint_activity"] = dict(
                max_predicted_slack_m=max(
                    (
                        p["event"]["max_slack"]
                        for p in preps
                        if p.get("event") and p["event"].get("max_slack") is not None
                    ),
                    default=None,
                ),
                max_abs_applied_delta_rad=max(
                    (abs(r["delta"]) for r in raw["controls"]), default=None
                ),
                acceleration=distribution(r["a_cmd"] for r in raw["controls"]),
            )
            future.to_csv(folder / (name + "_original_future_errors.csv"), index=False)
            raw_cases[name] = raw
            atomic_json(folder / (name + "_metrics.json"), cases[name])
    decisions = {
        point: {method: compare(point, method, cases, pairs) for method in "BC"}
        for point in ("CE5", "G2G10")
    }
    report = dict(
        classification="RETAINED_PENDING_INDEPENDENT_REVIEW",
        native=native_mode,
        cases=cases,
        paired_forecasts=counter[0],
        paired_summaries={
            s: {m: summarize_pairs(r for r in rows if r["method"] == m) for m in "ABC"}
            for s, rows in pairs.items()
        },
        decisions=decisions,
        global_decision={
            m: (
                "QUALIFIED_AT_BOTH_POINTS_PENDING_REVIEW"
                if all(decisions[p][m]["disposition"] == "QUALIFIED_AT_POINT" for p in decisions)
                else "NO_GLOBAL_QUALIFICATION"
            )
            for m in "BC"
        },
        interpretation=(
            "Complete predictor strategies, including different pending-input estimates; "
            "descriptive host cost against instrumented A, not production savings, Pi or WCET."
        ),
    )
    atomic_json(folder / "analysis.json", report)
    plots(folder, report, raw_cases, pairs)
    text = [
        "# A1 bounded numerical results",
        "",
        "RETAINED_PENDING_INDEPENDENT_REVIEW",
        "",
        report["interpretation"],
        "",
        "| Point | B | C |",
        "|---|---|---|",
    ]
    for point, values in decisions.items():
        text.append(f"| {point} | {values['B']['disposition']} | {values['C']['disposition']} |")
    text += [
        "",
        "All individual criteria, complete native and paired populations, exclusions and "
        "six-channel "
        "errors are retained in analysis.json and paired.jsonl. No production selection is made.",
    ]
    (folder / "REPORT.md").write_text("\n".join(text) + "\n")
    archives = {}
    for case in plan["cases"]:
        name = case["id"]
        if (OUTPUT / name).exists():
            target = folder / (name + "_evidence.tar.gz")
            with tarfile.open(target, "w:gz") as archive:
                archive.add(OUTPUT / name, arcname=name)
            archives[target.name] = dict(sha256=digest(target), bytes=target.stat().st_size)
    atomic_json(folder / "archives.json", archives)


def plots(folder, report, raw, pairs):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    for i, point in enumerate(("CE5", "G2G10")):
        for method in "ABC":
            name = point + "-" + method
            if name not in report["cases"]:
                continue
            x = report["cases"][name]["windows"]["whole"]
            if x["complete"]["wall"]["mean"] is not None:
                axes[i, 0].bar(method, 1000 * x["complete"]["wall"]["mean"])
            values = report["paired_summaries"][point + "-A"][method]["wall"]
            if values["mean"] is not None:
                axes[i, 1].bar(method, 1000 * values["mean"])
        axes[i, 0].set_title(point + " native complete preparation")
        axes[i, 1].set_title(point + " paired forecasts on A contexts")
        for ax in axes[i]:
            ax.set_ylabel("Mean wall time [ms]")
    fig.savefig(folder / "compute.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), constrained_layout=True)
    for i, point in enumerate(("CE5", "G2G10")):
        for method in "ABC":
            name = point + "-" + method
            if name not in raw:
                continue
            states = raw[name]["states"]
            axes[i, 0].plot([r["s_abs"] for r in states], [r["e_y"] for r in states], label=method)
            err = report["cases"][name]["prediction"]["individual_six_channel_errors"]
            axes[i, 1].plot([r["actual_s_abs"] for r in err], [r["e_y"] for r in err], label=method)
        axes[i, 0].set_title(point + " recorded lateral position")
        axes[i, 1].set_title(point + " accepted original node4 error")
        for ax in axes[i]:
            ax.set_xlabel("Absolute progress [m]")
            ax.set_ylabel("Lateral [m]")
            ax.legend()
    fig.savefig(folder / "tracking_prediction.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), constrained_layout=True)
    for key, ax in zip(STATE_NAMES, axes.ravel()):
        for j, point in enumerate(("CE5", "G2G10")):
            if point + "-A" not in report["paired_summaries"]:
                continue
            for k, method in enumerate("ABC"):
                value = report["paired_summaries"][point + "-A"][method]["errors"][key]
                if value is not None:
                    ax.bar(j + (k - 1) * 0.2, value, width=0.2, label=method if j == 0 else None)
        ax.set_title(key + " handoff RMS [SI]")
        ax.set_xticks([0, 1], ["CE5", "G2G10"])
        ax.legend()
    fig.suptitle("Matched A-source contexts; all source populations retained in tables")
    fig.savefig(folder / "six_channel_handoff.png", dpi=140)
    plt.close(fig)
