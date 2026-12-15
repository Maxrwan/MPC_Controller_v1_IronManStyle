"""Read-only ASAP failure reconstruction from the accepted one-use journals."""

import argparse
import hashlib
import json
from itertools import permutations
from pathlib import Path
from time import perf_counter

import numpy as np
from physics_refinement_v2.evidence import atomic_json
from task007d.forensics import packet_from_record

from apex.control.trajectory.tracker import LATERAL, TVLQR
from apex.physics_v2.plant import DynamicBicycleV2
from apex.state import STATE_NAMES
from experiments.a1_closure.qualification import configured_controller
from experiments.a1_closure.stitch import TOL, dense, dense_step
from experiments.a1_ct.linear import SCALE, gain_grid, riccati, transition, wrapped_error

KINEMATICS = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
TERMINAL = 23.102862472867827
PEAK_WINDOW_START = 4.1


def read(path):
    return json.loads(path.read_text())


def state(row):
    return np.array([row[k] for k in STATE_NAMES])


def inputs(row):
    return np.array([row["delta"], row["a_cmd"]])


def hash_files(root, case):
    result = {}
    for name in ("execution.jsonl", "raw.json", "configuration.json"):
        with (root / case / name).open("rb") as stream:
            result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def records(root, case, as_dense):
    raw = read(root / case / "raw.json")
    if as_dense is None:
        originals = raw["packets"]
        releases = []
    else:
        originals, releases = [], []
        with (root / case / "execution.jsonl").open() as journal:
            for line in journal:
                row = json.loads(line)
                if row["kind"] == "original_candidate":
                    originals.append(row["payload"])
                elif row["kind"] == "asap_release":
                    releases.append(row["payload"])
    packets = {p["plan_id"]: packet_from_record(p) for p in originals}
    active = {
        0: packets[0],
        **{
            row["plan_id"]: packets[row["plan_id"]].trim(row["time"])
            for row in raw["handoffs"]
            if row["accepted"]
        },
    }
    if as_dense is not None:
        active = {pid: as_dense(packets[pid]) for pid in active}
        packets = {pid: as_dense(p) for pid, p in packets.items()}
    states = raw["states"]
    if as_dense is not None:
        terminal = raw["terminal_state"]
        states = [
            *states,
            dict(
                zip(STATE_NAMES, terminal["state"]),
                time=terminal["time"],
                plan_id=raw["failure"]["active_plan_id"],
                **dict(zip(("delta", "a_cmd"), inputs(states[-1]))),
            ),
        ]
    return raw, states, packets, active, releases


def moments(plant, x, u, n, v):
    """Average marginal moment changes across every ordering of three factors."""
    values = {}
    for mask in range(8):
        mixed_u = [u[0] if mask & 2 else v[0], u[1] if mask & 4 else v[1]]
        d = plant.diagnostics(x if mask & 1 else n, mixed_u)
        values[mask] = d.yaw_moment / plant.parameters.yaw_inertia
    attribution = np.zeros(3)
    for order in permutations(range(3)):
        mask = 0
        for index in order:
            following = mask | (1 << index)
            attribution[index] += (values[following] - values[mask]) / 6
            mask = following
    return values[7] - values[0], attribution


