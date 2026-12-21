"""Finite synthetic excitation, with desired and actual held steering recorded."""

from math import pi, sin

import numpy as np

from apex.control.m1 import profile

from . import data, model

TEMPLATES = ("Straight accel/brake", "Steady steering", "Steering step", "Steering doublet",
             "Sinusoidal steering", "Progressive steering", "Combined steer and accel/brake")
DT = 0.02


def make(kind, speed, duration=2.4, steering=0.18, longitudinal=0.55):
    return dict(kind=kind, speed=speed, duration=duration, steering=steering, longitudinal=longitudinal)


def desired(kind, t, duration, steer, acceleration):
    phase = t/duration
    accel = acceleration if 0.15 <= phase < 0.52 else -acceleration if 0.52 <= phase < 0.90 else 0.0
    if kind == TEMPLATES[0]:
        return 0.0, accel
    if kind == TEMPLATES[1]:
        return steer, 0.0
    if kind == TEMPLATES[2]:
        return (steer if phase >= 0.25 else 0.0), 0.0
    if kind == TEMPLATES[3]:
        return (steer if 0.18 <= phase < 0.44 else -steer if 0.44 <= phase < 0.73 else 0.0), 0.0
    if kind == TEMPLATES[4]:
        return steer*sin(4*pi*phase), 0.0
    if kind == TEMPLATES[5]:
        return steer*phase*sin(4*pi*phase), 0.0
    if kind == TEMPLATES[6]:
        return steer*sin(3*pi*phase), accel
    raise ValueError("Unknown SID maneuver")


def schedule(spec):
    speed, duration, steer, longitudinal = (data.number(spec[k], k)
                                            for k in ("speed", "duration", "steering", "longitudinal"))
    if not 0.5 <= speed <= profile.MAX_SPEED or not 0.4 <= duration <= 10.0:
        raise ValueError("Maneuver speed or duration outside V2 laboratory bounds")
    if abs(steer) > profile.UPPER[0] or not 0 <= longitudinal <= min(profile.UPPER[1], -profile.LOWER[1]):
        raise ValueError("Requested excitation exceeds canonical actuator box")
    stamps = [round(i*DT, 6) for i in range(int(duration/DT)+1) if i*DT < duration-1e-9] + [duration]
    applied, exposure = [], []
    held = 0.0
    for i, stamp in enumerate(stamps):
        delta, accel = desired(spec["kind"], stamp, duration, steer, longitudinal)
        dt = stamp-stamps[i-1] if i else 0.0
        allowed = profile.PHYSICAL_RATE*dt
        limited = float(np.clip(delta, held-allowed, held+allowed))
        exposure.append(dict(time_s=stamp, desired_delta=delta, delta=limited, a_cmd=accel,
                             slew_limited=abs(limited-delta) > 1e-10,
                             magnitude_at_limit=abs(limited) >= profile.UPPER[0]-1e-10))
        applied.append([limited, accel])
        held = limited
    return dict(time_s=stamps, applied=applied, initial=[speed, 0., 0., 0., 0., 0.]), exposure


def synthesize(spec_groups, truth, noise, guard):
    seed = noise.get("seed", 1)
    if type(seed) is not int or seed < 0 or seed >= 2**32:
        raise ValueError("Noise seed must be an unsigned 32-bit integer")
    multiplier = data.number(noise.get("sigma_scale", 0), "noise multiplier")
    bias = data.number(noise.get("bias", 0), "bias")
    bias_channel = noise.get("bias_channel", "vy")
    if not 0 <= multiplier <= 3 or bias_channel not in data.FIT_CHANNELS or abs(bias) > 2:
        raise ValueError("Invalid observation noise or bias")
    rng = np.random.default_rng(seed)
    recordings = {"training": [], "validation": []}
    diagnostics = {"parameters": model.config(truth)[2], "maneuvers": []}
    for role in recordings:
        for index, spec in enumerate(spec_groups[role], start=1):
            clock, exposure = schedule(spec)
            replica = model.propagation(truth, clock, guard, diagnostics=True)
            name = f"{role} {index} · {spec['kind']}"
            diagnostics["maneuvers"].append(dict(name=name, role=role, spec=spec, exposure=exposure, **replica))
            meta = data.metadata(name, role, source="Frozen V2 synthetic CG observations",
                                 calibration="Synthetic ideal frames; optional declared bias and seeded noise",
                                 initial=clock["initial"])
            rows = []
            for stamp, command, modeled in zip(clock["time_s"], clock["applied"], replica["rows"]):
                observed = {key: modeled[key] + multiplier * data.SIGMA[key] * float(rng.standard_normal())
                            + (bias if key == bias_channel else 0) for key in data.FIT_CHANNELS}
                rows.append(dict(timestamp=str(stamp), **dict(zip(data.INPUT, command, strict=True)), **observed))
            if replica["failure"] is not None:
                diagnostics["maneuvers"][-1]["observed_prefix"] = rows
                diagnostics["maneuvers"][-1]["observation_metadata"] = meta
                return recordings, diagnostics, dict(maneuver=name, **replica["failure"])
            recordings[role].append(data.validate(meta, rows))
    return recordings, diagnostics, None


def demonstration(case):
    candidate = model.defaults()
    fit = dict(initial=candidate, selected=["front_cornering_stiffness", "rear_cornering_stiffness"],
               bounds={}, channels=["vx", "vy", "r"], sigma=data.SIGMA)
    groups = {"training": [make(TEMPLATES[3], 2.3), make(TEMPLATES[4], 3.6, steering=0.15)],
              "validation": [make(TEMPLATES[6], 3.0, steering=0.14)]}
    truth = candidate | {"front_cornering_stiffness": 53., "rear_cornering_stiffness": 37.}
    noise = {"seed": 513, "sigma_scale": 0}
    if case == "Low-slip grip and shape":
        groups = {"training": [make(TEMPLATES[4], 1.7, steering=0.004)],
                  "validation": [make(TEMPLATES[3], 2.0, steering=0.006)]}
        truth = candidate | {"tire_road_friction_coefficient": 0.88, "front_shape": 1.42, "rear_shape": 1.18}
        fit["selected"] = ["tire_road_friction_coefficient", "front_shape", "rear_shape"]
    if case == "Noisy held-out validation":
        groups["validation"] = [make(TEMPLATES[5], 3.8, steering=0.22)]
        noise["sigma_scale"] = 0.65
    return dict(source="Synthetic", truth=truth, maneuvers=groups, noise=noise, fit=fit, note=case)
