"""Recover common-progress steering/yaw comparisons and verify the causal timing trace."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from physics_refinement_v2.evidence import atomic_json, reconcile

from apex.state import STATE_NAMES
from experiments.a1_closure.analysis import record_groups
from experiments.a1_closure.steering_time import protocol

S_GATE = (23.102862472867827, 25.0904794678376)


def read(path):
    return json.loads(path.read_text())


def trace(raw, config):
    states, control = raw["states"], raw["controls"]
    t = np.array([r["time"] for r in states])
    ticks = np.array([r["time"] for r in control])
    indices = np.searchsorted(t, ticks - 1e-10)
    np.testing.assert_allclose(t[indices], ticks, rtol=0, atol=1e-10)
    actual_states = np.array([[states[i][name] for name in STATE_NAMES] for i in indices])
    s = actual_states[:, 4]
    err = np.array([[r["error_" + name] for name in STATE_NAMES] for r in control])
    desired = np.array([r["nominal_delta"] + r["delta_correction"] for r in control])
    requested = np.array([r["requested_delta"] for r in control])
    applied = np.array([r["delta"] for r in control])
    clipped = np.clip(desired, config["actual_control_lower"][0], config["actual_control_upper"][0])
    s_errors = s.copy()
    t_errors = ticks.copy()
    bad = raw["failure"]
    if isinstance(bad, dict) and bad.get("id") == "AC-ASAP-HANDOFF-01":
        s_errors = np.r_[s, raw["terminal_state"]["state"][4]]
        err = np.r_[err, np.asarray(bad["observed"]["error"])[None, :]]
        t_errors = np.r_[t_errors, raw["end_time"]]
    return dict(
        progress=s,
        error_progress=s_errors,
        error_time=t_errors,
        error=err,
        desired=desired,
        requested=requested,
        applied=applied,
        current_at_request=np.array([states[i]["delta"] for i in indices]),
        rate_clipped=abs(requested - clipped) > 1e-10,
        amplitude_clipped=abs(desired - clipped) > 1e-10,
        time=ticks,
        speed=np.hypot(actual_states[:, 0], actual_states[:, 1]),
    )


def timing_receipt(folder, raw):
    groups, torn = record_groups(folder)
    assert not torn and reconcile(folder, raw)["passed"]
    released = groups["asap_release"]
    kept = [p for p in raw["plans"] if not p["startup"]]
    orig = {p["plan_id"]: p for p in groups["original_candidate"]}
    cfg = protocol()
    actual_duration = cfg["logical_duration_sequence_s"]
    samples, requested, first_increments = [], [], []
    last_previous = None
    for index, release in enumerate(released):
        if index:
            previous = released[index - 1]
            assert abs(release["time"] - previous["scheduled_available_s"]) < 1e-10
            samples.append(previous["scheduled_available_s"] - previous["time"])
        expected = float(np.median(samples[-5:])) if samples else cfg["initial_estimate_s"]
        expected_stitch = release["time"] + expected + cfg["timing_margin_s"]
        np.testing.assert_allclose(release["estimator_samples_s"], samples[-5:], atol=1e-10, rtol=0)
        assert release["anchor"]["source_plan_id"] == release["plan_id"] - 1
        assert abs(release["estimated_preparation_s"] - expected) < 1e-12
        assert abs(release["stitch_s"] - expected_stitch) < 1e-10
        assert release["logical_preparation_s"] == actual_duration[index % len(actual_duration)]
        elapsed = release["stitch_s"] - release["previous_nominal_knot_s"]
        assert abs(0.9 * elapsed - release["first_steering_bound_rad"]) < 1e-12
        assert 0 < elapsed <= 0.1 + 1e-10
        knot_packet = orig[release["previous_nominal_knot_packet_id"]]
        knot_index = np.searchsorted(knot_packet["timestamps"], expected_stitch - 1e-10) - 1
        assert (
            abs(knot_packet["timestamps"][knot_index] - release["previous_nominal_knot_s"]) < 1e-10
        )
        assert np.array_equal(
            knot_packet["controls"][knot_index], release["previous_nominal_command"]
        )
        if release["plan_id"] in orig:
            candidate = orig[release["plan_id"]]
            np.testing.assert_allclose(
                candidate["states"][0], release["anchor"]["nominal_state"], atol=1e-6, rtol=0
            )
            actual = abs(candidate["controls"][0][0] - release["previous_nominal_command"][0])
            assert actual <= release["first_steering_bound_rad"] + 1e-6
            first_increments.append(actual)
        else:
            first_increments.append(np.nan)
        if last_previous is not None:
            requested.append(release["time"] - last_previous)
        last_previous = release["time"]
    assert all(
        abs(h["time"] - orig[h["plan_id"]]["timestamps"][0]) < 1e-10 for h in raw["handoffs"]
    )
    state_jump = max((np.max(np.abs(h["state_jump"])) for h in raw["handoffs"]), default=0)
    assert state_jump <= 1e-6
    assert all(abs(r["application_time"] - r["time"] - 0.005) < 1e-10 for r in raw["controls"])
    intervals = np.diff([h["time"] for h in raw["handoffs"]])
    prepared = [x["solution_ready_wall_s"] for x in kept]
    pending = raw.get("pending_nominal_at_end")
    completion = [x["observed_preparation_s"] for x in kept]

    def span(values):
        return [float(min(values)), float(max(values))] if len(values) else None

    result = dict(
        recurring_release_count=len(released),
        committed_count=len(kept),
        accepted_activations=len(raw["handoffs"]),
        release_spacing_s=span(requested),
        activation_spacing_s=span(intervals),
        estimated_preparation_s=span([r["estimated_preparation_s"] for r in released]),
        observed_preparation_s=span(completion),
        lead_s=span([r["stitch_lead_s"] for r in released]),
        prior_knot_elapsed_s=span([r["steering_elapsed_s"] for r in released]),
        first_bound_rad=span([r["first_steering_bound_rad"] for r in released]),
        deadline_slack_s=span([x["deadline_slack_s"] for x in kept]),
        prepared_wall_s=span(prepared),
        prepared_wall_mean_s=float(np.mean(prepared)) if prepared else None,
        recorded_wall_exceeding_own_logical_lead_count=sum(
            p["solution_ready_wall_s"] > p["stitch_lead_s"] for p in kept
        ),
        max_nominal_state_splice_error=state_jump,
        max_handoff_yaw_error_rad_s=max(
            (abs(h["physical_error"][2]) for h in raw["handoffs"]), default=0
        ),
        max_tracker_yaw_error_rad_s=max(
            (abs(row["error_r"]) for row in raw["controls"]), default=0
        ),
        terminal_state=raw["terminal_state"],
        pending_preparation=pending,
    )
    return result, released, first_increments


def common_progress(x, y, lower, upper=np.inf):
    hi = min(x["error_progress"][-1], y["error_progress"][-1], upper)
    if hi <= lower:
        return None
    # Include every observed tracker/terminal progress knot in the common
    # interval. A coarse equidistant grid can miss narrow yaw-error excursions.
    samples = np.r_[x["error_progress"], y["error_progress"]]
    grid = np.unique(np.r_[lower, samples[(samples > lower) & (samples < hi)], hi])
    width = np.diff(grid)[:, None]
    result = {
        "window_m": [lower, hi],
        "gates": {},
    }
    for label, item in (("retained", x), ("timed", y)):
        s = item["progress"]
        e = item["error_progress"]
        assert (np.diff(s) > 0).all() and (np.diff(e) > 0).all()
        e_values = np.stack([np.interp(grid, e, channel) for channel in item["error"].T], axis=1)
        # Integrate the squared piecewise-linear signal exactly per segment.
        left, right = e_values[:-1], e_values[1:]
        squared_integral = np.sum(width * (left**2 + left * right + right**2) / 3, axis=0)
        relevant = (s >= lower) & (s <= hi)
        gap = item["desired"][relevant] - item["applied"][relevant]
        result[label] = {
            "peak_error": np.max(np.abs(e_values), axis=0),
            "rms_error": np.sqrt(squared_integral / (hi - lower)),
            "steering_gap_peak_rad": np.max(np.abs(gap)),
            "steering_gap_rms_rad": np.sqrt(np.mean(gap**2)),
            "rate_limited_samples": int(item["rate_clipped"][relevant].sum()),
            "samples": int(relevant.sum()),
            "first_hold_gap_peak_rad": np.max(
                np.abs(item["desired"][relevant] - item["current_at_request"][relevant])
            ),
            "progress_weighted_speed_mps": (
                np.trapezoid(np.interp(grid, s, item["speed"]), grid) / (hi - lower)
            ),
        }
    for point in S_GATE:
        if point <= hi:
            result["gates"][str(point)] = {
                label: {
                    "yaw_error_rad_s": np.interp(
                        point, item["error_progress"], item["error"][:, 2]
                    ),
                    "elapsed_s": np.interp(point, item["error_progress"], item["error_time"]),
                }
                for label, item in (("retained", x), ("timed", y))
            }
    return result


def plot(output, traces, releases, increments, title, lower):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(3, 1, figsize=(9, 7), sharex=True, layout="constrained")
    limit = max(26, min(traces[title]["error_progress"][-1], 30))
    for (label, item), color in zip(traces.items(), ["#315873", "#b55a26", "#755486", "#147365"]):
        sx, sy = item["error_progress"], item["progress"]
        ex = (sx >= lower) & (sx <= limit)
        uy = (sy >= lower) & (sy <= limit)
        axes[0].plot(sx[ex], item["error"][ex, 2], label=label, color=color)
        axes[1].plot(sx[ex], 100 * item["error"][ex, 5], label=label, color=color)
        axes[2].plot(sy[uy], (item["desired"] - item["applied"])[uy], label=label, color=color)
    for ax, label in zip(
        axes, ("Yaw-rate error (rad/s)", "Lateral error (cm)", "Desired − applied steering (rad)")
    ):
        ax.set_ylabel(label)
        for gate in S_GATE:
            ax.axvline(gate, color="#555", ls="--", lw=0.8, alpha=0.65)
        ax.grid(alpha=0.23)
    for bound in (-1, 1):
        axes[0].axhline(bound, ls=":", color="#777", lw=0.9)
    axes[0].legend(fontsize=9, ncols=2)
    axes[-1].set_xlabel("Measured progress (m)")
    fig.suptitle("Steering authority and tracking at equal progress")
    fig.savefig(output / "comparison.png", dpi=155)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(9, 5), sharex=True, layout="constrained")
    t = [r["time"] for r in releases]
    for key, label in (
        ("estimated_preparation_s", "Causal estimate"),
        ("logical_preparation_s", "Logical availability"),
        ("stitch_lead_s", "Prospective stitching lead"),
    ):
        axes[0].plot(t, [1000 * r[key] for r in releases], label=label)
    axes[1].plot(t, [r["first_steering_bound_rad"] for r in releases], label="Per-request bound")
    axes[1].plot(t, increments, label="Admitted first increment")
    axes[1].axhline(0.09, color="#888", ls=":", label="Original first bound")
    axes[0].set_ylabel("Preparation and lead (ms)")
    axes[1].set(ylabel="Steering increment (rad)", xlabel="Preparation release time (s)")
    for ax in axes:
        ax.grid(alpha=0.23)
        ax.legend(fontsize=9, ncols=2)
    fig.suptitle("Continuous dispatch with time-aware first steering increments")
    fig.savefig(output / "timing.png", dpi=155)
    plt.close(fig)


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("accepted", "reserve", "study", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.mkdir()
    refs = {
        "A-JIT": args.accepted / "A-JIT",
        "ASAP-JIT": args.accepted / "ASAP-JIT",
        "ASAP-R fixed lead": args.reserve,
    }
    actual = {
        k: trace(read(p / "raw.json"), read(p / "configuration.json")) for k, p in refs.items()
    }
    cases = {}
    for stage in ("short", "lap"):
        p = args.study / stage
        if not (p / "raw.json").exists():
            continue
        raw = read(p / "raw.json")
        case = trace(raw, read(p / "configuration.json"))
        timing, r, u = timing_receipt(p, raw)
        lower = 19.52 if case["error_progress"][-1] > 19.62 else 0.0
        comparisons = {name: common_progress(other, case, lower) for name, other in actual.items()}
        common_end = min(item["error_progress"][-1] for item in actual.values())
        cases[stage] = dict(
            timing=timing,
            common_progress=comparisons,
            shared_corner={
                name: common_progress(other, case, lower, common_end)
                for name, other in actual.items()
            },
        )
        if stage == "short":
            label = "Time-aware ASAP-R"
            plot(args.output, {**actual, label: case}, r, u, label, lower)
    atomic_json(
        args.output / "readback.json", {"cases": cases, "analysis_wall_s": perf_counter() - started}
    )
    print("Verified causal release, bounds, application and retained equal-progress coverage.")


if __name__ == "__main__":
    main()
