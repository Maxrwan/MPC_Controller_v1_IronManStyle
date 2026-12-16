"""Polynomial interval hulls; all cells split at every participating polynomial knot."""

from math import comb, factorial

import numpy as np
from scipy.interpolate import PPoly


def partition(length, *knots, spacing=0.05):
    # Retain every actual knot. Subdivide its intervals rather than introducing a second,
    # almost coincident uniform grid (CSV stations have rounded decimal representations).
    mandatory = np.unique(np.r_[0.0, length, *knots])
    mandatory = mandatory[(mandatory >= 0) & (mandatory <= length)]
    pieces = [
        np.linspace(a, b, max(1, int(np.ceil((b - a) / spacing))) + 1)[:-1]
        for a, b in zip(mandatory[:-1], mandatory[1:])
    ]
    return np.r_[np.concatenate(pieces), length]


def bernstein(curve, knots, degree=None):
    """Exact reparameterization (up to floating arithmetic), optionally degree-elevated."""
    n = len(curve.c) - 1 if degree is None else degree
    if n < len(curve.c) - 1:
        raise ValueError("Cannot lower polynomial degree")
    h = np.diff(knots)
    power = np.array([curve(knots[:-1], k) * h**k / factorial(k) for k in range(n + 1)])
    transform = np.array(
        [[comb(k, i) / comb(n, i) if i <= k else 0 for i in range(n + 1)] for k in range(n + 1)]
    )
    return (transform @ power).T


def hull(curve, knots):
    coefficients = bernstein(curve, knots)
    # Explicit outward allowance for floating evaluation/conversion, not interval sampling.
    pad = 2e-12 * (1 + np.max(abs(coefficients), axis=1))
    return coefficients.min(axis=1) - pad, coefficients.max(axis=1) + pad


def product(a, b):
    if not np.array_equal(a.x, b.x):
        raise ValueError("Polynomial products require a shared partition")
    c = np.zeros((len(a.c) + len(b.c) - 1, a.c.shape[1]))
    for i, u in enumerate(a.c):
        for j, v in enumerate(b.c):
            c[i + j] += u * v
    return PPoly(c, a.x, extrapolate="periodic")


def difference(a, b, knots):
    n = max(len(a.c), len(b.c))
    coefficients = np.array(
        [(a(knots[:-1], k) - b(knots[:-1], k)) / factorial(k) for k in range(n)]
    )[::-1]
    return PPoly(coefficients, knots, extrapolate="periodic")


def basis_bernstein(basis, knots, degree=6, derivative=False):
    """Cubic Hermite endpoint data -> Bernstein controls -> degree elevation."""
    h = np.diff(knots)[:, None]
    a, b = basis.evaluate(knots[:-1]), basis.evaluate(knots[1:])
    c = np.stack(
        [a, a + h / 3 * basis.evaluate(knots[:-1], 1), b - h / 3 * basis.evaluate(knots[1:], 1), b],
        axis=1,
    )
    if derivative:
        a, b = basis.evaluate(knots[:-1], 1), basis.evaluate(knots[1:], 1)
        c = np.stack([a, a + h / 2 * basis.evaluate(knots[:-1], 2), b], axis=1)
    while c.shape[1] < degree + 1:
        n = c.shape[1]
        r = np.arange(1, n) / n
        c = np.concatenate(
            [c[:, :1], r[None, :, None] * c[:, :-1] + (1 - r)[None, :, None] * c[:, 1:], c[:, -1:]],
            axis=1,
        )
    c[abs(c) < 2e-14] = 0.0
    return c
