"""Experiment C's sampled native steering endpoint for the HF-W1 L2 force map."""

from dataclasses import dataclass
from math import isfinite
from time import perf_counter
from types import SimpleNamespace

import numpy as np
import slipx

from apex.control.m1 import profile

from ..plant import FORCE_TOL_N, MODE_A, NS, PlantFailure, SlipXPlant, _stage

SLIPX_GRAVITY = 9.80665  # pinned SlipX slipx/math.hpp


def matched_parameters(vehicle):
    """Set the effective L2 inputs, after the reference-car loader's load conversion."""
    vehicle.validate_for_dynamic()
    p = slipx.load_reference_car().params_for_tier(slipx.Tier.L2_DoubleTrack)
    # Keep the unused inertia entries consistent with upstream's validity check.
    inertia_ratio = vehicle.yaw_inertia / p.izz
    p.ixx *= inertia_ratio
    p.iyy *= inertia_ratio
    p.izz = vehicle.yaw_inertia
    p.mass = vehicle.mass
    p.lf, p.lr, p.h_cog = vehicle.lf, vehicle.lr, vehicle.cg_height
    p.steer_max = vehicle.maximum_steering_angle
    # L2 accepts axle slopes and divides them by two for its individual tires.
    p.c_alpha_f, p.c_alpha_r = vehicle.front_cornering_stiffness, vehicle.rear_cornering_stiffness
    p.mu_clip = vehicle.tire_road_friction_coefficient
    for tire in (p.tyre_front, p.tyre_rear):
        tire.mu_x0 = tire.mu_y0 = vehicle.tire_road_friction_coefficient
    p.layout = slipx.DriveLayout.AllWheelDrive
    if p.validate() is not None or abs(p.wheelbase - vehicle.wheelbase) > 1e-12:
        raise ValueError("Invalid isolated SlipX Experiment C vehicle mapping")
    return p


def parameter_register(p):
    axle_slopes = (p.c_alpha_f, p.c_alpha_r)
    nominal_loads = tuple(p.mass * SLIPX_GRAVITY * arm / (2 * p.wheelbase) for arm in (p.lr, p.lf))
    return dict(
        mass_kg=p.mass, yaw_inertia_kg_m2=p.izz, lf_m=p.lf, lr_m=p.lr, wheelbase_m=p.wheelbase,
        cg_height_m=p.h_cog, steering_limit_rad=p.steer_max,
        axle_slope_n_rad=axle_slopes, per_tire_slope_n_rad=tuple(slope / 2 for slope in axle_slopes),
        nominal_contact_load_n=nominal_loads,
        front_track_m=p.track_front, rear_track_m=p.track_rear, wheel_radius_m=p.wheel_radius,
        c_kappa_n_per_slip=p.c_kappa, differential=p.differential.name,
        drive_layout=p.layout.name, axle_demand_fraction=(0.5, 0.5),
        tires=[dict(mu_x0=t.mu_x0, mu_y0=t.mu_y0, load_exponent=t.k_mu,
                    relaxation_m=t.relax_length, shape_c=t.shape_c, curvature_e=t.curvature_e)
               for t in (p.tyre_front, p.tyre_rear)],
    )


@dataclass(frozen=True)
class LatchTrial:
    at_ns: int
    previous: tuple
    command: tuple
    steering_state: object
    stage: dict


