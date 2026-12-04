"""Fresh real-controller worker; bootstrap the accepted source before numerical imports."""

import gzip
import importlib.metadata
import json
import os
import resource
import sys
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter, process_time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.sirl.config import LearningConfig, Protocol  # noqa: E402
from experiments.sirl.history import write  # noqa: E402
from experiments.sirl.source import bootstrap, sha  # noqa: E402


def parameter_composition(nominal, reduction, steering_rate):
    if reduction not in (0.0, 0.05, 0.10, 0.15):
        raise ValueError("Unapproved plant discrepancy")
    plant = replace(
        nominal, front_cornering_stiffness=(nominal.front_cornering_stiffness * (1 - reduction))
    )
    backup = replace(nominal, maximum_steering_rate=steering_rate)
    return plant, backup


def nominal_backup(runner, nominal):
    """Composition only: replace the stock plant-parameter-derived backup with nominal."""
    from apex.control.baseline import BaselineController

    runner.fallback = BaselineController(nominal, runner.track, dt=runner.config.tracker_dt)


def main(request_path):
    request = json.loads(Path(request_path).read_text())
    folder = Path(request_path).parent
    protocol = Protocol(**request["protocol"])
    resource.setrlimit(resource.RLIMIT_CPU, (protocol.trial_cpu_s, protocol.trial_cpu_s + 1))
    resource.setrlimit(
        resource.RLIMIT_FSIZE, (protocol.trial_output_bytes, protocol.trial_output_bytes)
    )
    if sha(Path(request["runtime"]) / "source.json") != request["runtime_manifest_sha256"]:
        raise ValueError("Runtime authority changed after admission")
    guard, native_control = bootstrap(request["runtime"])
    os.chdir(request["runtime"])
    import numpy as np
    import psutil
    from task007dcx.worker import frozen_config
    from threadpoolctl import threadpool_info

    from apex.config import load_vehicle_parameters
    from apex.control.mpc.controller import make_mpc
    from apex.control.trajectory.planner import TrajectoryPlanner
    from apex.control.trajectory.tracker import TrajectoryTracker
    from apex.models.tire.config import RACING_TIRE_PHYSICS
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track
    from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
    from apex.simulation.diagnostic_timing import DiagnosticTiming
    from experiments.sirl.basis import PeriodicBasis
    from experiments.sirl.config import SOURCE, TARGET
    from experiments.sirl.metrics import analyze
    from experiments.sirl.reference import build_reference, package_identity

    target_folder = Path(request["runtime"]) / TARGET
    track, _, track_identity = load_track(target_folder / "track_source.json")
    target = PlanningReference(target_folder, track, track_identity)
    basis = PeriodicBasis(track.length, LearningConfig(**request["learning"]))
    weights = basis.weights(request["weights_m"])
    commanded, admission = build_reference(
        target_folder, folder / "reference", target, track_identity, basis, weights
    )
    write(folder / "reference_admission.json", admission)
    nominal = load_vehicle_parameters("configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
    config = frozen_config()
    plant_parameters, backup_parameters = parameter_composition(
        nominal, request["reduction"], config.steering_rate
    )
    controller = make_mpc(
        nominal,
        track,
        config=config,
        speed_reference=commanded,
        racing_reference=commanded,
        solver_options={"ipopt.warm_start_init_point": "yes"},
        warm_start=True,
    )
    process, observations, segments = psutil.Process(), [], []

    class Planner(TrajectoryPlanner):
        def prepare(self, *args, **kwargs):
            observations.append(process.num_threads())
            result = super().prepare(*args, **kwargs)
            observations.append(process.num_threads())
            return result

    class Plant(DynamicBicycle):
        physical_time = 0.0

        def step(self, state, command, dt):
            result = super().step(state, command, dt)
            diagnostic = self.diagnostics(state, command)
            segments.append(
                dict(
                    start=self.physical_time,
                    end=self.physical_time + dt,
                    state_before=np.asarray(state).tolist(),
                    state_after=result.tolist(),
                    control=np.asarray(command).tolist(),
                    front_utilization=diagnostic.front_combined_utilization,
                    rear_utilization=diagnostic.rear_combined_utilization,
                    forces_N=[
                        diagnostic.fx_front,
                        diagnostic.fx_rear,
                        diagnostic.fyf,
                        diagnostic.fyr,
                    ],
                    loads_N=[diagnostic.fzf, diagnostic.fzr],
                )
            )
            self.physical_time += dt
            return result

    planner = Planner(controller, track)
    problem = controller.problem
    tracker = TrajectoryTracker(
        nominal, problem.lbx[problem.nx : problem.nx + 2], problem.ubx[problem.nx : problem.nx + 2]
    )
    plant = Plant(plant_parameters, track, tire_physics=RACING_TIRE_PHYSICS)
    full = request["kind"] == "full"
    simulation = AsyncConfig(
        duration=(protocol.full_duration_s if full else protocol.pilot_duration_s),
        laps=2,
        latency_mode="injected",
        codriver_delay=0.005,
    )
    timing = DiagnosticTiming("replay", (0.035, 0.055, 0.045, 0.025) * 500, (0.005,) * 20000)
    runner = AsyncRunner(plant, planner, tracker, track, simulation, timing=timing)
    nominal_backup(runner, backup_parameters)
    assert planner.controller.problem.model is problem.model
    assert planner.gain_builder.jacobian is not None
    assert problem.model.parameters == nominal == tracker.parameters
    assert (
        controller.fallback.parameters.front_cornering_stiffness
        == nominal.front_cornering_stiffness
    )
    assert runner.fallback.parameters == backup_parameters
    start = 1.0 if full else protocol.pilot_start_m
    initial_ref = target.sample(start)  # Always original target, independent of learned weights.
    initial = [
        initial_ref["v_ref_mps"],
        0.0,
        initial_ref["v_ref_mps"] * initial_ref["kappa_ref_1pm"],
        initial_ref["e_psi_ref_rad"],
        start,
        initial_ref["e_y_ref_m"],
    ]
    write(
        folder / "composition.json",
        dict(
            source=SOURCE,
            basis=basis.spec,
            basis_id=basis.id,
            basis_diagnostics=basis.diagnostics,
            target_sha256=package_identity(target_folder),
            controller_configuration=asdict(config),
            nominal_parameters=asdict(nominal),
            plant_parameters=asdict(plant_parameters),
            backup_parameters=asdict(backup_parameters),
            initial_state=initial,
            simulation=asdict(simulation),
            timing=asdict(timing),
            native_control=native_control,
            imported_scientific_source=guard.audit(),
            dependencies={
                name: importlib.metadata.version(name)
                for name in ("numpy", "scipy", "casadi", "pandas", "psutil", "threadpoolctl")
            },
        ),
    )
    wall, cpu = perf_counter(), process_time()
    raw = None
    try:
        raw = runner.run(initial)
        measured = dict(
            wall_s=perf_counter() - wall,
            cpu_s=process_time() - cpu,
            native_thread_counts=sorted(set(observations)),
            threadpools=threadpool_info(),
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            rss_after_run_bytes=process.memory_info().rss,
        )
        # Persist native evidence before deriving a scientific outcome.
        with gzip.open(folder / "native.json.gz", "wt") as stream:
            json.dump(
                dict(raw=raw, segments=segments),
                stream,
                allow_nan=False,
                default=lambda value: value.tolist(),
            )
        write(folder / "measurement.json", measured)
        report, spatial = analyze(raw, segments, target, commanded, basis, protocol, full)
        if spatial is not None:
            np.savez_compressed(folder / "spatial.npz", **spatial)
        if measured["native_thread_counts"] != [1] or any(
            p.get("num_threads", 1) != 1 for p in measured["threadpools"]
        ):
            report["reasons"].append("native_single_not_observed")
            report["eligible"] = False
        report.update(
            measurement=measured,
            throughput_sim_s_per_wall_s=(raw.get("end_time", 0) / measured["wall_s"]),
        )
        write(folder / "report.json", report)
    finally:
        write(folder / "post_source.json", guard.audit())
        if raw is None:
            with gzip.open(folder / "partial_segments.json.gz", "wt") as stream:
                json.dump(segments, stream, default=lambda value: value.tolist())


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as error:
        import traceback

        write(
            Path(sys.argv[1]).parent / "failure.json",
            dict(error=repr(error), traceback=traceback.format_exc()),
        )
        raise
