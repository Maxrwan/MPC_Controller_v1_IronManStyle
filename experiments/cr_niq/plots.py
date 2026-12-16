"""Figures use recorded truth and the frozen prospective comparisons only."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from experiments.cr_niq.report import RESULTS, STUDY, read

A, P = "#11548c", "#bb451c"
INK = "#172e45"
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.labelcolor": INK,
        "text.color": INK,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
    }
)
matrix = read(STUDY / "matrix.json")
traces = read(RESULTS / "traces.json")
fig, ax = plt.subplots(3, 3, figsize=(13.4, 8.4), sharex=True)
fig.subplots_adjust(left=0.09, right=0.98, bottom=0.12, top=0.82, hspace=0.24, wspace=0.22)
fig.text(0.05, 0.942, "Recovery at equal track progress", fontsize=20, weight="bold")
fig.text(
    0.05,
    0.893,
    "Each trace subtracts its own undisturbed run. Shading marks the error bands. "
    "Bars show the first qualifying 0.300 s dwell.",
    fontsize=11,
)
for j, (case, title) in enumerate(
    zip("EDH", ["Reversal   /   +0.025 m", "Reversal   /   −0.025 m", "Second bend   /   combined"])
):
    ax[0, j].set_title(title, loc="left", pad=13)
    for i, (label, band) in enumerate(
        zip(["Lateral (m)", "Heading (rad)", "Yaw rate (rad/s)"], [0.01, 0.02, 0])
    ):
        a = ax[i, j]
        a.grid(color="#e0e6eb", lw=0.7)
        a.axhline(0, color="#8595a3", lw=0.7)
        if band:
            a.axhspan(-band, band, color="#d6ece4", zorder=-1)
        for m, col, y in [("A", A, 0.97), ("P", P, 0.925)]:
            key = case + m
            if traces[key]:
                z = np.array(traces[key])
                a.plot(
                    z[:, 0],
                    z[:, i + 1],
                    color=col,
                    lw=1.6,
                    label="A-JIT" if m == "A" else "ASAP Preview",
                )
                start = matrix["records"][key]["recovery"]["start"]
                if start is not None and i == 0:
                    a.plot(
                        [start, start + 0.3],
                        [y, y],
                        color=col,
                        lw=3,
                        transform=a.get_xaxis_transform(),
                    )
        a.set_xlim(0, 2)
        a.margins(y=0.20)
        if j == 0:
            a.set_ylabel(label)
        if i == 2:
            a.set_xlabel("Seconds after injection")
fig.legend(
    *ax[0, 0].get_legend_handles_labels(),
    loc="upper right",
    bbox_to_anchor=(0.97, 0.98),
    frameon=False,
    ncol=2,
)
fig.text(
    0.05,
    0.025,
    "Vertical scales vary by panel. "
    "A qualifying dwell can be followed by another excursion. All estimates are sampled.",
    fontsize=10,
)
fig.savefig(STUDY / "recovery.png", dpi=155)
plt.close(fig)

fig, ax = plt.subplots(1, 3, figsize=(13.6, 6.3))
fig.subplots_adjust(left=0.17, right=0.98, bottom=0.17, top=0.77, wspace=0.24)
fig.text(0.045, 0.925, "Sensitivity across the eight paired challenges", fontsize=20, weight="bold")
fig.text(
    0.045,
    0.865,
    "Points show whole-history extremes. "
    "Connecting lines link the two architectures under the same imposed challenge.",
    fontsize=11,
)
labels = [
    "Nominal lap",
    "Positive shift",
    "Lower friction",
    "Sensor bias",
    "Irregular timing",
    "Negative shift",
    "Mechanical",
    "Held-out bend",
]
for i, (title, unit) in enumerate(
    [
        ("Track clearance", "minimum (m)"),
        ("Tire utilization", "maximum (ratio)"),
        ("Handoff yaw error", "peak magnitude (rad/s)"),
    ]
):
    a = ax[i]
    for j, case in enumerate("NEFBIDMH"):
        rows = [matrix["records"][case + m]["headroom"] for m in "AP"]
        vals = [(r["width"], 1 - r["tire"], 1 - r["handoff"][2])[i] for r in rows]
        a.plot(vals, [j, j], color="#a4b3bf", lw=2)
        for k, (col, lab) in enumerate([(A, "A-JIT"), (P, "ASAP Preview")]):
            a.scatter(
                vals[k],
                j,
                s=57,
                color=col,
                zorder=3,
                label=lab if j == 0 else None,
                marker="o" if k == 0 else "D",
            )
    a.set_title(title, loc="left", pad=14)
    a.set_yticks(range(8), labels if i == 0 else [""] * 8)
    a.invert_yaxis()
    a.set_xlabel(unit, labelpad=8)
    a.margins(x=0.1)
    a.grid(axis="both", color="#e6ebef")
fig.legend(
    *ax[0].get_legend_handles_labels(),
    loc="upper right",
    bbox_to_anchor=(0.98, 0.98),
    frameon=False,
    ncol=2,
)
fig.text(
    0.045,
    0.035,
    "Compare within rows. Lap and screen durations differ. "
    "Mechanical combines changes to mass, inertia, stiffness and steering gain.",
    fontsize=10,
)
fig.savefig(STUDY / "sensitivity.png", dpi=155)
