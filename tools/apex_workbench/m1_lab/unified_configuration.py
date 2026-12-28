"""Independent, source-bound configuration for unified Workbench experiments."""

from copy import deepcopy
from functools import lru_cache
from math import isfinite
from pathlib import Path

import numpy as np
from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.control.m1.eligibility import Eligibility

from .assets.independent_v2 import DynamicBicycleV2
from .sandbox import ROOT, digest
from .treatments import PHYSICAL, PHYSICS_MODES, settings, vehicle, vehicle_pair
from .weights import parse

V2 = "V2"
PLANT_IDS = (V2, "C2-FINAL", "C2-OPEN", "C2-SPOOL")
PLANT_LABELS = {
    V2: "Matched V2 bicycle",
    "C2-FINAL": "C2-FINAL · open AWD synthetic reference",
    "C2-OPEN": "C2-OPEN · differential isolation",
    "C2-SPOOL": "C2-SPOOL · historically unsuccessful locked stress case",
}
FROZEN_REFERENCE = "frozen-m1"
GAMMA_REFERENCE = "gamma-1"
REFERENCE_IDS = (FROZEN_REFERENCE, GAMMA_REFERENCE)
V2_UNITS = ("kg", "kg·m²", "N/rad", "N/rad", "1", "m")
SLIPX_FIELDS = {
    "mass": ("Mass", "kg", "Vehicle mass used by the plant and native body-force target."),
    "izz": ("Yaw inertia", "kg·m²", "Inertia about the vehicle's vertical axis."),
    "ixx": ("Roll inertia", "kg·m²", "Retained L2 parameter. Planar L2 does not integrate roll."),
    "iyy": ("Pitch inertia", "kg·m²", "Retained L2 parameter. Planar L2 does not integrate pitch."),
    "lf": ("Front CG to axle", "m", "Longitudinal CG-to-front-axle distance."),
    "lr": ("Rear CG to axle", "m", "Longitudinal CG-to-rear-axle distance."),
    "wheelbase": ("Wheelbase", "m", "Derived by SlipX from the two axle distances."),
    "track_front": ("Front track", "m", "Center-to-center spacing of front contact patches."),
    "track_rear": ("Rear track", "m", "Center-to-center spacing of rear contact patches."),
    "h_cog": ("CG height", "m", "Height above the road used for quasi-static load transfer."),
    "wheel_radius": (
        "Effective rolling radius",
        "m",
        "Used for wheel speed and drive bookkeeping.",
    ),
    "c_alpha_f": (
        "Front axle cornering stiffness",
        "N/rad",
        "SlipX halves this axle value for each front tire.",
    ),
    "c_alpha_r": (
        "Rear axle cornering stiffness",
        "N/rad",
        "SlipX halves this axle value for each rear tire.",
    ),
    "c_kappa": (
        "Longitudinal slip stiffness per tire",
        "N",
        "Nominal force slope per unit slip ratio at one tire.",
    ),
    "layout": ("Drive layout", "1", "Drive axle selection in the pinned SlipX force map."),
    "differential": ("Differential", "1", "Differential applied by the pinned SlipX force map."),
    "lsd_preload": (
        "LSD preload",
        "N·m",
        "Locking preload torque across an axle when LSD is selected.",
    ),
    "steer_max": ("Steering travel limit", "rad", "Pinned to the M1 native steering command box."),
    "native_steering_rate": (
        "Native sampled steering rate",
        "rad/s",
        "Pinned to the exact-native Mode A latch contract.",
    ),
}
for axle in ("front", "rear"):
    for field, label, unit, help_text in (
        ("mu_x0", "longitudinal friction", "1", "Nominal coefficient at a reference tire load."),
        ("mu_y0", "lateral friction", "1", "Nominal coefficient at a reference tire load."),
        ("k_mu", "load sensitivity", "1", "Exponent in the pinned tire load scaling."),
        (
            "relax_length",
            "relaxation length",
            "m",
            "Distance scale of the lateral slip relaxation state.",
        ),
    ):
        SLIPX_FIELDS[f"tyre_{axle}.{field}"] = (f"{axle.title()} tire {label}", unit, help_text)
SLIPX_READONLY = {"wheelbase", "steer_max", "native_steering_rate"}


def default_scenario(plant_id=V2):
    if plant_id not in PLANT_IDS:
        raise ValueError(f"Unknown Workbench plant {plant_id!r}")
    return dict(
        plant_id=plant_id,
        plant_overrides={},
        reference_id=FROZEN_REFERENCE if plant_id == V2 else GAMMA_REFERENCE,
        initial_state=None,
        diagnostics=False,
    )


@lru_cache(maxsize=2)
def reference_binding(reference_id):
    """Return the loaded reference, its folder, and the exact source CSV identity."""
    from .replay import GAMMA_ONE, geometry

    if reference_id == FROZEN_REFERENCE:
        folder = installed_assets() / profile.REFERENCE
        reference_hash = profile.REFERENCE_HASH
    elif reference_id == GAMMA_REFERENCE:
        folder = ROOT / "configs/planning/task007b/gamma_1p000"
        reference_hash = GAMMA_ONE
    else:
        raise ValueError(f"Unsupported reference configuration {reference_id!r}")
    return geometry(reference_hash)[1], folder, reference_hash


