"""Compact publication-sized figures from A1-CT readback."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .contract import HISTORICAL_PROGRESS, NOMINAL

COLORS = {"A": "#143f64", "B": "#bf5e12", "C": "#007c6a", "C-JIT": "#872e6d"}


def style(case, summary):
    hz = 10 if case.removesuffix("-D").endswith("10") else 5
    method = case.removesuffix("-D").removesuffix(str(hz))
    complete = summary["cases"][case]["status"] == "lap_completed"
    return dict(
        color=COLORS[method],
        ls="-" if hz == 10 else "--",
        lw=1.15,
        label=f"{method} {hz} Hz" + ("" if complete else " (stopped)"),
    )


def finish(fig, root, name):
    fig.savefig(root / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(root / f"{name}.png", dpi=230, bbox_inches="tight")
    plt.close(fig)


def render(output, profiles, summary):
    root = Path(output) / "figures"
    root.mkdir(exist_ok=True)
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.2,
            "figure.constrained_layout.use": True,
        }
    )
    cases = [key for key in NOMINAL if key in profiles]
    if not cases:
        return

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.0))
    for case in cases:
        data = profiles[case]
        x, y = data["xy"].T
        axes[0].plot(x, y, **style(case, summary))
        mask = np.abs(data["state"][:, 4] - HISTORICAL_PROGRESS) <= 3
        axes[1].plot(x[mask], y[mask], **style(case, summary))
    for ax, title in zip(
        axes, ("Observed vehicle trajectories", "Historical failure section, ±3 m")
    ):
        ax.set(xlabel="East [m]", ylabel="North [m]", title=title)
        ax.set_aspect("equal")
    axes[0].legend(fontsize=7, ncol=2)
    finish(fig, root, "01_trajectory")

    fig, axes = plt.subplots(2, 3, figsize=(12, 6))
    for case in cases:
        d = profiles[case]
        time, progress = d["time_s"], d["state"][:, 4]
        spec = style(case, summary)
        axes[0, 0].plot(time, d["error"][:, 5], **spec)
        axes[1, 0].plot(time, d["error"][:, 3], **spec)
        axes[0, 1].plot(progress, d["error"][:, 5], **spec)
        axes[1, 1].plot(progress, d["error"][:, 3], **spec)
        axes[0, 2].plot(progress, np.hypot(d["state"][:, 0], d["state"][:, 1]), **spec)
        axes[1, 2].plot(progress, np.max(d["utilization"], axis=1), **spec)
    for ax in axes[:, 1:].flatten():
        ax.axvline(HISTORICAL_PROGRESS, c="0.55", lw=0.6)
    for ax, label in zip(
        axes.flatten(),
        (
            "Lateral error [m]",
            "Lateral error [m]",
            "Vehicle speed [m/s]",
            "Heading error [rad]",
            "Heading error [rad]",
            "Peak axle tire utilization",
        ),
    ):
        ax.set_ylabel(label)
    for ax, label in zip(axes[-1], ("Simulated time [s]", "Lap progress [m]", "Lap progress [m]")):
        ax.set_xlabel(label)
    axes[0, 0].legend(fontsize=6, ncol=2)
    finish(fig, root, "02_tracking_speed_tires")

    fig, axes = plt.subplots(3, 2, figsize=(11, 8), sharex="col")
    for column, hz in enumerate((10, 5)):
        for case in cases:
            if not case.endswith(str(hz)):
                continue
            data = profiles[case]["control"]
            spec = style(case, summary)
            jump = data.get("jumps", [])
            local = data.get("finite_time", [])
            if hz == 5:
                spec["ls"] = "-"
            if jump:
                axes[0, column].plot(
                    [r["progress_m"] for r in jump],
                    [r["nominal_state_jump_norm"] for r in jump],
                    **spec,
                )
                axes[1, column].plot(
                    [r["progress_m"] for r in jump],
                    [r["nominal_input_jump_norm"] for r in jump],
                    **spec,
                )
            local = [row for row in local if "n5" in row]
            if local:
                axes[2, column].plot(
                    [r["progress_m"] for r in local], [r["n5"]["sigma_max"] for r in local], **spec
                )
        axes[0, column].set_title(f"{hz} Hz")
        axes[2, column].set_xlabel("Lap progress [m]")
        axes[2, column].axhline(1, c=".5", lw=0.7)
        for ax in axes[:, column]:
            ax.axvline(HISTORICAL_PROGRESS, c=".5", lw=0.5)
    axes[0, 0].set_ylabel("Normalized nominal state jump")
    axes[1, 0].set_ylabel("Normalized nominal input jump")
    axes[2, 0].set_ylabel("50 ms idealized maximum singular value")
    if axes[0, 0].get_legend_handles_labels()[0]:
        axes[0, 0].legend(fontsize=7, ncol=2)
    finish(fig, root, "03_handoffs_and_transients")

    fig, axes = plt.subplots(2, 2, figsize=(11, 6), sharex="col")
    for column, hz in enumerate((10, 5)):
        for case in cases:
            if not case.endswith(str(hz)):
                continue
            data = profiles[case]["control"]
            obs = [
                row
                for row in data.get("histories", [])
                if abs(row["progress_m"] - HISTORICAL_PROGRESS) <= 5.0
            ]
            if not obs:
                continue
            spec = style(case, summary)
            axes[0, column].plot([r["progress_m"] for r in obs], [r["v"] for r in obs], **spec)
            axes[1, column].plot([r["progress_m"] for r in obs], [r["q"] for r in obs], **spec)
            for row in data.get("jumps", []):
                if abs(row["progress_m"] - HISTORICAL_PROGRESS) <= 5:
                    axes[0, column].scatter(
                        [row["progress_m"]] * 2, [row["v_pre"], row["v_post"]], c=spec["color"], s=7
                    )
                    axes[1, column].scatter(
                        [row["progress_m"]] * 2, [row["q_pre"], row["q_post"]], c=spec["color"], s=7
                    )
        axes[0, column].set_title(f"{hz} Hz, historical section ±5 m")
        axes[1, column].set_xlabel("Lap progress [m]")
    axes[0, 0].set_ylabel("Lateral Riccati energy")
    axes[1, 0].set_ylabel("Fixed-weight six-channel energy")
    if axes[0, 0].get_legend_handles_labels()[0]:
        axes[0, 0].legend(fontsize=7, ncol=2)
    finish(fig, root, "04_quadratic_energy")

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.7))
    for i, case in enumerate(cases):
        row = summary["cases"][case]
        color = style(case, summary)["color"]
        timing = row["timing"]["ready"]
        axes[0].scatter(i, timing["mean_s"] * 1e3, c=color, marker="o")
        if timing["p95_s"] is not None:
            axes[0].scatter(i, timing["p95_s"] * 1e3, c=color, marker="_")
        if row["lap_times_s"]:
            axes[1].bar(i, row["lap_times_s"][0], color=color, alpha=0.75)
            axes[2].bar(i, row["reference_tracking_rms"][5], color=color, alpha=0.75)
        else:
            axes[1].text(
                i, 0, "STOP", rotation=90, color=color, ha="center", va="bottom", fontsize=7
            )
            axes[2].text(
                i, 0, "STOP", rotation=90, color=color, ha="center", va="bottom", fontsize=7
            )
    for ax in axes:
        ax.set_xticks(range(len(cases)), cases, rotation=60, ha="right")
    axes[0].set_ylabel("Mac solution ready mean and p95 [ms]")
    axes[1].set_ylabel("Completed lap time [s]")
    axes[2].set_ylabel("Completed lap lateral RMS [m]")
    finish(fig, root, "05_computation_frequency")

    if summary["disturbances"]:
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.7))
        drawn = False
        for case, row in summary["disturbances"].items():
            if "relative_t" not in row:
                continue
            drawn = True
            spec = style(case, summary)
            axes[0].plot(row["relative_t"], row["excess_ey"], **spec)
            axes[1].plot(row["relative_t"], row["excess_heading"], **spec)
        for ax, limit, label in zip(
            axes, (0.01, 0.02), ("Excess lateral deviation [m]", "Excess heading deviation [rad]")
        ):
            ax.axhspan(-limit, limit, color="0.5", alpha=0.13)
            ax.set(xlabel="Time since injection [s]", ylabel=label)
        if drawn:
            axes[0].legend(fontsize=8)
        finish(fig, root, "06_disturbance_recovery")
