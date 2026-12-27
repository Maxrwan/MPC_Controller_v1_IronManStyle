"""Optimizer-free HF-W3-R1 retained evidence and replay reader.

Run from the accepted APEX worktree with the pinned HF-W1 environment:
PYTHONPATH=. python docs/workbench_m1_lab/hf_w3_r1/analyze.py OUTPUT [--replay]
Replay writes to a fresh folder. Without --replay it reads the saved CSV.
"""
import argparse
import csv
import gzip
import json
from hashlib import sha256
from pathlib import Path
from time import monotonic
from math import cos, sin

import numpy as np
import slipx

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.physics_v2.config import load_configuration
from tools.apex_workbench.m1_lab.assets.independent_v2 import DynamicBicycleV2
from tools.apex_workbench.m1_lab.higher_fidelity.plant import _stage
from tools.apex_workbench.m1_lab.higher_fidelity.w3.plant import DiscreteSlipX
from tools.apex_workbench.m1_lab.higher_fidelity.w3.runner import source_inputs

EVIDENCE = Path("docs/workbench_m1_lab/hf_w3_experiment_c")
STOP = 302461482
FIRST_LATCH = 165000000
RK_WEIGHT = np.array([1, 2, 2, 1]) / 6
WHEELS = ("FL", "FR", "RL", "RR")
NAMES = ("C2 reproduction", "Open", "Shorter relaxation", "V2 on C2 inputs")


def read(name):
    with gzip.open(EVIDENCE / name, "rt") as stream:
        return [json.loads(line) for line in stream]


def of(rows, event):
    return [row for row in rows if row["event"] == event]


def states(rows):
    return {row["t"]: row for row in of(rows, "state") if row["t"] <= STOP}


def applied(rows):
    return {row["t"]: tuple(row["receipt"]["native_latched"][key] for key in ("delta", "a_cmd"))
            for row in of(rows, "application") if row["t"] < STOP}


def make_slipx(vehicle, ref, kind):
    plant = DiscreteSlipX(vehicle, ref.track, lambda *args, **kwargs: None)
    p = plant.parameters
    if kind == "Open":
        p.differential = slipx.Differential.Open
    if kind == "Shorter relaxation":
        p.tyre_front.relax_length = p.tyre_rear.relax_length = 0.015
    assert p.validate() is None
    plant.model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, p)
    return plant


def replay(out, c2, v2, vehicle, ref):
    grid = states(c2)
    times = sorted(grid)
    intervals = of(c2, "slipx_interval")
    latches = applied(c2)
    assert len(latches) == 14 and set(latches) <= set(times)
    assert [(s["start_ns"], s["end_ns"]) for s in intervals] == list(zip(times, times[1:]))
    start = monotonic()
    with (out / "replays.csv").open("x", newline="") as stream, (out / "probe_ledger.jsonl").open("x") as ledger:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("configuration", "t_ns", "vx", "vy", "r", "epsi", "progress", "ey", "delta", "a_cmd"))
        for kind in NAMES:
            begin = monotonic()
            ledger.write(json.dumps(dict(event="start", configuration=kind, max_end_ns=STOP)) + "\n")
            ledger.flush()
            x = np.array(grid[0]["x"])
            native = (0.0, 0.0)
            plant = None if kind == NAMES[-1] else make_slipx(vehicle, ref, kind)
            if plant:
                plant.reset(x)
            writer.writerow((kind, 0, *x, *native))
            for span in intervals:
                assert monotonic() - start < 119, "aggregate replay wall cap"
                left, right = span["start_ns"], span["end_ns"]
                if left in latches:
                    native = latches[left]
                    if plant:
                        plant.latch(native, left)
                assert native == tuple(span["command"])
                target = (right - left) / 1e9
                x = plant.step(x, native, target) if plant else v2.step(x, native, target)
                assert np.all(np.isfinite(x)) and x[0] >= 1
                writer.writerow((kind, right, *x, *native))
                stream.flush()
                if kind == NAMES[0]:
                    np.testing.assert_allclose(x, grid[right]["x"], rtol=0, atol=1e-9)
            ledger.write(json.dumps(dict(event="finish", configuration=kind, end_ns=right,
                                         worker_wall_s=monotonic() - begin)) + "\n")
            ledger.flush()


