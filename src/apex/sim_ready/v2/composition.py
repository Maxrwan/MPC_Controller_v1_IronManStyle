"""Compose original W1 scientific classes with the pinned Levine provider."""

import json
from dataclasses import asdict
from pathlib import Path

from apex.preintegration.profile import (
    MANIFEST,
    Components,
    canonical,
    imported_identities,
    match,
    sha,
)
from apex.sim_ready.reference import load_levine


def compose_selected(root, reference, *, admission, solver_factory=None):
    from .runtime import require_admission

    require_admission(root, admission)
    from apex.config import load_vehicle_parameters
    from apex.control.mpc.controller import MPCController
    from apex.control.mpc.cost import CostScales
    from apex.control.mpc.problem import MPCConfig, MPCProblem
    from apex.control.trajectory.packet import TrajectoryBuffer
    from apex.control.trajectory.planner import TrajectoryPlanner
    from apex.control.trajectory.prediction import RollingDelay, UrgentReplan
    from apex.control.trajectory.tracker import TrackerConfig, TrajectoryTracker
    from apex.models.tire.config import RACING_TIRE_PHYSICS
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.optimization.solvers.ipopt import DEFAULT_OPTIONS, IpoptSolver

    root = Path(root)
    profile = json.loads((root / MANIFEST).read_text())["profile"]
    parameters = load_vehicle_parameters(root / profile["vehicle"]["file"]["path"])
    track, _ = load_levine(root)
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
    options = {**DEFAULT_OPTIONS, "ipopt.warm_start_init_point": "yes"}
    match(asdict(config), profile["nmpc"]["configuration"])
    match(options, profile["nmpc"]["solver"]["explicit_effective_options"])
    match(asdict(TrackerConfig()), profile["tracker"]["configuration"])
    problem = MPCProblem(parameters, config)
    solver = (solver_factory or (lambda pb, opts: IpoptSolver(pb, opts)))(problem, options)
    controller = MPCController(
        parameters, track, solver, problem, reference, warm_start=True, racing_reference=reference
    )
    tracker = TrajectoryTracker(
        parameters,
        problem.lbx[problem.nx : problem.nx + 2],
        problem.ubx[problem.nx : problem.nx + 2],
    )
    match(tracker.lower.tolist(), profile["tracker"]["control_lower"])
    match(tracker.upper.tolist(), profile["tracker"]["control_upper"])
    validator = DynamicBicycle(parameters, track, tire_physics=RACING_TIRE_PHYSICS).diagnostics
    snapshot = {
        "mpc": asdict(config),
        "solver": options,
        "tracker": asdict(tracker.config),
        "vehicle": asdict(parameters),
        "architecture": "A",
        "warm_start": True,
        "reference": reference.manifest,
        "reference_scope": "OFFLINE_UNAPPROVED",
        "integration": "SIM_READY_V2",
        "scientific_profile": {
            "path": MANIFEST,
            "sha256": sha(root / MANIFEST),
            "vehicle_path": profile["vehicle"]["file"]["path"],
            "vehicle_sha256": sha(root / profile["vehicle"]["file"]["path"]),
            "optimizer_admission": "initial-progress-restoration/1",
        },
        "prediction_feedback_grid": "genuine 100 Hz external feedback and application",
    }
    imported_identities(root, admission.environment)
    return Components(
        controller,
        TrajectoryPlanner(controller, track),
        tracker,
        TrajectoryBuffer(),
        RollingDelay(),
        UrgentReplan(),
        track,
        validator,
        parameters,
        canonical(snapshot),
    )
