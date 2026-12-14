"""Nominal reserve overlay. The accepted V2 model and actual tracker retain authority."""

from dataclasses import dataclass
from numbers import Real

import casadi as ca
import numpy as np

from experiments.a1.runtime import constraint_labels

from .persistent import check


@dataclass(frozen=True)
class Reserve:
    utilization: float = 0.80
    steering: float = 0.90
    steering_rate: float = 0.90
    longitudinal: float = 0.90

    def __post_init__(self):
        values = vars(self)
        check(
            all(
                isinstance(v, Real) and not isinstance(v, bool) and 0 < v <= 1
                for v in values.values()
            ),
            "AC-RESERVE-CONFIG-01",
            "nominal reserve profile",
            "finite real fractions in (0, 1]",
            values,
            "configure nominal-only limits",
        )


class ReservedProblem:
    def __init__(self, base, reserve):
        self.base, self.reserve = base, reserve
        self.lbx, self.ubx = base.lbx.copy(), base.ubx.copy()
        self.lbg, self.ubg = base.lbg.copy(), base.ubg.copy()
        command_fractions = np.tile([reserve.steering, reserve.longitudinal], base.config.horizon)
        for limits in (self.lbx, self.ubx):
            limits[base.nx : base.nx + base.nu] *= command_fractions
        names = constraint_labels(base)
        for i, label in enumerate(names):
            if label.endswith(".steering_increment"):
                self.lbg[i] *= reserve.steering_rate
                self.ubg[i] *= reserve.steering_rate
        n = base.config.horizon
        z, p = base.nlp["x"], base.nlp["p"]
        states = ca.reshape(z[: base.nx], 6, n + 1)
        controls = ca.reshape(z[base.nx : base.nx + base.nu], 2, n)
        # The runtime packs initial state, preceding input, then the existing preview.
        preview_columns = base.config.horizon + 1
        preview_width = (p.numel() - 8 - 16) // preview_columns
        preview = ca.reshape(
            p[8 : 8 + preview_width * preview_columns], preview_width, preview_columns
        )
        rows = []
        for k in range(n):
            command = controls[:, k]
            _, stages = base.transition(states[:, k], command, preview[0, k])
            # First stage covers the shooting node. The accepted next shooting state
            # receives its left-limit input. The next interval checks its right side.
            qualified = ca.horzcat(stages, states[:, k + 1])
            for j in range(qualified.shape[1]):
                rows.append(axle_margin(base.model, qualified[:, j], command, reserve.utilization))
        added = ca.vertcat(*rows)
        self.lbg = np.r_[self.lbg, np.full(added.numel(), -np.inf)]
        self.ubg = np.r_[self.ubg, np.zeros(added.numel())]
        self.inequality_count = base.inequality_count + added.numel()
        full = ca.vertcat(base.nlp["g"], added)
        self.nlp = dict(base.nlp, g=full)
        self.evaluate = ca.Function("evaluate_reserved_nlp", [z, p], [base.nlp["f"], full])

    def __getattr__(self, name):
        return getattr(self.base, name)


def axle_margin(model, state, command, utilization):
    force, _ = model.tire_diagnostics(state, command)
    load = model.loads(command)
    mu = model.parameters.tire_road_friction_coefficient
    return ca.vertcat(
        force[0] ** 2 + force[2] ** 2 - (utilization * mu * load[0]) ** 2,
        force[1] ** 2 + force[3] ** 2 - (utilization * mu * load[1]) ** 2,
    )
