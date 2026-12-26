"""One isolated solver request per fresh process, with the shared fixture retained."""

import argparse
import json
from pathlib import Path
import signal
from time import perf_counter

import casadi as ca
import numpy as np

from apex.control.m1 import profile
from apex.control.m1.nominal import dense
from apex.control.mpc.admission import admit_optimizer_output
from apex.control.mpc.cost import CostScales, TerminalSchedule
from apex.control.mpc.preview import Preview, make_preview
from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.control.trajectory.packet import TrajectoryPacket
from apex.control.trajectory.prediction import ActuationPredictor
from apex.control.trajectory.tracker import TVLQR
from apex.optimization.base import NLPRequest
from apex.optimization.solvers.ipopt import IpoptSolver

from .screen import digest, fixture, maps, timing


def composition(p, tire, model, resolution):
    config = MPCConfig(horizon=profile.HORIZON, dt=profile.NODE_PERIOD,
                       substeps=resolution, tire_physics=tire, costs=CostScales(lateral=2),
                       racing_reference=True, tracker_margin=0.08, steering_rate=profile.NOMINAL_RATE)
    return MPCProblem(p, config, prediction_model=model)


def make_request(p, tire, ref, model, state, destination):
    problem = composition(p, tire, model, 32)
    preview = make_preview(ref.track, p, ref, state[4], profile.HORIZON,
                           profile.NODE_PERIOD, racing_reference=ref)
    previous = np.zeros(2)
    terminal = TerminalSchedule(p).matrix(preview.values[3, -1])
    destination.write_text(json.dumps(dict(
        case="retained HF-W2 rolling startup", state=state.tolist(), previous=previous.tolist(),
        preview=preview.values.tolist(), progress=preview.progress.tolist(),
        initial=problem.pack(*problem.cold_start(state, previous, preview)).tolist(),
        parameters=problem.parameter_vector(state, previous, preview, terminal).tolist(),
    ), indent=2, allow_nan=False) + "\n")


def solve(p, tire, model, ref, request, resolution, partial=None):
    problem = composition(p, tire, model, resolution)
    z, params = np.array(request["initial"]), np.array(request["parameters"])
    constraints = ca.Function("constraint_jacobian", [problem.nlp["x"], problem.nlp["p"]],
                              [ca.jacobian(problem.nlp["g"], problem.nlp["x"])])
    measured = dict(resolution=resolution, construction_s=problem.construction_seconds,
                    evaluation_timing=timing(lambda: problem.evaluate(z, params), evaluations=30),
                    jacobian_timing=timing(lambda: constraints(z, params), evaluations=30))
    solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes", "ipopt.max_wall_time": 55.0})
    measured["optimizer_initialization_s"] = solver.construction_seconds
    answer = solver.solve(NLPRequest(z, params))
    measured.update(solver_success=answer.success, solver_status=answer.status, numerical_stats=answer.statistics)
    if partial is not None:
        partial.write_text(json.dumps(dict(
            measured, solution=None if answer.solution is None else answer.solution.tolist(),
        ), indent=2, allow_nan=False) + "\n")
    if not answer.success:
        return measured
    preview = Preview(np.array(request["progress"]), np.array(request["preview"]))
    start = perf_counter()
    admitted, admission = admit_optimizer_output(problem, answer.solution, params, np.array(request["state"]), preview)
    measured.update(admission=admission, admission_wall_s=perf_counter()-start, solution=answer.solution.tolist())
    if admitted is None:
        return measured
    states, controls, _ = problem.unpack(admitted)
    packet = TrajectoryPacket(
        plan_id=1, planner_release_time=0, planner_sample_time=0, intended_handoff_time=0,
        actual_completion_time=0, timestamps=np.arange(profile.HORIZON+1)*profile.NODE_PERIOD,
        states=states.T, controls=controls.T, source_sampled_state=states[:, 0],
        predicted_handoff_state=states[:, 0], solver_status=answer.status,
        solve_duration=answer.statistics["solve_time"], total_computation_duration=0,
        curvatures=preview.values[0],
    )
    predictor = ActuationPredictor(model, ref.track)
    tracker = TVLQR(model, ref.track, profile.TRACKER_PERIOD)
    tracker.jacobian = maps(model, profile.TRACKER_PERIOD, 4)[1]
    start = perf_counter()
    trajectory = dense(packet, predictor.step, profile.NODE_PERIOD / resolution, profile.MAX_SPEED)
    measured["dense_packet_create_wall_s"] = perf_counter() - start
    measured["dense_sample_timing"] = timing(
        lambda: [trajectory.sample(t) for t in np.arange(0, 0.8, 0.01)], evaluations=3,
    )
    start = perf_counter()
    times, gains = tracker.compute(trajectory)
    measured["dense_gain_preparation_wall_s"] = perf_counter() - start
    measured["gain_rows"] = len(times)
    measured["gain_maximum"] = float(np.max(abs(gains)))
    return measured


def require_reservation(ledger, request, resolution):
    if ledger is None or ledger.parent.resolve() != request.parent.resolve():
        raise ValueError("A paired campaign reservation is required")
    rows = [json.loads(line) for line in ledger.read_text().splitlines()]
    if rows[-1] != dict(event="reserved", shooting_steps=resolution, request_sha256=digest(request)):
        raise ValueError("Reservation does not match the worker request")
    with (ledger.parent / f"started_{resolution}.json").open("x") as stream:
        json.dump(rows[-1], stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--resolution", type=int, choices=(32, 40))
    parser.add_argument("--partial", type=Path)
    parser.add_argument("--ledger", type=Path)
    args = parser.parse_args()
    if args.resolution is not None:
        require_reservation(args.ledger, args.request, args.resolution)
    p, tire, ref, model, inputs = fixture()
    if args.resolution is None:
        if args.request.exists():
            raise ValueError("retain the initial shared input")
        make_request(p, tire, ref, model, inputs["startup"][0], args.request)
    else:
        print(json.dumps(solve(p, tire, model, ref, json.loads(args.request.read_text()),
                               args.resolution, args.partial), indent=2, allow_nan=False))


if __name__ == "__main__":
    signal.alarm(80)
    main()