@lru_cache(maxsize=1)
def slipx_dependency():
    try:
        import slipx
        from slipx import _slipx as binary
    except (ImportError, OSError) as error:
        raise RuntimeError(
            "SlipX Mode A needs the optional pinned SlipX build. "
            "See the HF-W1 build instructions in the Workbench guide."
        ) from error
    if (
        slipx.__version__ != "0.3.0"
        or not hasattr(slipx.DriveInput, "apex_force_mode")
        or not hasattr(slipx.StepDiagnostics, "apex_stages")
    ):
        raise RuntimeError("The installed SlipX is missing the pinned APEX Mode A extension")
    from .higher_fidelity.wfinal.qualify import installed_reference_identity

    return slipx, dict(
        version=slipx.__version__,
        binary_sha256=digest(Path(binary.__file__)),
        reference_assets=installed_reference_identity(),
    )


def slipx_plant(plant_id, track, overrides, record):
    """Overlay editable values on a fresh, independently composed HF-FINAL plant."""
    slipx, _ = slipx_dependency()
    from .higher_fidelity.wfinal.plant import loaded_register, make_plant

    plant = make_plant(plant_id, vehicle()[0], track, record)
    if overrides:
        for field, value in overrides.items():
            if field not in SLIPX_FIELDS or field in SLIPX_READONLY:
                raise ValueError(f"Unsupported or fixed SlipX Mode A parameter {field!r}")
            block, _, tire_field = field.partition(".")
            params = plant.parameters
            if field == "layout":
                value = enum_value(slipx.DriveLayout, value, field)
            elif field == "differential":
                value = enum_value(slipx.Differential, value, field)
            else:
                if not finite_number(value):
                    raise ValueError(f"{field} must be a finite number in its stated SI unit")
                validate_slipx_value(field, value)
            target = getattr(params, block) if tire_field else params
            setattr(target, tire_field or field, value)
        from slipx_schema.rules import check_inertia

        params = plant.parameters
        inertia = {field: getattr(params, field) for field in ("ixx", "iyy", "izz")}
        failures, _ = check_inertia(inertia, params.mass, {}, "")
        if failures:
            raise ValueError(str(failures[0]))
        if (reason := params.validate()) is not None:
            raise ValueError(f"Invalid coupled SlipX L2 parameters: {reason}")
        plant.model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, plant.parameters)
    register = loaded_register(plant)
    if register["quantities"]["drive_layout"] != "AllWheelDrive":
        # The HF-W3 register describes its historical AWD mapping only.
        del register["quantities"]["axle_demand_fraction"]
    return plant, dict(
        register,
        dependency=slipx_dependency()[1],
        provenance=PLANT_LABELS[plant_id],
        parameter_overrides=overrides.copy(),
    )


@lru_cache(maxsize=1)
def slipx_numeric_domains():
    """Use the shipped parameter schema without imposing competition body dimensions."""
    from slipx_schema import load_schema

    dynamics = load_schema("dynamics")["properties"]
    tire = load_schema("tyre")["properties"]
    domains = {"mass": dynamics["mass"], **dynamics["inertia"]["properties"]}
    domains.update(dynamics["geometry"]["properties"])
    domains["lsd_preload"] = dynamics["drivetrain"]["properties"]["lsd_preload"]
    domains["c_kappa"] = tire["linear"]["properties"]["c_kappa"]
    domains["c_alpha_f"] = domains["c_alpha_r"] = tire["linear"]["properties"]["c_alpha"]
    domains.update(tire["friction"]["properties"])
    domains["relax_length"] = tire["relaxation"]["properties"]["sigma"]
    return domains


def validate_slipx_value(field, value):
    from jsonschema import Draft202012Validator

    name = field.rsplit(".", 1)[-1]
    domain = slipx_numeric_domains()[name]
    is_axle_slope = name in ("c_alpha_f", "c_alpha_r")
    # The effective L2 struct takes aggregate axle slopes; the tire schema
    # documents and limits the corresponding nominal individual contact.
    effective = value / 2 if is_axle_slope else value
    error = next(Draft202012Validator(domain).iter_errors(effective), None)
    if error is not None:
        unit_basis = " (evaluated per tire)" if is_axle_slope else ""
        raise ValueError(f"{field}{unit_basis}: {error.message}")


def enum_value(enum, value, field):
    if not isinstance(value, str) or value not in enum.__members__:
        raise ValueError(f"{field} must be one of {', '.join(enum.__members__)}")
    return enum.__members__[value]


def finite_number(value):
    return type(value) in (int, float) and isfinite(value)


