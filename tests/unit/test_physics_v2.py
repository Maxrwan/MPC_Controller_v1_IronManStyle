"""Mechanics, force closure, independent transcriptions and optimizer domains."""

from dataclasses import replace
from math import cos, sin
from pathlib import Path

import casadi as ca
import numpy as np
import pytest

from apex.control.mpc.problem import MPCConfig, MPCProblem
from apex.models.constants import STANDARD_GRAVITY as G
from apex.models.errors import VehicleModelValidityError
from apex.physics_v2.config import load_configuration
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.symbolic import SymbolicBicycleV2
from apex.physics_v2.tire import ReducedPacejkaCircle, TirePhysicsV2

ROOT = Path(__file__).resolve().parents[2]


def test_configuration_identity_and_unknowns():
    p, tire, raw, digest = load_configuration(ROOT / "configs/vehicles/physics_refinement_v2.json")
    assert p.mass == 2 and tire.front_shape == 1.3 and len(digest) == 64
    assert raw["parameters"]["vehicle_width"]["category"] == "unknown"
    assert all(e["category"] != "measured" for e in raw["parameters"].values())


def test_legacy_candidate_mixing_refused(dynamic_vehicle, straight_geometry):
    from apex.control.mpc.symbolic_model import SymbolicBicycle
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle

    with pytest.raises(ValueError, match="Legacy plant"):
        DynamicBicycle(dynamic_vehicle, straight_geometry, tire_physics=TirePhysicsV2())
    with pytest.raises(ValueError, match="Legacy prediction"):
        SymbolicBicycle(dynamic_vehicle, TirePhysicsV2())
    with pytest.raises(ValueError, match="explicit independent"):
        MPCProblem(dynamic_vehicle, MPCConfig(tire_physics=TirePhysicsV2()))


@pytest.mark.parametrize("mu", [0.4, 1.0, 1.4])
def test_friction_dependence_and_independent_axles(dynamic_vehicle, straight_geometry, mu):
    p = replace(dynamic_vehicle, tire_road_friction_coefficient=mu)
    physics = TirePhysicsV2(front_shape=1.1, rear_shape=1.5)
    plant = DynamicBicycleV2(p, straight_geometry, tire_physics=physics)
    symbolic = SymbolicBicycleV2(p, physics)
    x, u = np.array([3, 0.08, 0.4, 0, 1, 0]), np.array([-0.2, -2.0])
    np.testing.assert_allclose(
        plant.derivative(x, u), np.asarray(symbolic.derivative(x, u, 0)).ravel(), atol=1e-10
    )
    tire = ReducedPacejkaCircle(mu, 1.3)
    d = tire.evaluate_combined(1e-8, 45, 10, 10, 0)
    assert d.lateral_force / 1e-8 == pytest.approx(45, rel=1e-12)
    assert d.friction_capacity == pytest.approx(mu * 10)


@pytest.mark.parametrize("shape", [1.0, 1.3, 1.6])
def test_tire_small_slip_peak_symmetry_and_load(shape):
    tire = ReducedPacejkaCircle(1, shape)
    for load in (1e-8, 4, 9.81, 16):
        for demand in (-0.99, 0, 0.8):
            fx = demand * load
            result = tire.evaluate_combined(1e-8, 45, load, 9.81, fx)
            assert result.lateral_force / 1e-8 == pytest.approx(
                45 * load / 9.81 * np.sqrt(1 - demand**2), rel=1e-12
            )
            for alpha in (0, 0.05, 0.5, 5):
                a = tire.evaluate_combined(alpha, 45, load, 9.81, fx)
                b = tire.evaluate_combined(-alpha, 45, load, 9.81, fx)
                assert a.lateral_force == -b.lateral_force
                assert a.combined_utilization <= 1 + 1e-12
        if shape > 1:
            peak_alpha = shape * load / (45 * load / 9.81) * np.tan(np.pi / (2 * shape))
            peak = tire.evaluate_combined(peak_alpha, 45, load, 9.81, 0)
            assert peak.lateral_force == pytest.approx(load)
            assert tire.evaluate_combined(10 * peak_alpha, 45, load, 9.81, 0).lateral_force < load


