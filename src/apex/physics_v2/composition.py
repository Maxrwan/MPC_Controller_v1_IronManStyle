"""One explicit V2 pipeline; no changes to SIM-READY-V1 admission or releases."""

from apex.control.mpc.controller import MPCController
from apex.control.mpc.cost import CostScales
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.symbolic import SymbolicBicycleV2


def compose(parameters, tire, track, reference, *, plant_parameters=None):
    from apex.physics_v2.reference import EnrichedReference, binding

    if isinstance(reference, EnrichedReference):
        expected = binding(
            reference.source, parameters, tire, reference.payload["binding"]["configuration"]
        )
        if (
            reference.payload["binding"] != expected
            or not reference.payload["mathematical_gate_pass"]
        ):
            raise ValueError("Enriched reference is stale or failed its mathematical gate")
    config = MPCConfig(
        horizon=8,
        dt=0.1,
        substeps=4,
        tire_physics=tire,
        costs=CostScales(lateral=2),
        tracker_margin=0.08,
        racing_reference=True,
    )
    model = SymbolicBicycleV2(parameters, tire)
    problem = MPCProblem(parameters, config, prediction_model=model)
    solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes"})
    controller = MPCController(
        parameters,
        track,
        solver,
        problem,
        reference,
        racing_reference=reference,
    )
    tracker = TrajectoryTracker(
        parameters,
        problem.lbx[problem.nx : problem.nx + 2],
        problem.ubx[problem.nx : problem.nx + 2],
    )
    planner = TrajectoryPlanner(controller, track)
    plant = DynamicBicycleV2(plant_parameters or parameters, track, tire_physics=tire)
    return controller, planner, tracker, plant
