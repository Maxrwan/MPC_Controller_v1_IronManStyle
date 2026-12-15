"""Compare the same reserved NLP and dynamic first bound after compiler-blocked loading."""

from contextlib import contextmanager, nullcontext
from time import perf_counter

import numpy as np
from task007d.forensics import packet_from_record

from apex.control.trajectory.packet import TrajectoryBuffer
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.physics_v2.plant import DynamicBicycleV2
from experiments.a1.runtime import constraint_labels
from experiments.a1_ext.authority import DOC as EXT_DOC
from experiments.a1_ext.authority import write
from experiments.a1_ext.jit_recovery_parity import oracles, values, within
from experiments.a1_pi.benchmark import BackendClock

from .analysis import nominal_utilization
from .persistent import ORACLES, load
from .prepi_contract import DOC, require
from .qualification import configured_controller, read
from .steering_time import preceding_step
from .stitch import TOL, DenseGains, Timeline, dense, dense_step
from .target_replay import tracker_for


class FixedAnchor:
    def predict(self, state, time, duration, buffer, tracker):
        return self.anchor


def reserve_row(problem):
    return constraint_labels(problem.base).index("input0.steering_increment")


@contextmanager
def first_bound(problem, row, bound):
    """Apply the same numerical bound to IPOPT and the controller's independent admission."""
    require(
        np.isfinite(bound) and 0 < bound <= problem.ubg[row] + TOL,
        "invalid dynamic first steering bound",
    )
    original = problem.lbg[row], problem.ubg[row]
    problem.lbg[row], problem.ubg[row] = -bound, bound
    try:
        yield
    finally:
        problem.lbg[row], problem.ubg[row] = original