def forces(stage, p):
    delta = stage["steer"]
    c, s = np.array([cos(delta), cos(delta), 1, 1]), np.array([sin(delta), sin(delta), 0, 0])
    fx = stage["fx"] * c - stage["fy"] * s
    fy = stage["fx"] * s + stage["fy"] * c
    lat = np.array([p.lf * sum(fy[:2]), -p.lr * sum(fy[2:])])
    lng = -np.array([p.track_front, -p.track_front, p.track_rear, -p.track_rear]) * fx / 2
    return np.r_[lat, lng], np.array([sum(fx), sum(fy)])


def v2_forces(v2, x, u):
    d = v2.diagnostics(x, u)
    p = v2.parameters
    return np.array([p.lf * d.front_body_y, -p.lr * d.fyr]), np.array([d.fx_total, d.total_body_y])


def probe(plant, template, stage, u, alpha):
    trial = template.copy()
    trial.vel_body = slipx.Vec3(*stage["motion"][:2], 0)
    trial.rates = slipx.Vec3(0, 0, stage["motion"][2])
    trial.steer = stage["steer"]
    trial.alpha_lag = alpha
    diagnostics = slipx.StepDiagnostics()
    plant.model.step(trial, plant._input(u), 0.0, diagnostics)
    result = _stage(diagnostics.apex_stages[0])
    assert result["status"] == "ok"
    return result


def rk_stages(substep):
    stages = substep["stages"]
    assert [stage["fraction"] for stage in stages] == [0., 0.5, 0.5, 1., 1.]
    return stages[:4]


def verify_stages(c2, plant):
    p = plant.parameters
    grid = states(c2)
    accum = np.zeros(6)
    reconstructed = {}
    stage_sets = []
    closure = 0.0
    maximum = np.zeros(5)
    for span in of(c2, "slipx_interval"):
        yaw = grid[span["start_ns"]]["x"][2]
        for sub in span["substeps"]:
            components = []
            for stage in rk_stages(sub):
                parts, net = forces(stage, p)
                errors = abs(np.r_[net - [stage["body_fx"], stage["body_fy"]],
                                  sum(parts) - stage["yaw_moment"],
                                  sum(parts) / p.izz - stage["dr"],
                                  net[0] - span["requested_body_force_n"]])
                maximum = np.maximum(maximum, errors)
                components.append(parts)
            change = RK_WEIGHT @ np.array(components) * sub["duration_ns"] / 1e9 / p.izz
            accum += change
            yaw += sum(change)
            stage_sets.extend(rk_stages(sub))
        t = span["end_ns"]
        reconstructed[t] = accum.copy()
        closure = max(closure, abs(yaw - grid[t]["x"][2]))
    assert max(maximum[:4]) < 1e-11 and maximum[4] <= 1e-6
    assert closure < 1e-12
    return reconstructed, stage_sets, maximum.tolist(), closure


