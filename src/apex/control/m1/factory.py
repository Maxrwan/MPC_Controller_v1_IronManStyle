"""Bind the selected science to the production session without starting a worker."""

from hashlib import sha256
from pathlib import Path

from apex.control.mpc.controller import MPCController
from apex.control.mpc.cost import CostScales
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.physics_v2.config import load_configuration
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from apex.supervision.vehicle_profile import load_vehicle_profile, verify_nominal_profile

from . import profile
from .eligibility import Eligibility
from .native import digest, load
from .prepare import PreparationWorker
from .session import ControlSession


def open_session(
    root, artifact, *, frame, clock, latch_producer, history_capacity, now_ns, telemetry=None
):
    """Open the production load-only controller, with the separately installed Pi artifact."""
    return compose(
        root,
        lambda problem: load(problem, artifact, profile.PI_SEAL),
        frame=frame,
        clock=clock,
        latch_producer=latch_producer,
        history_capacity=history_capacity,
        now_ns=now_ns,
        telemetry=telemetry,
    )


def compose(
    root, solver_factory, *, frame, clock, latch_producer, history_capacity, now_ns, telemetry=None
):
    """Explicit backend injection seam for deterministic verification and exact-native fixtures."""
    root = Path(root).resolve()
    for file, expected in profile.ASSETS.items():
        if digest(root / file) != expected:
            raise ValueError(f"M1 profile asset mismatch: {file}")
    p, tire, _, _ = load_configuration(root / profile.VEHICLE)
    folder = root / profile.REFERENCE
    track, manifest, identity = load_track(folder / "track_source.json")
    reference = PlanningReference(folder, track, identity, feasibility_policy="advisory")
    problem = MPCProblem(
        p,
        MPCConfig(
            horizon=profile.HORIZON,
            dt=profile.NODE_PERIOD,
            substeps=profile.SUBSTEPS,
            tire_physics=tire,
            costs=CostScales(lateral=2),
            tracker_margin=0.08,
            racing_reference=True,
        ),
        prediction_model=SymbolicBicycleV2(p, tire),
    )
    if sha256(problem.evaluate.serialize().encode()).hexdigest() != profile.GRAPH:
        raise ValueError("M1 shared NLP graph identity differs")
    controller = MPCController(
        p,
        track,
        solver_factory(problem),
        problem,
        reference,
        racing_reference=reference,
    )
    tracker = TrajectoryTracker(p, profile.LOWER, profile.UPPER)
    shared = load_vehicle_profile(root / profile.SHARED_VEHICLE, profile.SHARED_HASH)
    verify_nominal_profile(shared, controller, tracker)
    session = ControlSession(
        PreparationWorker(controller),
        tracker,
        Eligibility(p, tire, track),
        reference,
        track_id=manifest["name"],
        track_hash=identity,
        frame=frame,
        clock=clock,
        latch_producer=latch_producer,
        history_capacity=history_capacity,
        now_ns=now_ns,
        telemetry=telemetry,
    )
    session._reference_folder = folder
    return session
