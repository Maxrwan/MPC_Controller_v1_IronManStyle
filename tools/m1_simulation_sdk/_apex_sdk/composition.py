"""Initialization-only Levine composition using installed M1 1.0.1 authorities."""

from hashlib import sha256

import numpy as np
from apex.control.m1 import profile
from apex.control.m1.eligibility import Eligibility
from apex.control.m1.prepare import PreparationWorker, steering_rows
from apex.control.m1.session import ControlSession
from apex.control.mpc.controller import MPCController
from apex.control.mpc.cost import CostScales
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.physics_v2.config import load_configuration
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.supervision.vehicle_profile import load_vehicle_profile, verify_nominal_profile

from ._vendor.planning_adapter.reference import MPCReferenceAdapter
from ._vendor.planning_adapter.track import ApexTrackAdapter
from .integrity import ROOT, SDK_ID, read_manifest


def admit_reference():
    assets = ROOT / "_apex_sdk/assets"
    track = ApexTrackAdapter.from_yaml(assets / "levine/track.yaml")
    reference = MPCReferenceAdapter(assets / "reference", track)
    # Screen declared geometry without changing its values. This is point/CG
    # admission for an offline fixture; the external endpoint owns its guard.
    points = np.unique(np.r_[reference.table[:, 0], np.arange(0, track.length, 0.025)])
    clearance = float("inf")
    for s in points:
        geom = track.sample(float(s))
        row = reference.sample(float(s))
        ey = row["e_y_ref_m"]
        width = min(geom.left_width - ey, geom.right_width + ey)
        if width <= 0 or 1 - geom.curvature * ey <= 0.1 or row["a_ref_mps2"] != 0:
            raise ValueError("LEVINE_REFERENCE_DOMAIN")
        clearance = min(width, clearance)
    return track, reference, clearance


def make_problem(parameters, tire):
    return MPCProblem(
        parameters,
        MPCConfig(
            horizon=profile.HORIZON,
            dt=profile.NODE_PERIOD,
            substeps=profile.SUBSTEPS,
            tire_physics=tire,
            costs=CostScales(lateral=2),
            tracker_margin=0.08,
            racing_reference=True,
        ),
        prediction_model=SymbolicBicycleV2(parameters, tire),
    )


def graph_identity(problem):
    steering_rows(problem)
    bounds = b"".join(
        array.astype("<f8").tobytes()
        for array in (problem.lbx, problem.ubx, problem.lbg, problem.ubg)
    )
    return {
        "graph": sha256(problem.evaluate.serialize().encode()).hexdigest(),
        "bounds_sha256": sha256(bounds).hexdigest(),
        "layout": [len(problem.lbx), int(problem.nlp["p"].numel()), len(problem.lbg)],
    }


def compose(*, clock, frame, producer, now_ns, worker_type=PreparationWorker, solver_factory=None):
    manifest = read_manifest()
    assets = ROOT / "_apex_sdk/assets"
    params, tire, _, _ = load_configuration(assets / "vehicle.json")
    track, reference, clearance = admit_reference()
    problem = make_problem(params, tire)
    graph = graph_identity(problem)
    if graph != manifest["prediction"]:
        raise ValueError("SDK_PREDICTION_GRAPH_OR_BOUNDS_MISMATCH")
    if solver_factory is None:
        solver_factory = lambda prob: IpoptSolver(prob, {"ipopt.warm_start_init_point": "yes"})
    controller = MPCController(
        params, track, solver_factory(problem), problem, reference, racing_reference=reference
    )
    tracker = TrajectoryTracker(params, profile.LOWER, profile.UPPER)
    shared_path = "_apex_sdk/assets/shared_vehicle.json"
    shared = load_vehicle_profile(ROOT / shared_path, manifest["files"][shared_path])
    if verify_nominal_profile(shared, controller, tracker) != SDK_ID:
        raise ValueError("SDK_SHARED_VEHICLE_PROFILE_MISMATCH")
    session = ControlSession(
        worker_type(controller),
        tracker,
        Eligibility(params, tire, track),
        reference,
        track_id=track.track_id,
        track_hash=track.track_hash,
        frame=frame,
        clock=clock,
        latch_producer=producer,
        history_capacity=128,
        now_ns=now_ns,
    )
    return session, clearance
