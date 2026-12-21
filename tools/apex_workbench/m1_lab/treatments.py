"""Finite synthetic treatments for the isolated experimental runner."""

from dataclasses import asdict, replace
from functools import lru_cache
from itertools import cycle, repeat
import json
from math import isfinite

import numpy as np

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.physics_v2.config import identity, load_configuration

NS = 10**9
NOMINAL_MS = (143, 164, 136, 167, 152, 146, 161, 138)
PHYSICS_MODES = ("Matched model and plant", "Plant-only variation", "Controller-only variation")
TIMING_MODES = ("Frozen M1 nominal", "Constant duration", "Ordered duration sequence", "Retained Pi replay")
DISTURBANCE_MODES = ("None", "Direct plant-state kick", "Observation bias", "Seeded observation noise")
PHYSICAL = {
    "mass": "Total simulated vehicle mass. Affects inertia in translation and axle loads.",
    "yaw_inertia": "Yaw moment of inertia about the center of gravity. Sets response to yaw moment.",
    "front_cornering_stiffness": "Front axle aggregate lateral force slope at small slip.",
    "rear_cornering_stiffness": "Rear axle aggregate lateral force slope at small slip.",
    "tire_road_friction_coefficient": "Dimensionless tire–road friction coefficient in the V2 force closure.",
    "cg_height": "Center-of-gravity height above the road. Sets longitudinal load transfer.",
}
# Canonical state columns. Maximum absolute perturbations bound the scratch input.
CHANNELS = {
    "vx": (0, "m/s", 3.0), "vy": (1, "m/s", 2.0), "r": (2, "rad/s", 5.0),
    "e_psi": (3, "rad", 1.0), "e_y": (5, "m", 0.5),
}
PRESETS = {
    "Reduced plant friction": {"physics": {"mode": PHYSICS_MODES[1],
        "values": {"tire_road_friction_coefficient": 0.85}}},
    "Increased plant mass": {"physics": {"mode": PHYSICS_MODES[1], "values": {"mass": 2.4}}},
    "Reduced cornering stiffness": {"physics": {"mode": PHYSICS_MODES[0],
        "values": {"front_cornering_stiffness": 36.0, "rear_cornering_stiffness": 36.0}}},
    "Lateral disturbance": {"disturbance": {"mode": DISTURBANCE_MODES[1], "channel": "e_y",
        "magnitude": 0.05, "trigger": "time", "at": 0.7}},
    "Increased preparation latency": {"timing": {"mode": TIMING_MODES[1], "ms": [155]}},
}


@lru_cache(maxsize=1)
def vehicle():
    return load_configuration(installed_assets() / profile.VEHICLE)


def baseline_values():
    return {name: vehicle()[2]["parameters"][name]["value"] for name in PHYSICAL}


def vehicle_pair(physics):
    base, tire, registry, _ = vehicle()
    mode = physics["mode"]
    values = physics["values"]
    if mode not in PHYSICS_MODES or set(values) - PHYSICAL.keys():
        raise ValueError("Unknown experimental vehicle parameter or variation mode")
    for name, value in values.items():
        low, high = registry["parameters"][name]["range"]
        if type(value) not in (float, int) or not isfinite(value) or not low <= value <= high:
            raise ValueError(f"{name} is outside its canonical V2 range [{low:g}, {high:g}]")
    changed = replace(base, **values)
    changed.validate_for_dynamic()
    model = base if mode == PHYSICS_MODES[1] else changed
    plant = base if mode == PHYSICS_MODES[2] else changed
    return model, plant, tire


def effective_identity(physics):
    model, plant, tire = vehicle_pair(physics)
    result = {}
    for key, parameters in (("prediction", model), ("plant", plant)):
        effective = {"parameters": asdict(parameters), "tire": asdict(tire)}
        result[key] = dict(effective, sha256=identity(effective))
    return result


def pi_source():
    from pathlib import Path
    path = Path(__file__).with_name("assets") / "pi_preparation.json"
    return json.loads(path.read_text())


