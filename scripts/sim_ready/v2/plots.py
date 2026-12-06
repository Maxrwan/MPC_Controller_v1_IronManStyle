"""Offline plots from preserved raw standardized files; never runs a controller."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


def plot(directory):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory = Path(directory)
    output = directory / "plots"
    output.mkdir(exist_ok=True)
    summary = json.loads((directory / "summary.json").read_text())
    scope = (
        str(summary.get("status"))
        + " | "
        + str(summary.get("simulated_seconds", "scripted"))
        + " s coverage"
    )

    def read(name):
        with (directory / (name + ".csv")).open() as stream:
            return list(csv.DictReader(stream))

    def series(name, columns, title, filename, time="time", group=None):
        rows = read(name)
        fig, axes = plt.subplots(
            len(columns), 1, figsize=(9, max(3, 2 * len(columns))), squeeze=False, sharex=True
        )
        for ax, (field, label) in zip(axes[:, 0], columns):
            groups = {row.get(group) for row in rows} if group else {None}
            plotted = False
            for identity in sorted(groups, key=str):
                data = [
                    (float(row[time]), float(row[field]))
                    for row in rows
                    if row.get(field) not in (None, "")
                    and (group is None or row.get(group) == identity)
                ]
                if data:
                    ax.plot(*zip(*sorted(data)), linewidth=1)
                    plotted = True
            if not plotted:
                ax.text(0.5, 0.5, "Unavailable in this run", ha="center", transform=ax.transAxes)
            ax.set_ylabel(label)
            ax.grid(alpha=0.2)
        axes[-1, 0].set_xlabel("Logical simulation time [s]")
        fig.suptitle(title + "\n" + scope)
        fig.tight_layout()
        fig.savefig(output / (filename + ".png"), dpi=150)
        plt.close(fig)

    series(
        "localization_errors",
        [
            (k + "_error", k + " [" + u + "]")
            for k, u in zip(
                ("vx", "vy", "r", "e_psi", "s_abs", "e_y"), ("m/s", "m/s", "rad/s", "rad", "m", "m")
            )
        ],
        "Estimate minus independent truth",
        "localization",
    )
    series(
        "tracking",
        [
            ("planning_ey_error", "lateral [m]"),
            ("planning_epsi_error", "heading [rad]"),
            ("planning_vx_error", "vx [m/s]"),
        ],
        "Truth relative to Planning reference",
        "planning_tracking",
    )
    series(
        "tracking",
        [("nominal_" + k + "_error", k) for k in ("vx", "vy", "r", "e_psi", "s_abs", "e_y")],
        "Truth minus active optimized nominal trajectory (SI)",
        "nominal_tracking",
    )
    series(
        "prediction_errors",
        [(k + "_error", k) for k in ("vx", "vy", "r", "e_psi", "s_abs", "e_y")],
        "Original prediction errors; censored endpoints omitted (SI)",
        "prediction_errors",
        time="prediction_time",
        group="plan_id",
    )
    series(
        "commands",
        [
            ("requested_delta", "requested delta [rad]"),
            ("validated_delta", "validated delta [rad]"),
            ("validated_a_cmd", "validated a_cmd [m/s²]"),
        ],
        "Requested / validated native commands; see raw latch observations",
        "native_commands",
    )
    # Read original endpoint observations separately; never infer an ACK from a request.
    fig, axes = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
    command_rows = read("commands")
    for ax, channel, unit in zip(axes, ("delta", "a_cmd"), ("rad", "m/s²")):
        for prefix in ("requested_", "validated_"):
            data = [
                (float(row["time"]), float(row[prefix + channel]))
                for row in command_rows
                if row.get(prefix + channel) not in (None, "")
            ]
            if data:
                ax.plot(*zip(*data), label=prefix.rstrip("_"), linewidth=1)
        data = []
        for row in command_rows:
            if row.get("native_latched"):
                observation = json.loads(row["native_latched"])
                if channel in observation:
                    data.append((float(row["time"]), float(observation[channel])))
        if data:
            ax.plot(*zip(*data), ".", markersize=2, label="observed native latch")
        else:
            ax.text(0.5, 0.5, "Native latch unavailable", ha="center", transform=ax.transAxes)
        ax.set_ylabel(channel + " [" + unit + "]")
        ax.grid(alpha=0.2)
        ax.legend()
    axes[-1].set_xlabel("Logical simulation time [s]")
    fig.suptitle("Requested / validated / observed native application\n" + scope)
    fig.tight_layout()
    fig.savefig(output / "native_application.png", dpi=150)
    plt.close(fig)
    series(
        "truth",
        [("vx", "vx [m/s]"), ("vy", "vy [m/s]"), ("r", "r [rad/s]")],
        "Independent truth speed and yaw rate",
        "speed",
    )
    series(
        "authority",
        [("plan_id", "plan ID"), ("reserve_seconds", "reserve [s]")],
        "Active trajectory authority",
        "authority",
    )
    series(
        "timing",
        [("wall_seconds", "host wall [s]"), ("cpu_seconds", "host CPU [s]")],
        "Actual host preparation/tracker cost; logical delay remains 100ms",
        "timing",
    )
    # Canonical progress/lateral view, valid without inventing world coordinates.
    truth, feedback = read("truth"), read("feedback")
    # Only the independent synthetic plant supplies these modeled diagnostics.
    # Do not substitute controller forces or label them as measured Gym forces.
    synthetic = []
    for row in truth:
        observation = json.loads(row.get("physical_observation") or "{}")
        if observation.get("kind") == "synthetic_plant_diagnostics":
            synthetic.append((float(row["time"]), observation))
    if synthetic:
        fig, axes = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
        for axle in ("front", "rear"):
            data = [
                (time, obs["values"][axle + "_combined_utilization"])
                for time, obs in synthetic
                if axle + "_combined_utilization" in obs.get("values", {})
            ]
            if data:
                axes[0].plot(*zip(*data), label=axle)
        axes[0].set_ylabel("Modeled combined demand [-]")
        axes[0].legend()
        data = [
            (time, obs["frenet_center_corridor_clearance_m"])
            for time, obs in synthetic
            if "frenet_center_corridor_clearance_m" in obs
        ]
        if data:
            axes[1].plot(*zip(*data))
        axes[1].set_ylabel("Center corridor clearance [m]")
        axes[1].set_xlabel("Logical simulation time [s]")
        for ax in axes:
            ax.grid(alpha=0.2)
        fig.suptitle(
            "Synthetic plant diagnostics; no measured Gym forces / footprint clearance\n" + scope
        )
        fig.tight_layout()
        fig.savefig(output / "synthetic_plant_diagnostics.png", dpi=150)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 4))
    for rows, label in ((truth, "independent truth"), (feedback, "estimate")):
        if rows:
            ax.plot([float(x["s_abs"]) for x in rows], [float(x["e_y"]) for x in rows], label=label)
    for path in (directory / "references").glob("*.json"):
        message = json.loads(path.read_text())
        ax.plot(
            [x["s_abs_m"] for x in message["samples"]],
            [x["e_y_ref_m"] for x in message["samples"]],
            label=message["reference_id"],
            alpha=0.6,
        )
    if truth:
        ax.set_xlim(float(truth[0]["s_abs"]), float(truth[-1]["s_abs"]) + 0.1)
    ax.set(
        xlabel="Canonical progress [m]",
        ylabel="Centerline lateral position [m]",
        title="Planning, truth and estimate in Frenet coordinates\n" + scope,
    )
    ax.legend()
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(output / "trajectory.png", dpi=150)
    plt.close(fig)
    generated = sorted(p.name for p in output.glob("*.png"))
    (output / "availability.json").write_text(
        json.dumps(
            {
                "generated": generated,
                "physical_force_utilization": "not plotted: no measured Gym axle forces",
                "footprint_clearance": "not plotted: unavailable",
                "world_pose": "not plotted: canonical Frenet view used",
            },
            indent=2,
        )
        + "\n"
    )
    files = {
        str(p.relative_to(directory)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in directory.rglob("*")
        if p.is_file() and p.name != "CHECKSUMS.sha256"
    }
    (directory / "CHECKSUMS.sha256").write_text(
        "".join(h + "  " + n + "\n" for n, h in sorted(files.items()))
    )
    return generated


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory")
    print(json.dumps(plot(p.parse_args().directory)))