def sample_rows(case, data, plant, model):
    raw, states, _, active, _ = data
    times = np.array([r["time"] for r in states])
    physical, tracking, mismatches = [], [], []
    for sample in raw["controls"]:
        idx = np.searchsorted(times, sample["time"] - TOL)
        row = states[idx]
        assert abs(row["time"] - sample["time"]) < TOL
        x = state(row)
        xref, uref, k = active[sample["plan_id"]].sample(sample["time"])
        err = wrapped_error(x, xref)
        y = -k * err[LATERAL]
        np.testing.assert_allclose(
            xref, [sample["reference_" + key] for key in STATE_NAMES], rtol=0, atol=2e-10
        )
        np.testing.assert_allclose(y.sum(), sample["delta_correction"], rtol=0, atol=2e-10)
        np.testing.assert_allclose(
            uref, [sample["nominal_delta"], sample["nominal_a_cmd"]], rtol=0, atol=2e-10
        )
        desired = uref[0] + y.sum()
        clip = float(np.clip(desired, -0.4, 0.4))
        expected = float(np.clip(clip, row["delta"] - 0.01, row["delta"] + 0.01))
        # Exact simultaneous application can occur in A's scheduler. The retained
        # actual plant row and previous command are reconciled separately here.
        if abs(expected - sample["requested_delta"]) > 2e-10:
            mismatches.append(sample["time"])
        if 19.5 <= x[4] <= TERMINAL + 0.07:
            tracking.append(
                dict(
                    t=sample["time"],
                    s=x[4],
                    plan=sample["plan_id"],
                    state=x,
                    nominal=xref,
                    error=err,
                    ff=uref,
                    gain=k,
                    contributions=y,
                    desired=desired,
                    clipped=clip,
                    requested=sample["requested_delta"],
                    applied=sample["delta"],
                    preceding_applied=row["delta"],
                    due=sample["application_time"],
                    rate_limited=abs(clip - sample["requested_delta"]) > 2e-10,
                    amplitude_limited=abs(desired - clip) > 2e-10,
                    application_clamp=abs(sample["requested_delta"] - sample["delta"]) > 2e-10,
                    desired_acceleration=uref[1] + sample["acceleration_correction"],
                    requested_acceleration=sample["requested_a_cmd"],
                    applied_acceleration=sample["a_cmd"],
                )
            )
    physical_columns = (
        "alpha_f",
        "alpha_r",
        "fyf",
        "fyr",
        "fx_front",
        "fx_rear",
        "front_body_y",
        "front_combined_utilization",
        "rear_combined_utilization",
        "yaw_moment",
        "curvature",
    )
    # Use the right-side packet/input at retained event times. Integrals below
    # separately evaluate the interval's held commands at its two boundaries.
    for row in states:
        x, u = state(row), inputs(row)
        if not 19.5 <= x[4] <= TERMINAL + 0.07:
            continue
        pkt = active[row["plan_id"]]
        t = row["time"]
        n, v, gain = pkt.sample(t)
        real = plant.diagnostics(x, u)
        nom = plant.diagnostics(n, v)
        curvature = pkt.curvature(t)
        mismatch, contributions = moments(plant, x, u, n, v)
        symbolic = np.asarray(model.derivative(n, v, curvature)).ravel()
        assert abs(symbolic[2] - nom.yaw_moment / plant.parameters.yaw_inertia) < 1e-10
        if "front_utilization" in row:
            np.testing.assert_allclose(
                [row["front_utilization"], row["rear_utilization"]],
                [real.front_combined_utilization, real.rear_combined_utilization],
                atol=1e-12,
                rtol=0,
            )
        physical.append(
            dict(
                t=t,
                s=x[4],
                state=x,
                nominal=n,
                error=wrapped_error(x, n),
                applied=u,
                ff=v,
                gain=gain,
                plan=row["plan_id"],
                preview_curvature=curvature,
                actual_forces={k: getattr(real, k) for k in physical_columns},
                nominal_forces={k: getattr(nom, k) for k in physical_columns},
                yaw_error_rate=mismatch,
                moment_rate_contributions=contributions,
            )
        )
    rating = dict(
        control_rows=len(raw["controls"]),
        mismatched_rate_reconstructions=mismatches,
        max_application_gap=max(
            abs(r["application_time"] - r["time"] - 0.005) for r in raw["controls"]
        ),
        case=case,
    )
    return tracking, physical, rating


def integral(data, active, plant, start, stop):
    include = [r for r in data if start - TOL <= r["t"] <= stop + TOL]
    acc = np.zeros(3)
    for a, b in zip(include, include[1:]):
        pkt = active[a["plan"]]
        n, _, _ = pkt.sample(b["t"])
        _, right = moments(plant, b["state"], a["applied"], n, a["ff"])
        acc += (b["t"] - a["t"]) * (a["moment_rate_contributions"] + right) / 2
    observed = include[-1]["error"][2] - include[0]["error"][2]
    return dict(
        t=[include[0]["t"], include[-1]["t"]],
        actual_error_change=observed,
        contributions=acc,
        quadrature_residual=observed - acc.sum(),
    )


