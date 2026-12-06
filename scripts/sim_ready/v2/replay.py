"""Replay authentic recorded plant states in canonical Frenet coordinates; no simulation."""

import argparse
import csv
import json
from pathlib import Path


def replay(directory, output, *, fps=20, max_frames=1200):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    directory, output = Path(directory), Path(output)
    if output.exists() or not 1 <= fps <= 50 or not 2 <= max_frames <= 2000:
        raise ValueError("FRESH_OUTPUT_AND_FINITE_REPLAY_LIMITS_REQUIRED")
    with (directory / "truth.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) < 2 or any("SCRIPTED" in row["provenance"].upper() for row in rows):
        raise ValueError("GENUINE_RECORDED_PLANT_STATES_REQUIRED")
    selected = []
    last = -float("inf")
    for row in rows:
        if float(row["time"]) - last >= 1 / fps - 1e-9:
            selected.append(row)
            last = float(row["time"])
    if len(selected) > max_frames:
        raise ValueError("REPLAY_FRAME_LIMIT_CHOOSE_BOUNDED_RECORDING")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for path in (directory / "references").glob("*.json"):
        ref = json.loads(path.read_text())
        samples = [
            x
            for x in ref["samples"]
            if float(rows[0]["s_abs"]) - 0.1 <= x["s_abs_m"] <= float(rows[-1]["s_abs"]) + 0.1
        ]
        if samples:
            ax.plot(
                [x["s_abs_m"] for x in samples],
                [x["e_y_ref_m"] for x in samples],
                label="Planning reference",
            )
    xs = [float(row["s_abs"]) for row in selected]
    ys = [float(row["e_y"]) for row in selected]
    ax.set(
        xlim=(min(xs) - 0.05, max(xs) + 0.05),
        ylim=(min(ys) - 0.1, max(ys) + 0.1),
        xlabel="Canonical progress [m]",
        ylabel="Lateral position [m]",
        title="Recorded independent plant states - Frenet replay",
    )
    (trail,) = ax.plot([], [], label="recorded plant truth", color="#007C88")
    (point,) = ax.plot([], [], "o", color="#d77338")
    clock = ax.text(0.02, 0.94, "", transform=ax.transAxes)

    def update(index):
        trail.set_data(xs[: index + 1], ys[: index + 1])
        point.set_data([xs[index]], [ys[index]])
        row = selected[index]
        clock.set_text("t=" + row["time"] + " s   vx=" + row["vx"] + " m/s")
        return trail, point, clock

    ax.legend(loc="lower right")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    animation = FuncAnimation(fig, update, frames=len(selected), interval=1000 / fps, blit=True)
    animation.save(output, writer=PillowWriter(fps=fps))
    plt.close(fig)
    result = {
        "input": "truth.csv",
        "first_time": float(selected[0]["time"]),
        "last_time": float(selected[-1]["time"]),
        "frames": len(selected),
        "fps": fps,
        "interpolation": "none; downsampled original plant rows",
        "view": "canonical Frenet, no invented world pose",
    }
    output.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory")
    p.add_argument("--output", required=True)
    p.add_argument("--fps", type=int, default=20)
    p.add_argument("--max-frames", type=int, default=1200)
    a = p.parse_args()
    print(json.dumps(replay(a.directory, a.output, fps=a.fps, max_frames=a.max_frames)))
