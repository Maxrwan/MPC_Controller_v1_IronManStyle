"""Independent NumPy V2 plant, with full planar force rotation and exact a_cmd."""

from dataclasses import dataclass
from math import atan2, cos, isclose, sin

import numpy as np

from apex.models.constants import STANDARD_GRAVITY
from apex.models.errors import VehicleModelValidityError
from apex.models.frenet import frenet_rates, validated_denominator
from apex.models.vehicle.dynamic_bicycle import DynamicBicycle, DynamicDiagnostics
from apex.models.vehicle.load_transfer import validate_axle_loads
from apex.physics_v2.tire import ReducedPacejkaCircle, TirePhysicsV2
from apex.state import ControlIndex as U
from apex.state import StateIndex as S


@dataclass(frozen=True)
class DiagnosticsV2(DynamicDiagnostics):
    front_body_x: float = 0.0
    front_body_y: float = 0.0
    total_body_y: float = 0.0
    yaw_moment: float = 0.0
    longitudinal_balance_residual: float = 0.0


class DynamicBicycleV2(DynamicBicycle):
    """Reuse only input validation/RK4; tire and body evaluation are V2-specific."""

    def __init__(self, parameters, track, *, tire_physics=TirePhysicsV2(), **kwargs):
        if not isinstance(tire_physics, TirePhysicsV2):
            raise ValueError("V2 plant requires V2 tire configuration")
        if "tire_model" in kwargs or "force_allocation" in kwargs:
            raise ValueError("V2 closure requires its explicit tire/allocation composition")
        super().__init__(parameters, track, **kwargs)
        self.tire_physics = tire_physics
        self.front_tire = ReducedPacejkaCircle(
            parameters.tire_road_friction_coefficient, tire_physics.front_shape
        )
        self.rear_tire = ReducedPacejkaCircle(
            parameters.tire_road_friction_coefficient, tire_physics.rear_shape
        )
        if (
            parameters.maximum_steering_angle is None
            or parameters.maximum_steering_angle >= np.pi / 2
        ):
            raise ValueError("V2 requires maximum |steering| < pi/2")

    def _evaluate(self, x, u):
        p, physics = self.parameters, self.tire_physics
        delta, a = float(u[U.DELTA]), float(u[U.A_CMD])
        alpha_f = delta - atan2(x[S.VY] + p.lf * x[S.YAW_RATE], x[S.VX])
        alpha_r = -atan2(x[S.VY] - p.lr * x[S.YAW_RATE], x[S.VX])
        loads = self.load_model.evaluate(p, a)
        validate_axle_loads(loads)
        weight = p.mass * STANDARD_GRAVITY
        if not isclose(loads.front + loads.rear, weight, rel_tol=1e-12, abs_tol=1e-10):
            raise VehicleModelValidityError("V2 load model must conserve mg on a level road")
        # Allocation applies to NET BODY x forces, not wheel-frame Fx.
        front_target = p.mass * a * loads.front / weight
        fxr = p.mass * a * loads.rear / weight
        front = self.front_tire.front_for_body_demand(
            alpha_f,
            p.front_cornering_stiffness,
            loads.front,
            loads.front_static,
            front_target,
            delta,
            physics.demand_margin,
        )
        rear = self.rear_tire.evaluate_combined(
            alpha_r, p.rear_cornering_stiffness, loads.rear, loads.rear_static, fxr
        )
        fxf, fyf, fyr = front.longitudinal_force, front.lateral_force, rear.lateral_force
        front_x = fxf * cos(delta) - fyf * sin(delta)
        front_y = fxf * sin(delta) + fyf * cos(delta)
        total_x = front_x + fxr
        track_s = float(x[S.S_ABS]) % self.track.length
        curvature = self.track.sample(track_s).curvature
        denominator = validated_denominator(curvature, x[S.E_Y], x[S.S_ABS])
        return DiagnosticsV2(
            alpha_f=alpha_f,
            alpha_r=alpha_r,
            fyf=fyf,
            fyr=fyr,
            fzf=loads.front,
            fzr=loads.rear,
            fzf_static=loads.front_static,
            fzr_static=loads.rear_static,
            cf=p.front_cornering_stiffness,
            cr=p.rear_cornering_stiffness,
            cf_eff=front.effective_stiffness,
            cr_eff=rear.effective_stiffness,
            track_s=track_s,
            curvature=curvature,
            frenet_denominator=denominator,
            fx_total=total_x,
            a_cmd=a,
            mu=self.front_tire.mu,
            front_lateral_utilization=abs(fyf) / front.friction_capacity,
            rear_lateral_utilization=abs(fyr) / rear.friction_capacity,
            fx_front=fxf,
            fx_rear=fxr,
            front_friction_capacity=front.friction_capacity,
            rear_friction_capacity=rear.friction_capacity,
            front_lateral_capacity=front.lateral_capacity,
            rear_lateral_capacity=rear.lateral_capacity,
            front_combined_utilization=front.combined_utilization,
            rear_combined_utilization=rear.combined_utilization,
            front_body_x=front_x,
            front_body_y=front_y,
            total_body_y=front_y + fyr,
            yaw_moment=p.lf * front_y - p.lr * fyr,
            longitudinal_balance_residual=total_x - p.mass * a,
        )

    def derivative(self, state, control):
        x, u = self._inputs(state, control)
        d, p = self._evaluate(x, u), self.parameters
        depsi, ds, dey = frenet_rates(
            x[S.VX],
            x[S.VY],
            x[S.YAW_RATE],
            x[S.E_PSI],
            d.curvature,
            d.frenet_denominator,
        )
        result = np.array(
            [
                d.fx_total / p.mass + x[S.YAW_RATE] * x[S.VY],
                d.total_body_y / p.mass - x[S.YAW_RATE] * x[S.VX],
                d.yaw_moment / p.yaw_inertia,
                depsi,
                ds,
                dey,
            ]
        )
        if not np.isfinite(result).all():
            raise VehicleModelValidityError("Nonfinite V2 plant derivative")
        return result
