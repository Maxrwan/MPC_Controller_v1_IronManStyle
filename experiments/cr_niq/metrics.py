"""Progress alignment, signed differences and uninterrupted recovery."""

import numpy as np


def recovery(t, excess):
    """All samples of each dwell must lie inside the observed 2 s window."""
    t = np.asarray(t)
    margin = np.array([0.01, 0.02]) - np.abs(excess[:, :2])
    best = -np.inf
    first = None
    for i, start in enumerate(t):
        j = np.searchsorted(t, start + 0.300 - 1e-10)
        if j >= len(t) or t[j] > 2 + 1e-10:
            break
        score = np.min(margin[i : j + 1] / [0.01, 0.02])
        best = max(best, score)
        if score >= 0 and first is None:
            first = float(start)
    return dict(
        start=first,
        best_dwell_normalized=best if np.isfinite(best) else None,
        covered=bool(len(t) and t[-1] >= 2 - 1e-9),
        worst=margin.min(axis=0),
        peak=np.max(abs(excess), axis=0),
    )


def aligned(s, x, grid):
    if np.any(np.diff(s) <= 0) or grid[0] < s[0] - 1e-9 or grid[-1] > s[-1] + 1e-9:
        raise ValueError("unsupported spatial comparison")
    return np.stack([np.interp(grid, s, v) for v in x.T], axis=1)


def contrast(a, p, allowance):
    return dict(A=a, P=p, difference=p - a, allowed=allowance, margin=allowance - (p - a))
