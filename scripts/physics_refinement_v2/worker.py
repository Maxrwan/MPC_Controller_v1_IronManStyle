"""Fresh SINGLE worker: model analysis, offline cache, or one gated racing case."""

import argparse
import hashlib
import json
import os
import platform
import resource
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter, process_time

from threading_study.config import ROOT, configure_accelerate


def check_guards(root):
    """Admit only the launcher's own guard; never ignore an unrelated owner."""
    own = root / "results/physics_refinement_v2/MEASURED_ACTIVE"
    owner = os.environ.get("APEX_PHYSICS_V2_GUARD_OWNER")
    for pattern in ("MEASURED_ACTIVE", "D3_ACTIVE"):
        for path in (root / "results").rglob(pattern):
            if (
                path == own
                and owner == str(os.getppid())
                and path.read_text() == f"owner_pid={owner}\n"
            ):
                continue
            raise ValueError("Conflicting measurement guard: " + str(path))


def write(path, value):
    import numpy as np

    def convert(v):
        if isinstance(v, np.ndarray):
            return v.tolist()
        if isinstance(v, np.generic):
            return v.item()
        raise TypeError(type(v).__name__)

    with Path(path).open("x") as stream:
        json.dump(value, stream, indent=2, default=convert, allow_nan=False)
        stream.write("\n")


def load():
    from apex.physics_v2.config import load_configuration
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    p, tire, data, key = load_configuration(ROOT / "configs/vehicles/physics_refinement_v2.json")
    folder = ROOT / "configs/planning/synthetic_grand_prix_v1"
    track, _, track_key = load_track(folder / "track_source.json")
    source = PlanningReference(folder, track, track_key)
    return p, tire, data, key, track, source


