"""Focused recovery overlay tests, no optimizer calls."""

from types import SimpleNamespace

import numpy as np
import pytest

from apex.control.trajectory.tracker import TVLQR, TrajectoryTracker
from experiments.a1_closure.qualification import configured_controller
from experiments.a1_closure.tracking_recovery import CASES, select


def test_actuator_reserves_feedback_and_objective():
    c, track, _ = configured_controller("shared")
    p = c.problem
    bounds = p.lbx.copy(), p.ubx.copy()
    for name, box in (("amplitude", (0.36, 2)), ("actuators", (0.36, 1.8)), ("feedback", (0.4, 2))):
        p.lbx[:], p.ubx[:] = bounds
        builder = TVLQR(p.model, track)
        tracker = TrajectoryTracker(
            c.parameters, p.lbx[p.nx : p.nx + 2].copy(), p.ubx[p.nx : p.nx + 2].copy()
        )
        CASES[name].configure(
            p, SimpleNamespace(inner=SimpleNamespace(gain_builder=builder)), tracker
        )
        np.testing.assert_allclose(p.ubx[p.nx : p.nx + p.nu], np.tile(box, 8))
        np.testing.assert_allclose(p.lbx[p.nx : p.nx + p.nu], np.tile([-box[0], -1.5 * box[1]], 8))
        np.testing.assert_array_equal(tracker.upper, [0.4, 2])
        np.testing.assert_array_equal(tracker.lower, [-0.4, -3])
        np.testing.assert_allclose(builder.r, [[100 if name == "feedback" else 25]])
    z = np.zeros(88)
    z[: p.nx : 6] = 2
    z[p.nx : p.nx + p.nu : 2] = np.linspace(0.01, 0.08, 8)
    params = np.zeros(123)
    params[6] = -0.02
    original, constraints = p.evaluate(z, params)
    CASES["smooth"].set_objective(p)
    changed, other = p.evaluate(z, params)
    np.testing.assert_array_equal(constraints, other)
    assert float(changed - original) == pytest.approx(3 * (0.03**2 + 7 * 0.01**2))
    assert float(p.evaluate_components(z, params)[-1]) == pytest.approx(float(changed))


def test_recovery_gates():
    stopped = dict(valid_exit=True, passed=False, wall_s=1)
    passed = dict(stopped, passed=True)
    with pytest.raises(ValueError):
        select("lap", {"amplitude": stopped})
    with pytest.raises(ValueError):
        select("disturbance", {"feedback": passed})
    assert select("lap", {"amplitude": stopped, "feedback": passed}) == "feedback"
    with pytest.raises(ValueError):
        select("feedback", {"feedback": stopped})


def test_projection_respects_future_authority_and_physical_reach():
    from experiments.a1_closure.tracking_recovery import preview_limit

    active = SimpleNamespace(
        timestamps=[0, 0.1, 0.2], controls=np.array([[0, 0], [-0.09, 0]]), horizon_end_time=0.2
    )
    future = SimpleNamespace(
        timestamps=[0.08, 0.18, 0.28], controls=np.array([[0.07, 0], [0, 0]]), horizon_end_time=0.28
    )
    tracker = SimpleNamespace(
        config=SimpleNamespace(dt=0.01, steering_rate=1), lower=[-0.4], upper=[0.4]
    )

    def command(packets, prev, desired, delay=0.005):
        return preview_limit(
            SimpleNamespace(packets=packets), 0.05, prev, desired, tracker, delay, 0.2
        )

    assert command([active], 0, 0.3) == pytest.approx(0)
    assert command([active], 0, 0.3, 0) == pytest.approx(0.01)
    assert command([active, future], 0, -0.3) == pytest.approx(0)
    assert command([active, future], -0.1, -0.3) == pytest.approx(-0.09)
    assert command([active], 0.4, 0.7) == pytest.approx(0.39)
