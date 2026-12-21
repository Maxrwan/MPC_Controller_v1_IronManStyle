"""Bounded output-error fitting and local, uncertainty-scaled diagnostics."""

from math import sqrt

import numpy as np
from scipy.optimize import least_squares

from . import data, model

MAX_EVAL = 200
PRACTICAL_RMS_SINGULAR = 0.5
BOUND_FRACTION = 0.001


class EvaluationLimit(Exception):
    pass


class InvalidCandidate(Exception):
    def __init__(self, reason):
        self.reason = reason


def validate(spec):
    selected, channels = spec["selected"], spec["channels"]
    if not 1 <= len(selected) <= 4 or len(set(selected)) != len(selected) or not set(selected) <= model.ADJUSTABLE.keys():
        raise ValueError("Select 1–4 unique adjustable parameters. Mass and geometry are fixed.")
    if not channels or len(channels) != len(set(channels)) or not set(channels) <= data.FIT_CHANNELS.keys():
        raise ValueError("Select supported CG observation channels")
    base = model.defaults()
    initial = base | spec["initial"]
    model.config(initial)
    bounds, scales = [], []
    for key in selected:
        lo, hi = model.ADJUSTABLE[key][:2]
        lower, upper = map(float, spec["bounds"].get(key, [lo, hi]))
        if not lo <= lower < upper <= hi or not lower <= initial[key] <= upper:
            raise ValueError(f"Invalid fitting bounds or initial value for {key}")
        bounds.append((lower, upper))
        scales.append(base[key])
    sigma = {key: data.number(spec["sigma"][key], key) for key in channels}
    if any(not 0 < v <= 10 for v in sigma.values()):
        raise ValueError("Residual uncertainty scales must be positive and ≤10 in each channel unit")
    return initial, np.asarray(bounds), np.asarray(scales), sigma


def sensitivity(jac, partitions, selected, normalized, limits):
    j = np.asarray(jac)
    _, singular_raw, directions = np.linalg.svd(j, full_matrices=j.shape[0] < j.shape[1])
    singular_raw = np.pad(singular_raw, (0, len(selected)-len(singular_raw)))
    singular = singular_raw/sqrt(len(j))
    tol = (max(j.shape)*np.finfo(float).eps*singular_raw[0]) if len(singular) else 0
    rank = int(sum(singular_raw > tol))
    practical = int(sum(singular >= PRACTICAL_RMS_SINGULAR))
    norm = np.linalg.norm(j, axis=0)
    cosines = j.T @ j / np.outer(np.maximum(norm, 1e-30), np.maximum(norm, 1e-30))
    weak = np.sum(directions[singular < PRACTICAL_RMS_SINGULAR]**2, axis=0)
    margins = np.minimum(normalized - limits[:, 0], limits[:, 1]-normalized) / np.diff(limits, axis=1).ravel()
    flags = {}
    def advice(key):
        if key in ("tire_road_friction_coefficient", "front_shape", "rear_shape"):
            return "Use separately staged nonlinear slip and combined drive/brake excitation with independently fixed loads and inertia."
        if key == "cg_height":
            return "Use steady lateral excitation with varying longitudinal demand or independent axle-load measurements."
        return "Use additional steering signs and speeds with calibrated CG vy and yaw rate; fix measured inertia or stiffness as appropriate."

    for i, key in enumerate(selected):
        reasons = []
        if norm[i]/sqrt(len(j)) < PRACTICAL_RMS_SINGULAR or weak[i] > 0.10:
            reasons.append("weak or confounded local sensitivity")
        for k, other in enumerate(selected):
            if k != i and abs(cosines[i, k]) >= 0.98:
                reasons.append(f"sensitivity aligned with {other}")
        if margins[i] <= BOUND_FRACTION:
            reasons.append("estimate near a bound")
        flags[key] = dict(status="unresolved" if reasons else "locally informative", reasons=reasons,
                          next_excitation=advice(key) if reasons else None)
    return dict(jacobian=j.tolist(), row_partitions=partitions, singular_values=singular.tolist(),
                numerical_rank=rank, practical_rank=practical, parameters=len(selected),
                condition=float(singular_raw[0]/singular_raw[-1]) if rank == len(selected) else None,
                threshold=PRACTICAL_RMS_SINGULAR, flags=flags,
                column_cosine=cosines.tolist() if all(norm > 1e-12) else None,
                by_maneuver=[
                    dict(name=name, rms=np.sqrt(np.mean(j[start:end]**2, axis=0)).tolist())
                    for name, start, end in partitions
                ])


def fit(training, spec, guard, notify=lambda _: None):
    """Only training observations and the candidate spec cross this boundary."""
    initial, bounds, scales, sigma = validate(spec)
    selected = spec["selected"]
    z0 = np.array([initial[k] for k in selected])/scales
    limits = bounds/scales[:, None]
    history = []
    best = None
    partitions = []

    def residual(z):
        nonlocal best
        guard()
        if len(history) >= MAX_EVAL:
            raise EvaluationLimit
        values = initial | dict(zip(selected, map(float, z*scales), strict=True))
        entry = dict(evaluation=len(history)+1, parameters={k: values[k] for k in selected})
        history.append(entry)
        notify(entry["evaluation"])
        rows, slices = [], []
        for dataset in training:
            start = len(rows)
            output = model.propagation(values, dataset, guard)
            if output["failure"]:
                entry["failure"] = dict(maneuver=dataset["meta"]["maneuver"], **output["failure"])
                raise InvalidCandidate(entry["failure"])
            for observed, predicted in zip(dataset["observed"], output["rows"], strict=True):
                for channel, uncertainty in sigma.items():
                    if observed.get(channel) is not None:
                        rows.append((predicted[channel]-observed[channel])/uncertainty)
            slices.append([dataset["meta"]["maneuver"], start, len(rows)])
        if not partitions:
            partitions.extend(slices)
        result = np.array(rows)
        entry["weighted_rms"] = float(np.sqrt(np.mean(result**2)))
        if best is None or entry["weighted_rms"] < best[0]:
            best = (entry["weighted_rms"], z.copy())
        return result

    result = None
    local = None
    try:
        result = least_squares(residual, z0, bounds=limits.T, method="trf",
                               jac="3-point", diff_step=1e-4, max_nfev=MAX_EVAL,
                               ftol=1e-8, xtol=1e-8, gtol=1e-8)
        disposition = "Converged" if result.success else "Solver stopped"
        details = result.message
        local = sensitivity(result.jac, partitions, selected, result.x, limits)
    except EvaluationLimit:
        disposition, details = "Evaluation cap reached", "The best valid evaluated trial is retained. No final Jacobian is available."
    except InvalidCandidate as error:
        disposition, details = "Model-domain failure", error.reason
    z = result.x if result is not None else best[1] if best else z0
    values = initial | dict(zip(selected, map(float, z*scales), strict=True))
    return dict(disposition=disposition, detail=details, initial=initial, fitted=values,
                selected=selected, normalized_scales=dict(zip(selected, scales.tolist(), strict=True)),
                bounds=dict(zip(selected, bounds.tolist(), strict=True)), sigma=sigma,
                history=history, diagnostics=local, converged=bool(result is not None and result.success))