def local_gains(builder, packets, rows):
    errors, spectra, applied_slice = {}, [], []
    for i in (26, 27, 28, 29, 30):
        packet = packets[i]
        times, a, b, _ = gain_grid(builder, packet)
        lateral_a = a[:, LATERAL][:, :, LATERAL]
        lateral_b = b[:, LATERAL, :1]
        _, gains, checks = riccati(lateral_a, lateral_b, builder.q, builder.r)
        np.testing.assert_allclose(times, packet.gain_times, atol=TOL, rtol=0)
        diff = float(np.max(np.abs(gains[:, 0] - packet.gains)))
        assert diff < 1e-10
        errors[i] = dict(max_gain_difference=diff, **checks)
        for row in rows:
            if row["plan"] != i or row["t"] < PEAK_WINDOW_START - TOL:
                continue
            j = np.searchsorted(times, row["t"] + TOL, side="right") - 1
            xmat, umat = lateral_a[j], lateral_b[j]
            closed = xmat - umat @ gains[j]
            spectra.append(float(max(abs(np.linalg.eigvals(closed)))))
            applied_slice.append((row["t"], closed))
    _, sig, _ = transition(
        [x[1] for x in sorted(applied_slice, key=lambda x: x[0])], SCALE[LATERAL]
    )
    return dict(
        packet_checks=errors,
        frozen_spectral_radius=[min(spectra), max(spectra)],
        nominal_ideal_transition_max_singular=float(sig[0]),
    )


def signs(values):
    return [r for i, r in enumerate(values) if i == 0 or r["plan"] != values[i - 1]["plan"]]


def at_time(rows, key):
    return min(rows, key=lambda r: abs(r["t"] - key))


def aligned(a, b):
    x, u = [r["s"] for r in a], np.array([r["error"] for r in a])
    s, v = [r["s"] for r in b], np.array([r["error"] for r in b])
    assert np.all(np.diff(x) > 0) and np.all(np.diff(s) > 0)
    grid = np.linspace(max(min(x), min(s)), TERMINAL, 181)
    ai = np.column_stack([np.interp(grid, x, c) for c in u.T])
    bi = np.column_stack([np.interp(grid, s, c) for c in v.T])
    return dict(
        progress_bounds=[grid[0], grid[-1]],
        a_peak=np.max(abs(ai), axis=0),
        asap_peak=np.max(abs(bi), axis=0),
        a_terminal=ai[-1],
        asap_terminal=bi[-1],
    )