def analysis(folder, p, tire):
    import numpy as np
    from check_mpc_parity import ConstantCurvatureChart
    from scipy.integrate import solve_ivp
    from scipy.optimize import brentq, least_squares

    from apex.models.tire.config import RACING_TIRE_PHYSICS
    from apex.models.tire.grip import SmoothCombinedGripTire
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.physics_v2.symbolic import SymbolicBicycleV2
    from apex.physics_v2.tire import ReducedPacejkaCircle

    chart = ConstantCurvatureChart(0)
    old = DynamicBicycle(p, chart, tire_physics=RACING_TIRE_PHYSICS)
    new = DynamicBicycleV2(p, chart, tire_physics=tire)
    slices = []
    for alpha in np.linspace(-1, 1, 201):
        for q in (0, 0.5, 0.9):
            d = 9.81
            z = np.tan(alpha)
            c = 45
            fiala = (
                c * z - c * c / (3 * d) * abs(z) * z + c**3 / (27 * d * d) * z**3
                if abs(z) <= 3 * d / c
                else d * np.sign(z)
            )
            row = dict(
                alpha_rad=alpha,
                q=q,
                linear_N=c * alpha,
                legacy_tanh_N=SmoothCombinedGripTire(1)
                .evaluate_combined(alpha, c, d, d, q * d)
                .lateral_force,
                fiala_pure_N=fiala,
            )
            for shape in (1.0, 1.3, 1.6):
                row[f"pacejka_C{shape}_N"] = (
                    ReducedPacejkaCircle(1, shape)
                    .evaluate_combined(alpha, c, d, d, q * d)
                    .lateral_force
                )
            slices.append(row)
    write(folder / "tire_slices.json", slices)
    rotation = []
    for delta in (-0.35, -0.15, 0.0, 0.15, 0.35):
        for a in (-3.0, 0.0, 2.0):
            x = np.array([3, 0.12, 0.5, 0, 10, 0.0])
            u = np.array([delta, a])
            d = old.diagnostics(x, u)
            # Offline rotation-only legacy-tanh inverse. No production root solver.
            target = p.mass * a * d.fzf / (d.fzf + d.fzr)
            limit = d.mu * d.fzf

            def lateral(fx):
                cap = np.sqrt(limit**2 - fx**2)
                return cap * np.tanh(d.cf_eff * d.alpha_f / cap)

            fx = brentq(
                lambda v: v * np.cos(delta) - lateral(v) * np.sin(delta) - target,
                -limit * (1 - 1e-12),
                limit * (1 - 1e-12),
                xtol=1e-13,
            )
            fy = lateral(fx)
            front_y = fx * np.sin(delta) + fy * np.cos(delta)
            rotated = np.array(
                [
                    a + x[2] * x[1],
                    (front_y + d.fyr) / p.mass - x[2] * x[0],
                    (p.lf * front_y - p.lr * d.fyr) / p.yaw_inertia,
                ]
            )
            naive_x = d.fx_front * np.cos(delta) - d.fyf * np.sin(delta) + d.fx_rear
            rotation.append(
                dict(
                    delta_rad=delta,
                    a_cmd_mps2=a,
                    legacy_dx=old.derivative(x, u)[:3],
                    rotation_only_dx=rotated,
                    v2_dx=new.derivative(x, u)[:3],
                    naive_body_ax_error_mps2=naive_x / p.mass - a,
                    compensated_body_x_residual_N=fx * np.cos(delta) - fy * np.sin(delta) - target,
                )
            )
    write(folder / "rotation_ablation.json", rotation)
    rng = np.random.default_rng(20261204)
    transition = SymbolicBicycleV2(p, tire).rk4(0.1, 4)
    errors = []
    parity = []
    for _ in range(32):
        chart.curvature = k = rng.uniform(-0.4, 0.4)
        x = np.array(
            [
                rng.uniform(1.1, 5.5),
                rng.uniform(-0.1, 0.1),
                rng.uniform(-0.6, 0.6),
                rng.uniform(-0.1, 0.1),
                10.0,
                rng.uniform(-0.1, 0.1),
            ]
        )
        u = np.array([rng.uniform(-0.25, 0.25), rng.uniform(-1, 1)])
        exact = solve_ivp(
            lambda t, z: new.derivative(z, u), (0, 0.1), x, method="DOP853", rtol=1e-11, atol=1e-12
        ).y[:, -1]
        predicted = np.asarray(transition(x, u, k)[0]).ravel()
        numeric = x.copy()
        for _ in range(4):
            numeric = new.step(numeric, u, 0.025)
        parity.append(abs(predicted - numeric))
        errors.append(predicted - exact)
    errors = np.array(errors)
    scaled = np.linalg.norm(errors / [0.5, 0.5, 1, 0.1, 0.1, 0.1], axis=1)
    fidelity = dict(
        samples=32,
        seed=20261204,
        maximum_error_by_channel=np.max(abs(errors), axis=0),
        parity_max_by_channel=np.max(parity, axis=0),
        max_scaled=float(max(scaled)),
        rms_scaled=float(np.sqrt(np.mean(scaled**2))),
        pass_gate=bool(max(scaled) <= 0.02 and np.sqrt(np.mean(scaled**2)) <= 0.005),
    )
    write(folder / "fidelity.json", fidelity)
    if not fidelity["pass_gate"]:
        raise ValueError("Unchanged prediction integration fidelity gate failed")
    steady = []
    for vx in (1.0, 2.0, 4.0, 6.0):
        for curvature in (-0.1, 0.1):
            chart.curvature = curvature

            def trim(z):
                vy, delta = z
                r = np.hypot(vx, vy) * curvature
                x = np.array([vx, vy, r, -np.arctan2(vy, vx), 10, 0])
                u = np.array([delta, -r * vy])
                return x, u

            fit = least_squares(
                lambda z: new.derivative(*trim(z))[[1, 2]] / [1, 5],
                [0.0, p.wheelbase * curvature],
                bounds=([-0.5, -0.4], [0.5, 0.4]),
            )
            x, u = trim(fit.x)
            steady.append(
                dict(
                    vx_mps=vx,
                    curvature_1pm=curvature,
                    state=x,
                    control=u,
                    derivative=new.derivative(x, u),
                    residual_max=float(max(abs(fit.fun))),
                )
            )
    write(folder / "steady_cornering.json", steady)
    return dict(fidelity=fidelity, steady_cases=len(steady), rotation_cases=len(rotation))


