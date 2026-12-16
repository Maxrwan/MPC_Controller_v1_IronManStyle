"""Periodic cardinal cubic B-splines and a single regularized increment law."""

from dataclasses import asdict

import numpy as np
from scipy.interpolate import BSpline, CubicSpline
from scipy.linalg import cho_factor, cho_solve, eigvalsh

from .config import LearningConfig, identity


class PeriodicBasis:
    def __init__(self, length, config=LearningConfig()):
        if not np.isfinite(length) or length <= 0:
            raise ValueError("Positive track length required")
        self.length, self.config = float(length), config
        self.count = max(4, int(np.ceil(length / config.knot_spacing_m)))
        self.h = length / self.count
        self.grid = np.arange(int(np.ceil(length / config.evaluation_spacing_m)))
        self.grid = self.grid * length / len(self.grid)
        self.spec = dict(
            family="uniform_periodic_cardinal_cubic",
            degree=3,
            length_m=self.length,
            count=self.count,
            spacing_m=self.h,
            origin_m=0.0,
            ordering="increasing_centerline_station",
            normalization="partition_of_unity",
            coefficient_units="m",
            config=asdict(config),
            reset="zero_weights_no_transfer",
        )
        self.id = identity(self.spec)
        self._cardinal = BSpline.basis_element([-2, -1, 0, 1, 2], extrapolate=False)
        self.phi = self.evaluate(self.grid)
        gram = self.phi.T @ self.phi / len(self.grid)
        eig = eigvalsh(gram)
        self.regularization = config.eta * np.trace(gram) / self.count
        if eig[0] <= eig[-1] * 1e-12:
            raise ValueError("Basis is rank deficient or poorly observed")
        self.diagnostics = dict(
            rank=self.count,
            gram_eigenvalue_min=float(eig[0]),
            gram_eigenvalue_max=float(eig[-1]),
            weighted_design_condition=float(np.sqrt(eig[-1] / eig[0])),
            regularization=float(self.regularization),
        )
        self._factor = cho_factor(gram + self.regularization * np.eye(self.count))

    def evaluate(self, stations, derivative=0):
        if derivative not in (0, 1, 2):
            raise ValueError("Only C2 basis derivatives are admitted")
        s = np.asarray(stations, dtype=float)
        if not np.isfinite(s).all():
            raise ValueError("Nonfinite station")
        u = (s[..., None] % self.length) / self.h - np.arange(self.count)
        u = (u + self.count / 2) % self.count - self.count / 2
        return np.nan_to_num(self._cardinal(u, nu=derivative), nan=0.0) / self.h**derivative

    def weights(self, value):
        value = np.asarray(value, dtype=float)
        if value.shape != (self.count,) or not np.isfinite(value).all():
            raise ValueError("Invalid basis coefficients")
        return value

    def increment(self, error):
        error = np.asarray(error, dtype=float)
        if error.shape != self.grid.shape or not np.isfinite(error).all():
            raise ValueError("Complete finite aligned errors required; no padding")
        return -self.config.gain * cho_solve(self._factor, self.phi.T @ error / len(error))

    def spline(self, weights):
        weights = self.weights(weights)
        s = np.arange(self.count + 1) * self.h
        values = self.evaluate(s) @ weights
        values[-1] = values[0]
        return CubicSpline(s, values, bc_type="periodic")

    def extrema(self, weights):
        curve = self.spline(weights)
        result = []
        for order in (0, 1, 2):
            derivative = curve.derivative(order)
            roots = derivative.derivative().roots(extrapolate=False)
            stations = np.r_[curve.x, roots[np.isfinite(roots)]]
            result.append(float(np.max(abs(derivative(stations)))))
        return dict(correction_m=result[0], slope=result[1], second_derivative_1pm=result[2])

    def bounded_steps(self, current, increment):
        current, increment = self.weights(current), self.weights(increment)
        c = self.config
        scale = min(
            1.0,
            c.increment_m / max(self.extrema(increment)["correction_m"], 1e-30),
            c.coefficient_increment_m / max(float(max(abs(increment))), 1e-30),
        )
        for backtrack in (1.0, 0.5, 0.25, 0.125):
            delta = increment * scale * backtrack
            candidate = current + delta
            bounds = self.extrema(candidate)
            if (
                bounds["correction_m"] <= c.correction_m + 1e-12
                and bounds["slope"] <= c.slope + 1e-12
                and bounds["second_derivative_1pm"] <= c.second_derivative_1pm + 1e-12
            ):
                yield candidate, dict(scale=scale * backtrack, **bounds)
