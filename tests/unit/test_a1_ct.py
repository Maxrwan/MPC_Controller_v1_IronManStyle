"""Optimizer-free checks for the bounded A1-CT experiment's new boundaries."""

from dataclasses import asdict

import numpy as np
import pytest

from experiments.a1_ct.contract import diagnostic
from experiments.a1_ct.linear import full_feedback, riccati, transition
from experiments.a1_ct.run import simulation_config
from experiments.a1_ext.target_jit import graph_digest
from experiments.a1_pi.preparation import controller


def test_frequency_changes_release_period_only(monkeypatch):
    import casadi as ca

    def no_solve(*args, **kwargs):
        raise AssertionError("A1-CT predispatch graph check attempted solver initialization")

    monkeypatch.setattr(ca, "nlpsol", no_solve)
    slow, fast = map(lambda hz: asdict(simulation_config(hz)), (5, 10))
    assert slow.pop("planner_dt") == 2 * fast.pop("planner_dt")
    assert slow == fast
    assert slow["injected_delay"] == 0.060 and slow["codriver_delay"] == 0.005
    assert slow["latency_mode"] == "injected"
    a, _, initial_a = controller("G2G10")
    b, _, initial_b = controller("G2G10")
    assert (a.config.horizon, a.config.dt, a.config.substeps) == (8, 0.1, 4)
    assert asdict(a.config) == asdict(b.config) and graph_digest(a.problem) == graph_digest(
        b.problem
    )
    np.testing.assert_array_equal(initial_a, initial_b)


def test_discrete_riccati_scalar_identity_and_plant_channel_feedback():
    one = np.ones((3, 1, 1))
    p, gains, metrics = riccati(one, one, np.ones((1, 1)), np.ones((1, 1)))
    golden = (np.sqrt(5) + 1) / 2
    np.testing.assert_allclose(p, golden, atol=1e-13)
    np.testing.assert_allclose(gains, golden / (1 + golden), atol=1e-13)
    assert metrics["min_eigenvalue"] > 0 and metrics["max_bellman_residual"] < 1e-13
    full = full_feedback(np.array([[[1, 2, 3, 4]]]), 1.0)
    np.testing.assert_array_equal(full[0], [[0, 3, 4, 2, 0, 1], [1, 0, 0, 0, 0, 0]])


def test_transition_order_and_scaled_induced_norm():
    first = np.array([[1.0, 2.0], [0.0, 1.0]])
    last = np.array([[0.0, 1.0], [1.0, 0.0]])
    phi, values, direction = transition([first, last], np.array([2.0, 1.0]))
    np.testing.assert_array_equal(phi, last @ first)
    assert np.linalg.norm(
        (phi * np.array([2.0, 1.0]) / np.array([[2.0], [1.0]])) @ direction
    ) == pytest.approx(values[0])


def test_experiment_diagnostic_preserves_exception_and_context():
    try:
        raise ValueError("deliberate fixture error")
    except ValueError as error:
        record = diagnostic(
            "CT-TEST-01",
            "fixture",
            "rate",
            100,
            80,
            case="C10",
            unit="Hz",
            time=0.6,
            packet=4,
            operation="evaluate fixture",
            error=error,
        )
    assert record["configuration"] == "C10" and record["packet_id"] == 4
    assert "deliberate fixture error" in record["traceback"]
    assert record["units"] == "Hz" and record["simulated_time_s"] == 0.6
