"""Render retained experimental Workbench evidence after numerical workers exit."""

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("results/physics_refinement_v2"))
    parser.add_argument("--output", type=Path, default=Path("docs/physics_refinement_v2"))
    args = parser.parse_args()
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    args.output.mkdir(parents=True, exist_ok=True)
    slices = json.loads((args.root / "model_analysis/tire_slices.json").read_text())
    rotation = json.loads((args.root / "model_analysis/rotation_ablation.json").read_text())
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    for q, ax in zip((0, 0.9), axes[0]):
        rows = [r for r in slices if r["q"] == q]
        alpha = [r["alpha_rad"] for r in rows]
        for key, label in [
            ("legacy_tanh_N", "legacy tanh"),
            ("pacejka_C1.0_N", "MF C=1.0"),
            ("pacejka_C1.3_N", "MF C=1.3 candidate"),
            ("pacejka_C1.6_N", "MF C=1.6"),
        ]:
            ax.plot(alpha, [r[key] for r in rows], label=label)
        if q == 0:
            ax.plot(alpha, [r["fiala_pure_N"] for r in rows], label="Fiala pure", ls="--")
            ax.plot(
                alpha,
                np.clip([r["linear_N"] for r in rows], -12, 12),
                label="linear (display clipped)",
                ls=":",
            )
        ax.set(
            xlabel="wheel slip angle [rad]",
            ylabel="wheel lateral force [N]",
            title=f"Synthetic Fz=9.81 N; Fx/(mu Fz)={q}",
        )
        ax.legend(fontsize=7)
    for a in (-3, 0, 2):
        rows = [r for r in rotation if r["a_cmd_mps2"] == a]
        delta = [r["delta_rad"] for r in rows]
        axes[1, 0].plot(delta, [r["naive_body_ax_error_mps2"] for r in rows], label=f"a_cmd={a}")
        axes[1, 1].plot(
            delta,
            [r["rotation_only_dx"][2] - r["legacy_dx"][2] for r in rows],
            label=f"rotation only, a={a}",
        )
        axes[1, 1].plot(
            delta,
            [r["v2_dx"][2] - r["rotation_only_dx"][2] for r in rows],
            ls="--",
            label=f"new tire, a={a}",
        )
    axes[1, 0].set(
        xlabel="steering [rad]",
        ylabel="body ax error [m/s²]",
        title="Naive wheel-sum input breaks a_cmd",
    )
    axes[1, 1].set(
        xlabel="steering [rad]",
        ylabel="yaw acceleration difference [rad/s²]",
        title="Separated A and B effects, same state",
    )
    for ax in axes.flat:
        ax.grid(alpha=0.25)
    axes[1, 0].legend(fontsize=7)
    axes[1, 1].legend(fontsize=6)
    fig.suptitle("PHYSICS-REFINEMENT-V2: synthetic model comparisons, not identified tires")
    fig.savefig(args.output / "model_comparison.png", dpi=160)
    plt.close(fig)

    cases = {p.parent.name: json.loads(p.read_text()) for p in args.root.glob("*/summary.json")}
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), constrained_layout=True)
    for name in (
        "short_zero",
        "short_injected",
        "short_measured",
        "short_skipped",
        "short_enriched",
    ):
        path = args.root / name / "raw.json"
        if not path.exists():
            continue
        raw = json.loads(path.read_text())
        states = raw["states"]
        axes[0].plot([s["time"] for s in states], [s["e_y"] for s in states], label=name)
        axes[1].plot(
            [r["time"] for r in raw["reserves"]],
            [r["reserve"] for r in raw["reserves"]],
            label=name,
        )
    axes[0].set(
        xlabel="physical time [s]",
        ylabel="track-relative ey [m]",
        title="Bounded synthetic windows",
    )
    axes[1].set(
        xlabel="physical time [s]",
        ylabel="active trajectory reserve [s]",
        title="Physical time continues during preparation",
    )
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7)
    fig.savefig(args.output / "bounded_windows.png", dpi=160)
    plt.close(fig)

    stopped = {p.parent.name: json.loads(p.read_text()) for p in args.root.glob("*/failure.json")}
    # Flush redirected stdout before hashing the closed numerical evidence/logs.
    print(json.dumps(dict(cases=list(cases), stopped=list(stopped))), flush=True)
    record = dict(
        classification="RETAINED_UNREVIEWED",
        program_status="WORK_COMPLETE_PENDING_REVIEW_FULL_LAP_GATE_STOP",
        candidate_adoption="BLOCKED_PENDING_REVIEW_AND_REMAINING_VALIDATION",
        cases=cases,
        model_analysis=json.loads((args.root / "model_analysis/completed.json").read_text()),
        reference=json.loads((args.root / "reference_final/completed.json").read_text()),
        stopped_attempts=stopped,
        artifacts={
            str(p.relative_to(args.root)): dict(
                bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest()
            )
            for p in sorted(args.root.rglob("*"))
            if p.is_file()
        },
    )
    (args.output / "validation_record.json").write_text(
        json.dumps(record, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
