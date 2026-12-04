"""Compact offline plots from recorded trials, never concurrent with numerical work."""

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
    records = []
    for folder in sorted((output / "trials").glob("*")):
        if (folder / "report.json").exists() and (folder / "spatial.npz").exists():
            records.append(
                (
                    folder,
                    json.loads((folder / "report.json").read_text()),
                    np.load(folder / "spatial.npz"),
                )
            )
    if not records:
        return []
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for folder, report, spatial in records:
        s = spatial["stations_m"] % target.length
        label = folder.name
        axes[0, 0].plot(s, spatial["target_error_m"] * 1000, label=label)
        axes[0, 1].plot(
            s, (spatial["commanded_offset_m"] - spatial["target_offset_m"]) * 1000, label=label
        )
        axes[1, 0].plot(s, spatial["actual_offset_m"], label=label)
        axes[1, 1].plot(s, spatial["commanded_error_m"] * 1000, label=label)
    for ax, title in zip(
        axes.flat,
        (
            "Immutable-target error [mm]",
            "Commanded correction [mm]",
            "Realized Frenet offset [m]",
            "Commanded-reference error [mm]",
        ),
    ):
        ax.set(title=title, xlabel="Centerline station [m]")
        ax.grid(alpha=0.25)
    axes[0, 0].legend(fontsize=7)
    fig.suptitle("SIRL-W1 native-supported spatial analysis — synthetic/unqualified")
    fig.tight_layout()
    fig.savefig(destination / "spatial.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    names = [f.name for f, _, _ in records]
    axes[0].plot(names, [r["target_error"]["rms"] * 1000 for _, r, _ in records], "o-", label="RMS")
    axes[0].plot(
        names, [r["target_error"]["peak"] * 1000 for _, r, _ in records], "o-", label="Peak"
    )
    axes[0].set(title="Recorded trial error [mm]")
    axes[0].legend()
    laps = [r["lap_time_s"] for _, r, _ in records]
    if any(v is not None for v in laps):
        axes[1].plot(names, [np.nan if v is None else v for v in laps], "o-")
    else:
        axes[1].text(0.5, 0.5, "No completed-lap result", ha="center", transform=axes[1].transAxes)
    axes[1].set(title="Complete-lap time [s]")
    axes[2].plot(names, [r["preparation_time_s"]["p95"] * 1000 for _, r, _ in records], "o-")
    axes[2].set(title="Host preparation P95 [ms]")
    for ax in axes:
        ax.tick_params(axis="x", rotation=60, labelsize=7)
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(destination / "trial_history.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for folder, _, _ in records:
        request = json.loads((folder / "request.json").read_text())
        weights = np.array(request["weights_m"])
        axes[0, 0].plot(np.arange(basis.count) * basis.h, weights * 1000, label=folder.name)
        with gzip.open(folder / "native.json.gz", "rt") as stream:
            raw = json.load(stream)["raw"]
        rows = raw["states"]
        stride = max(1, len(rows) // 3000)
        rows = rows[::stride]
        time = [v["time"] for v in rows]
        axes[1, 0].plot(time, [v["delta"] for v in rows], label=folder.name)
        axes[1, 1].plot(
            time,
            [max(v["front_utilization"], v["rear_utilization"]) for v in rows],
            label=folder.name,
        )
        if np.any(weights):
            for index in np.argsort(abs(weights))[-3:]:
                axes[0, 1].plot(
                    basis.grid,
                    basis.phi[:, index] * weights[index] * 1000,
                    label=f"{folder.name}: w{index}",
                )
    axes[0, 0].set(title="Actually tested coefficient vectors [mm]", xlabel="Basis center [m]")
    axes[0, 1].set(title="Representative tested basis contributions [mm]", xlabel="Station [m]")
    axes[1, 0].set(title="Applied steering [rad]", xlabel="Native time [s]")
    axes[1, 1].set(title="Maximum axle combined utilization", xlabel="Native time [s]")
    axes[0, 0].legend(fontsize=7)
    if axes[0, 1].lines:
        axes[0, 1].legend(fontsize=6)
    else:
        axes[0, 1].text(
            0.5, 0.5, "No nonzero correction tested", ha="center", transform=axes[0, 1].transAxes
        )
    for ax in axes.flat:
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(destination / "basis_controls.png", dpi=140)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 6))
    geometry = np.array([target.track.centerline.geometry(float(s)) for s in target.s])
    normal = np.c_[-np.sin(geometry[:, 2]), np.cos(geometry[:, 2])]
    original = geometry[:, :2] + target.frame.e_y_ref_m.to_numpy()[:, None] * normal
    ax.plot(*original.T, color="black", label="Immutable original target", linewidth=2)
    for folder, _, _ in records:
        with gzip.open(folder / "native.json.gz", "rt") as stream:
            rows = json.load(stream)["raw"]["states"]
        rows = rows[:: max(1, len(rows) // 3000)]
        g = np.array([target.track.centerline.geometry(r["s_abs"] % target.length) for r in rows])
        xy = (
            g[:, :2]
            + np.array([r["e_y"] for r in rows])[:, None] * np.c_[-np.sin(g[:, 2]), np.cos(g[:, 2])]
        )
        ax.plot(*xy.T, label=folder.name + " realized", alpha=0.7)
        weights = np.array(json.loads((folder / "request.json").read_text())["weights_m"])
        command = original + (basis.evaluate(target.s) @ weights)[:, None] * normal
        ax.plot(*command.T, linestyle="--", alpha=0.5, label=folder.name + " commanded")
    ax.set(
        title="Recorded coverage and reference overlays", xlabel="World x [m]", ylabel="World y [m]"
    )
    ax.axis("equal")
    ax.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(destination / "trajectories.png", dpi=140)
    plt.close(fig)
    return [str(p.relative_to(output)) for p in destination.glob("*.png")]
