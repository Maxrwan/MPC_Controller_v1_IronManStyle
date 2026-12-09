"""Exercise the real MPCController up to its solver boundary, without a solve."""

from contextlib import contextmanager
from dataclasses import replace
from time import perf_counter, process_time

import numpy as np

from apex.control.mpc import controller as controller_module
from apex.control.mpc.controller import MPCController
from apex.control.mpc.cost import CostScales
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.prediction import ActuationPredictor, CommittedControlPrefix
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.models.tire.config import RACING_TIRE_PHYSICS
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.simulation.prediction_capture import PredictionRelease
from experiments.a1.analysis import decode
from experiments.a1.predictors import Candidate, PlannerAdapter
from experiments.a1.runtime import inputs
from experiments.a1_pi.fixtures import DOC
from experiments.a1_pi.handoff import CurrentState


class RequestReady(BaseException):
    """Intentional test/benchmark-only boundary before any solver or postprocessing."""


class CaptureRequest:
    def solve(self, request):
        self.request = request
        self.wall, self.cpu = perf_counter(), process_time()
        raise RequestReady()


def controller(point, formulation="V2", solver=None):
    """Exact accepted N=8/dt=.1/RK4=4 setup; optional formulation-only V1 contrast."""
    p, tire, track, source, reference, initial = inputs(
        point, cache_path=DOC / "fixtures/reference_final.json"
    )
    if hasattr(reference, "payload") and not reference.payload["mathematical_gate_pass"]:
        raise ValueError("Retained enriched reference failed its unchanged mathematical gate")
    config = MPCConfig(
        horizon=8,
        dt=0.1,
        substeps=4,
        tire_physics=tire,
        costs=CostScales(lateral=2),
        tracker_margin=0.08,
        racing_reference=True,
    )
    if formulation == "V2":
        problem = MPCProblem(p, config, prediction_model=SymbolicBicycleV2(p, tire))
    elif formulation == "V1":
        if point != "G2G10":
            raise ValueError("Formulation contrast requires the common geometric reference")
        problem = MPCProblem(p, replace(config, tire_physics=RACING_TIRE_PHYSICS))
    else:
        raise ValueError("Unknown formulation")
    c = MPCController(
        p, track, solver or CaptureRequest(), problem, reference, racing_reference=reference
    )
    return c, track, initial


def request_only(c, state, previous):
    """Call actual production reference/warm-start/parameter code, stop at solve()."""
    capture = CaptureRequest()
    original, c.solver = c.solver, capture
    try:
        c.compute_control(state, {"dt": c.config.dt, "previous_control": previous})
    except RequestReady:
        return capture
    finally:
        c.solver = original
    raise RuntimeError("Controller failed to reach the expected solver boundary")


class Stages:
    def __init__(self, enabled=True):
        self.values, self.enabled = {}, enabled

    def wrap(self, name, function):
        if not self.enabled:
            return function

        def call(*args, **kwargs):
            w, c = perf_counter(), process_time()
            try:
                return function(*args, **kwargs)
            finally:
                row = self.values.setdefault(name, dict(wall_s=0.0, cpu_s=0.0, calls=0))
                row["wall_s"] += perf_counter() - w
                row["cpu_s"] += process_time() - c
                row["calls"] += 1

        return call

    @contextmanager
    def patch(self, changes):
        originals = []
        try:
            for obj, attribute, name in changes:
                previous = getattr(obj, attribute)
                originals.append((obj, attribute, previous))
                setattr(obj, attribute, self.wrap(name, previous))
            yield self
        finally:
            for obj, attribute, previous in reversed(originals):
                setattr(obj, attribute, previous)


