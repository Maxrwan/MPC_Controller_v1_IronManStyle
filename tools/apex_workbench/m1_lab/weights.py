"""Weights for isolated laboratory sessions. The frozen composer stays intact."""

from dataclasses import asdict, replace
from hashlib import sha256

from apex.control.baseline.lqr import DesignScales
from apex.control.m1 import profile
from apex.control.m1.eligibility import Eligibility
from apex.control.m1.factory import compose
from apex.control.m1.prepare import PreparationWorker
from apex.control.m1.session import ControlSession
from apex.control.mpc.controller import MPCController
from apex.control.mpc.cost import CostScales
from apex.control.mpc.problem import MPCProblem
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.physics_v2.symbolic import SymbolicBicycleV2

if __package__:
    from .treatments import settings, vehicle_pair
else:
    from treatments import settings, vehicle_pair

EXACT = "Exact frozen M1"
EXPERIMENT = "Experimental weights"
BASE_NMPC = CostScales(lateral=2)
BASE_TVLQR = DesignScales()
COST_LABELS = {
    "lateral": "Heading and lateral position error",
    "dynamic": "Lateral velocity and yaw-rate error",
    "speed": "Longitudinal speed error",
    "control": "Steering and acceleration reference error",
    "rate": "Steering and acceleration increment",
    "terminal": "Terminal tracking cost",
    "alpha_vy": "Lateral velocity subweight and terminal-design scale",
    "alpha_r": "Yaw rate subweight and terminal-design scale",
}
DESIGN_LABELS = {
    "e_y": "Lateral position error [m]",
    "e_psi": "Heading error [rad]",
    "vy_error": "Lateral velocity error [m/s]",
    "r_error": "Yaw-rate error [rad/s]",
    "delta_feedback": "Steering feedback [rad]",
}


def baseline(mode=EXACT):
    return dict(mode=mode, nmpc=asdict(BASE_NMPC), tvlqr=asdict(BASE_TVLQR))


def parse(configuration):
    mode = configuration["mode"]
    if mode not in (EXACT, EXPERIMENT):
        raise ValueError("Unknown controller mode")
    if mode == EXACT and configuration != baseline():
        raise ValueError("Exact frozen M1 weights must match the release")
    settings(configuration)
    costs = CostScales(**configuration["nmpc"])
    design = DesignScales(**configuration["tvlqr"])
    for key, value in configuration["nmpc"].items():
        minimum = 0 if key in ("terminal", "alpha_vy", "alpha_r") else 0.001
        if not minimum <= value <= 100:
            raise ValueError(f"NMPC {key} is outside the laboratory range")
    if not all(0.001 <= value <= 100 for value in configuration["tvlqr"].values()):
        raise ValueError("TVLQR design scales must lie within [0.001, 100] in their stated SI units")
    return costs, design


def graph(problem):
    return sha256(problem.evaluate.serialize().encode()).hexdigest()


def session_for(root, configuration, solver_factory, **transport):
    costs, design = parse(configuration)
    if configuration["mode"] == EXACT:
        return compose(root, solver_factory, **transport)

    # Use the verified frozen composition as the configuration template. Its
    # backend placeholder is never used and does not construct an optimizer.
    template = compose(root, lambda _: None, **transport)
    base = template.worker._controller.problem
    reference = template.reference
    parameters, _, tire = vehicle_pair(settings(configuration)["physics"])
    predictor = base.model if parameters == base.parameters else SymbolicBicycleV2(parameters, tire)
    problem = MPCProblem(parameters, replace(base.config, costs=costs), prediction_model=predictor)
    controller = MPCController(parameters, reference.track, solver_factory(problem),
                               problem, reference, racing_reference=reference)
    worker = PreparationWorker(controller)
    worker._planner.gain_builder.original.q, worker._planner.gain_builder.original.r = design.weights()
    tracker = TrajectoryTracker(parameters, profile.LOWER, profile.UPPER)
    session = ControlSession(
        worker, tracker, Eligibility(parameters, tire, reference.track),
        reference, track_id=template._transport["track_id"], track_hash=template._transport["track_hash"],
        **transport,
    )
    return session