def plot(root, ta, pa, tb, pb):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(3, 1, figsize=(9.5, 8), sharex=True, layout="constrained")
    for rows, label, color in ((pa, "A-JIT", "#328090"), (pb, "ASAP-JIT", "#b03a32")):
        s = [r["s"] for r in rows]
        e = np.array([r["error"] for r in rows])
        axes[0].plot(s, e[:, 2], label=label, color=color)
        axes[1].plot(s, e[:, 3], label=label, color=color)
        axes[2].plot(s, 100 * e[:, 5], label=label, color=color)
    for limit in (-1, 1):
        axes[0].axhline(limit, color="#6a6a6a", lw=1, linestyle=":")
    for ax, label in zip(
        axes, ("Yaw-rate error (rad/s)", "Heading error (rad)", "Lateral error (cm)")
    ):
        ax.set_ylabel(label)
        ax.grid(alpha=0.2)
        ax.axvline(TERMINAL, color="#555", lw=0.8, ls="--")
    axes[0].legend(loc="upper left")
    axes[-1].set_xlabel("Measured track progress (m)")
    fig.suptitle("Retained tracking error at equal progress")
    fig.savefig(root / "tracking.png", dpi=165)
    plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(9.5, 8), sharex=True, layout="constrained")
    t = [r["t"] for r in tb]
    for key, label, color, width in (
        ("ff", "Nominal steering", "#555555", 1.2),
        ("desired", "Desired", "#ac3c2a", 1.5),
        ("clipped", "Amplitude clipped", "#da945a", 1),
        ("requested", "Rate-limited request", "#286d88", 1),
    ):
        axes[0].plot(
            t,
            [r[key][0] if key == "ff" else r[key] for r in tb],
            label=label,
            color=color,
            lw=width,
        )
    axes[0].step(
        [r["t"] for r in pb],
        [r["applied"][0] for r in pb],
        where="post",
        label="Applied after 5 ms",
        color="#171c2b",
        lw=1.3,
    )
    y = np.array([r["contributions"] for r in tb])
    for i, name in enumerate(("Lateral", "Heading", "Lateral speed", "Yaw rate")):
        axes[1].plot(t, y[:, i], label=name)
    for label, color in (("front", "#da694b"), ("rear", "#307b8b")):
        for kind, ls in (("actual", "-"), ("nominal", "--")):
            axes[2].plot(
                [r["t"] for r in pb],
                [r[kind + "_forces"][f"{label}_combined_utilization"] for r in pb],
                label=f"{label.title()} {kind}",
                color=color,
                ls=ls,
            )
    axes[2].axhline(1, color="#555", lw=1, ls=":")
    for ax, label in zip(
        axes, ("Steering (rad)", "TVLQR contribution (rad)", "Combined tire utilization")
    ):
        ax.set_ylabel(label)
        ax.grid(alpha=0.2)
        ax.legend(loc="best", fontsize=8, ncols=2)
        for r in signs(tb)[1:]:
            ax.axvline(r["t"], color="#888", alpha=0.34, lw=0.8)
    axes[-1].set_xlabel("ASAP simulated time (s)")
    fig.suptitle("Steering authority, feedback and tire loading near the ASAP stop")
    fig.savefig(root / "authority.png", dpi=165)
    plt.close(fig)


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retained", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    c, track, _ = configured_controller("shared")
    model = c.problem.model
    plant = DynamicBicycleV2(c.parameters, track, tire_physics=model.tire_physics)
    step = dense_step(model, track)

    def as_dense(packet):
        return dense(packet, step, c.config.dt / c.config.substeps, c.parameters.maximum_speed)

    a = records(args.retained, "A-JIT", None)
    b = records(args.retained, "ASAP-JIT", as_dense)
    ta, pa, ad = sample_rows("A-JIT", a, plant, model)
    tb, pb, bd = sample_rows("ASAP-JIT", b, plant, model)
    np.testing.assert_allclose(pb[-1]["error"], b[0]["failure"]["observed"]["error"], atol=1e-10)
    assert b[0]["failure"]["observed"]["plan_id"] == 30 and pb[-1]["plan"] == 29
    corners = [r for r in b[-1] if r["plan_id"] in range(26, 32)]
    handoffs = []
    for r in b[0]["handoffs"]:
        t, p = r["time"], r["plan_id"]
        if p not in range(26, 30):
            continue
        old, new = b[2][p - 1], b[2][p]
        a0 = old.sample(t)[0]
        _, u, k = old.sample(t - 4 * TOL)
        n, v, gain = new.sample(t)
        old_derivative = np.asarray(model.derivative(a0, u, old.curvature(t - 4 * TOL))).ravel()
        new_derivative = np.asarray(model.derivative(n, v, new.curvature(t))).ravel()
        handoffs.append(
            dict(
                t=t,
                plan=p,
                state_jump=n - a0,
                input_jump=v - u,
                gain_jump=gain - k,
                derivative_jump=new_derivative - old_derivative,
                pending=r["pending_actuator"],
            )
        )
    focus = [r for r in tb if r["t"] >= 3.95 - TOL]
    summary = dict(
        identities={
            candidate: hash_files(args.retained, candidate) for candidate in ("A-JIT", "ASAP-JIT")
        },
        channel_order=KINEMATICS,
        feedback_order=("e_y", "e_psi", "vy", "r"),
        attribution_order=("dynamic state", "steering", "longitudinal command"),
        audit=[ad, bd],
        matched_progress=aligned(pa, pb),
        moments=[integral(pb, b[3], plant, 4.1, 4.32), integral(pb, b[3], plant, 4.32, 4.55)],
        gains=local_gains(TVLQR(model, track), b[2], tb),
        handoffs=handoffs,
        releases=corners,
        yaw_landmarks=[at_time(pb, t) for t in (3.95, 4.1, 4.17, 4.25, 4.32, 4.45, 4.55)],
        steering_landmarks=[at_time(tb, t) for t in (3.95, 4.1, 4.17, 4.25, 4.32, 4.45, 4.54)],
        rate_limited=[sum(r["rate_limited"] for r in focus), len(focus)],
        amplitude_limited=sum(r["amplitude_limited"] for r in focus),
        application_clamped=sum(r["application_clamp"] for r in focus),
        inertia=plant.parameters.yaw_inertia,
    )
    atomic_json(
        args.out / "window.json",
        dict(a_tracking=ta, a_physical=pa, asap_tracking=tb, asap_physical=pb),
    )
    plot(args.out, ta, pa, tb, pb)
    summary["internal_wall_s"] = perf_counter() - started
    atomic_json(args.out / "diagnosis.json", summary)
    print("Retained steering, tire forces, RK4 state and gain schedules reconciled.")


if __name__ == "__main__":
    main()
