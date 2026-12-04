"""Independent CasADi derivation of the V2 force closure, never the plant."""

from math import cos

import casadi as ca

from apex.control.mpc.symbolic_model import SymbolicBicycle
from apex.models.constants import STANDARD_GRAVITY
from apex.physics_v2.tire import TirePhysicsV2
from apex.state import StateIndex as S


class SymbolicBicycleV2(SymbolicBicycle):
    def __init__(self, parameters, tire_physics=TirePhysicsV2()):
        parameters.validate_for_dynamic()
        if not isinstance(tire_physics, TirePhysicsV2):
            raise ValueError("V2 prediction requires V2 tires")
        p, self.parameters, self.tire_physics = parameters, parameters, tire_physics
        mu = p.tire_road_friction_coefficient
        if mu is None or mu <= 0 or p.maximum_steering_angle is None:
            raise ValueError("V2 prediction requires mu and steering bound")
        if not 0 < p.maximum_steering_angle < ca.pi / 2:
            raise ValueError("V2 steering bound must be below pi/2")
        self.longitudinal_box_scale = cos(p.maximum_steering_angle)
        self.longitudinal_margin = tire_physics.demand_margin
        x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), ca.SX.sym("curvature")
        vx, vy, r, delta, a = x[0], x[1], x[2], u[0], u[1]
        length = p.lf + p.lr
        fzf0, fzr0 = (
            p.mass * STANDARD_GRAVITY * p.lr / length,
            p.mass * STANDARD_GRAVITY * p.lf / length,
        )
        transfer = p.mass * a * p.cg_height / length
        fzf, fzr = fzf0 - transfer, fzr0 + transfer
        af, ar = delta - ca.atan2(vy + p.lf * r, vx), -ca.atan2(vy - p.lr * r, vx)
        df, dr = mu * fzf, mu * fzr
        bf = (p.front_cornering_stiffness * fzf / fzf0) / (tire_physics.front_shape * df)
        br = (p.rear_cornering_stiffness * fzr / fzr0) / (tire_physics.rear_shape * dr)
        hf = ca.sin(tire_physics.front_shape * ca.atan(bf * af))
        hr = ca.sin(tire_physics.rear_shape * ca.atan(br * ar))
        t, c, s = a / (mu * STANDARD_GRAVITY), ca.cos(delta), ca.sin(delta)
        v = hf * s
        den = c * c + v * v
        rho = ca.sqrt(den - t * t)
        fxf = df * (t * c + v * rho) / den
        capf = df * (c * rho - t * v) / den
        fxr, capr = dr * t, dr * ca.sqrt(1 - t * t)
        fyf, fyr = capf * hf, capr * hr
        body_x, body_y = fxf * c - fyf * s + fxr, fxf * s + fyf * c + fyr
        moment = p.lf * (fxf * s + fyf * c) - p.lr * fyr
        denominator = 1 - k * x[S.E_Y]
        ds = (vx * ca.cos(x[S.E_PSI]) - vy * ca.sin(x[S.E_PSI])) / denominator
        dx = ca.vertcat(
            body_x / p.mass + r * vy,
            body_y / p.mass - r * vx,
            moment / p.yaw_inertia,
            r - k * ds,
            ds,
            vx * ca.sin(x[S.E_PSI]) + vy * ca.cos(x[S.E_PSI]),
        )
        self.derivative = ca.Function("bicycle_v2", [x, u, k], [dx])
        self.loads = ca.Function("loads_v2", [u], [ca.vertcat(fzf, fzr)])
        # A projected demand bound; actual wheel utilization is state dependent.
        self.longitudinal_domain = ca.Function("demand_v2", [u], [ca.vertcat(t / c, t)])
        self.domain = ca.Function("domain_v2", [x, k], [ca.vertcat(vx, denominator)])
        self.tire_diagnostics = ca.Function(
            "tires_v2",
            [x, u],
            [
                ca.vertcat(fxf, fxr, fyf, fyr),
                ca.vertcat(
                    ca.sqrt(fxf * fxf + fyf * fyf) / df, ca.sqrt(fxr * fxr + fyr * fyr) / dr
                ),
            ],
        )
        self.force_balance = ca.Function(
            "balance_v2", [x, u], [ca.vertcat(body_x, body_y, moment), ca.vertcat(capf, capr)]
        )
