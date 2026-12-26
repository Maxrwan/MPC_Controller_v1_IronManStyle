"""Regenerate and qualify experiment A before any closed-loop attempt."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

import casadi as ca
import numpy as np
import slipx
from scipy.optimize import brentq

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.control.mpc.cost import CostScales, TerminalSchedule
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.tracker import TVLQR
from apex.coordinates.frenet import frenet_to_global, project_pose
from apex.models.constants import STANDARD_GRAVITY
from apex.physics_v2.config import load_configuration
from apex.physics_v2.symbolic import SymbolicBicycleV2
from tools.apex_workbench.m1_lab.assets.independent_v2 import DynamicBicycleV2
from tools.apex_workbench.m1_lab.higher_fidelity.plant import FORCE_TOL_N, MODE_A, SlipXPlant, _stage

from .reference import compare_geometry, digest, dump, load_reference, regenerate

ROOT = Path(__file__).resolve().parents[5]
CONFIG = ROOT / "configs/planning/hf_w2/experiment_a.json"
HF = Path(__file__).resolve().parents[1]
FROZEN_WHEEL = HF.parent / "assets/apex_control-1.0.1-py3-none-any.whl"
ZERO = np.zeros(2)


def parameters(config, output):
    base, tire, _, _ = load_configuration(installed_assets() / profile.VEHICLE)
    approved = replace(base, **config["v2_parameters"])
    approved.validate_for_dynamic()

    shipped = Path(slipx.reference_car_path())
    expected = {
        name.removeprefix("examples/cars/reference_1_10/"): sha
        for sha, name in (line.split() for line in (HF / "upstream/reference.sha256").read_text().splitlines())
    }
    if {key: digest(shipped / key) for key in expected} != expected:
        raise ValueError("SlipX reference assets differ from HF-W1")
    folder = output / "slipx_reference"
    folder.mkdir()
    for name in expected:
        target = folder / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(shipped / name, target)
    tire_file = folder / "tyres/sponge_carpet.yaml"
    old = "  mu_y0: 1.10\n  mu_x0: 1.05"
    original = tire_file.read_text()
    if original.count(old) != 1 or config["slipx_nominal_friction"] != dict(mu_x0=1.05, mu_y0=1.05):
        raise ValueError("Unexpected SlipX substitution")
    tire_file.write_text(original.replace(old, "  mu_y0: 1.05\n  mu_x0: 1.05"))
    p = slipx.load_car(folder).params_for_tier(slipx.Tier.L2_DoubleTrack)
    reference = slipx.load_reference_car().params_for_tier(slipx.Tier.L2_DoubleTrack)
    common_v2 = [
        approved.mass, approved.yaw_inertia, approved.wheelbase, approved.lf, approved.lr, approved.cg_height,
        approved.maximum_steering_angle, approved.front_cornering_stiffness, approved.rear_cornering_stiffness,
    ]
    common_slipx = [
        p.mass, p.izz, p.lf + p.lr, p.lf, p.lr, p.h_cog, p.steer_max, p.c_alpha_f, p.c_alpha_r,
    ]
    friction = [getattr(block, axis) for block in (p.tyre_front, p.tyre_rear) for axis in ("mu_x0", "mu_y0")]
    if not np.allclose(common_v2, common_slipx, atol=1e-12, rtol=0) or friction != [1.05] * 4:
        raise ValueError("Resolved equivalent vehicle mismatch")
    if (p.layout, p.differential, p.track_front, p.track_rear) != (
        reference.layout, reference.differential, reference.track_front, reference.track_rear
    ):
        raise ValueError("SlipX physical layout changed")
    matching = dict(
        effective_vehicle=config["v2_parameters"],
        v2_static_axle_load_n=[p.mass * STANDARD_GRAVITY * distance / (p.lf + p.lr) for distance in (p.lr, p.lf)],
        slipx_static_wheel_load_n=p.mass * STANDARD_GRAVITY / 4,
        slipx_nominal_friction_axes=friction,
        slipx_drive_layout=p.layout.name,
        slipx_differential=p.differential.name,
        source_reference_sha256=expected,
        experimental_reference_sha256={key: digest(folder / key) for key in expected},
    )
    return approved, tire, p, matching


def qualify_frames(ref):
    length = ref.length
    positions = np.r_[np.linspace(0, length, 65, endpoint=False), length - 0.002, length, length + 0.002]
    rows = []
    for s in positions:
        sample = ref.sample(float(s))
        pose = frenet_to_global(ref.track, s, sample["e_y_ref_m"], sample["e_psi_ref_rad"])
        projected = project_pose(ref.track, pose, previous_s_abs=max(0.0, s - 0.003))
        rows.append([
            float(s), projected.s_abs, projected.e_y, projected.e_psi,
            abs(projected.s_abs - s),
            abs(projected.e_y - sample["e_y_ref_m"]),
            abs(projected.e_psi - sample["e_psi_ref_rad"]),
        ])
    errors = np.max(np.asarray(rows)[:, 4:], axis=0)
    return dict(
        pass_=bool(np.max(errors) <= 1e-6 and rows[-3][1] < rows[-2][1] < rows[-1][1]),
        max_error_s_y_psi=errors.tolist(), samples=rows,
    )


def qualify_initial(ref, parameters, tire, slip_parameters):
    first = ref.sample(0)
    v = first["v_ref_mps"]
    state = np.array([v, 0, v * first["kappa_ref_1pm"], first["e_psi_ref_rad"], 0.0, first["e_y_ref_m"]])
    a1 = DynamicBicycleV2(parameters, ref.track, tire_physics=tire).diagnostics(state, ZERO)
    # Reuse the audited reset to obtain the complete hidden state. Evaluate the
    # separately parameterized model with a zero-duration HF-W1 force probe.
    reset = SlipXPlant(ref.track, MODE_A)
    reset_truth = reset.reset(state)
    stock_model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, slip_parameters)
    u = slipx.DriveInput(0, 0)
    u.apex_force_mode = True
    diagnostics = slipx.StepDiagnostics()
    stock_model.step(reset._state.copy(), u, 0.0, diagnostics)
    a2 = _stage(diagnostics.apex_stages[0])
    traction = max(a1.front_combined_utilization, a1.rear_combined_utilization)
    valid = (a2["status"] == "ok" and abs(a2["body_fx"]) <= FORCE_TOL_N and
             abs(a1.fx_total) <= FORCE_TOL_N and traction <= 1 + 1e-12 and
             np.max(abs(state - np.array(reset_truth))) <= 1e-6)
    return dict(pass_=bool(valid), state=state.tolist(), held_control=ZERO.tolist(),
                a1_body_force_n=float(a1.fx_total), a1_max_utilization=float(traction), a2_probe=a2)


def rk_stability(z):
    return 1 + z * (1 + z * (0.5 + z * (1 / 6 + z / 24)))


def jacobian(function):
    x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), ca.SX.sym("k")
    result = function(x, u, k)
    value = result[0] if isinstance(result, tuple) else result
    return ca.Function("qualification_jacobian", [x, u, k], [ca.jacobian(value, x)])


def extrema(ref):
    slope_zero = ref.splines["v_ref_mps"].derivative().roots(extrapolate=False)
    points = np.unique(np.r_[ref.s, slope_zero[np.isfinite(slope_zero)]])
    speeds = ref.splines["v_ref_mps"](points)
    return float(points[speeds.argmin()]), float(points[speeds.argmax()])


def modal_rows(ref, problem, tvlqr, terminal):
    minimum_s, maximum_s = extrema(ref)
    points = np.unique(np.r_[np.linspace(0, ref.length, 65, endpoint=False), minimum_s, maximum_s])
    fx = jacobian(problem.model.derivative)
    nmpc_dx = jacobian(problem.transition)
    tracker_half = jacobian(problem.model.rk4(tvlqr.dt, 4))
    rows = []
    for s in points:
        v = ref.sample(s)["v_ref_mps"]
        k = ref.track.sample(s).curvature
        x = np.array([v, 0, 0, 0, s, 0])
        # With symmetric axle parameters and zero slip, the (vy,r) block is
        # triangular and its two diagonal entries are the decay modes.
        poles = np.diag(np.asarray(fx(x, ZERO, k)))[1:3]
        nmpc = np.diag(np.asarray(nmpc_dx(x, ZERO, k)))[1:3]
        tracker = np.diag(np.asarray(tvlqr.jacobian(x, ZERO, k)[0]))[1:3]
        half = np.diag(np.asarray(tracker_half(x, ZERO, k)))[1:3]
        analytic = rk_stability(poles * (profile.NODE_PERIOD / profile.SUBSTEPS)) ** profile.SUBSTEPS
        if not np.allclose(analytic, nmpc, rtol=1e-10, atol=1e-10) or not np.all(poles < 0):
            raise ValueError("Independent RK4 or low-slip linearization identity differs")
        rows.append(dict(s_m=s, speed_mps=v, continuous_per_s=poles.tolist(), nmpc=nmpc.tolist(),
                         nmpc_exact=np.exp(poles * profile.NODE_PERIOD).tolist(), tvlqr=tracker.tolist(),
                         tvlqr_half=half.tolist(), tvlqr_exact=np.exp(poles * tvlqr.dt).tolist()))
    for s in (0.0, minimum_s, maximum_s):
        k = ref.track.sample(s).curvature
        v = ref.sample(s)["v_ref_mps"]
        x = np.array([v, 0, 0, 0, s, 0])
        packet = SimpleNamespace(timestamps=[0], horizon_end_time=0.02, curvatures=[k],
                                 sample=lambda t: (x, ZERO, None), curvature=lambda t: k)
        _, gains = tvlqr.compute(packet)
        if not np.isfinite(gains).all() or not np.isfinite(terminal.matrix(v)).all():
            raise ValueError("Parameter-dependent design became nonfinite")
    return rows


def nonlinear_witness(ref, problem, state):
    k = ref.track.sample(0).curvature
    x = np.asarray(state)
    probe = np.array([x[0], 0, 0, 0, 0, 0])
    offset = np.array([0, 0, 1e-7, 0, 0, 0])
    plus = np.array(problem.transition(probe + offset, ZERO, k)[0]).ravel()
    minus = np.array(problem.transition(probe - offset, ZERO, k)[0]).ravel()
    refinements = {}
    for n in (4, 8, 16, 100):
        advance = problem.transition if n == 4 else problem.model.rk4(profile.NODE_PERIOD, n)
        end, stages = advance(x, ZERO, k)
        refinements[str(n)] = dict(endpoint=np.array(end).ravel().tolist(),
                                   peak_stage_abs_yaw_rate_radps=float(np.max(abs(np.array(stages)[2]))))
    return dict(perturbation_radps=1e-7, central_difference_yaw_multiplier=float((plus[2] - minus[2]) / 2e-7),
                initial_hold_100ms_by_substeps=refinements)


def evaluate(config, output):
    if digest(FROZEN_WHEEL) != config["frozen_wheel_sha256"]:
        raise ValueError("Frozen M1 wheel identity differs")
    reference = regenerate(ROOT, config, output / "reference")
    original = load_reference(ROOT / config["reference"]["historical"])
    p, tire, slip_parameters, matching = parameters(config, output)
    geometry = compare_geometry(reference, original, p.wheelbase)
    frames = qualify_frames(reference)
    initial = qualify_initial(reference, p, tire, slip_parameters)
    model = SymbolicBicycleV2(p, tire)
    controls = CostScales(lateral=2)
    problem = MPCProblem(p, MPCConfig(
        horizon=profile.HORIZON, dt=profile.NODE_PERIOD, substeps=profile.SUBSTEPS,
        tire_physics=tire, costs=controls, tracker_margin=0.08, racing_reference=True,
    ), prediction_model=model)
    tvlqr = TVLQR(model, reference.track, profile.TRACKER_PERIOD)
    terminal = TerminalSchedule(p, alpha_vy=controls.alpha_vy, alpha_r=controls.alpha_r)
    modal = modal_rows(reference, problem, tvlqr, terminal)
    nmpc_peak = max(max(abs(x) for x in row["nmpc"]) for row in modal)
    tracking_peak = max(max(abs(x) for x in row["tvlqr"]) for row in modal)
    tracking_error = max(max(abs(x - y) for x, y in zip(row["tvlqr"], row["tvlqr_exact"])) for row in modal)
    stability_boundary = brentq(lambda z: rk_stability(-z) - 1, 2.5, 3.0)
    speed_coefficient = (p.front_cornering_stiffness * p.lf**2 + p.rear_cornering_stiffness * p.lr**2) / p.yaw_inertia
    result = dict(
        git_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        wheel_sha256=digest(FROZEN_WHEEL), parameter_matching=matching,
        reference_sha256={path.name: digest(path) for path in (output / "reference").iterdir()},
        geometry=geometry, frames=frames, initial=initial, modes=modal,
        witness=nonlinear_witness(reference, problem, initial["state"]),
        nmpc_max_abs_decay_mode=nmpc_peak, nmpc_decay_gate=nmpc_peak <= 1 + 1e-8,
        tvlqr_max_abs_decay_mode=tracking_peak, tvlqr_decay_gate=tracking_peak <= 1 + 1e-8,
        tvlqr_max_abs_modal_error=tracking_error, tvlqr_damping_gate=tracking_error <= 0.05,
        nmpc_rk4_minimum_stable_yaw_probe_speed_mps=(
            speed_coefficient * profile.NODE_PERIOD / profile.SUBSTEPS / stability_boundary
        ),
        closed_loop_attempts=0,
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh qualification output directory")
    args = parser.parse_args()
    args.output.mkdir()
    config = json.loads(CONFIG.read_text())
    result = evaluate(config, args.output)
    dump(args.output / "qualification.json", result)
    qualified = (result["nmpc_decay_gate"] and result["tvlqr_decay_gate"] and result["tvlqr_damping_gate"]
                 and result["initial"]["pass_"] and result["frames"]["pass_"]
                 and result["geometry"]["maximum_delta_rad_at_approved_wheelbase"] <= 0.4
                 and result["geometry"]["maximum_delta_rate_rad_s_at_approved_wheelbase"] <= 1)
    dump(args.output / "attempt_ledger.json", dict(
        status="QUALIFICATION_REVIEW_REQUIRED" if qualified else "BLOCKED_BEFORE_CLOSED_LOOP",
        smoke_attempts=0, lap_attempts=0, closed_loop_worker_wall_seconds=0,
    ))
    return 0 if qualified else 2


if __name__ == "__main__":
    raise SystemExit(main())
