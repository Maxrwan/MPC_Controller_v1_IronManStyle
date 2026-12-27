"""Opt-in HF-FINAL treatments of the unchanged sampled HF-W3 Mode A plant."""

import slipx

from ..plant import MAX_STEP_NS
from ..w3.plant import DiscreteSlipX, parameter_register

SPOOL = "C2-SPOOL"
OPEN = "C2-OPEN"
FINAL = "C2-FINAL"
KINDS = (SPOOL, OPEN, FINAL)
FINAL_TRACK_M = 0.182
FINAL_RADIUS_M = 0.038
FINAL_C_KAPPA = 68.6
FINAL_RELAXATION_M = 0.020

# Use public model.params to inspect the values copied into L2. The original
# HF-W3 register supplies physical units and readable comparison quantities.
CORE_FIELDS = (
    "mass", "izz", "ixx", "iyy", "lf", "lr", "track_front", "track_rear",
    "h_cog", "wheel_radius", "c_alpha_f", "c_alpha_r", "mu_clip", "c_kappa",
    "accel_max", "decel_max", "v_max", "steer_max", "drag_coeff", "roll_resist",
    "provenance", "v_eps", "layout", "differential", "lsd_preload", "torque_stall",
    "omega_free", "torque_per_amp", "drive_efficiency", "current_max",
    "regen_current_max", "pack_nominal_v", "pack_v_full", "pack_v_empty",
    "pack_capacity_ah", "pack_internal_resistance", "steer_rate_max",
    "steer_bandwidth", "steer_damping",
)
TIRE_FIELDS = ("mu_y0", "mu_x0", "k_mu", "relax_length", "shape_c", "curvature_e")


def snapshot(params):
    """Read the full L2 parameter block as comparable primitive values."""
    core = {}
    for field in CORE_FIELDS:
        value = getattr(params, field)
        core[field] = value.name if hasattr(value, "name") else value
    for axle in ("front", "rear"):
        tire = getattr(params, f"tyre_{axle}")
        for field in TIRE_FIELDS:
            core[f"tyre_{axle}.{field}"] = getattr(tire, field)
    return core


def loaded_register(plant):
    """Bind effective model parameters, integrator and declared treatment."""
    params = plant.model.params
    if snapshot(params) != snapshot(plant.parameters):
        raise ValueError("SlipX L2 model did not copy the complete effective parameter block")
    return dict(
        id=plant.treatment,
        mode=plant.mode,
        tier=plant.model.tier.name,
        integrator=plant.model.integrator.name,
        max_step_ns=plant.max_step_ns,
        quantities=parameter_register(params),
        effective_l2=snapshot(params),
    )


def make_plant(kind, vehicle, track, record, *, max_step_ns=MAX_STEP_NS):
    """Compose a new, independent Mode A plant for the selected treatment."""
    if kind not in KINDS:
        raise ValueError(f"Unsupported HF-FINAL double-track treatment: {kind!r}")
    plant = DiscreteSlipX(vehicle, track, record, max_step_ns=max_step_ns)
    plant.treatment = kind
    if kind != SPOOL:
        params = plant.parameters
        params.differential = slipx.Differential.Open
        if kind == FINAL:
            params.track_front = params.track_rear = FINAL_TRACK_M
            params.wheel_radius = FINAL_RADIUS_M
            params.c_kappa = FINAL_C_KAPPA
            params.tyre_front.relax_length = FINAL_RELAXATION_M
            params.tyre_rear.relax_length = FINAL_RELAXATION_M
        reason = params.validate()
        if reason is not None:
            raise ValueError(f"Invalid effective SlipX L2 parameters: {reason}")
        plant.model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, params)
    loaded_register(plant)
    return plant