@pytest.mark.parametrize("delta", [-0.4, -0.2, 0, 0.2, 0.4])
@pytest.mark.parametrize("a", [-3, 0, 2])
@pytest.mark.parametrize("asymmetric", [False, True])
def test_newton_euler_and_parity(dynamic_vehicle, straight_geometry, delta, a, asymmetric):
    p = dynamic_vehicle
    if asymmetric:
        p = replace(p, lf=0.11, lr=0.19, front_cornering_stiffness=38, rear_cornering_stiffness=53)
    plant, symbolic = DynamicBicycleV2(p, straight_geometry), SymbolicBicycleV2(p)
    x, u = np.array([3, 0.12, 0.5, 0.03, 1, 0.04]), np.array([delta, a])
    d, dx = plant.diagnostics(x, u), plant.derivative(x, u)
    assert d.fzf + d.fzr == pytest.approx(p.mass * G)
    assert d.fx_total == pytest.approx(p.mass * a, abs=1e-12)
    assert d.front_body_x == pytest.approx(d.fzf / G * a, abs=1e-12)
    assert dx[0] - x[1] * x[2] == pytest.approx(a, abs=1e-12)
    assert p.mass * (dx[1] + x[0] * x[2]) == pytest.approx(
        d.fx_front * sin(delta) + d.fyf * cos(delta) + d.fyr
    )
    assert p.yaw_inertia * dx[2] == pytest.approx(
        p.lf * (d.fx_front * sin(delta) + d.fyf * cos(delta)) - p.lr * d.fyr
    )
    assert max(d.front_combined_utilization, d.rear_combined_utilization) <= 1 + 1e-12
    np.testing.assert_allclose(
        dx, np.asarray(symbolic.derivative(x, u, 0)).ravel(), atol=1e-10, rtol=0
    )
    forces, util = symbolic.tire_diagnostics(x, u)
    np.testing.assert_allclose(
        np.asarray(forces).ravel(), [d.fx_front, d.fx_rear, d.fyf, d.fyr], atol=1e-10, rtol=0
    )
    if delta == 0:
        assert d.fx_front + d.fx_rear == pytest.approx(p.mass * a)
        assert d.front_body_y == d.fyf


def test_mirror_symmetry(dynamic_vehicle, straight_geometry):
    plant = DynamicBicycleV2(dynamic_vehicle, straight_geometry)
    mirror = np.array([1, -1, -1, -1, 1, -1])
    x, u = np.array([3, 0.12, 0.5, 0.03, 1, 0.04]), np.array([0.2, -1])
    np.testing.assert_allclose(
        plant.derivative(x * mirror, u * [-1, 1]), plant.derivative(x, u) * mirror, atol=1e-12
    )


def test_jacobians_and_equivalent_geometry_rk4(dynamic_vehicle, analytic_circle):
    p = dynamic_vehicle
    plant, symbolic = DynamicBicycleV2(p, analytic_circle), SymbolicBicycleV2(p)
    x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), 0.2
    z = ca.vertcat(x, u)
    jac = ca.Function("v2_test_jacobian", [x, u], [ca.jacobian(symbolic.derivative(x, u, k), z)])
    for a in (-2.9, 0, 1.9):
        for delta in (-0.35, 0.0, 0.35):
            state, command = np.array([3, 0.1, 0.5, 0.03, 1, 0.04]), np.array([delta, a])
            point = np.r_[state, command]
            numerical = []
            for j in range(8):
                h = 1e-6
                dz = np.eye(8)[j] * h
                plus, minus = point + dz, point - dz
                numerical.append(
                    (plant.derivative(plus[:6], plus[6:]) - plant.derivative(minus[:6], minus[6:]))
                    / (2 * h)
                )
            np.testing.assert_allclose(
                np.asarray(jac(state, command)), np.array(numerical).T, rtol=2e-5, atol=2e-6
            )
            independent = state.copy()
            for _ in range(4):
                independent = plant.step(independent, command, 0.025)
            predicted, _ = symbolic.rk4(0.1, 4)(state, command, k)
            np.testing.assert_allclose(
                independent, np.asarray(predicted).ravel(), atol=1e-10, rtol=0
            )


def test_domain_boundary_and_optimizer_trial_box(dynamic_vehicle):
    p = replace(dynamic_vehicle, maximum_acceleration=12, maximum_braking_deceleration=12)
    model = SymbolicBicycleV2(p)
    problem = MPCProblem(
        p,
        MPCConfig(horizon=8, dt=0.1, substeps=4, tire_physics=TirePhysicsV2()),
        prediction_model=model,
    )
    x, u = ca.SX.sym("x", 6), ca.SX.sym("u", 2)
    jac = ca.Function(
        "boundary_jac", [x, u], [ca.jacobian(model.derivative(x, u, 0), ca.vertcat(x, u))]
    )
    lo, hi = problem.lbx[problem.nx : problem.nx + 2], problem.ubx[problem.nx : problem.nx + 2]
    for a in (lo[1], hi[1]):
        for delta in (-0.4, 0, 0.4):
            assert np.isfinite(jac([3, 0.1, 0.5, 0, 1, 0], [delta, a])).all()
            assert (
                np.max(abs(np.asarray(model.longitudinal_domain([delta, a])))) <= 1 - 1e-4 + 1e-14
            )
    tire = ReducedPacejkaCircle(1, 1.3)
    with pytest.raises(VehicleModelValidityError):
        tire.front_for_body_demand(0.2, 45, 10, 10, 10, 0.4, 1e-4)
