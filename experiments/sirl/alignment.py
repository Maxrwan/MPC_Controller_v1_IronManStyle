"""Derived spatial data from genuine integration segments; no repair or extrapolation."""

import numpy as np


def native_samples(segments):
    if not segments:
        raise ValueError("No native integration evidence")
    times, states = [segments[0]["start"]], [segments[0]["state_before"]]
    for segment in segments:
        before, after = np.asarray(segment["state_before"]), np.asarray(segment["state_after"])
        if (
            before.shape != (6,)
            or after.shape != (6,)
            or not np.isfinite(np.r_[before, after]).all()
            or abs(segment["start"] - times[-1]) > 1e-10
            or not 0 < segment["end"] - segment["start"] <= 0.005 + 1e-10
            or not np.array_equal(before, states[-1])
        ):
            raise ValueError("Invalid or discontinuous native segment")
        times.append(segment["end"])
        states.append(after)
    t, x = np.asarray(times), np.asarray(states)
    if not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError("Invalid native times")
    if np.any(x[:, 4] < 0) or np.any(np.diff(x[:, 4]) <= 0):
        raise ValueError("Progress reversal/stall; samples must not be sorted or repaired")
    return t, x


def align(segments, stations):
    t, x = native_samples(segments)
    stations = np.asarray(stations, dtype=float)
    if (
        stations.ndim != 1
        or not len(stations)
        or not np.isfinite(stations).all()
        or np.any(np.diff(stations) <= 0)
    ):
        raise ValueError("Increasing finite evaluation stations required")
    s = x[:, 4]
    if stations[0] < s[0] or stations[-1] > s[-1]:
        raise ValueError("Incomplete coverage; extrapolation is forbidden")
    high = np.clip(np.searchsorted(s, stations, side="right"), 1, len(s) - 1)
    low = high - 1
    if np.any(s[high] - s[low] > 0.1) or np.any(t[high] - t[low] > 0.020):
        raise ValueError("Unsupported native observation gap")
    fraction = (stations - s[low]) / (s[high] - s[low])
    return dict(
        stations_m=stations,
        time_s=t[low] + fraction * (t[high] - t[low]),
        actual_offset_m=x[low, 5] + fraction * (x[high, 5] - x[low, 5]),
        support_low=low,
        support_high=high,
    )