def timing_values(settings):
    mode = settings["mode"]
    if mode == TIMING_MODES[0]:
        return 143, NOMINAL_MS, None
    if mode == TIMING_MODES[3]:
        source = pi_source()
        return 143, source["ms"], source["provenance"]
    if mode not in TIMING_MODES[1:3]:
        raise ValueError("Unknown simulated timing profile")
    sequence = settings["ms"]
    if not isinstance(sequence, list) or not 1 <= len(sequence) <= 256:
        raise ValueError("Enter 1–256 preparation durations")
    if mode == TIMING_MODES[1] and len(sequence) != 1:
        raise ValueError("Constant timing requires one duration")
    if any(type(ms) not in (int, float) or not isfinite(ms) or not 1 <= ms <= 500 for ms in sequence):
        raise ValueError("Preparation durations must be finite and between 1 and 500 ms")
    recurring = sequence[1:] + sequence[:1] if mode == TIMING_MODES[2] else sequence
    return sequence[0], recurring, None


def availability(settings):
    startup, sequence, _ = timing_values(settings)
    recurring = cycle(sequence) if settings["mode"] != TIMING_MODES[1] else repeat(startup)
    return lambda is_startup: round((startup if is_startup else next(recurring)) * 1e6)


def defaults():
    return {
        "physics": {"mode": PHYSICS_MODES[0], "values": {}},
        "timing": {"mode": TIMING_MODES[0]},
        "disturbance": {"mode": DISTURBANCE_MODES[0]},
    }


def settings(configuration):
    result = defaults() | configuration.get("treatments", {})
    if result.keys() != defaults().keys():
        raise ValueError("Unknown treatment group")
    vehicle_pair(result["physics"])
    timing_values(result["timing"])
    Disturbance(result["disturbance"])
    return result


class Disturbance:
    def __init__(self, config):
        self.config = config
        self.mode = config["mode"]
        self.first = None
        self.last = None
        if self.mode == DISTURBANCE_MODES[0]:
            return
        if self.mode not in DISTURBANCE_MODES or config["channel"] not in CHANNELS:
            raise ValueError("Unknown disturbance channel or mode")
        self.column, self.unit, bound = CHANNELS[config["channel"]]
        self.magnitude = config["magnitude"]
        self.at = config["at"]
        self.trigger = config["trigger"]
        self.duration_ns = round(config.get("duration_s", 0) * NS)
        upper = 40 if self.trigger == "time" else 1000
        if self.trigger not in ("time", "progress") or not isfinite(self.at) or not 0 <= self.at <= upper:
            raise ValueError(f"Trigger must be within [0, {upper}]")
        if not isfinite(self.magnitude) or abs(self.magnitude) > bound:
            raise ValueError(f"Disturbance amplitude exceeds {bound:g} {self.unit}")
        if not 0 <= self.duration_ns <= 5*NS or (self.is_kick and self.duration_ns):
            raise ValueError("Duration must be 0–5 s and zero for a state kick")
        if self.mode == DISTURBANCE_MODES[3]:
            seed = config["seed"]
            if self.magnitude < 0 or type(seed) is not int or not 0 <= seed < 2**32:
                raise ValueError("Noise requires a nonnegative sigma and an unsigned 32-bit seed")
            self.rng = np.random.default_rng(seed)

    @property
    def is_kick(self):
        return self.mode == DISTURBANCE_MODES[1]

    def boundary(self, t):
        if self.is_kick and self.trigger == "time" and self.first is None:
            target = round(self.at * NS)
            if target > t:
                return target
        return None

    def apply(self, t, truth, *, observation):
        if self.mode == DISTURBANCE_MODES[0] or observation == self.is_kick:
            return truth, None
        trigger_reached = (t >= round(self.at*NS) if self.trigger == "time" else truth[4] >= self.at)
        if self.first is None and not trigger_reached:
            return truth, None
        if self.first is not None and (t >= self.first+self.duration_ns or t == self.last):
            return truth, None
        self.first = t if self.first is None else self.first
        self.last = t
        amount = self.magnitude
        if self.mode == DISTURBANCE_MODES[3]:
            amount *= float(np.clip(self.rng.standard_normal(), -3, 3))
        changed = truth.copy()
        changed[self.column] += amount
        return changed, {
            "mode": self.mode, "channel": self.config["channel"], "unit": self.unit,
            "magnitude": amount, "progress_m": float(truth[4]), "trigger": self.trigger,
            "requested_trigger": self.at, "first": self.first == t,
            "before": truth.tolist(), "after": changed.tolist(),
        }