def tire_grid(stages, plant, v2):
    """Contact-scale comparison with shared load, lag/geometry angle and Fx demand."""
    p = plant.parameters
    all_grid = []
    summary = {}
    for axle, ids, tyre, model in (("front", (0, 1), p.tyre_front, v2.front_tire),
                                  ("rear", (2, 3), p.tyre_rear, v2.rear_tire)):
        nominal = p.mass * 9.80665 / 4
        mf = slipx.make_mf_lite(tyre, 22.5, nominal)
        def curve(alpha, load, fx):
            pure = slipx.mf_lite_fy(mf, alpha, load)
            combined = slipx.friction_ellipse(fx, pure, slipx.peak_longitudinal_force(mf, load),
                                             slipx.peak_lateral_force(mf, load))
            v2_fy = model.evaluate_combined(-alpha, 22.5, load, 2 * 9.81 / 4, fx).lateral_force
            return pure, combined.fy, v2_fy

        observed = [(s["alpha_lag"][i], s["fz"][i], s["fx"][i]) for s in stages for i in ids]
        at_observed = np.array([curve(*sample)[1:] for sample in observed])
        max_angle = max(abs(s[key][i]) for s in stages for i in ids for key in ("alpha", "alpha_lag"))
        loads = np.array(observed)[:, 1]
        ratios = sorted({0., min(abs(s[2]) / s[1] for s in observed), max(abs(s[2]) / s[1] for s in observed)})
        for fz in (min(loads), nominal, max(loads)):
            for q in ratios:
                for alpha in np.linspace(-max_angle, max_angle, 161):
                    all_grid.append((axle, float(alpha), float(fz), float(q*fz), *curve(alpha, fz, q*fz)))
        eps = 1e-7
        v2_static = 2 * 9.81 / 4
        summary[axle] = dict(angle_limit_rad=max_angle, loads_n=[min(loads), max(loads)],
                             max_contact_fx_fraction=ratios[-1],
                             axle_slopes_n_rad=[
                                 (model.evaluate_combined(eps, 22.5, v2_static, v2_static, 0).lateral_force
                                  - model.evaluate_combined(-eps, 22.5, v2_static, v2_static, 0).lateral_force) / eps,
                                 -2 * (slipx.mf_lite_fy(mf, eps, nominal)
                                       - slipx.mf_lite_fy(mf, -eps, nominal)) / (2 * eps)],
                             sampled_contact_fy_rms_delta_n=float(np.sqrt(np.mean(np.diff(at_observed)**2))),
                             sampled_contact_fy_max_delta_n=float(np.max(abs(np.diff(at_observed)))),
                             matched_static_zero_fx_at_limit_n=list(curve(max_angle, nominal, 0)[1:]))
    return all_grid, summary


