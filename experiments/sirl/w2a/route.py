"""Admitted packet authority and plant-only composition for the unchanged real controller."""

import json
import shutil
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from ..config import LearningConfig, identity
from ..reference import package_identity
from ..source import sha
from ..velocity.config import VelocityBasis, VelocityConfig
from ..velocity.feasibility import certify
from ..velocity.geometry import from_reference, geometry_identity
from ..velocity.polynomial import product
from ..velocity.reference import validate_mode
from .config import ALLOCATION, SCHEMA, W2Protocol, capability


def scenario_composition(nominal, steering_rate):
    if (
        nominal.tire_road_friction_coefficient != 1.0
        or nominal.front_cornering_stiffness != 45
        or nominal.rear_cornering_stiffness != 45
    ):
        raise ValueError("Nominal controller scenario drift")
    return replace(nominal, tire_road_friction_coefficient=0.25), replace(
        nominal, maximum_steering_rate=steering_rate
    )


def load_commanded(request, folder, target, track_id, lateral_basis):
    """Copy and reload exactly the admitted package; never regenerate W1 fixed speed here."""
    from apex.planning_reference.reference import PlanningReference

    if (
        request["schema"] != SCHEMA
        or request.get("dispatch_authority") != ALLOCATION
        or identity(request["protocol"]) != identity(asdict(W2Protocol()))
    ):
        raise ValueError("W2 request/protocol authority failed")
    if request["learning"] != asdict(LearningConfig()) or request["velocity_config"] != asdict(
        VelocityConfig()
    ):
        raise ValueError("Accepted learner configuration changed")
    packet_path = Path(request["packet_folder"]) / "packet.json"
    if sha(packet_path) != request["packet_sha256"]:
        raise ValueError("Admitted packet metadata changed")
    packet = json.loads(packet_path.read_text())
    if request["kind"] == "pilot" and packet["reference_kind"] != "baseline":
        raise ValueError("Health pilots cannot execute partial-lap learning corrections")
    source = packet_path.parent / "reference"
    if (
        package_identity(source) != packet["commanded_sha256"]
        or packet["target_sha256"] != request["target_sha256"]
    ):
        raise ValueError("Commanded/original reference identity failed")
    velocity = VelocityBasis(target.length)
    if packet["velocity_basis_id"] != velocity.id or packet["lateral_basis_id"] != lateral_basis.id:
        raise ValueError("Reference coefficient/basis identity changed")
    lateral = lateral_basis.weights(packet["lateral_weights_m"])
    if not np.array_equal(lateral, request["weights_m"]):
        raise ValueError("Worker lateral weights differ from admitted packet")
    shutil.copytree(source, Path(folder) / "reference")
    commanded = PlanningReference(
        Path(folder) / "reference", target.track, track_id, feasibility_policy="strict"
    )
    if geometry_identity(commanded) != packet["geometry_id"]:
        raise ValueError("Admitted geometry changed")
    stations = np.unique(np.r_[target.s, lateral_basis.grid])
    error = (
        commanded.splines["e_y_ref_m"](stations)
        - target.splines["e_y_ref_m"](stations)
        - lateral_basis.evaluate(stations) @ lateral
    )
    if max(abs(error)) > lateral_basis.config.export_error_m:
        raise ValueError("Lateral reference/weight reconstruction failed")
    previous = PlanningReference(
        packet["previous_reference"], target.track, track_id, feasibility_policy="strict"
    )
    if (
        package_identity(packet["previous_reference"]) != packet["previous_sha256"]
        or geometry_identity(previous) != packet["geometry_id"]
    ):
        raise ValueError("Retained parent reference authority failed")
    geometry = from_reference(
        commanded,
        target.splines["v_ref_mps"],
        previous.splines["v_ref_mps"],
        velocity,
        capability(),
    )
    kwargs = {}
    if packet["reference_kind"] == "uniform_control":
        alpha = packet["uniform_scale"]
        if not 1 / 1.05 <= alpha <= 1 or packet["velocity_weights_m2ps2"] is not None:
            raise ValueError("Uniform comparison control authority failed")
        original = target.splines["v_ref_mps"]
        expected = product(original, original)
        from scipy.interpolate import PPoly

        kwargs = dict(
            expected_reduction=PPoly(
                expected.c * (1 - alpha**2), expected.x, extrapolate="periodic"
            ),
            enforce_increment=False,
        )
        weights = np.zeros(velocity.count)
    else:
        weights = velocity.weights(packet["velocity_weights_m2ps2"])
        if np.any(weights < 0):
            raise ValueError("Negative velocity coefficient")
        validate_mode(packet["mode"], lateral, weights)
    certificate = certify(
        commanded.splines["v_ref_mps"],
        target.splines["v_ref_mps"],
        previous.splines["v_ref_mps"],
        velocity,
        weights,
        geometry,
        capability(),
        **kwargs,
    )
    if package_identity(Path(folder) / "reference") != packet["commanded_sha256"]:
        raise ValueError("Worker did not consume the admitted package")
    return commanded, dict(
        reference_admitted=True,
        scientific_retention=False,
        packet=packet,
        velocity_certificate=certificate,
        commanded_sha256=packet["commanded_sha256"],
    )


def bind_controller(factory, nominal, track, config, commanded):
    return factory(
        nominal,
        track,
        config=config,
        speed_reference=commanded,
        racing_reference=commanded,
        solver_options={"ipopt.warm_start_init_point": "yes"},
        warm_start=True,
    )
