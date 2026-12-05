"""Only Primary's CACHE/P1/P2/P3/conditional P4, fresh bounded SINGLE processes."""

import argparse
import inspect
import os
import platform
import resource
import sys
from dataclasses import asdict
from time import perf_counter, process_time
from types import SimpleNamespace

from threading_study.config import ROOT, configure_accelerate, environment

from physics_refinement_v2.evidence import ExecutionEvidence, atomic_json, run_recorded
from physics_refinement_v2.gamma2_contract import ACTIONS, AGGREGATE_LIMIT, digest, require


def inputs():
    from apex.physics_v2.config import load_configuration
    from apex.physics_v2.reference import reference_state
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    p, tire, data, key = load_configuration(ROOT / "configs/vehicles/physics_refinement_v2.json")
    folder = ROOT / "configs/planning/task007b/gamma_2p000"
    track, _, identity = load_track(folder / "track_source.json")
    source = PlanningReference(folder, track, identity, feasibility_policy="advisory")
    initial, _ = reference_state(source, p, 0.0)
    return p, tire, data, key, track, source, initial


class _ReferenceObservation:
    """Gamma-2 cache-only location/phase evidence; never changes diagnostic values."""

    def __init__(self, folder, generation_points):
        self.folder, self.phase, self.s = folder, "generation", None
        self.failures = []
        self.coverage = {
            phase: dict(expected=count, started=0, completed=0)
            for phase, count in [
                ("generation", generation_points),
                ("enriched_defects", 2 * generation_points),
                ("geometric_defects", 2 * generation_points),
                ("post_return_feasibility", 2 * generation_points),
            ]
        }
        self.coverage["generation"]["admissible"] = 0
        self.persist()

    def persist(self):
        atomic_json(
            self.folder / "reference_coverage.json",
            dict(
                phase=self.phase,
                s_m=self.s,
                coverage=self.coverage,
                failures=self.failures,
                diagnostic_checkpoint_stride_locations=32,
            ),
        )

    def generation_start(self, s):
        self.phase, self.s = "generation", float(s)
        self.coverage["generation"]["started"] += 1
        self.persist()

    def generation_end(self, admissible):
        row = self.coverage["generation"]
        row["completed"] += 1
        row["admissible"] += bool(admissible)
        if row["admissible"] == row["expected"]:
            self.phase, self.s = "cache_construction", None

    def violation(self, details):
        self.failures.append({**details, "phase": self.phase, "s_m": self.s})
        self.persist()

    def failure(self, error, details=None):
        details = dict(details or {})
        details.update(error_type=type(error).__name__, reason=str(error))
        if (
            self.failures
            and self.failures[-1]["phase"] == self.phase
            and self.failures[-1]["s_m"] == self.s
        ):
            self.failures[-1].update(details)
            self.persist()
        else:
            self.violation(details)

    def locations(self, phase, progress):
        self.phase, self.s = phase, None
        row = self.coverage[phase]
        row["expected"] = len(progress)
        self.persist()
        for s in progress:
            self.s = float(s)
            row["started"] += 1
            if row["started"] % 32 == 1:
                self.persist()
            yield s  # Preserve the original scalar, order and diagnostic call count.
            row["completed"] += 1
        self.phase, self.s = phase + "_aggregation", None
        self.persist()

    def defects(self, original, reference, parameters, tire, progress, phase):
        try:
            return original(reference, parameters, tire, self.locations(phase, progress))
        except ValueError as error:
            self.failure(error)
            raise

    def summary(self):
        generation = self.coverage["generation"]
        return dict(
            location_coverage=self.coverage,
            unattempted_grid_locations_censored=generation["started"] < generation["expected"],
            unattempted_diagnostic_locations_censored=any(
                row["started"] < row["expected"]
                for phase, row in self.coverage.items()
                if phase != "generation"
            ),
            terminal_observation_phase=self.phase,
        )


