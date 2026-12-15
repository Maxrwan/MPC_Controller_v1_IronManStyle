"""Focused acceptance checks for continuous time-aware ASAP steering."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest
from test_a1_closure_asap import packet

from apex.control.trajectory.tracker import TVLQR, TrajectoryTracker
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.symbolic import SymbolicBicycleV2
from experiments.a1_closure import continual
from experiments.a1_closure.persistent import Blocked
from experiments.a1_closure.steering_time import TimeAwareRunner, preceding_step
from experiments.a1_closure.stitch import Timeline


@pytest.mark.parametrize(
    ("stitch", "knot", "command"), [(0.3, 0.2, 0.02), (0.35, 0.3, 0.03), (0.4, 0.3, 0.03)]
)
def test_prior_nominal_knot_for_exact_and_fractional_stitch(stitch, knot, command):
    current = packet(0)
    future = packet(1, 0.2, current.sample(0.2)[0])
    u = future.controls.copy()
    u[:, 0] = 0.02 + np.arange(len(u)) * 0.01
    future = replace(future, controls=u)
    step = preceding_step(Timeline((current, future)), stitch, 0.1)
    assert step.packet_id == 1
    assert step.knot_s == pytest.approx(knot)
    assert step.previous[0] == pytest.approx(command)
    assert step.elapsed_s == pytest.approx(stitch - knot)
    with pytest.raises(Blocked):
        preceding_step(Timeline((current,)), 0.0, 0.1)


@pytest.mark.parametrize("overdue", [False, True])
def test_causal_nonperiodic_preparation_and_physical_clock(
    dynamic_vehicle, straight_geometry, monkeypatch, overdue
):
    monkeypatch.setattr(continual, "DURATION", 0.63)
    track = straight_geometry
    model = SymbolicBicycleV2(dynamic_vehicle)
    plant = DynamicBicycleV2(dynamic_vehicle, track, tire_physics=model.tire_physics)
    tracker = TrajectoryTracker(dynamic_vehicle, [-0.4, -3], [0.4, 2])
    events = []
    consumed = []
    # Exactly shaped fake bounds avoid invoking IPOPT. The packet and plant
    # run on the real V2 event, dense reference and tracker paths.
    base = SimpleNamespace(config=SimpleNamespace(horizon=8), lbg=np.zeros(500), ubg=np.zeros(500))
    # The historical label helper asserts its length; mock only the index lookup.
    labels = ["other", "input0.steering_increment", "input1.steering_increment"]
    monkeypatch.setattr("experiments.a1_closure.steering_time.constraint_labels", lambda _: labels)
    original_lower, original_upper = np.array([-3.0, -0.09, -0.09]), np.array([3.0, 0.09, 0.09])
    problem = SimpleNamespace(
        config=SimpleNamespace(dt=0.1, substeps=4, steering_rate=1.0),
        base=base,
        lbg=original_lower.copy(),
        ubg=original_upper.copy(),
        reserve=SimpleNamespace(steering_rate=0.9),
        model=model,
    )
    seen = []

    class Planner:
        c = SimpleNamespace(problem=problem)
        inner = SimpleNamespace(gain_builder=TVLQR(model, track))

        def prepare(self, pid, x, t, lead, buffer, local, *, startup=False):
            assert len(consumed) == max(0, pid - 1)
            if startup:
                initial = x
                np.testing.assert_array_equal(problem.ubg, original_upper)
            else:
                initial, preceding = self.inner.predictor.predict(x, t, lead, buffer, local)
                seen.append((pid, problem.ubg.copy(), preceding))
                assert 0 < problem.ubg[1] <= 0.09 + 1e-10
                np.testing.assert_array_equal(problem.ubg[[0, 2]], original_upper[[0, 2]])
                np.testing.assert_array_equal(problem.lbg[[0, 2]], original_lower[[0, 2]])
                assert problem.lbg[1] == -problem.ubg[1]
            return packet(pid, t + lead, initial), {"plan_id": pid, "release_time": t}

    def durations():
        for value in (0.215 if overdue else 0.143, 0.164, 0.136, 0.167, 0.152):
            consumed.append(value)
            yield value

    runner = TimeAwareRunner(
        plant, Planner(), tracker, track, SimpleNamespace(append=lambda k, v: events.append((k, v)))
    )
    runner.replay_durations = durations()
    raw = runner.run(np.array([2.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
    np.testing.assert_array_equal(problem.lbg, original_lower)
    np.testing.assert_array_equal(problem.ubg, original_upper)
    releases = [row for key, row in events if key == "asap_release"]
    if overdue:
        assert raw["failure"]["id"] == "AC-ASAP-DEADLINE-01"
        assert raw["end_time"] == pytest.approx(0.190)
        assert runner.buffer.active_plan_id == 0 and not runner.latency.samples
        return

    assert raw["failure"] is None and len(raw["handoffs"]) >= 3
    assert len(releases) == 5
    assert releases[0]["estimated_preparation_s"] == 0.150
    assert releases[1]["time"] == pytest.approx(0.143)
    assert releases[1]["estimated_preparation_s"] == pytest.approx(0.143)
    assert releases[1]["stitch_s"] == pytest.approx(0.326)
    assert releases[1]["active_id"] == 0 and releases[1]["anchor"]["source_plan_id"] == 1
    for i, release in enumerate(releases):
        assert release["estimated_preparation_s"] == pytest.approx(
            np.median(consumed[:i]) if i else 0.150
        )
        assert seen[i][1][1] == pytest.approx(release["first_steering_bound_rad"])
        if i:
            assert release["time"] == pytest.approx(releases[i - 1]["scheduled_available_s"])
    assert [h["time"] for h in raw["handoffs"]] == pytest.approx(
        [r["stitch_s"] for r in releases[: len(raw["handoffs"])]]
    )
    assert all(np.max(np.abs(h["state_jump"])) < 1e-10 for h in raw["handoffs"])
    assert all(
        row["application_time"] - row["time"] == pytest.approx(0.005) for row in raw["controls"]
    )


def test_admission_rejects_only_out_of_budget_first_input(dynamic_vehicle):
    from apex.control.mpc.admission import admit_optimizer_output
    from apex.control.mpc.problem import MPCConfig, MPCProblem
    from experiments.a1.runtime import constraint_labels
    from experiments.a1_closure.reserve import Reserve, ReservedProblem

    model = SymbolicBicycleV2(dynamic_vehicle)
    cfg = MPCConfig(horizon=8, dt=0.1, substeps=4, tire_physics=model.tire_physics)
    base = MPCProblem(dynamic_vehicle, cfg, prediction_model=model)
    problem = ReservedProblem(base, Reserve())
    state = np.array([2.0, 0, 0, 0, 0, 0])
    preview = SimpleNamespace(values=np.zeros((7, 9)))
    preview.values[1:3, :] = 10.0
    preview.values[3, :] = state[0]
    parameters = problem.parameter_vector(state, np.zeros(2), preview, np.eye(4))
    row = constraint_labels(base).index("input0.steering_increment")
    baseline_lower, baseline_upper = problem.lbg.copy(), problem.ubg.copy()

    def decision(steering):
        states = np.empty((6, 9))
        states[:, 0] = state
        controls = np.tile([steering, 0.0], (8, 1)).T
        for k in range(8):
            end, _ = problem.transition(states[:, k], controls[:, k], 0.0)
            states[:, k + 1] = np.asarray(end).ravel()
        return problem.pack(states, controls, np.zeros((2, 9)))

    start = decision(0.06)
    admitted, _ = admit_optimizer_output(problem, start, parameters, state, preview)
    assert admitted is not None
    problem.lbg[row], problem.ubg[row] = -0.045, 0.045
    rejected, info = admit_optimizer_output(problem, start, parameters, state, preview)
    assert rejected is None
    assert info["raw_feasibility"]["constraint_violation"] == pytest.approx(0.015)
    admitted, info = admit_optimizer_output(problem, decision(0.04), parameters, state, preview)
    assert admitted is not None and info["accepted"]
    unaffected = np.arange(len(problem.lbg)) != row
    np.testing.assert_array_equal(problem.lbg[unaffected], baseline_lower[unaffected])
    np.testing.assert_array_equal(problem.ubg[unaffected], baseline_upper[unaffected])
