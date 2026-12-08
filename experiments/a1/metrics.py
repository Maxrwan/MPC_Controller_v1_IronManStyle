"""Prospective A1 scoring primitives; recorded truth only, never physical evolution."""

from bisect import bisect_left
from math import isfinite

import numpy as np
from physics_refinement_v2.completion import assess_completion, scientific_gate
from task007d.metrics import chronology

from apex.state import STATE_NAMES


def distribution(values):
    values = list(values)
    if not values or not all(isinstance(v, (int, float)) and isfinite(v) for v in values):
        return dict(count=len(values), mean=None, median=None, p05=None, p95=None, max=None)
    return dict(
        count=len(values),
        mean=float(np.mean(values)),
        median=float(np.median(values)),
        p05=float(np.quantile(values, 0.05)) if len(values) >= 20 else None,
        p95=float(np.quantile(values, 0.95)) if len(values) >= 20 else None,
        max=float(max(values)),
    )


def rms(rows, key):
    values = [r[key] for r in rows if r.get(key) is not None]
    return float(np.sqrt(np.mean(np.square(values)))) if values else None


def urgent_origins(raw):
    """Every release consumes pending urgency; preserve the first unconsumed trigger."""
    origins = {}
    previous = -np.inf
    for release in raw["releases"]:
        requests = [
            r
            for r in raw["triggers"]
            if r.get("kind") == "urgent_replan" and previous < r["time"] <= release["time"] + 1e-10
        ]
        if release["urgent"]:
            if not requests:
                raise ValueError("Urgent release lacks its recorded triggering demand")
            origins[release["plan_id"]] = requests[0]
        previous = release["time"]
    return origins


def scientific_failure_observed(raw):
    return bool(
        raw.get("fallbacks")
        or any(not h["accepted"] for h in raw.get("handoffs", []))
        or raw.get("stop_reason")
        in (
            "exhausted_outside_baseline_domain",
            "fallback_outside_validity_domain",
            "scientific_model_invalid_handoff",
            "model_or_control_validity_failure",
            "startup_failed",
        )
    )


class Truth:
    def __init__(self, raw):
        self.raw = raw
        self.times = [r["time"] for r in raw["states"]]
        self.x = np.asarray([[r[k] for k in STATE_NAMES] for r in raw["states"]])
        if len(self.x):
            self.x[:, 3] = np.unwrap(self.x[:, 3])
        if any(b <= a for a, b in zip(self.times, self.times[1:])):
            raise ValueError("Nonmonotonic recorded truth")

    def at(self, target, release):
        if not self.times or not self.times[0] <= target <= self.times[-1]:
            return dict(eligible=False, reason="outside_recorded_truth_no_extrapolation")
        j = bisect_left(self.times, target)
        if j < len(self.times) and self.times[j] == target:
            x, bracket, kind = self.x[j].copy(), 0.0, "native_sample"
        else:
            i = j - 1
            bracket = self.times[j] - self.times[i]
            if bracket > 0.005 + 1e-10:
                return dict(eligible=False, reason="truth_bracket_exceeds5ms", bracket_s=bracket)
            f = (target - self.times[i]) / bracket
            x, kind = self.x[i] + f * (self.x[j] - self.x[i]), "recorded_interpolation"
        prefix = release.prefix
        u = np.array(prefix.applied_control)
        for row in self.raw["controls"]:
            if "application_time" not in row:
                return dict(eligible=False, reason="unknown_input_application_phase")
            app, sample = row["application_time"], row["time"]
            if app < prefix.release_time - 1e-10 or app > target + 1e-10:
                continue
            known_pending = (
                prefix.pending_control is not None
                and sample <= prefix.release_time + 1e-10
                and abs(app - prefix.pending_application_time) <= 1e-10
                and np.array_equal(
                    [row["requested_delta"], row["requested_a_cmd"]], prefix.pending_control
                )
            )
            if sample < target - 1e-10 or known_pending:
                u = np.array([row["delta"], row["a_cmd"]])
        contaminated = any(
            h["accepted"] and prefix.release_time < h["time"] < target - 1e-10
            for h in self.raw["handoffs"]
        )
        return dict(
            eligible=True,
            state=x,
            control=u,
            kind=kind,
            bracket_s=bracket,
            contaminated=contaminated,
        )


def case_summary(raw, reference, track, point, initial):
    clearances = []
    for row in raw["states"]:
        g = track.sample(row["s_abs"] % track.length)
        clearances.append(min(g.left_width - row["e_y"], g.right_width + row["e_y"]))
    completion = assess_completion(
        raw,
        dict(
            completion=dict(kind="laps", required_crossings=2),
            duration_limit_s=point["physical_ceiling_s"],
        ),
        track.length,
        expected_initial=initial,
    )
    checks = dict(
        scientific_completion=scientific_gate(raw, completion, bool(raw["plans"])),
        original_chronology=not chronology(raw),
        no_rejections=all(h["accepted"] for h in raw["handoffs"]),
        no_boundary_violation=bool(raw["states"])
        and not any(r["boundary_violation"] for r in raw["states"]),
        utilization=bool(raw["states"])
        and max(max(r["front_utilization"], r["rear_utilization"]) for r in raw["states"])
        <= 1 + 1e-9,
        positive_reserve=bool(raw["reserves"]) and min(r["reserve"] for r in raw["reserves"]) > 0,
        positive_center_clearance=bool(clearances) and min(clearances) > 0,
        slack=bool(raw["plans"])
        and all(
            p.get("max_slack") is not None and p["max_slack"] <= point["scientific_slack_m"]
            for p in raw["plans"]
        ),
    )
    return dict(
        pass_gate=all(checks.values()),
        checks=checks,
        completion=completion,
        failure=raw["failure"],
        stop_reason=raw["stop_reason"],
        chronology_issues=chronology(raw),
        preparation_count=len(raw["plans"]),
    )


def criterion(a, b, *, improvement=0.0, degradation=0.0, margin=False):
    """Three-valued result; no epsilon or retrospective near-zero allowance."""
    available = all(isinstance(v, (int, float)) and isfinite(v) and v >= 0 for v in (a, b))
    if not available:
        return dict(status="INCONCLUSIVE", baseline=a, candidate=b)
    if margin:
        ok = a > 0 and b > 0 and b >= 0.9 * a
        change = None if a == 0 else (b - a) / a
    elif a == 0:
        ok, change = b == 0 and improvement == 0, None if b else 0.0
    else:
        change = (a - b) / a
        ok = b <= (1 - improvement + degradation) * a
    return dict(
        status="PASS" if ok else "FAIL", baseline=a, candidate=b, relative_improvement=change
    )


def summarize_pairs(rows):
    rows = list(rows)
    eligible = [r for r in rows if r.get("eligible") and r.get("forecast_success")]
    return dict(
        count=len(rows),
        eligible_count=len(eligible),
        eligible_fraction=len(eligible) / len(rows) if rows else None,
        forecast_failures=sum(not r.get("forecast_success") for r in rows),
        contaminated=sum(r.get("contaminated", False) for r in eligible),
        errors={k: rms(eligible, k) for k in [*STATE_NAMES, "delta", "a_cmd"]},
        wall=distribution(r["wall_s"] for r in rows),
        cpu=distribution(r["cpu_s"] for r in rows),
        exclusions={
            reason: sum(r.get("reason") == reason for r in rows)
            for reason in sorted({r.get("reason") for r in rows if r.get("reason")})
        },
        spatial_bins=[sum(r.get("spatial_bin") == i for r in eligible) for i in range(8)],
    )