def cache_attempt(folder, contract):
    require("CACHE", folder, worker=True)
    import numpy as np

    from apex.physics_v2 import reference as refmod

    p, tire, _, _, track, source, _ = inputs()
    log = []
    observation = _ReferenceObservation(folder, max(8, int(np.ceil(source.length / 0.1))))
    original = refmod.least_squares
    original_defects = refmod.defects

    def observed(fun, x0, **kwargs):
        candidate = inspect.getclosurevars(fun).nonlocals["candidate"]
        progress = float(inspect.getclosurevars(candidate).nonlocals["s"])
        observation.generation_start(progress)
        row = dict(s_m=progress, initial_guess=np.asarray(x0).tolist())
        log.append(row)

        def evaluated(z):
            try:
                return fun(z)
            except ValueError as error:
                x, u = candidate(z)
                row.update(
                    failure_type=type(error).__name__,
                    reason=str(error),
                    trial_state=x.tolist(),
                    trial_control=u.tolist(),
                )
                observation.failure(error, dict(row))
                raise

        try:
            answer = original(evaluated, x0, **kwargs)
            row.update(
                success=bool(answer.success),
                residual=answer.fun.tolist(),
                solution=answer.x.tolist(),
                message=str(answer.message),
            )
            admissible = bool(answer.success and max(abs(answer.fun)) <= 1e-7)
            if not admissible:
                observation.violation(
                    dict(kind="quasi_steady_root_criterion", root_result=dict(row))
                )
            observation.generation_end(admissible)
            return answer
        finally:
            atomic_json(folder / "location_attempts.json", log)

    refmod.least_squares = observed

    def observed_defects(reference, parameters, tire_config, progress):
        phase = "geometric_defects" if reference is source else "enriched_defects"
        return observation.defects(
            original_defects, reference, parameters, tire_config, progress, phase
        )

    refmod.defects = observed_defects
    try:
        enriched = refmod.preprocess(source, p, tire)
        enriched.save(folder / "cache.json")
        grid = np.asarray(enriched.payload["s_m"])
        dense = np.sort(np.r_[grid[:-1], (grid[:-1] + grid[1:]) / 2])
        plant = refmod.DynamicBicycleV2(p, track, tire_physics=tire)
        for s in observation.locations("post_return_feasibility", dense):
            try:
                x, u = refmod.reference_state(enriched, p, float(s))
                dx = plant.derivative(x, u)
                diag = plant.diagnostics(x, u)
                _, up = refmod.reference_state(enriched, p, float(s) + 1e-4)
                _, um = refmod.reference_state(enriched, p, float(s) - 1e-4)
                rate = abs((up[0] - um[0]) / (2e-4) * dx[4])
                if (
                    rate > 1
                    or max(diag.front_combined_utilization, diag.rear_combined_utilization)
                    > 1 + 1e-12
                ):
                    observation.violation(
                        dict(
                            kind="steering_rate_or_utilization_constraint",
                            steering_rate_radps=float(rate),
                            utilization=max(
                                diag.front_combined_utilization, diag.rear_combined_utilization
                            ),
                        )
                    )
            except ValueError as error:
                observation.failure(error)
        observation.phase, observation.s = "seam_consistency", None
        seam = dict(
            value=float(np.max(abs(enriched.spline(0) - enriched.spline(track.length)))),
            derivative=float(np.max(abs(enriched.spline(0, 1) - enriched.spline(track.length, 1)))),
        )
        geometric_defect = enriched.payload["geometric_diagnostics"]["normalized_rms"]
        passed = bool(
            enriched.payload["mathematical_gate_pass"]
            and geometric_defect > 0
            and not observation.failures
            and seam["value"] <= 1e-12
            and seam["derivative"] <= 1e-12
        )
        result = dict(
            pass_gate=passed,
            status="PASS" if passed else "NOT_RUN_INFEASIBLE",
            cache_sha256=digest(folder / "cache.json"),
            payload_sha256=enriched.payload["sha256"],
            diagnostics=enriched.payload["diagnostics"],
            geometric_diagnostics=enriched.payload["geometric_diagnostics"],
            defect_ratio=enriched.payload["defect_ratio"],
            seam=seam,
            infeasible_locations=observation.failures,
            attempted_locations=len(log),
            **observation.summary(),
        )
    except ValueError as error:
        observation.failure(error)
        result = dict(
            pass_gate=False,
            status="NOT_RUN_INFEASIBLE",
            error_type=type(error).__name__,
            error=str(error),
            infeasible_locations=observation.failures,
            attempted_locations=len(log),
            **observation.summary(),
            limitation=(
                "Unchanged generator fails fast; no retry or invented "
                "diagnostics for untested locations."
            ),
        )
    finally:
        refmod.least_squares = original
        refmod.defects = original_defects
        observation.persist()
    atomic_json(folder / "assessment.json", result)
    return result


