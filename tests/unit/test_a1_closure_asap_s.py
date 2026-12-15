"""Steering bounds share the frozen numerical graph and scoped admission path."""

from contextlib import nullcontext

import numpy as np
import pytest

from apex.control.mpc.admission import admit_optimizer_output
from experiments.a1.runtime import constraint_labels
from experiments.a1_closure.asap_s import POLICIES, next_policy
from experiments.a1_closure.qualification import configured_controller
from experiments.a1_closure.steering_time import TimeAwareRunner


@pytest.mark.parametrize(
    ("policy", "first", "regular", "startup", "accepted"),
    [
        ("control", 0.100, 0.100, 0.100, True),
        ("s1", 0.050, 0.100, 0.100, True),
        ("s2", 0.045, 0.090, 0.090, False),
    ],
)
def test_shared_graph_bounds_and_raw_restored_admission(policy, first, regular, startup, accepted):
    from types import SimpleNamespace

    c, _, _ = configured_controller("shared")
    problem = c.problem
    runner = TimeAwareRunner(
        None,
        SimpleNamespace(c=c, inner=SimpleNamespace(gain_builder=None)),
        None,
        c.track,
        None,
        **POLICIES[policy],
    )
    rows = [
        i
        for i, label in enumerate(constraint_labels(problem))
        if label.endswith(".steering_increment")
    ]
    original = problem.evaluate.serialize()
    lo, hi = problem.lbg.copy(), problem.ubg.copy()
    assert len(lo) == 386 and problem.nlp["p"].numel() == 123
    with runner.request_bounds():
        np.testing.assert_allclose(problem.ubg[rows], startup)
    elapsed_first = runner.nominal_rate * 0.05 if runner.elapsed_first else None

    initial = np.array([2.0, 0, 0, 0, 0, 0])
    preview = SimpleNamespace(values=np.zeros((11, 9)))
    preview.values[1:3] = 10
    preview.values[3] = 2
    p = problem.parameter_vector(initial, np.zeros(2), preview, np.eye(4))
    states = np.empty((6, 9))
    states[:, 0] = initial
    controls = np.tile([0.048, 0.0], (8, 1)).T
    for k in range(8):
        end, _ = problem.transition(states[:, k], controls[:, k], 0.0)
        states[:, k + 1] = np.asarray(end).ravel()
    z = problem.pack(states, controls, np.zeros((2, 9)))
    with runner.request_bounds(elapsed_first):
        np.testing.assert_allclose(problem.ubg[rows], [first, *([regular] * 7)], atol=1e-15)
        np.testing.assert_array_equal(problem.lbg[rows], -problem.ubg[rows])
        others = np.setdiff1d(np.arange(len(lo)), rows)
        np.testing.assert_array_equal(problem.lbg[others], lo[others])
        np.testing.assert_array_equal(problem.ubg[others], hi[others])
        answer, record = admit_optimizer_output(problem, z, p, initial, preview)
        assert (answer is not None) == accepted
        assert record["raw_feasibility"]["passed"] == accepted
        if accepted:
            assert record["restored_feasibility"]["passed"]
        else:
            assert record["raw_feasibility"]["constraint_violation"] == pytest.approx(0.003)
    with pytest.raises(RuntimeError), runner.request_bounds(elapsed_first):
        raise RuntimeError("forced preparation error")
    np.testing.assert_array_equal(problem.lbg, lo)
    np.testing.assert_array_equal(problem.ubg, hi)
    assert problem.evaluate.serialize() == original


@pytest.mark.parametrize(
    ("stage", "s1", "s2", "lap", "expected"),
    [
        ("s1", None, None, None, "s1"),
        ("s2", False, None, None, "s2"),
        ("s2", True, None, None, None),
        ("s2", None, None, None, None),
        ("lap", True, None, None, "s1"),
        ("lap", False, True, None, "s2"),
        ("lap", False, False, None, None),
        ("disturbance", True, None, False, None),
        ("disturbance", True, None, True, "s1"),
    ],
)
def test_predecessor_gate(stage, s1, s2, lap, expected):
    attempts = {"control": {"screen_observed": True, "passed": False}}
    for label, passed in (("s1", s1), ("s2", s2), ("lap", lap)):
        if passed is not None:
            attempts[label] = {"screen_observed": True, "passed": passed, "policy": "s1"}
    with pytest.raises(ValueError) if expected is None else nullcontext():
        assert next_policy(stage, attempts) == expected
