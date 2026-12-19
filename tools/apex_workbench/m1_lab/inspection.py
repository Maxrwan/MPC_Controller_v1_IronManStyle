"""Capture native solver inputs and tracker outputs, then evaluate for display."""

import casadi as ca
import numpy as np

from apex.control.m1 import profile
from apex.control.m1.nominal import preview_limit
from apex.control.mpc.cost import (
    SLACK_LINEAR, SLACK_QUADRATIC, stage_components, terminal_cost, tracking_error,
)
from apex.control.trajectory.tracker import LATERAL

REFERENCE = (
    "Track curvature [1/m]", "Left half-width [m]", "Right half-width [m]", "vx reference [m/s]",
    "vy reference [m/s]", "Yaw-rate reference [rad/s]", "Steering reference [rad]",
    "Lateral reference [m]", "Heading reference [rad]", "Planning curvature [1/m]",
    "Fx/m reference [m/s²]",
)
STATES = ("vx [m/s]", "vy [m/s]", "r [rad/s]", "eψ [rad]", "s_abs [m]", "e_y [m]")
INPUTS = ("δ [rad]", "Fx/m [m/s²]")
TERMS = ("state_tracking", "input_reference", "input_increment")


def finite(values):
    return [float(value) if np.isfinite(value) else None for value in np.asarray(values).ravel()]


class SolverCapture:
    def __init__(self, problem, backend):
        self.problem = problem
        self.backend = backend
        self.capture = None

    def solve(self, request):
        result = self.backend.solve(request)
        self.capture = (
            request, result, self.problem.lbg.copy(), self.problem.ubg.copy(),
        )
        return result

    def evaluate(self, prepared, controller):
        if self.capture is None:
            return None
        request, result, lower, upper = self.capture
        self.capture = None
        problem = self.problem
        p = request.parameters
        preview = np.reshape(p[8:-16], (11, 9), order="F")
        terminal = np.reshape(p[-16:], (4, 4), order="F")
        prediction = controller.last_prediction
        stats = result.statistics
        data = dict(
            status=result.status, success=result.success, iterations=stats.get("iterations"),
            solve_wall_s=stats.get("solve_time"), objective_native=stats.get("objective"),
            primal_infeasibility=stats.get("primal_infeasibility"),
            warm_start=controller.last_diagnostics.get("warm_start"),
            reference=preview.T.tolist(), reference_progress_m=prediction["preview_progress"],
            anchor=p[:6].tolist(), previous=p[6:8].tolist(), terminal_matrix=terminal.tolist(),
            guess=[a.T.tolist() for a in problem.unpack(request.initial)],
            constraint_lower=finite(lower), constraint_upper=finite(upper),
            decision_lower=finite(problem.lbx), decision_upper=finite(problem.ubx),
            admission=controller.last_diagnostics.get("optimizer_output_admission"),
        )
        if result.solution is None:
            return data
        raw = np.asarray(result.solution).ravel()
        x, u, slack = problem.unpack(raw)
        objective, constraints = problem.evaluate(raw, p)
        aggregate = dict(zip(problem.component_names, finite(problem.evaluate_components(raw, p))))
        stages = []
        for index in range(9):
            state, ref = ca.DM(x[:, index]), ca.DM(preview[:, index])
            prior = p[6:8] if index == 0 else u[:, index-1]
            terms = (
                dict(zip(TERMS, map(float, stage_components(state, ca.DM(u[:, index]),
                                                           ca.DM(prior), ref, problem.config.costs))))
                if index < 8 else
                {"terminal_tracking": float(problem.config.costs.terminal * terminal_cost(state, ref, terminal))}
            )
            terms.update(
                slack_linear=float(SLACK_LINEAR * ca.sum1(ca.DM(slack[:, index]))),
                slack_quadratic=float(SLACK_QUADRATIC * ca.sumsqr(ca.DM(slack[:, index]))),
            )
            stages.append(dict(error=finite(tracking_error(state, ref)), terms=terms))
        data.update(
            optimized=[x.T.tolist(), u.T.tolist(), slack.T.tolist()],
            objective_recomputed=float(objective), components=aggregate, stages=stages,
            constraints=finite(constraints),
        )
        if prepared.warm_seed is not None:
            admitted = np.frombuffer(prepared.warm_seed, dtype="<f8")
            data["admitted"] = [a.T.tolist() for a in problem.unpack(admitted)]
        return data


class TrackerCapture:
    def __init__(self, tracker):
        self.command = tracker.command
        self.last = None

    def __call__(self, state, nominal_state, nominal_command, gain):
        ordinary, error, correction, desired = self.command(state, nominal_state, nominal_command, gain)
        # Publication replaces ordinary[0] in place with the committed preview result.
        self.last = (state, nominal_state, nominal_command, gain, error, correction,
                     desired, float(ordinary[0]))
        return ordinary, error, correction, desired

    def inspect(self, session, now, previous, proposal):
        if self.last is None:
            return None
        state, nominal_state, nominal, gain, error, correction, desired, ordinary = self.last
        self.last = None
        tracker = session._tracker

        def project(value):
            return float(preview_limit(session._timeline, now, previous, value, tracker,
                                       profile.APPLICATION_DELAY, profile.PREVIEW))

        return dict(
            actual=finite(state), nominal_state=finite(nominal_state), nominal=finite(nominal),
            error=finite(error), lateral_error=finite(error[LATERAL]), gain=finite(gain),
            lateral_feedback_terms=finite(-gain*error[LATERAL]),
            longitudinal_correction_mps2=float(correction[1]),
            desired=finite(desired), previous_steering_rad=previous,
            magnitude_limited_rad=float(np.clip(desired[0], tracker.lower[0], tracker.upper[0])),
            ordinary_slew_limited_rad=ordinary,
            preview_rad=[project(-np.inf), project(np.inf)],
            proposed=proposal,
        )
