# Copyright 2020 Technical University of Munich, Professorship of Cyber-Physical Systems,
# Matthew O'Kelly, Aman Sinha, Hongrui Zheng

# Redistribution and use in source and binary forms, with or without modification, are permitted
# provided that the following conditions are met:

# 1. Redistributions of source code must retain the above copyright notice, this list of
# conditions and the following disclaimer.

# 2. Redistributions in binary form must reproduce the above copyright notice, this list of
# conditions and the following disclaimer in the documentation and/or other materials provided
# with the distribution.

# 3. Neither the name of the copyright holder nor the names of its contributors may be used to
# endorse or promote products derived from this software without specific prior written
# permission.

# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR
# IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
# AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR
# CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
# THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR
# OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.


"""Version-specific upstream actuator algebra; no plant evolution or command authority.

Derived from f1tenth/f1tenth_gym4fdb9c7 dynamic_models.py. Repository MIT and
per-file notices are retained in resources/sim_ready_v2/upstream_f1tenth/.
"""

import math
import sys

from .wire import InterfaceError, number


def pid_request(speed_target, steer_target, speed, steer, p):
    """Exact pinned piecewise algebra, including reverse/rest for characterization only."""
    error = steer_target - steer
    rate = math.copysign(p["sv_max"], error) if abs(error) > 1e-4 else 0.0
    difference = speed_target - speed
    if speed > 0:
        gain = 10 * p["a_max"] / (p["v_max"] if difference > 0 else -p["v_min"])
    else:
        gain = 2 * p["a_max"] / (p["v_max"] if difference > 0 else -p["v_min"])
    return gain * difference, rate


def constrained_acceleration(speed, requested, p):
    upper = p["a_max"] * p["v_switch"] / speed if speed > p["v_switch"] else p["a_max"]
    if speed <= p["v_min"] and requested <= 0 or speed >= p["v_max"] and requested >= 0:
        return 0.0
    return max(-p["a_max"], min(upper, requested))


def constrained_steering(angle, requested_rate, p):
    if angle <= p["s_min"] and requested_rate <= 0 or angle >= p["s_max"] and requested_rate >= 0:
        return 0.0
    return max(p["sv_min"], min(p["sv_max"], requested_rate))


def beta_affine(speed, beta, yaw_rate, actual_steering, p):
    """Pinned high-speed beta_dot=b0+b1*a, from the upstream load-transfer terms."""
    length = p["lf"] + p["lr"]
    mu, front, rear, h = p["mu"], p["C_Sf"], p["C_Sr"], p["h"]
    lf, lr = p["lf"], p["lr"]
    gravity = 9.81  # Exact constant in the pinned upstream equation, not an APEX parameter.
    b0 = (
        mu / (speed**2 * length) * (rear * gravity * lf * lr - front * gravity * lr * lf) - 1
    ) * yaw_rate
    b0 -= mu / (speed * length) * (rear * gravity * lf + front * gravity * lr) * beta
    b0 += mu / (speed * length) * front * gravity * lr * actual_steering
    b1 = mu * h / (speed**2 * length) * (rear * lr + front * lf) * yaw_rate
    b1 -= mu * h / (speed * length) * (rear - front) * beta
    b1 -= mu * h * front / (speed * length) * actual_steering
    return b0, b1


def scalar_acceleration_for_native(native_a, speed, beta, yaw_rate, actual_steering, p):
    """Instantaneous high-speed compatibility, not an interval/native-latch guarantee."""
    values = tuple(number(x) for x in (native_a, speed, beta, yaw_rate, actual_steering))
    native_a, speed, beta, yaw_rate, actual_steering = values
    cosine, sine = math.cos(beta), math.sin(beta)
    if speed < 0.5 or speed * cosine < 0.5 or cosine <= 0:
        raise InterfaceError("GYM_LOW_SPEED_REVERSE_OR_NONFORWARD_UNSUPPORTED")
    b0, b1 = beta_affine(speed, beta, yaw_rate, actual_steering, p)
    coupling = speed * sine * b1
    denominator = cosine - coupling
    if not math.isfinite(denominator) or abs(denominator) <= sys.float_info.epsilon * max(
        1.0, abs(cosine), abs(coupling)
    ):
        raise InterfaceError("GYM_SCALAR_INVERSE_SINGULAR")
    desired = (native_a + speed * sine * (b0 + yaw_rate)) / denominator
    if not math.isfinite(desired):
        raise InterfaceError("GYM_SCALAR_INVERSE_NONFINITE")
    return desired, {
        "beta_dot_at_zero": b0,
        "beta_dot_acceleration_slope": b1,
        "inverse_denominator": denominator,
        "vx": speed * cosine,
        "vy": speed * sine,
    }


def native_effect_of_scalar(acceleration, speed, beta, yaw_rate, actual_steering, p):
    b0, b1 = beta_affine(speed, beta, yaw_rate, actual_steering, p)
    return acceleration * math.cos(beta) - speed * math.sin(beta) * (
        b0 + b1 * acceleration + yaw_rate
    )


def inverse_forward_pid(speed, desired, p, *, external_speed_cap=None):
    if speed <= 0:
        raise InterfaceError("GYM_FORWARD_PID_INVERSE_ONLY")
    gain = 10 * p["a_max"] / (p["v_max"] if desired > 0 else -p["v_min"])
    target = speed + desired / gain
    upper = p["v_max"] if external_speed_cap is None else min(p["v_max"], external_speed_cap)
    bounded = max(p["v_min"], min(upper, target))
    raw, _ = pid_request(bounded, 0.0, speed, 0.0, p)
    constrained = constrained_acceleration(speed, raw, p)
    return bounded, {
        "intended_scalar_acceleration": desired,
        "inverse_branch_gain": gain,
        "unbounded_velocity_target": target,
        "bounded_velocity_target": bounded,
        "expected_raw_acceleration": raw,
        "expected_constrained_acceleration": constrained,
        "target_saturated": bounded != target,
        "acceleration_saturated": constrained != raw,
        "external_speed_cap_mps": external_speed_cap,
    }


class SteeringTargetBuffer:
    """Diagnostic copy of exact upstream queue semantics; never advances physical steering."""

    def __init__(self, entries):
        if type(entries) is not int or entries != 2:
            raise InterfaceError("PINNED_UPSTREAM_BUFFER_REQUIRES_TWO_ENTRIES")
        self.entries = entries
        self.reset()

    def reset(self):
        self._queue = []

    def update(self, raw_target):
        raw_target = number(raw_target)
        delayed = 0.0 if len(self._queue) < self.entries else self._queue.pop()
        self._queue.insert(0, raw_target)
        return delayed

    @property
    def targets(self):
        return tuple(self._queue)
