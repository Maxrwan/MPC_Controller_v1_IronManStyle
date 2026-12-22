"""Prospective numerical screen for the bounded Levine smoke, outside the NLP."""

import casadi as ca
import numpy as np

PROGRESS_M = (7.9, 17.0)
FORWARD_MPS = (0.65, 1.50)
MIN_DENOMINATOR = 0.50
FAST_REAL_PER_S = -20.0
STEP_S = 0.0125


class NumericalNeighborhood:
    def __init__(self, model):
        x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), ca.SX.sym("k")
        derivative = model.derivative(x, u, k)
        self.jacobian = ca.Function(
            "levine_qualification_A", [x, u, k], [ca.jacobian(derivative, x)]
        )
        self.reset()

    def reset(self):
        self.samples = 0
        self.min_vx, self.max_vx = np.inf, -np.inf
        self.min_s, self.max_s = np.inf, -np.inf
        self.min_denominator, self.max_fast_gain = np.inf, 0.0

    def observe(self, state, command, curvature):
        vx, progress, ey = state[0], state[4], state[5]
        denom = 1 - curvature * ey
        if (
            not np.isfinite(state).all()
            or not np.isfinite(command).all()
            or not np.isfinite(curvature)
            or not PROGRESS_M[0] <= progress <= PROGRESS_M[1]
            or not FORWARD_MPS[0] <= vx <= FORWARD_MPS[1]
            or denom < MIN_DENOMINATOR
        ):
            raise ValueError(f"LEVINE_NUMERICAL_NEIGHBORHOOD: vx={vx}, s={progress}, D={denom}")
        modes = np.linalg.eigvals(np.asarray(self.jacobian(state, command, curvature)))
        z = STEP_S * modes[modes.real <= FAST_REAL_PER_S]
        gain = float(np.max(np.abs(1 + z + z**2 / 2 + z**3 / 6 + z**4 / 24), initial=0.0))
        if not np.isfinite(gain) or gain >= 1:
            raise ValueError(f"LEVINE_NUMERICAL_FAST_MODE: vx={vx}, s={progress}, gain={gain}")
        self.samples += 1
        self.min_vx, self.max_vx = min(self.min_vx, vx), max(self.max_vx, vx)
        self.min_s, self.max_s = min(self.min_s, progress), max(self.max_s, progress)
        self.min_denominator = min(self.min_denominator, denom)
        self.max_fast_gain = max(self.max_fast_gain, gain)

    def summary(self):
        return {
            "samples": self.samples,
            "vx_range_mps": [float(self.min_vx), float(self.max_vx)],
            "progress_range_m": [float(self.min_s), float(self.max_s)],
            "min_frenet_denominator": float(self.min_denominator),
            "max_fast_substep_gain": self.max_fast_gain,
        }

    def prediction(self, problem, packet):
        """Screen the admitted knots and every prediction stage at its own held input."""
        self.reset()
        for k, (state, command, kappa) in enumerate(
            zip(packet.states[:-1], packet.controls, packet.curvatures[:-1])
        ):
            _, stages = problem.transition(state, command, kappa)
            for j, row in enumerate(np.asarray(stages).T):
                try:
                    self.observe(row, command, kappa)
                except ValueError as error:
                    raise ValueError(f"interval {k}, stage {j}: {error}") from error
        self.observe(packet.states[-1], packet.controls[-1], packet.curvatures[-1])
        for stamp in packet.gain_times:
            state, command, _ = packet.sample(stamp)
            self.observe(state, command, packet.curvature(stamp))
        return self.summary()


def reference_screen(model, track, reference):
    """Coupled local Jacobian screen of sampled geometric reference states."""
    screen = NumericalNeighborhood(model)
    for progress in np.linspace(*PROGRESS_M, 183):
        geom, target = track.sample(progress), reference.sample(progress)
        for vx in (FORWARD_MPS[0], 0.75, 1.0, 1.25, FORWARD_MPS[1]):
            k_ref = target["kappa_ref_1pm"]
            state = [vx, 0.0, vx * k_ref, target["e_psi_ref_rad"], progress, target["e_y_ref_m"]]
            command = [np.arctan(model.parameters.wheelbase * k_ref), target["a_ref_mps2"]]
            screen.observe(state, command, geom.curvature)
    return screen.summary()
