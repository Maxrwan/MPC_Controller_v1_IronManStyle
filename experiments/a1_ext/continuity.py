"""Experimental objective-only wrapper; original dynamics/constraints are delegated."""

from dataclasses import dataclass

import casadi as ca
import numpy as np

from apex.control.mpc.cost import INPUT_WEIGHTS, STATE_WEIGHTS


@dataclass(frozen=True)
class ContinuitySettings:
    state: float = 0.0
    control: float = 0.0

    def __post_init__(self):
        if any(
            isinstance(v, bool) or not np.isfinite(v) or v < 0 for v in (self.state, self.control)
        ):
            raise ValueError("Finite nonnegative continuity coefficients required")

    @classmethod
    def variant(cls, name):
        return cls(*{"C": (0.0, 0.0), "E": (0.1, 0.0), "F": (0.0, 0.1), "G": (0.1, 0.1)}[name])


def kernel(time, center, width):
    return max(0.0, 1.0 - abs(time - center) / width)


def kernel_integral(time, center, width):
    u = (time - center) / width
    if u <= -1:
        return 0.0
    if u <= 0:
        return width * 0.5 * (u + 1) ** 2
    if u < 1:
        return width * (0.5 + u - 0.5 * u * u)
    return width


def targets(packet, time, estimate, n, dt):
    """Only release-known nominal lookup; no future measurement/model propagation."""
    if not np.isfinite([time, estimate]).all() or min(time, estimate) < 0:
        raise ValueError("Invalid release/causal estimate")
    old_x, old_u = np.zeros((6, n + 1)), np.zeros((2, n))
    wx, wu = np.zeros(n + 1), np.zeros(n)
    reasons = []
    for k in range(n + 1):
        offset = k * dt
        sx = 0.0 if k == 0 else kernel(offset, estimate, 2 * dt)
        su = (
            (
                (
                    kernel_integral(offset + dt, estimate, 2 * dt)
                    - kernel_integral(offset, estimate, 2 * dt)
                )
                / dt
            )
            if k < n
            else 0.0
        )
        if not sx and not su:
            continue
        if (
            packet is None
            or not packet.valid
            or packet.actual_completion_time > time + 1e-10
            or time + offset < packet.timestamps[0] - 1e-10
            or time + offset > packet.horizon_end_time + 1e-10
        ):
            reasons.append(dict(node=k, reason="no_release_known_old_sample"))
            continue
        x, u, _ = packet.sample(time + offset)
        old_x[:, k], wx[k] = x, sx
        if k < n:
            old_u[:, k], wu[k] = u, su
    vector = np.r_[old_x.ravel(order="F"), old_u.ravel(order="F"), wx, wu]
    vector.setflags(write=False)
    return vector, dict(
        release_time=time,
        estimated_handoff_time=time + estimate,
        old_plan_id=None if packet is None else packet.plan_id,
        state_weights=wx.tolist(),
        input_weights=wu.tolist(),
        coverage_exclusions=reasons,
        state_times=(time + np.arange(n + 1) * dt).tolist(),
        old_states=old_x.T.tolist(),
        old_inputs=old_u.T.tolist(),
        alignment="causal original-time grid; no future measured state",
    )


class ContinuityProblem:
    """Add parameters/objective terms only to an independently constructed base NLP."""

    def __init__(self, base, settings):
        self.base, self.settings = base, settings
        self.original_parameter_count = int(base.nlp["p"].numel())
        n = base.config.horizon
        self.extra_count = 6 * (n + 1) + 2 * n + (n + 1) + n
        extra = ca.MX.sym("continuity_reference", self.extra_count)
        p = ca.vertcat(base.nlp["p"], extra)
        z = base.nlp["x"]
        x = ca.reshape(z[: base.nx], 6, n + 1)
        u = ca.reshape(z[base.nx : base.nx + base.nu], 2, n)
        cursor = 6 * (n + 1)
        ox = ca.reshape(extra[:cursor], 6, n + 1)
        ou = ca.reshape(extra[cursor : cursor + 2 * n], 2, n)
        cursor += 2 * n
        wx = extra[cursor : cursor + n + 1]
        cursor += n + 1
        wu = extra[cursor : cursor + n]
        c = base.config.costs
        q = np.array(
            [
                STATE_WEIGHTS[0] * c.speed,
                STATE_WEIGHTS[1] * c.dynamic * c.alpha_vy,
                STATE_WEIGHTS[2] * c.dynamic * c.alpha_r,
                STATE_WEIGHTS[3] * c.lateral,
                0.0,
                STATE_WEIGHTS[4] * c.lateral,
            ]
        )
        r = INPUT_WEIGHTS * c.control
        jx, ju = 0, 0
        for k in range(n + 1):
            e = x[:, k] - ox[:, k]
            e = ca.vertcat(e[:3], ca.atan2(ca.sin(e[3]), ca.cos(e[3])), e[4:])
            jx += wx[k] * ca.dot(q * e, e)
            if k < n:
                d = u[:, k] - ou[:, k]
                ju += wu[k] * ca.dot(r * d, d)
        sx, su = settings.state * jx, settings.control * ju
        total = base.nlp["f"] + sx + su
        self.nlp = {**base.nlp, "p": p, "f": total}
        self.evaluate = ca.Function("continuity_nlp", [z, p], [total, base.nlp["g"]])
        values = base.evaluate_components(z, base.nlp["p"])
        names = [name for name in base.component_names if name != "total"]
        components = [values[base.component_names.index(name)] for name in names]
        self.component_names = tuple(
            names + ["inter_trajectory_state", "inter_trajectory_input", "total"]
        )
        self.evaluate_components = ca.Function(
            "continuity_components", [z, p], [ca.vertcat(*components, sx, su, total)]
        )
        self.evaluate_penalty = ca.Function("continuity_penalty", [z, p], [ca.vertcat(sx, su)])
        self.bound = False
        self.payload = np.zeros(self.extra_count)
        self.last_binding = None

    def __getattr__(self, name):
        return getattr(self.base, name)

    def bind(self, packet, time, estimate):
        self.payload, self.last_binding = targets(
            packet, time, estimate, self.config.horizon, self.config.dt
        )
        self.bound = True
        return self.last_binding

    def parameter_vector(self, state, previous, preview, terminal_p):
        if not self.bound:
            raise ValueError("Continuity target must be bound for this preparation")
        self.bound = False
        return np.r_[self.base.parameter_vector(state, previous, preview, terminal_p), self.payload]


def augment(base, settings):
    if settings.state == 0 and settings.control == 0:
        return base  # Exact disabled-C objective/parameters/solver construction.
    return ContinuityProblem(base, settings)
