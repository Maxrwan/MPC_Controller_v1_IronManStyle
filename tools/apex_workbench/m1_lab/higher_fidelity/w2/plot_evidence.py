"""Render the reference regeneration and pre-execution numerical evidence."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import pandas as pd


def plot(original_folder, output_folder, figure_path):
    original = pd.read_csv(original_folder / "planning_reference.csv")
    generated = pd.read_csv(output_folder / "reference/planning_reference.csv")
    evidence = json.loads((output_folder / "qualification.json").read_text())
    samples = pd.DataFrame(evidence["modes"])

    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "hf-w2"})
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    original_style = dict(color="#303030", linewidth=2.5, label="Historical γ=1")
    generated_style = dict(color="#1785a0", linewidth=1.4, linestyle="--", label="HF-W2 regenerated")

    ax = axes[0, 0]
    ax.plot(original.x_ref_m, original.y_ref_m, **original_style)
    ax.plot(generated.x_ref_m, generated.y_ref_m, **generated_style)
    ax.set(title="Racing line on the same Grand Prix track", xlabel="World x (m)", ylabel="World y (m)",
           aspect="equal")
    ax.legend(frameon=False)

    ax = axes[0, 1]
    ax.plot(original.s_track_m, original.v_ref_mps, **original_style)
    ax.plot(generated.s_track_m, generated.v_ref_mps, **generated_style)
    ax.set(title="Velocity profile from the original generator", ylabel="Reference speed (m/s)")
    ax.legend(frameon=False)

    ax = axes[1, 0]
    yaw_mode = lambda field: samples[field].map(lambda modes: abs(modes[1]))
    ax.semilogy(samples.s_m, yaw_mode("nmpc"), color="#b24b33", label="Frozen RK4 · 25 ms substep")
    ax.semilogy(samples.s_m, yaw_mode("nmpc_exact"), color="#294e80", label="Continuous modal decay")
    ax.axhline(1, color="#303030", linestyle=":", label="Unit-magnitude boundary")
    ax.set(title="NMPC yaw-mode multiplier over one 100 ms node", ylabel="Absolute multiplier")
    ax.legend(frameon=False)

    ax = axes[1, 1]
    exact = yaw_mode("tvlqr_exact")
    ax.plot(samples.s_m, abs(yaw_mode("tvlqr") - exact), label="TVLQR · 5 ms substep", color="#b24b33")
    ax.plot(samples.s_m, abs(yaw_mode("tvlqr_half") - exact), label="2.5 ms diagnostic refinement",
            color="#294e80")
    ax.axhline(0.05, color="#303030", linestyle=":", label="Prospective error screen")
    ax.set(title="TVLQR yaw-mode damping error over 10 ms", ylabel="Absolute multiplier error")
    ax.legend(frameon=False)

    for ax in (axes[0, 1], axes[1, 0], axes[1, 1]):
        ax.set_xlabel("Centerline progress (m)")
    for ax in axes.flat:
        ax.grid(alpha=0.2)
    fig.suptitle("HF-W2 · Reference regeneration and frozen discretization qualification", fontweight="bold")
    fig.savefig(figure_path, metadata={"Date": None})
    if figure_path.suffix == ".svg":
        figure_path.write_text("\n".join(line.rstrip() for line in figure_path.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("historical", type=Path)
    parser.add_argument("qualification", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    plot(args.historical, args.qualification, args.figure)
