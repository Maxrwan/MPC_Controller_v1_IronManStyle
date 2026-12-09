"""Retained-only screening analysis and prospective three-valued selection."""

import json
from pathlib import Path

import numpy as np
from physics_refinement_v2.evidence import inspect_journal

from apex.coordinates.angles import wrap_angle
from apex.physics_v2.reference import reference_state
from apex.state import STATE_NAMES
from experiments.a1.metrics import criterion
from experiments.a1.runtime import inputs
from experiments.a1_ext.authority import OUTPUT, plan, write
from experiments.a1_ext.pipeline import INPUT_R
from experiments.a1_pi.benchmark import distribution


def rms(values):
    return float(np.sqrt(np.mean(np.square(values)))) if values else None


def summarize(folder, reference_context=None):
    summary = (
        json.loads((folder / "summary.json").read_text())
        if (folder / "summary.json").exists()
        else dict(pass_gate=False)
    )
    journal = inspect_journal(folder)
    costs = [r["payload"]["cost"] for r in journal["records"] if r["kind"] == "preparation_cost"]
    diags = [r["payload"] for r in journal["records"] if r["kind"] == "handoff_diagnostics"]
    raw = json.loads((folder / "raw.json").read_text()) if (folder / "raw.json").exists() else None
    metrics = {}
    applied = []
    tracking = []
    if raw is not None:
        if reference_context is None:
            p, _, _, _, reference, _ = inputs("G2G10")
        else:
            p, reference = reference_context
        for row in raw["states"]:
            x = np.array([row[n] for n in STATE_NAMES])
            ref, _ = reference_state(reference, p, x[4])
            e = x - ref
            e[3] = wrap_angle(e[3])
            tracking.append(e)
        for h in diags:
            controls = [
                r
                for r in raw["controls"]
                if r["plan_id"] == h["plan_id"] and r["time"] >= h["time"] - 1e-10
            ]
            if not controls:
                applied.append(
                    dict(
                        plan_id=h["plan_id"],
                        available=False,
                        reason="no_new_plan_native_application_before_termination",
                    )
                )
                continue
            first = controls[0]
            preceding = [
                r
                for r in raw["controls"]
                if r["application_time"] < first["application_time"] - 1e-10
            ]
            previous = (
                [preceding[-1]["delta"], preceding[-1]["a_cmd"]]
                if preceding
                else raw["plans"][0]["prepositioned_control"]
            )
            delta = np.array([first["delta"], first["a_cmd"]]) - previous
            applied.append(
                dict(
                    plan_id=h["plan_id"],
                    available=True,
                    application_time=first["application_time"],
                    sample_time=first["time"],
                    previous=previous,
                    command=[first["delta"], first["a_cmd"]],
                    delta=delta.tolist(),
                    norm=float(np.sqrt(np.dot(INPUT_R * delta, delta))),
                )
            )
        metrics.update(
            tracking_rms=dict(
                zip(STATE_NAMES, np.sqrt(np.mean(np.square(tracking), axis=0)).tolist())
            )
            if tracking
            else {},
            saturation_or_rate_clamp_count=sum(
                abs(r["nominal_delta"] + r["delta_correction"] - r["requested_delta"]) > 1e-10
                or abs(r["nominal_a_cmd"] + r["acceleration_correction"] - r["requested_a_cmd"])
                > 1e-10
                for r in raw["controls"]
            ),
            max_utilization=max(
                (max(r["front_utilization"], r["rear_utilization"]) for r in raw["states"]),
                default=None,
            ),
            boundary_violation_count=sum(r["boundary_violation"] for r in raw["states"]),
            minimum_reserve_s=min((r["reserve"] for r in raw["reserves"]), default=None),
            planner_misses=len(raw["misses"]),
            codriver_misses=len(raw["codriver_misses"]),
            fallbacks=len(raw["fallbacks"]),
            handoffs_attempted=len(raw["handoffs"]),
            handoffs_accepted=sum(h["accepted"] for h in raw["handoffs"]),
            remaining_horizon_s=[h.get("reserve") for h in raw["handoffs"]],
            pending_at_end=raw["pending_at_end"],
            initial=raw["initial_state"],
            progress_coverage_m=[raw["initial_state"][4], raw["terminal_state"]["state"][4]],
        )
    all_diagnostics = bool(diags) and all("unavailable" not in h for h in diags)
    for key, label in [
        ("normalized_state_jump", "state_jump"),
        ("normalized_input_jump", "input_jump"),
        ("normalized_desired_jump", "desired_jump"),
    ]:
        metrics[label] = rms([h[key] for h in diags]) if all_diagnostics else None
    metrics["applied_jump"] = (
        rms([a["norm"] for a in applied])
        if applied and all(a["available"] for a in applied)
        else None
    )
    for name, key in [
        ("mean_iterations", "iterations"),
        ("mean_ready_s", "solution_ready_controller"),
    ]:
        vals = [c[key]["wall_s"] if isinstance(c.get(key), dict) else c.get(key) for c in costs]
        metrics[name] = float(np.mean(vals)) if vals and all(v is not None for v in vals) else None
    timing = {}
    for name, fn in {
        "predictor": lambda c: c["forward_predictor_wall_s"],
        "continuity_preparation": lambda c: c["continuity_preparation"]["wall_s"],
        "common_preparation": lambda c: sum(
            v for v in c["common_preparation"].values() if v is not None
        ),
        "solver_invocation": lambda c: (c["solver_invocation"] or {}).get("wall_s"),
        "gain_construction": lambda c: c["gain_construction_wall_s"],
        "complete_solution_ready": lambda c: c["solution_ready_controller"]["wall_s"],
        "evidence_only": lambda c: c["evidence_only"]["wall_s"],
    }.items():
        vals = [fn(c) for c in costs]
        timing[name] = (
            distribution(vals)
            if all(v is not None for v in vals)
            else dict(count=len(vals), unavailable=sum(v is None for v in vals), mean_s=None)
        )
    post = [r["payload"] for r in journal["records"] if r["kind"] == "post_run_instrumentation"]
    clipping = post[-1]["clipping"] if post else []
    timing["actual_clipping"] = distribution([c["wall_s"] for c in clipping])
    return dict(
        disposition=summary,
        metrics=metrics,
        timing=timing,
        costs=costs,
        handoff_diagnostics=diags,
        applied_jumps=applied,
        tracking_errors=[dict(zip(STATE_NAMES, e.tolist())) for e in tracking],
        clipping=clipping,
        evidence_boundary={k: v for k, v in journal.items() if k != "records"},
        diagnostic_coverage_complete=all_diagnostics and all(a["available"] for a in applied),
    )