def plant_preset(plant_id):
    """Return fresh editor values, units, and constraints for an approved preset."""
    if plant_id == V2:
        return {
            field: dict(
                value=getattr(vehicle()[0], field),
                label=field.replace("_", " ").capitalize(),
                unit=unit,
                help=help_text,
            )
            for (field, help_text), unit in zip(PHYSICAL.items(), V2_UNITS, strict=True)
        }
    if plant_id not in PLANT_IDS:
        raise ValueError(f"Unknown Workbench plant {plant_id!r}")
    return deepcopy(_slipx_preset(plant_id))


@lru_cache(maxsize=3)
def _slipx_preset(plant_id):
    slipx, _ = slipx_dependency()
    reference, _, _ = reference_binding(GAMMA_REFERENCE)
    plant, register = slipx_plant(plant_id, reference.track, {}, lambda *_args, **_data: None)
    values = register["effective_l2"] | dict(
        wheelbase=plant.parameters.wheelbase,
        native_steering_rate=profile.PHYSICAL_RATE,
    )
    fields = {
        name: dict(
            value=values[name],
            label=label,
            unit=unit,
            help=help_text,
            readonly=name in SLIPX_READONLY,
        )
        for name, (label, unit, help_text) in SLIPX_FIELDS.items()
    }
    for name, enum in (("layout", slipx.DriveLayout), ("differential", slipx.Differential)):
        fields[name]["choices"] = list(enum.__members__)
    return fields


def v2_plant(configuration, overrides, track):
    physics = settings(configuration)["physics"]
    _, _, tire = vehicle_pair(physics)
    values = physics["values"] if physics["mode"] != PHYSICS_MODES[2] else {}
    conflicts = [
        name for name in overrides.keys() & values.keys() if overrides[name] != values[name]
    ]
    if conflicts:
        raise ValueError(f"Conflicting V2 plant parameter edits: {', '.join(sorted(conflicts))}")
    _, parameters, _ = vehicle_pair(dict(mode=PHYSICS_MODES[1], values=values | overrides))
    return DynamicBicycleV2(parameters, track, tire_physics=tire)


def initial_state(scenario, ref):
    """Apply the historical defaults or validate an explicitly supplied state."""
    provided = scenario["initial_state"]
    if provided is not None:
        if (
            not isinstance(provided, (list, tuple))
            or len(provided) != 6
            or not all(map(finite_number, provided))
        ):
            raise ValueError(
                "Initial state must give six finite SI values in canonical state order"
            )
        return np.asarray(provided, dtype=float)
    first = ref.sample(0)
    speed = 4.0 if scenario["reference_id"] == FROZEN_REFERENCE else first["v_ref_mps"]
    return np.array(
        [
            speed,
            0.0,
            speed * first["kappa_ref_1pm"],
            first["e_psi_ref_rad"],
            0.0,
            first["e_y_ref_m"],
        ]
    )


def validate_scenario(scenario, configuration):
    """Validate reference and the actual plant's neutral boundary before dispatch."""
    parse(configuration)
    treatment = settings(configuration)
    if not isinstance(scenario, dict) or scenario.keys() - default_scenario().keys():
        raise ValueError("Unknown Workbench scenario field")
    plant_id = scenario.get("plant_id", V2)
    scenario = default_scenario(plant_id) | deepcopy(scenario)
    overrides = scenario["plant_overrides"]
    if not isinstance(overrides, dict) or type(scenario["diagnostics"]) is not bool:
        raise ValueError("Invalid plant overrides or diagnostics setting")
    if plant_id != V2:
        if scenario["reference_id"] != GAMMA_REFERENCE:
            raise ValueError("SlipX Mode A requires the accepted gamma-1 reference")
        if treatment["disturbance"]["mode"] == "Direct plant-state kick":
            raise ValueError(
                "Direct state kicks require a separate SlipX internal-state reset contract"
            )
        physics = treatment["physics"]
        if physics["values"] and physics["mode"] != PHYSICS_MODES[2]:
            raise ValueError(
                "Edit SlipX plant parameters independently. "
                "Select Controller-only variation for V2 prediction edits"
            )
    ref, _, _ = reference_binding(scenario["reference_id"])
    x = initial_state(scenario, ref)
    if not 0 <= x[4] < ref.length:
        raise ValueError("Initial progress must be within the selected reference lap")
    predictor, _, tire = vehicle_pair(treatment["physics"])
    Eligibility(predictor, tire, ref.track).state(x)
    if plant_id == V2:
        plant = v2_plant(configuration, overrides, ref.track)
        plant.diagnostics(x, (0.0, 0.0))
    else:
        if not 1.0 <= x[0] <= 6.0:
            raise ValueError(
                "SlipX Mode A initial speed must be within the 1–6 m/s operating envelope"
            )
        plant, _ = slipx_plant(plant_id, ref.track, overrides, lambda *_args, **_data: None)
        plant.reset(x)
    if scenario["initial_state"] is not None:
        scenario["initial_state"] = x.tolist()
    return scenario