def moving(action, folder, contract):
    require(action, folder, worker=True)
    import numpy as np
    import psutil
    from threadpoolctl import threadpool_info

    from apex.control.mpc.controller import make_mpc
    from apex.control.mpc.cost import CostScales
    from apex.control.mpc.problem import MPCConfig
    from apex.control.trajectory.tracker import TrajectoryTracker
    from apex.models.errors import ModelValidationError
    from apex.models.tire.config import RACING_TIRE_PHYSICS
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.models.vehicle.parameters import VehicleParameters
    from apex.physics_v2.composition import compose
    from apex.physics_v2.plant import DynamicBicycleV2
    from apex.physics_v2.reference import load_cache
    from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
    from apex.simulation.diagnostic_timing import DiagnosticTiming
    from physics_refinement_v2.gamma2_metrics import assess
    from physics_refinement_v2.scientific_planner import ScientificPlanner

    p, tire, _, _, track, source, initial = inputs()
    assert initial.tolist() == contract["common_initial"]["state"]
    reference = source
    if action == "P4":
        reference = load_cache(ROOT / contract["outputs"]["CACHE"] / "cache.json", source, p, tire)
    if action == "P1":
        # Historical manifest remains read-only. All mechanical values match V2;
        # the historical unknown vehicle-rate field stays unknown, while both
        # experiments use the same explicit 1 rad/s MPC/Tracker actuator policy.
        p = VehicleParameters(**contract["legacy_vehicle_parameters"])
        config = MPCConfig(
            horizon=8,
            dt=0.1,
            substeps=4,
            costs=CostScales(lateral=2),
            tire_physics=RACING_TIRE_PHYSICS,
            tracker_margin=0.08,
            racing_reference=True,
            progress_weight=0,
        )
        assert asdict(config) == contract["legacy_nmpc_configuration"]
        controller = make_mpc(
            p,
            track,
            config=config,
            speed_reference=reference,
            racing_reference=reference,
            solver_options={"ipopt.warm_start_init_point": "yes"},
            warm_start=True,
        )
        tracker = TrajectoryTracker(
            p,
            controller.problem.lbx[controller.problem.nx : controller.problem.nx + 2],
            controller.problem.ubx[controller.problem.nx : controller.problem.nx + 2],
        )
        plant_class, selected_tire = DynamicBicycle, RACING_TIRE_PHYSICS
    else:
        controller, _, tracker, _ = compose(p, tire, track, reference)
        plant_class, selected_tire = DynamicBicycleV2, tire
    for key, value in contract["legacy_nmpc_configuration"].items():
        if key != "tire_physics" and asdict(controller.config)[key] != value:
            raise ValueError("Unapproved controller configuration difference: " + key)
    if not np.array_equal(tracker.previous, contract["common_initial"]["previous_control"]):
        raise ValueError("Tracker does not start with the approved preceding command")

    class Checked(plant_class):
        def diagnostics(self, state, command):
            d = super().diagnostics(state, command)
            g = track.sample(state[4] % track.length)
            if (
                not -g.right_width <= state[5] <= g.left_width
                or max(d.front_combined_utilization, d.rear_combined_utilization) > 1 + 1e-9
            ):
                raise ModelValidationError("Gamma2 physical scientific stop")
            return d

    plant = Checked(p, track, tire_physics=selected_tire)
    evidence = ExecutionEvidence(
        folder,
        dict(
            case=action,
            contract=contract,
            initial_state=initial,
            configuration=asdict(controller.config),
            legacy_compatibility=(
                "reviewed optimizer admission and type/injection "
                "wrappers; legacy equations unchanged"
            )
            if action == "P1"
            else None,
        ),
    )

    class Planner(ScientificPlanner):
        def prepare(self, *args, **kwargs):
            self.observed_threads.append(psutil.Process().num_threads())
            packet, event = super().prepare(*args, **kwargs)
            if event["max_slack"] > 1e-6:
                raise ValueError("Gamma2 predicted slack exceeds1e-6m")
            return packet, event

    planner = Planner(controller, track, evidence)
    releases = []
    observer_wall = 0.0

    def capture(context):
        nonlocal observer_wall
        start = perf_counter()
        previous = tracker.previous.copy()
        evidence.append(
            "legacy_A_release_context", dict(context=asdict(context), tracker_previous=previous)
        )
        releases.append((context, previous))
        observer_wall += perf_counter() - start

    sim = AsyncConfig(
        planner_dt=0.1 if action in ["P1", "P2"] else 0.2,
        duration=80.0,
        laps=2,
        latency_mode="injected",
        codriver_delay=0.005,
        committed_prefix_prediction=False,
    )
    timing = DiagnosticTiming(
        "replay", tuple([0.035, 0.055, 0.045, 0.025][i % 4] for i in range(8001)), (0.005,) * 8001
    )
    runner = AsyncRunner(
        plant,
        planner,
        tracker,
        track,
        sim,
        timing=timing,
        release_observer=capture,
        strict_model_handoffs=True,
        stop_after_laps=True,
    )

    class RefuseFallback:
        def compute_control(self, *a, **k):
            raise ValueError("Gamma2 unexpected fallback")

    runner.fallback = RefuseFallback()

    def observe(kind, payload):
        evidence.append(kind, payload)
        if kind == "handoff" and payload["event"]["time"] > 0 and not payload["event"]["accepted"]:
            raise ValueError("Gamma2 rejected handoff: " + payload["event"]["reason"])

    # run_recorded installs evidence.append; retain its exact mechanics with a thin
    # observer object so rejections still stop after their complete event is synced.
    sink = SimpleNamespace(append=observe, folder=evidence.folder, finish=evidence.finish)
    raw = run_recorded(runner, initial, sink)
    atomic_json(folder / "preparation_journal.json", planner.journal)
    matches = []
    events = {p["plan_id"]: p for p in planner.journal}
    for context, previous in releases:
        try:
            buffer, local = context.forecast_inputs()
            local.previous = previous.copy()
            x, u = planner.predictor.predict(
                context.state, context.prefix.release_time, context.estimated_delay, buffer, local
            )
            event = events.get(context.plan_id)
            matches.append(
                event is not None
                and x.tolist() == event["predicted_state"]
                and u.tolist() == event["predicted_previous_control"]
            )
        except ValueError:
            matches.append(False)
    telemetry = []
    for row in raw["states"]:
        x = np.array([row[k] for k in ["vx", "vy", "r", "e_psi", "s_abs", "e_y"]])
        u = np.array([row["delta"], row["a_cmd"]])
        diag = plant.diagnostics(x, u)
        dx = plant.derivative(x, u)
        telemetry.append(
            dict(
                time=row["time"],
                **asdict(diag),
                body_ax=dx[0] - x[2] * x[1],
                body_ay=dx[1] + x[2] * x[0],
                beta=float(np.arctan2(x[1], x[0])),
                force_balance_x_N=getattr(
                    diag,
                    "longitudinal_balance_residual",
                    diag.fx_front + diag.fx_rear - p.mass * u[1],
                ),
                force_balance_y_mps2=(
                    dx[1]
                    + x[2] * x[0]
                    - getattr(diag, "total_body_y", diag.fyf + diag.fyr) / p.mass
                ),
            )
        )
    atomic_json(folder / "physics_telemetry.json", telemetry)
    case = dict(
        completion=dict(kind="laps", required_crossings=2),
        duration_limit_s=80.0,
        disturbance_time_s=None,
    )
    summary = assess(
        raw,
        planner.journal,
        reference,
        source,
        track,
        case,
        initial.tolist(),
        matches,
        planner.observed_threads,
    )
    summary.update(
        case_id=action,
        simulation=asdict(sim),
        timing=asdict(timing),
        configuration=asdict(controller.config),
        effective_vehicle_parameters=asdict(p),
        observed_process_threads=sorted(set(planner.observed_threads)),
        threadpools=threadpool_info(),
        release_capture_wall_s=observer_wall,
        evidence_write_wall_s=evidence.write_wall_s,
    )
    atomic_json(folder / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    from physics_refinement_v2.gamma2_contract import load_plan

    contract = load_plan()
    folder = ROOT / contract["outputs"][args.action]
    require(args.action, folder, worker=args.worker)
    if not args.worker:
        from physics_refinement_v2.run import preflight, supervise

        checked = preflight(aggregate_limit=AGGREGATE_LIMIT)
        if checked["free_bytes"] < contract["resource"]["dispatch_free_reservation_bytes"]:
            raise ValueError(
                (
                    "Insufficient free storage for outputs, temporary "
                    "files and final archive plus floor"
                )
            )
        folder.parent.mkdir(parents=True, exist_ok=True)
        guard = ROOT / "results/physics_refinement_v2/MEASURED_ACTIVE"
        with guard.open("x") as stream:
            stream.write(f"owner_pid={os.getpid()}\n")
        try:
            atomic_json(folder.with_name(args.action + ".preflight.json"), checked)
            result = supervise(
                [sys.executable, "-m", "physics_refinement_v2.gamma2", args.action, "--worker"],
                folder=folder,
                timeout=180 if args.action == "CACHE" else 600,
                cwd=ROOT,
                env={
                    **environment(1),
                    "PYTHONPATH": os.pathsep.join([str(ROOT / "scripts"), str(ROOT / "src")]),
                    "APEX_PHYSICS_V2_GUARD_OWNER": str(os.getpid()),
                },
                output_root=guard.parent,
                aggregate_limit=AGGREGATE_LIMIT,
                minimum_free_bytes=2**30,
            )
            raise SystemExit(result["returncode"] if result["reason"] == "worker_exit" else 124)
        finally:
            guard.unlink()
    native = configure_accelerate(1)
    from physics_refinement_v2.worker import check_guards

    check_guards(ROOT)
    folder.mkdir(exist_ok=False)
    wall, cpu = perf_counter(), process_time()
    atomic_json(
        folder / "provenance.json",
        dict(
            native=native,
            python=sys.version,
            platform=platform.platform(),
            source_sha256=contract["source_sha256"],
            common_initial=contract["common_initial"],
            parameters_interface=(
                "configs/performance/apex_performance_synthetic_v1.json#/profile/vehicle/parameters"
                if args.action == "P1"
                else "configs/vehicles/physics_refinement_v2.json"
            ),
        ),
    )
    try:
        result = (
            cache_attempt(folder, contract)
            if args.action == "CACHE"
            else moving(args.action, folder, contract)
        )
        atomic_json(
            folder / "completed.json",
            dict(
                summary=result,
                wall_s=perf_counter() - wall,
                cpu_s=process_time() - cpu,
                peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            ),
        )
        raise SystemExit(0 if result["pass_gate"] else 2)
    except SystemExit:
        raise
    except BaseException as error:
        atomic_json(
            folder / "failure.json",
            dict(
                error_type=type(error).__name__,
                error=str(error),
                wall_s=perf_counter() - wall,
                cpu_s=process_time() - cpu,
                peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            ),
        )
        raise


if __name__ == "__main__":
    main()