def racing(args, folder, p, tire, track, source):
    from physics_refinement_v2.execution_plan import require_case_execution

    require_case_execution()
    import numpy as np
    import psutil
    from threadpoolctl import threadpool_info

    from apex.control.trajectory.planner import TrajectoryPlanner
    from apex.models.errors import ModelValidationError
    from apex.physics_v2.composition import compose
    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.physics_v2.reference import load_cache
    from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
    from physics_refinement_v2.execution_plan import common_initial_state

    reference = source
    if args.enriched:
        reference = load_cache(args.cache, source, p, tire)
        if not reference.payload["mathematical_gate_pass"]:
            raise ValueError("Reference enrichment prerequisite did not pass")
    plant_p = (
        replace(
            p,
            front_cornering_stiffness=p.front_cornering_stiffness * 1.1,
            rear_cornering_stiffness=p.rear_cornering_stiffness * 0.9,
        )
        if args.mismatch
        else p
    )
    controller, planner, tracker, plant = compose(
        p, tire, track, reference, plant_parameters=plant_p
    )
    observations = []
    journal = []

    class CheckedPlanner(TrajectoryPlanner):
        def prepare(self, *a, **kw):
            call_start = perf_counter()
            packet, event = super().prepare(*a, **kw)
            journal.append(event)
            observations.append(psutil.Process().num_threads())
            if packet is None or event.get("max_slack", 0) > 1e-5:
                raise ValueError("V2 planner/slack scientific stop: " + str(event.get("status")))
            event["native_preparation_s"] = event["planner_total_time"]
            event["planner_total_time"] = perf_counter() - call_start
            packet = replace(packet, total_computation_duration=event["planner_total_time"])
            return packet, event

    class CheckedPlant(DynamicBicycleV2):
        def diagnostics(self, state, control):
            d = super().diagnostics(state, control)
            g = track.sample(state[4] % track.length)
            if (
                not -g.right_width <= state[5] <= g.left_width
                or max(d.front_combined_utilization, d.rear_combined_utilization) > 1 + 1e-9
            ):
                raise ModelValidationError("V2 physical feasibility scientific stop")
            return d

    class RefuseFallback:
        def compute_control(self, *a, **kw):
            raise ValueError("V2 unexpected fallback scientific stop")

    planner = CheckedPlanner(controller, track)
    plant = CheckedPlant(plant_p, track, tire_physics=tire)
    sim = AsyncConfig(
        planner_dt=1 / args.hz,
        duration=args.duration,
        laps=1,
        latency_mode=args.mode,
        injected_delay=args.delay,
        codriver_delay=None if args.mode == "measured" else 0.0,
        disturbance_time=1.0 if args.disturbance else None,
        disturbance_ey=0.04,
        disturbance_heading=-0.02,
    )
    initial = common_initial_state(source, p)
    runner = AsyncRunner(plant, planner, tracker, track, sim)
    runner.fallback = RefuseFallback()
    result = runner.run(initial)
    write(folder / "preparation_journal.json", journal)
    write(folder / "raw.json", result)
    if not result["states"]:
        raise ValueError("No completed physical coverage")
    rows = result["states"]
    errors = []
    telemetry = []
    for row in rows:
        ref = reference.sample(row["s_abs"])
        errors.append(
            [
                row["e_y"] - ref["e_y_ref_m"],
                row["e_psi"] - ref["e_psi_ref_rad"],
                row["vx"] - ref["v_ref_mps"],
            ]
        )
        x = np.array([row[k] for k in ("vx", "vy", "r", "e_psi", "s_abs", "e_y")])
        u = np.array([row["delta"], row["a_cmd"]])
        d = plant.diagnostics(x, u)
        dx = plant.derivative(x, u)
        telemetry.append(
            dict(
                time=row["time"],
                **asdict(d),
                body_ax=dx[0] - x[2] * x[1],
                body_ay=dx[1] + x[2] * x[0],
                beta=np.arctan2(x[1], x[0]),
            )
        )
    write(folder / "physics_telemetry.json", telemetry)
    times = np.array([r["time"] for r in rows])
    weights = np.diff(np.r_[times, result["end_time"]])
    errors = np.array(errors)
    rms = np.sqrt(np.average(errors**2, axis=0, weights=weights))
    successful = [e for e in result["plans"] if e.get("success")]
    timing = {}
    for key, values in [
        ("preparation_s", [e["planner_total_time"] for e in result["plans"]]),
        ("tracker_s", [c["total_time"] for c in result["controls"]]),
    ]:
        timing[key] = (
            dict(
                median=float(np.median(values)),
                p95=float(np.quantile(values, 0.95)),
                max=float(max(values)),
            )
            if values
            else None
        )
    summary = dict(
        classification="RETAINED_UNREVIEWED",
        simulation=asdict(sim),
        nmpc=asdict(controller.config),
        reference="enriched" if args.enriched else "geometric",
        mismatch=args.mismatch,
        stop_reason=result["stop_reason"],
        failure=result["failure"],
        end_time_s=result["end_time"],
        lap_times=result["lap_times"],
        rms_ey_epsi_vx=rms,
        solver_successes=len(successful),
        solver_failures=sum(not e.get("success") for e in result["plans"]),
        iterations_mean=float(np.mean([e["iterations"] for e in successful])),
        max_slack_m=max(e.get("max_slack", 0) for e in successful),
        planner_misses=len(result["misses"]),
        codriver_misses=len(result["codriver_misses"]),
        fallback_events=len(result["fallbacks"]),
        min_reserve_s=min(r["reserve"] for r in result["reserves"]),
        max_utilization=max(max(r["front_utilization"], r["rear_utilization"]) for r in rows),
        max_abs_steering_rad=max(abs(r["delta"]) for r in rows),
        max_body_x_balance_residual_N=max(
            abs(r["longitudinal_balance_residual"]) for r in telemetry
        ),
        timing=timing,
        observed_process_threads=sorted(set(observations)),
        threadpools=threadpool_info(),
        physical_motion_during_latency=True,
        external_50Hz_qualification=False,
    )
    summary["pass_gate"] = (
        not summary["failure"]
        and summary["fallback_events"] == 0
        and summary["solver_failures"] == 0
    )
    write(folder / "summary.json", summary)
    if not summary["pass_gate"]:
        raise ValueError("Racing scientific stop; see retained raw and summary")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["analysis", "reference", "case"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--cache", type=Path, default=Path("results/physics_refinement_v2/reference/cache.json")
    )
    parser.add_argument("--duration", type=float, default=2.0)
    parser.add_argument("--hz", type=float, choices=[5.0, 10.0], default=5.0)
    parser.add_argument("--mode", choices=["zero", "injected", "measured"], default="zero")
    parser.add_argument("--delay", type=float, default=0.06)
    parser.add_argument("--enriched", action="store_true")
    parser.add_argument("--disturbance", action="store_true")
    parser.add_argument("--mismatch", action="store_true")
    args = parser.parse_args()
    if args.action == "case":
        from physics_refinement_v2.execution_plan import require_case_execution

        require_case_execution()
    native = configure_accelerate(1)
    import shutil

    if shutil.disk_usage(ROOT).free < 2**30:
        raise ValueError("1GiB disk floor")
    check_guards(ROOT)
    folder = args.output
    folder.mkdir(parents=True, exist_ok=False)
    start, cpu = perf_counter(), process_time()
    p, tire, data, key, track, source = load()
    write(
        folder / "provenance.json",
        dict(
            base="840df0c0d31173791c7f22ded70e2763ef8dcf34",
            source_sha256={
                str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
                for tree in ("src", "scripts/physics_refinement_v2")
                for f in (ROOT / tree).rglob("*.py")
            },
            configuration_identity=key,
            configuration=data,
            native=native,
            python=platform.python_version(),
            platform=platform.platform(),
            environment={k: os.environ.get(k) for k in ["VECLIB_MAXIMUM_THREADS"]},
        ),
    )
    try:
        if args.action == "analysis":
            summary = analysis(folder, p, tire)
        elif args.action == "reference":
            from apex.physics_v2.reference import preprocess

            ref = preprocess(source, p, tire)
            ref.save(folder / "cache.json")
            summary = {k: v for k, v in ref.payload.items() if k not in ("values", "s_m")}
        else:
            summary = racing(args, folder, p, tire, track, source)
        write(
            folder / "completed.json",
            dict(
                status="WORK_EVIDENCE_ONLY",
                summary=summary,
                wall_s=perf_counter() - start,
                cpu_s=process_time() - cpu,
                peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            ),
        )
        print(json.dumps(dict(output=str(folder), status="completed")), flush=True)
    except Exception as error:
        write(
            folder / "failure.json",
            dict(
                status="STOPPED_PRESERVED",
                error=str(error),
                wall_s=perf_counter() - start,
                cpu_s=process_time() - cpu,
            ),
        )
        raise


if __name__ == "__main__":
    main()
