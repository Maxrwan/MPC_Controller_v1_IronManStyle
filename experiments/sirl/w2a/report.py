"""Post-campaign scientific plots from actual native observations; no vehicle execution."""

import gzip
import json
from pathlib import Path


def plots(output, target, basis):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    output = Path(output)
    destination = output / "plots"
    destination.mkdir(exist_ok=True)
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    records = []
    for folder in sorted((output / "trials").glob("*")):
        if not (folder / "native.json.gz").exists():
            continue
        with gzip.open(folder / "native.json.gz", "rt") as stream:
            data = json.load(stream)
        raw = data["raw"]
        states = raw.get("states", [])
        if not states:
            continue
        request = json.loads((folder / "request.json").read_text())
        name = folder.name
        station = np.array([s["s_abs"] for s in states])
        lateral = np.array([s["e_y"] for s in states])
        vx = np.array([s["vx"] for s in states])
        from apex.planning_reference.reference import PlanningReference

        ref = PlanningReference(folder / "reference", target.track, target.manifest["track_sha256"])
        original = target.splines["v_ref_mps"](station % target.length)
        commanded = ref.splines["v_ref_mps"](station % target.length)
        axes[0, 0].plot(
            station, lateral - target.splines["e_y_ref_m"](station % target.length), label=name
        )
        axes[0, 1].plot(station, vx, label=name + " realized")
        axes[0, 1].plot(station, original, ":", color="black", alpha=0.5, label=name + " original")
        axes[0, 1].plot(station, commanded, "--", alpha=0.5, label=name + " commanded")
        axes[0, 2].plot(station, original - commanded, label=name)
        segments = data["segments"]
        axes[1, 0].plot(
            [v["state_before"][4] for v in segments],
            [max(v["front_utilization"], v["rear_utilization"]) for v in segments],
            label=name,
        )
        stride = max(1, len(states) // 1500)
        chosen = states[::stride]
        g = np.array(
            [target.track.centerline.geometry(float(v["s_abs"] % target.length)) for v in chosen]
        )
        xy = (
            g[:, :2]
            + np.array([v["e_y"] for v in chosen])[:, None]
            * np.c_[-np.sin(g[:, 2]), np.cos(g[:, 2])]
        )
        axes[1, 1].plot(*xy.T, label=name)
        norm = np.c_[-np.sin(g[:, 2]), np.cos(g[:, 2])]
        chosen_s = np.array([v["s_abs"] % target.length for v in chosen])
        original_xy = g[:, :2] + target.splines["e_y_ref_m"](chosen_s)[:, None] * norm
        commanded_xy = g[:, :2] + ref.splines["e_y_ref_m"](chosen_s)[:, None] * norm
        axes[1, 1].plot(*original_xy.T, ":", color="black", alpha=0.5, label=name + " original")
        axes[1, 1].plot(*commanded_xy.T, "--", alpha=0.5, label=name + " commanded")
        s = basis.grid
        z = ref.splines["v_ref_mps"](s) ** 2
        axes[1, 2].plot(s, target.splines["v_ref_mps"](s) ** 2 - z, label=name)
        report = json.loads((folder / "offline_assessment.json").read_text())
        records.append(
            dict(
                name=name,
                completed_lap=report["completed_lap"],
                lap_time_s=report.get("lap_time_s"),
                native_observed_station_m=[float(station[0]), float(station[-1])],
                realized_speed_mps=[float(min(vx)), float(max(vx))],
                max_realized_commanded_speed_excess_mps=float(max(vx - commanded)),
                reference_kind=json.loads(
                    (Path(request["packet_folder"]) / "packet.json").read_text()
                )["reference_kind"],
            )
        )
    titles = [
        "Actual target-relative lateral error [m]",
        "Original/commanded/realized body velocity [m/s]",
        "Commanded speed reduction [m/s]",
        "Actual native combined utilization",
        "Actual recorded trajectory coverage",
        "Admitted squared-speed reduction [m²/s²]",
    ]
    for ax, title in zip(axes.flat, titles):
        ax.set_title(title)
        ax.grid(alpha=0.2)
        ax.legend(fontsize=6)
        ax.set_xlabel(
            "Absolute station [m]"
            if ax not in (axes[1, 1], axes[1, 2])
            else ("World x [m]" if ax == axes[1, 1] else "Centerline station [m]")
        )
    axes[1, 1].axis("equal")
    axes[1, 1].set_ylabel("World y [m]")
    fig.suptitle(
        "SIRL-W2-A — actual synthetic native coverage; partial pilots are not full-lap learning"
    )
    fig.tight_layout()
    fig.savefig(destination / "actual_results.png", dpi=150)
    plt.close(fig)
    (output / "trajectory_summary.json").write_text(json.dumps(records, indent=2) + "\n")
    return ["plots/actual_results.png"]
