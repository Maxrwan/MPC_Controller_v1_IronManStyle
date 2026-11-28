"""Static descriptive plot of retained Pi 5 observations; no controller execution."""

import argparse
import json
import statistics
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--derived", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FuncFormatter

    record = json.loads((args.derived / "review_record.json").read_text())
    trace = json.loads((args.derived / "plan_timing_trace.json").read_text())
    full = next(r for r in record["runs"] if not r["self_check"])
    names = ["straight", "high_curvature", "curvature_transition"]
    labels = ["Straight", "High curvature", "Curvature transition"]
    colors = ["#237D91", "#E29339", "#7571B4", "#4E9B73", "#9BA7B3"]
    keys = ["prediction_s", "solver_adapter_s", "preview_s", "gain_s", "other_s"]
    fig = plt.figure(figsize=(11.7, 8.3), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 1.15])
    phase_ax, planner_ax, tracker_ax = (
        fig.add_subplot(grid[0, :]),
        fig.add_subplot(grid[1, 0]),
        fig.add_subplot(grid[1, 1]),
    )
    for i, name in enumerate(names):
        rows = [p for p in trace if p["window"] == name and not p["startup"]]
        means = {key: statistics.mean(p[key] for p in rows) * 1000 for key in keys[:-1]}
        total = statistics.mean(p["prepare_s"] for p in rows) * 1000
        means["other_s"] = total - sum(means.values())
        start = 0
        for key, color in zip(keys, colors):
            value = means[key]
            phase_ax.barh(i, value, left=start, color=color, height=0.55)
            if value > 12:
                phase_ax.text(
                    start + value / 2,
                    i,
                    f"{value:.1f}",
                    ha="center",
                    va="center",
                    color="white",
                    fontsize=10,
                )
            start += value
        phase_ax.text(total + 2, i, f"{total:.1f} ms  (n={len(rows)})", va="center", fontsize=10)
    phase_ax.axvline(
        100, color="#A53F3F", ls="--", lw=1.5, ymax=0.86, label="100 ms planner period"
    )
    phase_ax.set(
        yticks=range(3),
        yticklabels=labels,
        xlim=(0, 265),
        xlabel="Recurring preparation time (ms)",
        title="A. Mean preparation cost: prediction and solver costs accumulate",
    )
    phase_ax.invert_yaxis()
    phase_ax.set_ylim(2.5, -0.8)
    phase_ax.legend(
        handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in colors],
        labels=["State prediction", "IPOPT adapter", "Reference preview", "TVLQR gains", "Other"],
        loc="upper left",
        frameon=False,
        ncol=5,
        bbox_to_anchor=(0, 1),
        fontsize=9,
    )
    warm = [p for p in trace if not p["startup"]]

    def ecdf(ax, values, label, color):
        values = sorted(1000 * v for v in values)
        ax.step(
            values,
            [(i + 1) / len(values) for i in range(len(values))],
            where="post",
            label=f"{label} (n={len(values)})",
            color=color,
            lw=1.8,
        )

    ecdf(planner_ax, [p["ipopt_s"] for p in warm], "IPOPT", colors[1])
    ecdf(planner_ax, [p["prepare_s"] for p in warm], "Full preparation", colors[0])
    planner_ax.axvline(100, color="#A53F3F", ls="--", lw=1.4)
    planner_ax.text(103, 0.22, "100 ms", color="#A53F3F")
    planner_ax.set(
        xlim=(0, 275),
        ylim=(0, 1.03),
        xlabel="Recurring wall time (ms)",
        ylabel="Empirical cumulative fraction",
        title="B. Planner: full preparation exceeds period",
    )
    planner_ax.legend(loc="lower right", frameon=False, fontsize=9)
    ticks, controls = [], []
    for window in full["windows"]:
        folder = args.source / full["run"] / window["folder"]
        ticks.extend(json.loads((folder / "tracker.json").read_text()))
        controls.extend(json.loads((folder / "raw_simulation.json").read_text())["controls"])
    ecdf(tracker_ax, [t["update_wall_s"] for t in ticks], "TVLQR update", colors[2])
    ecdf(tracker_ax, [c["total_time"] for c in controls], "Tracker + validation", colors[3])
    tracker_ax.axvline(10, color="#A53F3F", ls="--", lw=1.4)
    tracker_ax.text(8.7, 0.16, "10 ms", ha="right", color="#A53F3F")
    tracker_ax.set(
        xscale="log",
        xlim=(0.05, 14),
        ylim=(0, 1.03),
        xlabel="Wall time (ms, log scale)",
        title="C. Tracker: observed calls below period",
    )
    tracker_ax.xaxis.set_major_locator(FixedLocator([0.1, 1, 10]))
    tracker_ax.xaxis.set_major_formatter(FuncFormatter(lambda value, pos: f"{value:g}"))
    tracker_ax.legend(loc="lower right", frameon=False, fontsize=9)
    for ax in (phase_ax, planner_ax, tracker_ax):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", alpha=0.15)
        ax.set_axisbelow(True)
    fig.suptitle(
        "Pi 5 • frozen APEX Synthetic v1 • one thread\n"
        "One repetition, three 2 s synthetic windows; descriptive samples, no WCET claim",
        fontsize=14,
        fontweight="bold",
    )
    fig.savefig(args.derived / "pi5_compute_summary.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
