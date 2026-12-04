"""Strict versioned synthetic vehicle admission and reproducible SID identity."""

import hashlib
import json
from dataclasses import fields
from pathlib import Path

from apex.models.vehicle.parameters import VehicleParameters
from apex.physics_v2.tire import TirePhysicsV2

UNITS = dict(
    mass="kg",
    yaw_inertia="kg m^2",
    wheelbase="m",
    lf="m",
    lr="m",
    cg_height="m",
    vehicle_width="m",
    vehicle_length="m",
    front_cornering_stiffness="N/rad",
    rear_cornering_stiffness="N/rad",
    tire_road_friction_coefficient="1",
    maximum_steering_angle="rad",
    maximum_steering_rate="rad/s",
    maximum_acceleration="m/s^2",
    maximum_braking_deceleration="m/s^2",
    maximum_speed="m/s",
)
CATEGORIES = {"measured", "literature", "synthetic", "derived", "unknown"}


def identity(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def load_configuration(path):
    data = json.loads(Path(path).read_text())
    if set(data) != {
        "schema",
        "model_version",
        "name",
        "coordinates",
        "parameters",
        "tire",
        "assumptions",
    }:
        raise ValueError("Unexpected V2 configuration fields")
    if data["schema"] != "apex.vehicle.v2.1" or data["model_version"] != "physics-refinement-v2.1":
        raise ValueError("Unsupported vehicle/model version")
    if data["coordinates"] != "CG; body x forward/y left; yaw CCW; SI; vx,vy,r,e_psi,s_abs,e_y":
        raise ValueError("Invalid V2 coordinates")
    required = {f.name for f in fields(VehicleParameters)} - {"name"}
    if set(data["parameters"]) != required:
        raise ValueError("Incomplete V2 parameter registry")
    values = {}
    for key, entry in data["parameters"].items():
        if set(entry) != {"value", "unit", "category", "source", "range"}:
            raise ValueError("Malformed parameter metadata: " + key)
        if (
            entry["unit"] != UNITS[key]
            or entry["category"] not in CATEGORIES
            or not entry["source"]
        ):
            raise ValueError("Invalid parameter provenance: " + key)
        value, interval = entry["value"], entry["range"]
        if value is None:
            if entry["category"] != "unknown":
                raise ValueError("Null parameter must be explicitly unknown")
        elif entry["category"] == "unknown" or not interval[0] <= value <= interval[1]:
            raise ValueError("Parameter outside declared range: " + key)
        values[key] = value
    p = VehicleParameters(name=data["name"], **values)
    p.validate_for_dynamic()
    tire = TirePhysicsV2(**data["tire"])
    return p, tire, data, identity(data)
