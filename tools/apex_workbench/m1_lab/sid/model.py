"""Frozen V2 propagation over a straight chart for offline CG observations."""

from dataclasses import asdict, replace
from math import ceil

import numpy as np

from apex.control.m1 import profile
from apex.physics_v2.config import identity
from apex.track.base import TrackSample

from ..assets.independent_v2 import DynamicBicycleV2
from ..treatments import vehicle
from .data import number

ADJUSTABLE = {
    "front_cornering_stiffness": (15., 100., "N/rad", "Front axle small-slip force slope"),
    "rear_cornering_stiffness": (15., 100., "N/rad", "Rear axle small-slip force slope"),
    "tire_road_friction_coefficient": (0.4, 1.8, "1", "Tire force capacity coefficient"),
    "yaw_inertia": (0.008, 0.075, "kg m^2", "CG yaw inertia"),
    "cg_height": (0., 0.15, "m", "Longitudinal load-transfer lever arm"),
    "front_shape": (1., 1.6, "1", "V2 front tire slip-curve shape"),
    "rear_shape": (1., 1.6, "1", "V2 rear tire slip-curve shape"),
}
FIXABLE = {
    "mass": (0.5, 10., "kg", "Independently measured mass"),
    "lf": (0.05, 0.40, "m", "CG to front axle"),
    "lr": (0.05, 0.40, "m", "CG to rear axle"),
}
PARAMETERS = ADJUSTABLE | FIXABLE
INTEGRATION_STEP = 0.01


class StraightChart:
    """Local geometric chart, with no track-corridor or Planning reference."""

    length = 1000.0

    def sample(self, s):
        return TrackSample(s, s, 0.0, 0.0, 0.0, self.length, self.length)


def config(values):
    if values.keys() - PARAMETERS.keys():
        raise ValueError("Unknown SID parameter")
    p, tire, _, base_sha = vehicle()
    clean = {}
    for key, proposed in values.items():
        v = number(proposed, key)
        lo, hi, unit, _ = PARAMETERS[key]
        if not lo <= v <= hi:
            raise ValueError(f"{key} requires [{lo:g}, {hi:g}] {unit}")
        clean[key] = v
    shape = {k: v for k, v in clean.items() if k in ("front_shape", "rear_shape")}
    rigid = {k: v for k, v in clean.items() if k not in shape}
    if {"lf", "lr"} & rigid.keys():
        rigid["wheelbase"] = rigid.get("lf", p.lf) + rigid.get("lr", p.lr)
    p, tire = replace(p, **rigid), replace(tire, **shape)
    p.validate_for_dynamic()
    effective = dict(vehicle=asdict(p), tire=asdict(tire))
    return p, tire, dict(effective, sha256=identity(effective), baseline_sha256=base_sha)


def defaults():
    p, tire, _ = config({})
    return {key: getattr(p, key) if hasattr(p, key) else getattr(tire, key) for key in PARAMETERS}


def propagation(values, record, guard, *, diagnostics=False):
    p, tire, effective = config(values)
    plant = DynamicBicycleV2(p, StraightChart(), tire_physics=tire, v_dynamic_min=profile.MIN_SPEED)
    state = np.asarray(record["initial"], dtype=float)
    elapsed = record["time_s"]
    commands = record["applied"]
    result = []
    for i, (t, command) in enumerate(zip(elapsed, commands, strict=True)):
        if i % 16 == 0:
            guard()
        try:
            if i:
                dt = t-elapsed[i-1]
                prior = commands[i-1]
                if abs(command[0]-prior[0]) > p.maximum_steering_rate*dt + 1e-10:
                    raise ValueError("Applied steering history exceeds V2 slew bound")
                count = max(1, ceil(dt / INTEGRATION_STEP - 1e-10))
                for _ in range(count):
                    state = plant.step(state, prior, dt/count)
            d = plant.diagnostics(state, command)
        except (ValueError, RuntimeError, ArithmeticError) as error:
            return dict(rows=result, failure=dict(time_s=t, row=i, reason=str(error),
                         attempted_command=list(command), interval_start_s=elapsed[max(0, i-1)],
                         interval_hold=list(commands[max(0, i-1)])), effective=effective)
        vx, vy, r, e_psi, s_abs, e_y = map(float, state)
        row = dict(vx=vx, vy=vy, r=r, e_psi=e_psi, s_abs=s_abs, e_y=e_y,
                   body_ax=d.fx_total/p.mass, body_ay=d.total_body_y/p.mass)
        if diagnostics:
            row["tire"] = dict(front_slip=d.alpha_f, rear_slip=d.alpha_r, front_fy=d.fyf, rear_fy=d.fyr,
                                front_fx=d.fx_front, rear_fx=d.fx_rear,
                                front_utilization=d.front_combined_utilization,
                                rear_utilization=d.rear_combined_utilization)
        result.append(row)
    return dict(rows=result, failure=None, effective=effective)
