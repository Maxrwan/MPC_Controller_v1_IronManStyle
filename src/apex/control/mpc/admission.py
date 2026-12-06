"""Narrow boundary restoration of optimizer output; never of measured state."""

import numpy as np

from apex.models.frenet import FRENET_DENOMINATOR_MIN
from apex.models.tire.grip import LONGITUDINAL_MARGIN
from apex.models.vehicle.dynamic_bicycle import DYNAMIC_SPEED_TOLERANCE
from apex.models.vehicle.load_transfer import MIN_AXLE_LOAD
from apex.state import StateIndex as S
from apex.state import state_vector

# Existing controller feasibility tolerances, unchanged by this contract.
CONSTRAINT_TOLERANCE = 1e-6
VARIABLE_TOLERANCE = 1e-8
CONTRACT = "initial-progress-restoration/1"


def _feasibility(problem, decision, parameters):
    objective, constraints = problem.evaluate(decision, parameters)
    constraints = np.asarray(constraints, dtype=float).ravel()
    objective = float(objective)
    if constraints.shape != problem.lbg.shape or not np.isfinite(constraints).all():
        raise ValueError("Nonfinite or malformed NLP constraints")
    if not np.isfinite(objective):
        raise ValueError("Nonfinite NLP objective")
    constraint_error = float(
        max(
            np.max(np.maximum(problem.lbg - constraints, 0)),
            np.max(np.maximum(constraints - problem.ubg, 0)),
        )
    )
    bound_error = float(
        max(
            np.max(np.maximum(problem.lbx - decision, 0)),
            np.max(np.maximum(decision - problem.ubx, 0)),
        )
    )
    initial_error = float(np.max(abs(constraints[:6])))
    return dict(
        objective=objective,
        constraint_violation=constraint_error,
        variable_violation=bound_error,
        initial_equality_violation=initial_error,
        initial_progress_equality_violation=float(abs(constraints[S.S_ABS])),
        passed=bool(
            constraint_error <= CONSTRAINT_TOLERANCE
            and bound_error <= VARIABLE_TOLERANCE
            and initial_error <= CONSTRAINT_TOLERANCE
        ),
    )


def _downstream_domain(problem, decision, preview):
    """Check the canonical packet and physical domain without repairing anything."""
    states, controls, _ = problem.unpack(decision)
    p, model, config = problem.parameters, problem.model, problem.config

    def state_domain(state, curvature):
        state_vector(state)  # In particular, exact s_abs >= 0 remains mandatory.
        speed, denominator = np.asarray(model.domain(state, curvature)).ravel()
        if (
            not np.isfinite([speed, denominator]).all()
            or speed < config.minimum_speed - DYNAMIC_SPEED_TOLERANCE
            or speed > p.maximum_speed + DYNAMIC_SPEED_TOLERANCE
            or denominator <= FRENET_DENOMINATOR_MIN
        ):
            raise ValueError("Nominal state outside physical domain")

    if np.any(np.diff(states[S.S_ABS]) < -1e-9):
        raise ValueError("Nominal progress violates the existing packet contract")
    for k in range(states.shape[1]):
        state_domain(states[:, k], preview.values[0, k])
    for k, command in enumerate(controls.T):
        loads = np.asarray(model.loads(command))
        if (
            abs(command[0]) > p.maximum_steering_angle
            or command[1] > p.maximum_acceleration
            or command[1] < -p.maximum_braking_deceleration
            or not np.isfinite(loads).all()
            or np.min(loads) <= MIN_AXLE_LOAD
        ):
            raise ValueError("Nominal input/load outside physical domain")
        if model.longitudinal_domain is not None:
            demand = np.asarray(model.longitudinal_domain(command))
            margin = getattr(model, "longitudinal_margin", LONGITUDINAL_MARGIN)
            if not np.isfinite(demand).all() or np.any(abs(demand) > 1 - margin):
                raise ValueError("Nominal force demand outside physical domain")
        end, stages = problem.transition(states[:, k], command, preview.values[0, k])
        for stage in np.asarray(stages).T:
            state_domain(stage, preview.values[0, k])
        state_domain(np.asarray(end).ravel(), preview.values[0, k])


def admit_optimizer_output(problem, output, parameters, initial_state, preview):
    """Return an owned restored vector or None, plus JSON-safe admission evidence.

    Raw feasibility is a prerequisite, not something restoration may rescue.
    Only decision index4 (the first state's progress) may change. Both the raw
    and restored vectors are evaluated against the same original NLP/bounds.
    """
    record = dict(contract=CONTRACT, accepted=False, restoration_applied=False)
    try:
        initial = state_vector(initial_state)
        if np.iscomplexobj(parameters):
            raise ValueError("Complex NLP parameters are not admissible")
        parameter_copy = np.array(parameters, dtype=float, copy=True)
        if parameter_copy.ndim != 1 or not np.isfinite(parameter_copy).all():
            raise ValueError("Malformed or nonfinite NLP parameters")
        record["known_initial_state"] = initial.tolist()
        record["nlp_parameters"] = parameter_copy.tolist()
        record["nlp_parameters_float64_le_hex"] = parameter_copy.astype("<f8").tobytes().hex()
        if np.iscomplexobj(output):
            record["original_repr"] = repr(output)
            raise ValueError("Complex optimizer decisions are not admissible")
        raw = np.array(output, dtype=float, copy=True).ravel()
        record["original_shape"] = list(np.shape(output))
        # Bits preserve even rejected nonfinite float64 values without invalid JSON.
        record["original_float64_le_hex"] = raw.astype("<f8").tobytes().hex()
        record["original_decision"] = raw.tolist() if np.isfinite(raw).all() else None
        if np.shape(output) != problem.lbx.shape or not np.isfinite(raw).all():
            raise ValueError("Malformed or nonfinite optimizer decision")
        if not np.array_equal(parameter_copy[:6], initial):
            raise ValueError("NLP initial-state parameters differ from the known state")
        record["raw_feasibility"] = _feasibility(problem, raw, parameter_copy)
        if not record["raw_feasibility"]["passed"]:
            raise ValueError("Raw optimizer output violates existing feasibility tolerances")
        discrepancy = float(raw[S.S_ABS] - initial[S.S_ABS])
        record.update(
            original_initial_progress=float(raw[S.S_ABS]),
            known_initial_progress=float(initial[S.S_ABS]),
            progress_discrepancy_m=discrepancy,
        )
        if abs(discrepancy) > CONSTRAINT_TOLERANCE:
            raise ValueError("Initial progress discrepancy exceeds the existing equality tolerance")
        restored = raw.copy()
        restored[S.S_ABS] = initial[S.S_ABS]
        record["restoration_applied"] = bool(
            raw[S.S_ABS] != restored[S.S_ABS]
            or np.signbit(raw[S.S_ABS]) != np.signbit(restored[S.S_ABS])
        )
        record["admitted_candidate_decision"] = restored.tolist()
        record["admitted_candidate_float64_le_hex"] = restored.astype("<f8").tobytes().hex()
        record["restored_feasibility"] = _feasibility(problem, restored, parameter_copy)
        if (
            not record["restored_feasibility"]["passed"]
            or record["restored_feasibility"]["initial_progress_equality_violation"] != 0
        ):
            raise ValueError("Restored optimizer output violates the original NLP/bounds")
        _downstream_domain(problem, restored, preview)
        record.update(accepted=True, reason="accepted", downstream_domain_passed=True)
        return restored, record
    except (ValueError, TypeError, RuntimeError, OverflowError) as error:
        record["reason"] = str(error)
        return None, record