def parity(artifact, seal, output, *, limited=False):
    c, track, _ = configured_controller("reserve")
    problem = c.problem
    native = load(problem, artifact, seal)
    symbolic = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes"})
    native_oracles, symbolic_oracles = native.backend, symbolic.backend
    for solver in (native, symbolic):
        solver.backend = BackendClock(solver.backend)
    tuning = read(EXT_DOC / "final_readiness/CHECK_PLAN.json")
    planner = TrajectoryPlanner(c, track)
    planner.predictor = FixedAnchor()
    dt = c.config.dt
    step = dense_step(problem.model, track)
    planner.gain_builder = DenseGains(
        planner.gain_builder, step, dt / c.config.substeps, c.parameters.maximum_speed
    )
    physical = DynamicBicycleV2(c.parameters, track, tire_physics=problem.model.tire_physics)
    tracker = tracker_for(c)
    base_lower, base_upper = problem.lbg.copy(), problem.ubg.copy()
    row_index = reserve_row(problem)
    fixture_data = read(DOC / "parity_fixtures.json")
    fixtures = fixture_data["fixtures"]
    if limited:
        fixtures = [fixtures[0], fixtures[-1]]
    results = []
    for fixture in fixtures:
        is_start = fixture["plan_id"] == 0
        t = fixture["time_s"]
        board = TrajectoryBuffer()
        previous = np.asarray(fixture["track_prev"])
        bound, lead, initial = None, 0.0, np.asarray(fixture["state"])
        if not is_start:
            prior = dense(
                packet_from_record(fixture["previous_packet"]),
                step,
                dt / c.config.substeps,
                c.parameters.maximum_speed,
            )
            planned = fixture["stitch_s"]
            lead = planned - t
            timeline = Timeline((prior,))
            x, u, pid = timeline.anchor(planned)
            step_info = preceding_step(timeline, planned, dt)
            bound = (
                problem.config.steering_rate * problem.reserve.steering_rate * step_info.elapsed_s
            )
            require(
                pid == prior.plan_id and np.array_equal(u, step_info.previous), "anchor provenance"
            )
            if fixture["exact_node"] is not None:
                np.testing.assert_allclose(step_info.elapsed_s, dt, atol=TOL, rtol=0)
            else:
                np.testing.assert_allclose(
                    x, fixture["retained_anchor"]["nominal_state"], atol=1e-10, rtol=0
                )
            planner.predictor.anchor = x, u
            initial, previous = x, u
        results.append(
            record := {
                "fixture": fixture["name"],
                "plan_id": fixture["plan_id"],
                "bound_rad": float(problem.ubg[row_index]) if bound is None else bound,
                "nominal_initial": initial,
                "nominal_previous": previous,
                "passed": False,
            }
        )
        for name, backend in (("symbolic", symbolic), ("native", native)):
            c.reset()
            c.solver = backend
            tracker.previous[:] = fixture["track_prev"]
            if not is_start:
                c.solution = tuple(np.asarray(value).copy() for value in fixture["warm_seed"])
            with first_bound(problem, row_index, bound) if bound is not None else nullcontext():
                began = perf_counter()
                packet, event = planner.prepare(
                    fixture["plan_id"],
                    fixture["state"],
                    t,
                    lead,
                    board,
                    tracker,
                    startup=is_start,
                )
                elapsed = perf_counter() - began - backend.backend.evidence_wall_s
                record[name] = {
                    "event": event,
                    "packet": packet.as_dict() if packet is not None else None,
                    "invocation": backend.backend.last,
                    "complete_preparation_s": elapsed,
                }
                write(output / "parity.json", results)
                require(
                    packet is not None and event["success"] and event["max_slack"] <= 1e-6,
                    f"{fixture['name']}: {name} preparation/physical slack rejected",
                )
                admission = event["optimizer_output_admission"]
                require(
                    admission["accepted"]
                    and admission["raw_feasibility"]["passed"]
                    and admission["restored_feasibility"]["passed"],
                    "raw/restored admission",
                )
                request = backend.backend.last["request"]
                np.testing.assert_array_equal(
                    values(request["p"]).ravel()[:8], np.r_[initial, previous]
                )
                np.testing.assert_array_equal(values(request["lbg"]).ravel(), problem.lbg)
                np.testing.assert_array_equal(values(request["ubg"]).ravel(), problem.ubg)
                np.testing.assert_allclose(packet.states[0], initial, atol=1e-6, rtol=0)
                physical.diagnostics(packet.states[0], packet.controls[0])
                tire = nominal_utilization([packet.as_dict()], problem.model)
                require(float(np.max(tire)) <= 0.8 + 1e-7, "nominal stage/endpoint tire reserve")
                require(
                    abs(packet.controls[0, 0] - previous[0]) <= record["bound_rad"] + 1e-6,
                    "admitted first steering step exceeds request",
                )
                record[name]["tire_max"] = tire
            np.testing.assert_array_equal(problem.lbg, base_lower)
            np.testing.assert_array_equal(problem.ubg, base_upper)

        a, b = record["symbolic"], record["native"]
        answer = a["invocation"]["answer"]
        request = a["invocation"]["request"]
        record["oracles"] = oracles(
            symbolic_oracles,
            native_oracles,
            values(answer["x"]),
            values(request["p"]),
            values(answer["lam_g"]),
            tuning,
        )
        record["comparisons"] = {
            "exact_request": request == b["invocation"]["request"],
            "objective": within(
                a["event"]["objective"],
                b["event"]["objective"],
                tuning["objective_absolute_tolerance"],
                tuning["objective_relative_tolerance"],
            ),
            "states": within(
                a["packet"]["states"],
                b["packet"]["states"],
                tuning["state_maximum_absolute_difference"],
            ),
            "inputs": within(
                a["packet"]["controls"],
                b["packet"]["controls"],
                tuning["input_maximum_absolute_difference"],
            ),
            "gains": within(a["packet"]["gains"], b["packet"]["gains"], 1e-5, 1e-7),
        }
        record["passed"] = (
            all(record["comparisons"].values())
            and set(record["oracles"]) == set(ORACLES)
            and all(v["passed"] for v in record["oracles"].values())
        )
        write(output / "parity.json", results)
        require(record["passed"], f"{fixture['name']} native parity rejected")
    require(not (output / "toolchain-denied.jsonl").exists(), "toolchain attempted during load")
    write(
        output / "result.json",
        {
            "passed": True,
            "seal": seal,
            "cold_load_s": native.construction_seconds,
            "first_invocation_s": results[0]["native"]["invocation"]["wall_s"],
            "recurring_prepare_s": [x["native"]["complete_preparation_s"] for x in results[1:]],
            "recurring_optimizer_s": [x["native"]["invocation"]["wall_s"] for x in results[1:]],
            "fixtures": [x["fixture"] for x in results],
        },
    )
