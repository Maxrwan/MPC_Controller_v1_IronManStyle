"""Plot retained HF-W1 evidence. No plant or controller execution."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

from tools.apex_workbench.m1_lab.higher_fidelity.check_evidence import read

SECOND = 1_000_000_000


def intervals(folder, name):
    return [row for row in read(folder / f"{name}.jsonl.gz") if row["event"] == "plant_interval"]


def stage(row):
    return row["substeps"][-1]["stages"][-1]


def plot(folder, stock, output):
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "hf-w1"})
    figure, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained")
    stock_braking = intervals(stock, "b_stock_limit")
    axes[0, 0].step([0] + [row["start_ns"] / SECOND for row in stock_braking[1:]] +
                    [stock_braking[-1]["end_ns"] / SECOND],
                    [row["requested_body_force_n"] for row in stock_braking] +
                    [stock_braking[-1]["requested_body_force_n"]],
                    where="post", label="Requested", color="#252525", linestyle="--")
    axes[0, 0].plot([row["end_ns"] / SECOND for row in stock_braking],
                    [stage(row)["body_fx"] for row in stock_braking],
                    label="Realized", color="#a65628")
    axes[0, 0].set(title="B · Straight braking at the stock torque cap", ylabel="Body tire force (N)")
    axes[0, 0].legend(frameon=False)

    for label, name, color in (("A · left", "a_left", "#2166ac"), ("A · right", "a_right", "#238b45"),
                               ("B · left", "b_left", "#a65628")):
        rows = intervals(folder, name)
        axes[0, 1].plot([row["end_ns"] / SECOND for row in rows],
                        [row["steer_rad"][0] for row in rows], color=color, label=label)
    axes[0, 1].set(title="Step steering", ylabel="Achieved road-wheel angle (rad)")
    axes[0, 1].legend(frameon=False)

    combined = intervals(folder, "a_combined")
    colors = ("#2166ac", "#238b45", "#a65628", "#88419d")
    for index, (wheel, color) in enumerate(zip(("FL", "FR", "RL", "RR"), colors, strict=True)):
        times, values = [], []
        for row in combined:
            for substep in row["substeps"]:
                times.append((substep["start_ns"] + substep["duration_ns"]) / SECOND)
                values.append(substep["stages"][-1]["utilization"][index])
        axes[1, 0].plot(times, values, label=wheel, color=color)
    axes[1, 0].axhline(1.0, color="#252525", linestyle="--")
    axes[1, 0].set(title="A · Combined braking and cornering", ylabel="Tire ellipse utilization")
    axes[1, 0].legend(ncol=4, frameon=False)

    coarse, fine = intervals(folder, "b_left"), intervals(folder, "b_left_half")
    axes[1, 1].plot([row["end_ns"] / SECOND for row in coarse],
                    [abs(x["truth"][2] - y["truth"][2]) for x, y in zip(coarse, fine, strict=True)],
                    color="#88419d")
    axes[1, 1].set(title="B · 1 ms versus 0.5 ms", ylabel="Yaw-rate difference (rad/s)")
    for axis in axes.flat:
        axis.set_xlabel("Simulated time (s)")
        axis.grid(alpha=0.18)
    figure.suptitle("HF-W1 · SlipX provisional reference vehicle", fontweight="bold")
    figure.savefig(output, metadata={"Date": None})
    if output.suffix == ".svg":
        output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("stock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.folder, args.stock, args.output)
