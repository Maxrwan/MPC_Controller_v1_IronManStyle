"""Illustrative analytic profile plots and read-only W1-B reuse; never controller trials."""

import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from ..config import TARGET
from .config import Capability, VelocityBasis
from .feasibility import certify
from .geometry import Geometry, from_reference
from .learner import propose
from .polynomial import partition
from .reference import speed_polynomial
from .signal import desired_reduction, from_record


def create(root, output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    output = Path(output)
    output.mkdir(exist_ok=True)
    basis = VelocityBasis(20.0)
    original = CubicSpline([0, 10, 20], [2.0] * 3, bc_type="periodic")
    capability = Capability(0.03, 0.09, 1.9, 7.8, 0.3, 0.4, 1.0)
    records = []
    fig, axes = plt.subplots(2, 3, figsize=(14, 7))
    arrays = {}
    for row, center in enumerate((10.0, 0.1)):
        displacement = (basis.grid - center + 10) % 20 - 10
        desired = 0.24 * np.exp(-((displacement / 0.45) ** 2))
        knots = partition(20, original.x, np.arange(basis.count + 1) * basis.h, spacing=0.1)
        n = len(knots) - 1
        geometry = Geometry(
            knots,
            np.ones(n),
            np.ones(n),
            np.full(n, 2 * np.pi / 20),
            np.zeros(n),
            "analytic_circle_20m",
        )
        w, qp = propose(
            basis, original, original, np.zeros(basis.count), desired, geometry, capability
        )
        speed, export = speed_polynomial(original, basis, w)
        knots = partition(20, knots, speed.x, spacing=0.05)
        n = len(knots) - 1
        delivered_geometry = Geometry(
            knots,
            np.ones(n),
            np.ones(n),
            np.full(n, 2 * np.pi / 20),
            np.zeros(n),
            "analytic_circle_20m",
        )
        certificate = certify(speed, original, original, basis, w, delivered_geometry, capability)
        s = np.linspace(0, 20, 2001)
        z = speed(s) ** 2
        acceleration = speed(s) * speed(s, 1)
        local_distance = (s - center + 10) % 20 - 10
        desired_z = 4 - 0.24 * np.exp(-((local_distance / 0.45) ** 2))
        axes[row, 0].plot(s, np.full(len(s), 4), color="black", label="Original z")
        axes[row, 0].plot(s, desired_z, ":", color="#8b8b8b", label="Desired before propagation")
        axes[row, 0].plot(s, z, color="#2677ae", label="Delivered z")
        axes[row, 0].set(ylabel="Squared speed [m²/s²]")
        axes[row, 1].plot(s, np.full(len(s), 2), color="black", label="Original speed")
        axes[row, 1].plot(
            s, np.sqrt(desired_z), ":", color="#8b8b8b", label="Desired before propagation"
        )
        axes[row, 1].plot(s, speed(s), color="#2677ae", label="Delivered speed")
        axes[row, 1].set(ylabel="Speed [m/s]")
        axes[row, 2].plot(s, acceleration, color="#14835c", label="Tangential acceleration")
        axes[row, 2].axhline(0.03, color="#ad6c21", linestyle="--", label="+0.03 limit")
        axes[row, 2].axhline(-0.09, color="#bd3232", linestyle="--", label="−0.09 limit")
        axes[row, 2].set(ylabel="Tangential acceleration [m/s²]")
        for col in range(3):
            axes[row, col].set(
                xlabel="Centerline station [m]",
                title=("Interior correction" if row == 0 else "Periodic seam correction"),
            )
            axes[row, col].grid(alpha=0.2)
            axes[row, col].legend(fontsize=7)
        arrays.update(
            {
                f"case{row}_{k}": v
                for k, v in dict(
                    stations_m=s,
                    desired_grid_m=basis.grid,
                    desired_reduction_m2ps2=desired,
                    weights_m2ps2=w,
                    squared_speed_m2ps2=z,
                    speed_mps=speed(s),
                    tangential_acceleration_mps2=acceleration,
                ).items()
            }
        )
        records.append(
            dict(
                center_m=center,
                classification="Analytic software fixture; no simulated vehicle execution",
                qp=qp,
                export=export,
                certificate=certificate,
            )
        )
    fig.suptitle("SIRL-W2 asymmetric propagation — analytic software examples, not racing results")
    fig.tight_layout()
    fig.savefig(output / "asymmetric_profiles.png", dpi=150)
    plt.close(fig)
    np.savez_compressed(output / "asymmetric_profiles.npz", **arrays)
    folder = root / "results/sirl_w2/runtime" / TARGET
    track, _, track_id = load_track(folder / "track_source.json")
    target = PlanningReference(folder, track, track_id)
    real_basis = VelocityBasis(track.length)
    laps = [
        from_record(
            root / "results/sirl_w1_b/trials" / name, target, real_basis, target_folder=folder
        )
        for name in ("C_B_mismatch_1", "C_B_mismatch_2")
    ]
    desired, signal = desired_reduction(*laps, real_basis)
    assert not np.any(desired)
    cap = Capability(0.65, 0.85, 1.9, 0.8 * 0.25 * 9.81, 0.3, 0.4, 1.0)
    speed = target.splines["v_ref_mps"]
    geometry = from_reference(target, speed, speed, real_basis, cap)
    static = certify(speed, speed, speed, real_basis, np.zeros(real_basis.count), geometry, cap)
    report = dict(
        examples=records,
        reused_W1_B_signal=signal,
        new_controller_trials=0,
        proposed_mu_0p25_static_reference_certificate=static,
        proposed_case_closed_loop_eligibility="UNTESTED_REQUIRES_NUMERICAL_AUTHORIZATION",
    )
    (output / "examples.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