def pooled(rows):
    if not rows:
        return {}
    # Equal scenario weight; no favorable handoff/sample subset.
    out = {}
    for key in ("state_jump", "input_jump", "desired_jump", "applied_jump"):
        vals = [r["metrics"].get(key) for r in rows]
        out[key] = rms(vals) if all(v is not None for v in vals) else None
    for key in ("mean_iterations", "mean_ready_s"):
        vals = [r["metrics"].get(key) for r in rows]
        out[key] = float(np.mean(vals)) if all(v is not None for v in vals) else None
    out["tracking_rms"] = (
        {n: rms([r["metrics"]["tracking_rms"][n] for r in rows]) for n in STATE_NAMES}
        if all(r["metrics"].get("tracking_rms") for r in rows)
        else {}
    )
    return out


def assess(base, candidate):
    b, c = pooled(base), pooled(candidate)
    hard = bool(
        base
        and len(base) == len(candidate)
        and all(
            r["disposition"].get("pass_gate") and r["diagnostic_coverage_complete"]
            for r in base + candidate
        )
    )
    comparisons = {
        k: criterion(b.get(k), c.get(k), degradation=0.1)
        for k in (
            "state_jump",
            "input_jump",
            "desired_jump",
            "applied_jump",
            "mean_iterations",
            "mean_ready_s",
        )
    }
    comparisons.update(
        {
            "tracking_" + n: criterion(
                b.get("tracking_rms", {}).get(n), c.get("tracking_rms", {}).get(n), degradation=0.1
            )
            for n in STATE_NAMES
            if n != "s_abs"
        }
    )
    benefits = {
        k: criterion(b.get(k), c.get(k), improvement=0.2) for k in ("state_jump", "input_jump")
    }
    return dict(
        viable=hard
        and all(v["status"] == "PASS" for v in comparisons.values())
        and any(v["status"] == "PASS" for v in benefits.values()),
        hard=hard,
        comparisons=comparisons,
        benefits=benefits,
        baseline=b,
        candidate=c,
    )


def analyze(folder):
    p = plan()
    parameters, _, _, _, reference, _ = inputs("G2G10")
    context = (parameters, reference)
    rows = {}
    for segment in p["initial_segments"] + [p["heldout_segment"]]:
        for variant in p["variants"]:
            path = folder / (segment + "-" + variant)
            if path.exists():
                rows[segment + "-" + variant] = summarize(path, context)

    def initial(v):
        return [rows[s + "-" + v] for s in p["initial_segments"] if s + "-" + v in rows]

    scores = {v: assess(initial("C"), initial(v)) for v in "EFG"}
    viable = [v for v in "EFG" if len(initial(v)) == 2 and scores[v]["viable"]]
    viable.sort(
        key=lambda v: (
            -max(r.get("relative_improvement") or 0 for r in scores[v]["benefits"].values()),
            scores[v]["candidate"]["mean_ready_s"],
            scores[v]["candidate"]["tracking_rms"]["e_y"],
        )
    )
    selected = viable[:1]
    if selected:
        strongest = selected[0]
        primary = max(
            scores[strongest]["benefits"],
            key=lambda k: scores[strongest]["benefits"][k].get("relative_improvement") or 0,
        )
        for v in viable[1:]:
            other = "input_jump" if primary == "state_jump" else "state_jump"
            pair = assess(initial(strongest), initial(v))
            if (
                criterion(
                    scores[strongest]["candidate"][other],
                    scores[v]["candidate"][other],
                    improvement=0.2,
                )["status"]
                == "PASS"
                and pair["hard"]
                and all(t["status"] == "PASS" for t in pair["comparisons"].values())
            ):
                selected.append(v)
                break
    heldout = ["A", "C", *selected] if selected else []
    heldout_scores = {}
    for v in selected[:]:
        names = [p["heldout_segment"] + "-" + s for s in ("C", v)]
        if all(n in rows for n in names):
            h = assess([rows[names[0]]], [rows[names[1]]])
            heldout_scores[v] = h
            # Heldout needs hard/quality preservation; initial benefit need not recur.
            if not h["hard"] or not all(t["status"] == "PASS" for t in h["comparisons"].values()):
                selected.remove(v)
    result = dict(
        schema="apex.a1-ext.screen-results/1",
        cases=rows,
        initial_scores=scores,
        requested_heldout=heldout,
        heldout_scores=heldout_scores,
        pi_configurations=["A", "B", "C", *selected],
        scope="Small controlled local screening; no Pi timing or operational adoption",
        pooling=(
            "Equal scenario weighting; all handoffs; startup costs included, startup has "
            "no jump. No post-termination extrapolation."
        ),
        full_asap="Future research candidate; no duplicate D or published-method rejection",
    )
    write(folder / "analysis.json", result)
    return result


if __name__ == "__main__":
    import sys

    analyze(Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUT / "screen_20261210")