class DiscreteSlipX(SlipXPlant):
    """Discrete steer at the native event, then a zero-order hold at every stage."""

    def __init__(self, parameters, track, record, *, max_step_ns=1_000_000):
        super().__init__(track, MODE_A, max_step_ns=max_step_ns)
        self.parameters = matched_parameters(parameters)
        self.model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, self.parameters)
        self.record = record
        self.held = None
        self.latch_ns = None
        self._diagnostic_stage = None

    def reset(self, state):
        super().reset(state, steer=0.0)
        # Keep the exact common external initial Frenet vector. The HF-W1
        # reset already checked its projection using the initialized world pose.
        self.truth = tuple(map(float, state))
        self.held = (0.0, 0.0)
        self.latch_ns = 0
        trial = self._preflight(self.held, 0)
        self._diagnostic_stage = trial.stage
        self.record("slipx_initial", t=0, state=list(self.truth),
                    alpha_lag=list(self._state.alpha_lag), omega_w=list(self._state.omega_w),
                    parameters=parameter_register(self.parameters))
        return self.truth

    def _preflight(self, command, t_ns):
        if type(t_ns) is not int or t_ns != self.time_ns or t_ns < self.latch_ns:
            raise PlantFailure("native_latch_time")
        u = self._input(command)
        native = (u.steer_cmd, u.accel_cmd)
        if abs(native[0] - self.held[0]) > profile.PHYSICAL_RATE * (t_ns - self.latch_ns) / NS + 1e-10:
            raise PlantFailure("native_sampled_steering_increment")
        candidate = self._state.copy()
        candidate.steer = native[0]
        candidate.steer_rate = 0.0
        diagnostic = slipx.StepDiagnostics()
        start = perf_counter()
        self.model.step(candidate, u, 0.0, diagnostic)
        model_wall = perf_counter() - start
        stage = _stage(diagnostic.apex_stages[0])
        residual = None if stage["body_fx"] is None else stage["body_fx"] - self.parameters.mass * native[1]
        self.record("slipx_latch_preflight", t=t_ns, native=list(native), residual_n=residual,
                    model_wall_s=model_wall, stage=stage)
        if stage["status"] != "ok":
            raise PlantFailure(stage["status"], [stage])
        if abs(residual) > FORCE_TOL_N or stage["steer"] != native[0]:
            raise PlantFailure("native_preflight_identity", [stage])
        return LatchTrial(t_ns, self.held, native, candidate, stage)

    def prepare_latch(self, native, t_ns):
        """Validate the intended actuator value without publishing or changing plant state."""
        if self.held is None or type(t_ns) is not int or t_ns <= self.latch_ns:
            raise PlantFailure("native_latch_time")
        return self._preflight(native, t_ns)

    def commit_latch(self, trial):
        if trial.at_ns != self.time_ns or trial.at_ns <= self.latch_ns or trial.previous != self.held:
            raise PlantFailure("stale_native_preflight")
        self._state = trial.steering_state
        self.held, self.latch_ns = trial.command, trial.at_ns
        self._diagnostic_stage = trial.stage

    def latch(self, native, t_ns):
        self.commit_latch(self.prepare_latch(native, t_ns))

    def step(self, state, control, dt):
        if tuple(control) != self.held or self._state.steer != self.held[0]:
            raise PlantFailure("native_hold_mismatch")
        start = perf_counter()
        try:
            endpoint = super().step(state, control, dt)
        except PlantFailure as error:
            self.record("slipx_interval_rejected", t=self.time_ns, reason=error.reason,
                        native=list(control), trials=error.trials, wall_s=perf_counter() - start)
            raise
        wall = perf_counter() - start
        step = self._last
        stages = [stage for substep in step["substeps"] for stage in substep["stages"]]
        self._diagnostic_stage = stages[-1]
        self.record("slipx_interval", t=step["start_ns"], wall_s=wall,
                    inverse_evaluations=sum(s["evaluations"] for s in stages),
                    max_residual_n=max(abs(s["body_fx"] - step["requested_body_force_n"]) for s in stages),
                    **step)
        return np.asarray(endpoint)

    def diagnostics(self, state, control):
        if tuple(state) != self.truth or tuple(control) != self.held:
            raise PlantFailure("stale_slipx_diagnostics")
        sample = self._diagnostic_stage
        if sample is None or any(v is None or not isfinite(v) for v in sample["utilization"]):
            raise PlantFailure("invalid_slipx_utilization")
        return SimpleNamespace(
            front_combined_utilization=max(sample["utilization"][:2]),
            rear_combined_utilization=max(sample["utilization"][2:]),
            alpha_f=sum(sample["alpha"][:2]) / 2, alpha_r=sum(sample["alpha"][2:]) / 2,
            fx_front=sum(sample["fx"][:2]), fx_rear=sum(sample["fx"][2:]),
            fyf=sum(sample["fy"][:2]), fyr=sum(sample["fy"][2:]),
        )
