"""Render engineering evidence from an actual extended journal prefix."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from apex.control.m1 import profile
from apex.coordinates.frenet import frenet_to_global
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track

from .verify import NS, ORIGIN, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("png", type=Path)
    args = parser.parse_args()
    opener = gzip.open if args.journal.suffix == ".gz" else open
    with opener(args.journal, "rt") as stream:
        rows = [json.loads(line) for line in stream]
    states = [r for r in rows if r["event"] == "state"]
    if not states:
        raise ValueError("NO_EXECUTED_STATE_EVIDENCE")
    context = {r["t"]: r for r in rows if r["event"] == "tracking_context"}
    folder = ROOT / profile.REFERENCE
    track, _, identity = load_track(folder / "track_source.json")
    reference = PlanningReference(folder, track, identity, feasibility_policy="advisory")
    xy = [frenet_to_global(track, r["x"][4], r["x"][5], r["x"][3]) for r in states]
    t = np.array([(r["t"] - ORIGIN) / NS for r in states])
    x = np.array([r["x"] for r in states])
    errors = np.array([r["error"] for r in states])
    fig, axes = plt.subplots(4, 2, figsize=(13, 12), layout="constrained")
    ax = axes.ravel()
    path_xy = []
    for station in np.linspace(0, track.length, 1500):
        row = reference.sample(station)
        path_xy.append(frenet_to_global(track, station, row["e_y_ref_m"], row["e_psi_ref_rad"]))
    ax[0].plot(
        [p.x for p in path_xy], [p.y for p in path_xy], color="#b9c0ca", lw=1, label="Planning path"
    )
    for mode, color in (("LITE", "#db7900"), ("DYNAMIC", "#1566b1")):
        mask = np.array(
            [context.get(r["t"], {}).get("applied_mode", r["mode"]) == mode for r in states]
        )
        ax[0].plot(
            np.where(mask, [p.x for p in xy], np.nan),
            np.where(mask, [p.y for p in xy], np.nan),
            label=mode,
            color=color,
        )
    ax[0].set(
        aspect="equal", xlabel="X [m]", ylabel="Y [m]", title="Driven trajectory by held authority"
    )
    ax[0].legend()
    ax[1].plot(t, x[:, 0], label="Body longitudinal speed")
    ax[1].plot(
        t,
        [context.get(r["t"], {}).get("reference_speed", np.nan) for r in states],
        label="Reference",
    )
    for value in (1.35, 1.6):
        ax[1].axhline(value, color="#666666", ls=":", lw=0.8)
    ax[1].set(ylabel="Speed [m/s]", title="Speed and switching thresholds")
    ax[1].legend()
    native = [r for r in rows if r["event"] == "native"]
    if native:
        applied = [(r["t"] - ORIGIN) / NS for r in native]
        for index, axis, label in (
            (0, ax[2], "Steering [rad]"),
            (1, ax[3], "Native effort [m/s²]"),
        ):
            axis.step(applied, [r["native"][index] for r in native], where="post")
            axis.set_ylabel(label)
    ax[4].plot(t, errors[:, 0])
    ax[4].set_ylabel("Lateral error [m]")
    ax[5].plot(t, errors[:, 1])
    ax[5].set_ylabel("Heading error [rad]")
    for event, y in (("release", 0), ("completion", 1), ("activation", 2)):
        times = [(r["t"] - ORIGIN) / NS for r in rows if r["event"] == event]
        ax[6].scatter(times, [y] * len(times), s=7)
    ax[6].set(
        yticks=[0, 1, 2],
        yticklabels=["Release", "Completion", "Activation"],
        title="NMPC chronology",
    )
    ax[7].plot(t, [r["clearance"] for r in states], label="Clearance [m]")
    ax[7].plot(t, [r["utilization"] for r in states], label="Tire utilization")
    ax[7].legend()
    switches = [(r["t"] - ORIGIN) / NS for r in rows if r["event"] == "switch"]
    for axis in ax[1:]:
        axis.grid(alpha=0.18)
        axis.set_xlabel("Logical time [s]")
        for marker in switches:
            axis.axvline(marker, color="#777777", alpha=0.4, lw=0.7)
    fig.suptitle(args.journal.name.split(".")[0] + " · retained synthetic evidence")
    fig.savefig(args.png, dpi=150)


if __name__ == "__main__":
    main()