class Strategies:
    def __init__(self, model, track):
        self.a = ActuationPredictor(model, track)
        self.b = PlannerAdapter(Candidate("C", model, track))  # Previous C, now comparator B.
        self.c = CurrentState()

    def forecast(self, method, context, buffer, tracker, stages):
        t, delay = context.prefix.release_time, context.estimated_delay
        if method == "A":
            return self.a.predict(context.state, t, delay, buffer, tracker)
        if method == "B":
            # Both required capture layers are inside the total preparation clock.
            capture = stages.wrap("required_release_capture", PredictionRelease.capture)
            prefix = stages.wrap("required_prefix_copy", CommittedControlPrefix)(
                **vars(context.prefix)
            )
            first = capture(context.plan_id, context.state, delay, prefix, buffer, tracker)
            stages.wrap("private_release_binding", self.b.bind)(first, tracker.previous)
            return self.b.predict(context.state, t, delay, buffer, tracker)
        if method == "C":
            return self.c.predict(context.state, t, 0.0, buffer, tracker)
        raise ValueError("A1-Pi configuration must be A/B/C")


def measure_preparation(c, engines, snapshot, method, *, detailed=False):
    context = decode(snapshot["release"])
    buffer, tracker = context.forecast_inputs()
    tracker.previous[:] = snapshot["release"]["tracker_previous"]
    c.solution = tuple(np.asarray(x).copy() for x in snapshot["warm_seed"])
    stages = Stages(enabled=detailed)
    changes = []
    if detailed:
        changes = [
            (controller_module, "make_preview", "reference_and_geometry_preparation"),
            (controller_module, "shift_solution", "warm_start_shift"),
            (controller_module, "state_vector", "initial_state_validation_conversion"),
            (controller_module, "control_vector", "previous_input_validation_conversion"),
            (c.terminal, "matrix", "terminal_matrix"),
            (c.problem, "pack", "decision_conversion_and_packing"),
            (c.problem, "parameter_vector", "solver_parameter_initial_condition_update"),
            (engines.a, "step", "A_internal_RK4_and_stage_domains"),
            (c.problem.model, "domain", "predictor_domain_evaluation"),
            (c.problem.model, "loads", "predictor_load_evaluation"),
            (c.problem.model, "longitudinal_domain", "predictor_longitudinal_domain_evaluation"),
            (TrajectoryTracker, "command", "predictor_feedback_evaluation"),
        ]
    capture = CaptureRequest()
    original, c.solver = c.solver, capture  # Benchmark injection outside the measured span.
    try:
        with stages.patch(changes):
            wall, cpu = perf_counter(), process_time()
            w, cput = perf_counter(), process_time()
            x, u = engines.forecast(method, context, buffer, tracker, stages)
            forecast = dict(wall_s=perf_counter() - w, cpu_s=process_time() - cput)
            try:
                c.compute_control(x, {"dt": c.config.dt, "previous_control": u})
            except RequestReady:
                pass
            else:
                raise RuntimeError("Unexpected return before solver boundary")
            total = dict(wall_s=capture.wall - wall, cpu_s=capture.cpu - cpu)
    finally:
        c.solver = original
    nonpredictor = {k: total[k] - forecast[k] for k in total}
    common = (
        "reference_and_geometry_preparation",
        "warm_start_shift",
        "initial_state_validation_conversion",
        "previous_input_validation_conversion",
        "terminal_matrix",
        "decision_conversion_and_packing",
        "solver_parameter_initial_condition_update",
    )
    unattributed = (
        nonpredictor["wall_s"] - sum(stages.values.get(k, {}).get("wall_s", 0) for k in common)
        if detailed
        else None
    )
    return dict(
        configuration=method,
        snapshot=snapshot["id"],
        detailed=detailed,
        preparation=total,
        nonpredictor_preparation=nonpredictor,
        other_unattributed_preparation_wall_s=unattributed,
        solve_state_or_forecast=forecast,
        stages=stages.values,
        request_initial=capture.request.initial.tolist(),
        request_parameters=capture.request.parameters.tolist(),
        initial_state=np.asarray(x).tolist(),
        previous_input=np.asarray(u).tolist(),
        solver_invocations=0,
    )
