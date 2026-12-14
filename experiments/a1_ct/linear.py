"""Offline gain-grid reconstruction and finite-time local tracking diagnostics."""

from functools import reduce

import numpy as np
from scipy.linalg import solve_discrete_are

from apex.control.trajectory.tracker import LATERAL

SCALE = np.array([0.5, 0.5, 1.0, 0.1, 0.75, 0.1])
U_SCALE = np.array([0.2, 1.0])


def wrapped_error(actual, nominal):
    error = np.array(actual) - nominal
    heading = (error[..., 3] + np.pi) % (2 * np.pi) - np.pi
    error[..., 3] = np.where(heading == -np.pi, np.pi, heading)
    return error


def gain_grid(tvlqr, packet):
    times = np.arange(packet.timestamps[0], packet.horizon_end_time - 1e-9, tvlqr.dt)
    full_a, full_b, tuples = [], [], []
    for time in times:
        state, command, _ = packet.sample(time)
        curvature = packet.curvature(time)
        square, input_map = tvlqr.jacobian(state, command, curvature)
        full_a.append(np.asarray(square))
        full_b.append(np.asarray(input_map))
        tuples.append((state, command, curvature))
    return times, np.array(full_a), np.array(full_b), tuples


def riccati(a, b, q, r):
    matrices = [solve_discrete_are(a[-1], b[-1], q, r)]
    raw_symmetry, identity, gains = [], [], []
    for state, inputs in zip(a[::-1], b[::-1]):
        next_p = matrices[-1]
        gain = np.linalg.solve(r + inputs.T @ next_p @ inputs, inputs.T @ next_p @ state)
        closed = state - inputs @ gain
        raw_p = q + state.T @ next_p @ state - state.T @ next_p @ inputs @ gain
        p = (raw_p + raw_p.T) / 2
        raw_symmetry.append(float(np.max(np.abs(raw_p - raw_p.T))))
        identity.append(
            float(np.max(np.abs(p - (q + gain.T @ r @ gain + closed.T @ next_p @ closed))))
        )
        matrices.append(p)
        gains.append(gain)
    return (
        np.array(matrices[::-1]),
        np.array(gains[::-1]),
        dict(
            max_symmetry_residual=max(raw_symmetry),
            max_bellman_residual=max(identity),
            min_eigenvalue=float(np.linalg.eigvalsh(matrices).min()),
        ),
    )


def full_feedback(gains, speed_kp):
    feedback = np.zeros((len(gains), 2, 6))
    feedback[:, 0, LATERAL] = gains[:, 0, :]
    feedback[:, 1, 0] = speed_kp
    return feedback


def transition(matrices, scales):
    """Chronological right-to-left product and physically scaled singular spectrum."""
    phi = reduce(lambda product, matrix: matrix @ product, matrices, np.eye(len(scales)))
    normalized = phi * scales[None, :] / scales[:, None]
    _, values, vectors = np.linalg.svd(normalized)
    return phi, values, vectors[0]


def controllability(a, b, scales, input_scales):
    a = a * scales[None, :] / scales[:, None]
    b = b * input_scales[None, :] / scales[:, None]
    columns = [b]
    for _ in range(len(scales) - 1):
        columns.append(a @ columns[-1])
    singular = np.linalg.svd(np.concatenate(columns, axis=1), compute_uv=False)
    rank = np.count_nonzero(singular > max(1e-12, 1e-10 * singular[0]))
    return dict(rank=int(rank), singular_values=singular)


def central_difference(step, x, u, k, valid):
    values = np.r_[x, u]
    columns = []
    for dimension, scale in enumerate(np.r_[SCALE, U_SCALE]):
        dx = np.zeros_like(values)
        h = 1e-4 * scale
        dx[dimension] = h
        forward, backward = values + dx, values - dx
        if not all(valid(pair[:6], pair[6:], k) for pair in (forward, backward)):
            return None
        plus = np.asarray(step(forward[:6], forward[6:], k)[0]).ravel()
        minus = np.asarray(step(backward[:6], backward[6:], k)[0]).ravel()
        columns.append((plus - minus) / (2 * h))
    return np.array(columns).T
