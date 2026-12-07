"""Plot retained second-lap data and an unexecuted geometric feedforward calculation."""

# Scientific imports follow the source-pinned bootstrap.
# ruff: noqa: E402
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.sirl.source import bootstrap

bootstrap(ROOT / "results/sirl_w2_a/runtime")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

folder = ROOT / "results/sirl_w2_b0/final"
fig, axes = plt.subplots(4, 2, figsize=(13, 10), sharex=True, sharey="row")
for col, g in enumerate(["A", "B"]):
    d = np.load(folder / (g + "_baseline_1.npz"))
    keep = (d["station_m"] >= 18) & (d["station_m"] <= 29)
    s = d["station_m"][keep]
    for key, label, style in [
        ("planning_vx_mps", "Planning", "k--"),
        ("nominal_vx_mps", "NMPC nominal", "C1-"),
        ("actual_vx_mps", "Realized", "C0-"),
    ]:
        axes[0, col].plot(s, d[key][keep], style, label=label)
    axes[0, col].set_title(
        g + (" — original geometry" if g == "A" else " — retained lateral geometry")
    )
    axes[0, col].set_ylabel("Body longitudinal speed [m/s]")
    for key, label, style in [
        ("nominal_a_cmd_mps2", "NMPC nominal input", "C1-"),
        ("applied_a_at_sample_mps2", "Currently applied input", "C0-"),
        (
            "computed_geometric_feedforward_mps2",
            "Computed geometric feedforward (unexecuted)",
            "0.5",
        ),
    ]:
        if style == "0.5":
            axes[1, col].plot(s, d[key][keep], color="0.5", ls="--", label=label)
        else:
            axes[1, col].plot(s, d[key][keep], style, label=label)
    axes[1, col].axhline(0, color="red", ls=":", label="Actual reference: zero")
    axes[1, col].set_ylabel("Force/mass input [m/s²]")
    axes[2, col].plot(s, d["feedback_a_mps2"][keep], label="Longitudinal feedback correction")
    axes[2, col].plot(s, d["body_r_vy_mps2"][keep], label="r · vy body-rotation term")
    axes[2, col].set_ylabel("Acceleration terms [m/s²]")
    axes[3, col].plot(
        s,
        np.maximum(d["front_longitudinal_utilization"], d["rear_longitudinal_utilization"])[keep],
        label="Longitudinal (maximum axle)",
    )
    axes[3, col].plot(
        s,
        np.maximum(d["front_lateral_utilization"], d["rear_lateral_utilization"])[keep],
        label="Lateral (maximum axle)",
    )
    axes[3, col].plot(
        s, d["combined_utilization"][keep], color="black", ls=":", label="Combined (maximum axle)"
    )
    axes[3, col].axhline(0.8, color="red", ls="--", alpha=0.5)
    axes[3, col].set_ylabel("Synthetic tire utilization")
    axes[3, col].set_xlabel("Second-lap station modulo L [m]")
    for ax in axes[:, col]:
        ax.legend(fontsize=6)
        ax.grid(alpha=0.2)
fig.suptitle(
    "SIRL-W2-B0 — retained W2-A data only; repeat 2 is identical\n"
    "Geometric feedforward was calculated, never executed. "
    "No acceleration-reference response was measured.",
    fontsize=11,
)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(folder / "retained_diagnosis.png", dpi=150)
plt.close(fig)
