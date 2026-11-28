"""Native event-clock summaries and explicitly controlled experimental comparisons."""

import copy
import math
from numbers import Real


def scheduling(raw, selection):
    duration = raw.get("end_time")
    duration = (
        duration
        if isinstance(duration, Real)
        and not isinstance(duration, bool)
        and math.isfinite(duration)
        and duration > 0
        else None
    )
    plans = [p for p in raw.get("plans", []) if p.get("startup") is False]
    releases = raw.get("releases", [])
    handoffs = raw.get("handoffs", [])
    accepted = [r for r in handoffs if r.get("accepted") is True]

    def rate(count):
        return count / duration if duration else None

    times = [p["release_time"] for p in plans]
    gaps = [b - a for a, b in zip(times, times[1:])]
    return {
        "nominal_release_hz": selection["frequency_hz"],
        "latency_profile": selection["latency_profile"],
        "observation_s": [0, duration],
        "recurring_preparations_started": len(plans),
        "recurring_preparations_completed": sum(p.get("completed") is True for p in plans),
        "actual_preparation_hz": rate(len(plans)),
        "accepted_trajectory_hz": rate(len(accepted)),
        "accepted_handoffs": len(accepted),
        "rejected_handoffs": sum(r.get("accepted") is False for r in handoffs),
        "busy_nominal_releases": len(raw.get("misses", [])),
        "urgent_preparations": sum(r.get("urgent") is True for r in releases),
        "release_gap_min_s": min(gaps) if gaps else None,
        "release_gap_max_s": max(gaps) if gaps else None,
        "startup": "Prelaunch startup excluded from preparation and acceptance rates",
        "rate_definition": (
            "Recurring launch/accepted handoff count divided by observed "
            "simulated duration; finite-window rates need not equal nominal "
            "Hz. Urgent launches are included and separately counted."
        ),
        "clock": (
            "Native event scheduler uses k*(1/frequency_hz) in floating "
            "arithmetic, including off-tracker-grid 3 Hz; no frequency "
            "rounding. Tracker remains 100 Hz and plant steps at most 0.005 s."
        ),
        "host_clock": (
            "planner_total_time and solve_time are actual host durations, "
            "distinct from imposed simulated physical_delay; replay does not "
            "demonstrate Pi closed-loop capability"
        ),
    }


def comparison(a, b):
    from tools.apex_workbench.lap import analysis

    values = [v["request"]["effective"] for v in (a, b)]
    x, y = [v["experiment"] for v in values]
    axes = []
    if x["frequency_hz"] != y["frequency_hz"]:
        axes.append("frequency")
    if (x["latency_profile"], x["pi5_trace"]) != (y["latency_profile"], y["pi5_trace"]):
        axes.append("latency")
    if values[0]["scratch"]["costs"] != values[1]["scratch"]["costs"]:
        axes.append("weights")

    def conditions(view):
        capture = copy.deepcopy(view["request"]["capture"])

        def scrub(node):
            if isinstance(node, dict):
                return {
                    k: scrub(v)
                    for k, v in node.items()
                    if k not in {"configuration_id", "version"}
                    and not (axes == ["weights"] and k == "costs")
                }
            return [scrub(v) for v in node] if isinstance(node, list) else node

        capture = scrub(capture)
        if axes == ["frequency"]:
            capture["resolved"]["simulation"].pop("planner_dt")
            capture["resolved"]["experiment"].pop("frequency_hz")
            capture["resolved"]["effective"]["experiment"].pop("frequency_hz")
        if axes == ["latency"]:
            capture["resolved"].pop("timing")
            for selection in (
                capture["resolved"]["experiment"],
                capture["resolved"]["effective"]["experiment"],
            ):
                selection.pop("latency_profile")
                selection.pop("pi5_trace")
        return capture

    complete = all(
        v["status"].get("state") == v["status"].get("scientific_outcome") == "completed"
        and v["status"].get("evidence_state") == "valid"
        and v["status"].get("returncode") == 0
        and not v.get("recovery")
        and v["summary"]["coverage_completed"]
        and not v["raw"].get("failure")
        for v in (a, b)
    )
    full = all(v["mode"] == "full_lap" for v in values)
    coverage = (
        all(analysis.metrics(v)["lap"]["completed_laps"] == 1 for v in (a, b))
        if full
        else values[0]["mode"] == values[1]["mode"]
        and a["raw"].get("end_time") == b["raw"].get("end_time")
    )
    controlled = len(axes) == 1 and complete and coverage and conditions(a) == conditions(b)
    return {
        "classification": f"Controlled {axes[0]} comparison candidate / experimental, unqualified"
        if controlled
        else (
            "Illustrative comparison: multiple/no treatments, mismatched "
            "conditions/source or incomplete execution"
        ),
        "treatment_axes": axes,
        "controlled_candidate": controlled,
        "scientific_adoption": False,
        "interpretation": (
            "Matching software conditions establish a comparison candidate, "
            "not stability, physical feasibility, Pi viability or a "
            "recommended frequency. Native off-grid samples can differ; sample"
            " metrics are not a common interpolated time grid."
        ),
    }