def analyze(out, c1, c2, v2, vehicle, ref):
    grid1, grid2 = states(c1), states(c2)
    assert sorted(grid1) == sorted(grid2)
    times = sorted(grid2)
    assert grid1[0]["x"] == grid2[0]["x"]
    plant = make_slipx(vehicle, ref, NAMES[0])
    plant.reset(grid2[0]["x"])
    opened = make_slipx(vehicle, ref, "Open")
    template = plant._state
    cumulative, stages, errors, closure = verify_stages(c2, plant)
    tire_points, tire_summary = tire_grid(stages, plant, v2)
    with (out / "tire_grid.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("axle", "alpha_slipx_rad", "fz_n", "fx_demand_n", "mf_pure_fy_n",
                         "mf_combined_fy_n", "v2_combined_fy_n"))
        writer.writerows(tire_points)

    impulses = np.zeros((2, 4))
    max_probe_error = 0.
    max_speed_lock_error = 0.
    instantaneous = []
    samples = []
    for interval in of(c2, "slipx_interval"):
        u = interval["command"]
        phase = int(interval["start_ns"] >= FIRST_LATCH)
        for sub in interval["substeps"]:
            for weight, stage in zip(RK_WEIGHT, rk_stages(sub), strict=True):
                t = sub["start_ns"] + sub["duration_ns"] * stage["fraction"]
                parts, net = forces(stage, plant.parameters)
                # Only the first three canonical components enter V2's body-force law.
                x = [*stage["motion"], *grid2[interval["start_ns"]]["x"][3:]]
                v2_lat, v2_net = v2_forces(v2, x, u)
                original = probe(plant, template, stage, u, stage["alpha_lag"])
                open_diff = probe(opened, template, stage, u, stage["alpha_lag"])
                no_lag = probe(plant, template, stage, u, stage["alpha"])
                max_probe_error = max(max_probe_error, abs(original["yaw_moment"] - stage["yaw_moment"]))
                wheel_speed = np.array(stage["vx_wheel"]) * (1 + np.array(stage["kappa"])) / plant.parameters.wheel_radius
                max_speed_lock_error = max(max_speed_lock_error, abs(wheel_speed[0] - wheel_speed[1]),
                                           abs(wheel_speed[2] - wheel_speed[3]))
                impulses[phase] += weight * sub["duration_ns"] / 1e9 * np.array([
                    sum(parts[2:]) / vehicle.yaw_inertia,
                    (sum(parts[:2]) - sum(v2_lat)) / vehicle.yaw_inertia,
                    open_diff["dr"] - original["dr"],
                    no_lag["dr"] - original["dr"],
                ])
                instantaneous.append((t, *stage["alpha"], *stage["alpha_lag"]))
                samples.append((t, *parts, *net, *v2_lat, *v2_net, *stage["fx"], *stage["fy"],
                                *stage["fz"], *stage["kappa"], *stage["vx_wheel"]))
    assert max_probe_error < 1e-12
    c1_integral = np.zeros((2, 2))
    c1_change = np.zeros(2)
    c1_native = applied(c1)
    for left, right in zip(times, times[1:]):
        u = c1_native.get(left, grid1[left]["u"])
        lhs, _ = v2_forces(v2, grid1[left]["x"], u)
        rhs, _ = v2_forces(v2, grid1[right]["x"], u)
        phase = int(left >= FIRST_LATCH)
        c1_integral[phase] += (lhs + rhs) * (right - left) / 2e9 / vehicle.yaw_inertia
        c1_change[phase] += grid1[right]["x"][2] - grid1[left]["x"][2]
    c1_aligned = [v2_forces(v2, grid1[t]["x"], grid1[t]["u"]) for t in times]
    for t, (lat, net) in zip(times, c1_aligned, strict=True):
        grip = grid1[t]["grip"]
        d = v2.diagnostics(grid1[t]["x"], grid1[t]["u"])
        np.testing.assert_allclose([d.fyf, d.fyr, d.fx_front, d.fx_rear],
                                  [grip[key] for key in ("front_fy_n", "rear_fy_n", "front_fx_n", "rear_fx_n")],
                                  atol=1e-12, rtol=0)
    first_three1, first_three2 = of(c1, "prepared")[:3], of(c2, "prepared")[:3]
    for a, b in zip(first_three1, first_three2, strict=True):
        assert all(a[key] == b[key] for key in ("plan", "seed", "states", "controls"))
    release = of(c2, "release")[1]
    anchor = release["anchor"]
    assert anchor == first_three2[1]["states"][0]
    newest = grid2[300000000]["x"][2]
    terminal2, terminal1 = grid2[STOP]["x"][2], grid1[STOP]["x"][2]
    native1, native2 = applied(c1), applied(c2)
    assert native1.keys() == native2.keys()
    spans = np.array(samples)
    slips = np.array(instantaneous)
    np.testing.assert_array_equal(spans[:, 0], slips[:, 0])
    trace, saved_inputs = {}, {}
    with (out / "replays.csv").open() as stream:
        for row in csv.DictReader(stream):
            trace.setdefault(row["configuration"], []).append([float(row[k]) for k in ("t_ns", "vx", "vy", "r", "epsi", "progress", "ey")])
            saved_inputs.setdefault(row["configuration"], []).append([float(row["delta"]), float(row["a_cmd"])])
    expected_inputs = [grid2[0]["u"], *[span["command"] for span in of(c2, "slipx_interval")]]
    for name in NAMES:
        np.testing.assert_array_equal(saved_inputs[name], expected_inputs)
        np.testing.assert_array_equal(np.array(trace[name])[:, 0], times)
    np.testing.assert_allclose(np.array(trace[NAMES[0]])[:, 1:], [grid2[t]["x"] for t in times], atol=1e-9, rtol=0)
    terminal_replay_yaw = {name: data[-1][3] for name, data in trace.items()}
    baseline_yaw = terminal_replay_yaw[NAMES[0]]
    common_input_gap = terminal_replay_yaw[NAMES[-1]] - baseline_yaw
    fraction_recovered = {
        name: (terminal_replay_yaw[name] - baseline_yaw) / common_input_gap for name in NAMES[1:3]
    }
    report = dict(
        terminal_common_input_yaw_gap_radps=common_input_gap,
        terminal_common_input_gap_fraction_recovered=fraction_recovered,
        saturated_wheel_stage_count=sum(sum(stage["saturated"]) for stage in stages),
        retained_sha256={p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(EVIDENCE.glob("*.gz"))},
        c2_rk_stages=len(spans), common_times=len(times),
        max_force_moment_rate_errors=errors, max_rk4_yaw_closure_radps=closure,
        matched_probe_max_moment_error_nm=max_probe_error, wheel_lock_error_radps=max_speed_lock_error,
        max_wheel_kinematic_error_mps=float(np.max(abs(
            spans[:, 29:33] - (np.array([s["motion"] for s in stages])[:, :1]
                               - np.array([s["motion"] for s in stages])[:, 2:3] *
                               np.array([.12, -.12, .12, -.12]))))),
        stage_sample_columns=["t_ns", "front_xFy_nm", "rear_xFy_nm",
                              *[f"{w}_minus_yFx_nm" for w in WHEELS], "body_fx_n", "body_fy_n",
                              "v2_front_xFy_nm", "v2_rear_xFy_nm", "v2_body_fx_n", "v2_body_fy_n",
                              *[f"{w}_{key}" for key in ("fx_n", "fy_n", "fz_n", "kappa", "vx_mps") for w in WHEELS]],
        initial=[grid1[0]["x"], of(c2, "slipx_initial")[0]["alpha_lag"],
                 of(c2, "slipx_initial")[0]["omega_w"]],
        retained_moments=dict(reset=spans[0].tolist(), terminal_rk_k4=spans[-1].tolist(),
                              c1_reset=[*c1_aligned[0][0], *c1_aligned[0][1]],
                              c1_terminal=[*c1_aligned[-1][0], *c1_aligned[-1][1]]),
        impulse_names=["C2 width term", "C2 lateral minus V2 lateral at C2 state",
                       "Open minus original at C2 state", "equilibrium lag minus original at C2 state"],
        impulse_phase_radps=impulses.tolist(),
        c1_trapezoidal_yaw_contributions_radps=c1_integral.tolist(),
        c1_trapezoidal_yaw_closure_radps=(c1_integral.sum(axis=1)-c1_change).tolist(),
        c2_rk_yaw_contributions_radps=[cumulative[FIRST_LATCH].tolist(),
                                      (cumulative[STOP] - cumulative[FIRST_LATCH]).tolist()],
        wheel_fz_range_n=[float(spans[:, 21:25].min()), float(spans[:, 21:25].max())],
        wheel_kappa_range=[float(spans[:, 25:29].min()), float(spans[:, 25:29].max())],
        max_abs_alpha_lag_gap_rad=float(np.max(abs(slips[:, 1:5] - slips[:, 5:9]))),
        max_abs_alpha_lag_gap_after_first_latch_rad=float(np.max(abs(
            (slips[:, 1:5] - slips[:, 5:9])[slips[:, 0] >= FIRST_LATCH]))),
        applied_max_abs_c2_minus_c1=np.max(abs(np.array(list(native2.values())) - list(native1.values())), axis=0).tolist(),
        first_latch_ns=FIRST_LATCH, plan_2_release=release,
        plan_2_residual_decomposition_radps=[terminal1-anchor[2], terminal2-terminal1, newest-terminal2],
        plan_2_residual_radps=newest-anchor[2],
        replay_full_state_at_5ms_stitch1_and_stitch2={name: [
            data[times.index(t)][1:] for t in (5000000, 159461482, STOP)] for name, data in trace.items()},
        replay_max_yaw_gap_to_c2_radps={name: float(np.max(abs(np.array(data)[:, 3] - np.array(trace[NAMES[0]])[:, 3])))
                                       for name, data in trace.items()},
        tire_comparison=tire_summary)
    (out / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    render(out, times, grid1, grid2, spans, c1_aligned, trace, anchor[2])


def render(out, times, grid1, grid2, spans, aligned, trace, anchor):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = np.array(times) / 1e6
    ts = spans[:, 0] / 1e6
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True, layout="constrained")
    yaw, moments, wheels, lateral = axes.flat
    yaw.plot(t, [grid1[x]["x"][2] for x in times], label="C1 retained", color="tab:blue")
    yaw.plot(t, [grid2[x]["x"][2] for x in times], label="C2 retained", color="black")
    for name, color in zip(NAMES[1:3], ("tab:green", "tab:purple"), strict=True):
        data = np.array(trace[name])
        yaw.plot(data[:, 0] / 1e6, data[:, 3], "--", color=color, label=name + " replay")
    yaw.scatter([t[-1]], [anchor], marker="x", color="tab:red", label="Plan 2 first node")
    yaw.set_ylabel("Yaw rate [rad/s]")
    lat_c1 = np.array([item[0] for item in aligned])
    for j, side in enumerate(("Front", "Rear")):
        color = ("tab:blue", "tab:orange")[j]
        moments.plot(t, lat_c1[:, j], "--", color=color, label=f"{side} lateral C1")
        moments.plot(ts, spans[:, 1+j], color=color, label=f"{side} lateral C2")
        lateral.plot(t, lat_c1[:, j] / (0.15 * (-1)**j), "--", color=color, label=f"{side} C1")
        lateral.plot(ts, spans[:, 1+j] / (0.15 * (-1)**j), color=color, label=f"{side} C2")
    moments.plot(ts, spans[:, 3:7].sum(axis=1), color="tab:red", label="C2 −ΣyFx")
    moments.plot(ts, spans[:, 1:7].sum(axis=1), color="black", lw=0.9, label="C2 total")
    moments.set_ylabel("Yaw moment about CG [N m]")
    for i, wheel in enumerate(WHEELS):
        wheels.plot(ts, spans[:, 13+i], label=wheel, lw=1, ls=("--" if i >= 2 else "-"))
    wheels.set_ylabel("C2 wheel-frame longitudinal force [N]")
    lateral.set_ylabel("Body-frame lateral axle force [N]")
    for ax in axes.flat:
        ax.axvline(159.461482, color="0.65", lw=1)
        ax.axvline(165, color="0.65", lw=1, ls=":")
        ax.grid(alpha=0.22)
        ax.legend(fontsize=8, ncol=2)
    for ax in axes[1]:
        ax.set_xlabel("Time since reset [ms]")
    fig.suptitle("Experiment C through the second stitch")
    fig.savefig(out / "yaw_diagnosis.png", dpi=165)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    vehicle, tire, _, _ = load_configuration(installed_assets() / profile.VEHICLE)
    reference = source_inputs()
    v2 = DynamicBicycleV2(vehicle, reference.track, tire_physics=tire)
    c1, c2 = read("1_C1_3s.jsonl.gz"), read("2_C2_3s.jsonl.gz")
    if args.replay:
        args.output.mkdir(parents=True, exist_ok=True)
        replay(args.output, c2, v2, vehicle, reference)
    analyze(args.output, c1, c2, v2, vehicle, reference)


if __name__ == "__main__":
    main()
