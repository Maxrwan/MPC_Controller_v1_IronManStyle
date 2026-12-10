"""Read retained Pi/local records; no numerical libraries, model or solver calls."""

import hashlib
import json
import math
import subprocess
from pathlib import Path
from statistics import mean
from time import monotonic

ROOT = Path(__file__).resolve().parents[4]
DOC = Path(__file__).resolve().parent
PI = Path("/Users/marwansaber/Grad_proj/The_Project_PREP/pi5_results")
REV = "ae3444e82cb98489412868e8c705eddd6322e32f"
REVIEW = "exports/pi_compute_benchmark_v0/reviews/pi5_20261128/"


def blob(path):
    return subprocess.check_output(["git", "show", REV + ":" + path], cwd=ROOT)


def steps(t, duration):
    end = t + duration
    tick = (math.floor((t + 1e-9) / 0.01) + 1) * 0.01
    n = 0
    while t < end - 1e-12:
        if t >= tick - 1e-10:
            tick += 0.01
        h = min(0.005, end - t, tick - t)
        if h <= 0:
            raise ValueError("Nonpositive retained predictor interval")
        t += h
        n += 1
    return n


def stats(rows, local=False):
    recurring = [r for r in rows if not r.get("startup")]

    def population(rs):
        return dict(
            count=len(rs),
            prediction_mean_s=mean(r["prediction_time"] for r in rs),
            solver_mean_s=mean(r["solve_time"] for r in rs),
            ready_mean_s=mean(r["planner_total_time"] for r in rs),
            forecast_duration_mean_s=mean(r["estimated_delay"] for r in rs),
            predictor_RK4_steps_mean=mean(
                0 if r.get("startup") else steps(r["release_time"], r["estimated_delay"])
                for r in rs
            ),
            predictor_RK4_steps=[
                0 if r.get("startup") else steps(r["release_time"], r["estimated_delay"])
                for r in rs
            ],
        )

    return dict(
        all=population(rows),
        recurring=population(recurring),
        startup=population([r for r in rows if r.get("startup")]),
    )


def run():
    start = monotonic()
    old = []
    identities = {}
    run = PI / "run-20261128T193742Z-hOs9LP"
    for folder in sorted(run.glob("rep-*")):
        p = folder / "plans.json"
        old.extend(json.loads(p.read_text()))
        identities[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    local = ROOT / "results/computational_a1_ext/screen_20261210/G2G10_straight-A"
    raw = json.loads((local / "raw.json").read_text())
    records = [json.loads(s) for s in (local / "execution.jsonl").read_text().splitlines()]
    costs = [r["payload"]["cost"] for r in records if r["kind"] == "preparation_cost"]
    local_stats = stats(raw["plans"], True)
    for label in ("all", "recurring", "startup"):
        rs = [r for r in costs if label == "all" or r["startup"] == (label == "startup")]
        local_stats[label]["exclusive_solver_mean_s"] = mean(
            r["solver_invocation"]["wall_s"] for r in rs
        )
        local_stats[label]["exclusive_ready_mean_s"] = mean(
            r["solution_ready_controller"]["wall_s"] for r in rs
        )
        local_stats[label]["reported_forward_predictor_mean_s"] = mean(
            r["forward_predictor_wall_s"] for r in rs
        )
    sources = {}
    for name in ("PRIMARY_REVIEW.md", "review_record.json", "input_manifest.json"):
        data = blob(REVIEW + name)
        path = DOC / ("historical_" + name)
        path.write_bytes(data)
        sources[name] = hashlib.sha256(data).hexdigest()
    # Check original input manifest bytes before using this historical population.
    manifest = json.loads((DOC / "historical_input_manifest.json").read_text())
    matched = 0
    for relative, identity in manifest["files"].items():
        path = PI / relative
        assert path.stat().st_size == identity["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == identity["sha256"]
        matched += 1
    (DOC / "discrepancy_input_manifest_shape.json").write_text(
        json.dumps(dict(type=type(manifest).__name__, keys=list(manifest)[:5]), indent=2) + "\n"
    )
    result = dict(
        historical_review_revision=REV,
        historical_review_sha256=sources["PRIMARY_REVIEW.md"],
        historical_source="48adbdf64d492592d15e23c917aca71fa58aa8a5",
        current_science="2d8697ed5ccb0decc8ec02979328808ae48e1c74",
        historical_plans_sha256=identities,
        local_raw_sha256=hashlib.sha256((local / "raw.json").read_bytes()).hexdigest(),
        historical=stats(old),
        matched_historical_files=matched,
        local=local_stats,
        method=(
            "Exact retained release times/delays through the unchanged at-most5ms predictor "
            "loop; four derivative evaluations and five stage domains per RK4 call. "
            "No model evaluation."
        ),
        caution=(
            "Historical outer complete-call means are206.083ms; stored planner_total_time "
            "is the native inner clock, about0.143ms lower. Local instrumented events "
            "are preserved; exclusive backend and ready clocks are reported separately."
        ),
        wall_s=monotonic() - start,
    )
    (DOC / "discrepancy.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
