"""Optimizer-free qualification witnesses for the two HF-FINAL endpoints."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import slipx

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.control.m1.ports import ExactNativeSimulationPort
from apex.physics_v2.config import load_configuration

from ..plant import FORCE_TOL_N, NS, PlantFailure
from ..w2.reference import digest
from ..w3.runner import source_inputs, starting_state
from .plant import FINAL, OPEN, SPOOL, loaded_register, make_plant

HF = Path(__file__).resolve().parents[1]
REFINE_TOL = 1e-5
ALG_TOL = 1e-10
NEUTRAL = (0.0, 0.0)
EVENT_NS = 5_000_000
OFF_GRID_NS = 4_321_123
FINAL_DIFF = {
    "track_front": 0.182, "track_rear": 0.182, "wheel_radius": 0.038,
    "c_kappa": 68.6, "tyre_front.relax_length": 0.020, "tyre_rear.relax_length": 0.020,
}
EXPECTED_SHARED = {
    "mass": 2, "izz": .025, "ixx": .0125, "iyy": .035, "lf": .15, "lr": .15,
    "h_cog": .04, "c_alpha_f": 45, "c_alpha_r": 45, "mu_clip": 1, "steer_max": .4,
    "layout": "AllWheelDrive",
}
EXPECTED_TIRE = dict(mu_x0=1, mu_y0=1, k_mu=.15, shape_c=1.68, curvature_e=.42)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def installed_reference_identity():
    folder = Path(slipx.reference_car_path())
    records = {}
    for line in (HF / "upstream/reference.sha256").read_text().splitlines():
        expected, name = line.split()
        relative = name.removeprefix("examples/cars/reference_1_10/")
        actual = digest(folder / relative)
        require(actual == expected, f"Pinned SlipX reference differs: {relative}")
        records[relative] = actual
    return records


def effective_identities(vehicle, track):
    plants = {kind: make_plant(kind, vehicle, track, lambda *args, **kwargs: None)
              for kind in (SPOOL, OPEN, FINAL)}
    registers = {kind: loaded_register(plant) for kind, plant in plants.items()}
    spool = registers[SPOOL]["effective_l2"]
    opened = registers[OPEN]["effective_l2"]
    final = registers[FINAL]["effective_l2"]
    require(all(spool[key] == value for key, value in EXPECTED_SHARED.items()),
            "Frozen HF-W3 shared parameter identity")
    for axle in ("front", "rear"):
        require(all(spool[f"tyre_{axle}.{key}"] == value for key, value in EXPECTED_TIRE.items()),
                "HF-W3 tire shape and friction identity")
    require(spool["differential"] == "Spool" and
            all(spool[key] == value for key, value in {
                "track_front": .240, "track_rear": .240, "wheel_radius": .050, "c_kappa": 120,
                "tyre_front.relax_length": .045, "tyre_rear.relax_length": .045,
            }.items()), "HF-W3 spool stress identity")
    require({key: value for key, value in opened.items() if value != spool[key]} ==
            {"differential": "Open"}, "C2-OPEN must differ from C2-SPOOL only in differential")
    require({key: value for key, value in final.items() if value != opened[key]} ==
            FINAL_DIFF, "C2-FINAL effective changes must match the approved parameter values")
    require(all(reg["integrator"] == "RK4" and reg["tier"] == "L2_DoubleTrack"
                for reg in registers.values()), "Unexpected SlipX tier or integration mode")
    return registers


def wheel_checks(stage, params, native):
    """Reconstruct contact budgets, wheel kinematics and resultant body force."""
    require(stage["status"] == "ok" and stage["force_evaluated"] and
            stage["steer"] == native[0], "Invalid exact-native force stage")
    require(stage["resistance"] == 0, "Mode A must bypass the stock resistance term")
    loads = np.array(stage["fz"])
    axle_x = np.array([params.lf, params.lf, -params.lr, -params.lr])
    wheel_y = np.array([params.track_front, -params.track_front,
                        params.track_rear, -params.track_rear]) / 2
    vx, vy, yaw_rate = stage["motion"]
    wheel_vx = vx - wheel_y * yaw_rate
    require(np.all(loads > 0) and np.all(wheel_vx > params.v_eps), "Contact domain")
    static = params.mass * 9.80665 / (2 * params.wheelbase) * abs(axle_x[::-1])
    steer = np.array([native[0], native[0], 0, 0])
    alpha = np.arctan2(vy + axle_x * yaw_rate, wheel_vx) - steer
    require(np.max(abs(stage["alpha"] - alpha)) <= ALG_TOL and
            np.max(abs(stage["vx_wheel"] - wheel_vx)) <= ALG_TOL and
            abs(sum(loads) - sum(static)) <= ALG_TOL, "Wheel kinematics or normal-load closure")
    exponent = np.repeat([1 - params.tyre_front.k_mu, 1 - params.tyre_rear.k_mu], 2)
    load_factor = (loads / static) ** exponent
    mux = np.repeat([params.tyre_front.mu_x0, params.tyre_rear.mu_x0], 2)
    muy = np.repeat([params.tyre_front.mu_y0, params.tyre_rear.mu_y0], 2)
    fx, fy = map(np.asarray, (stage["fx"], stage["fy"]))
    cap_x, cap_y = mux * static * load_factor, muy * static * load_factor
    slip_closure = np.max(abs(fx - params.c_kappa * load_factor * stage["kappa"]))
    utilization = np.hypot(fx / cap_x, fy / cap_y)
    require(np.max(abs(stage["fx_max"] - cap_x)) <= ALG_TOL and
            np.max(abs(stage["fy_max"] - cap_y)) <= ALG_TOL and
            slip_closure <= ALG_TOL and np.max(utilization) <= 1 + ALG_TOL and
            np.max(abs(stage["utilization"] - utilization)) <= ALG_TOL,
            "Tire combined budget or longitudinal slip stiffness identity")
    body_x = fx * np.cos(steer) - fy * np.sin(steer)
    body_y = fx * np.sin(steer) + fy * np.cos(steer)
    moment = axle_x * body_y - wheel_y * body_x
    require(abs(sum(body_x) - stage["body_fx"]) <= ALG_TOL and
            abs(sum(body_y) - stage["body_fy"]) <= ALG_TOL and
            abs(sum(moment) - stage["yaw_moment"]) <= ALG_TOL and
            abs(sum(moment) / params.izz - stage["dr"]) <= ALG_TOL, "Body force or yaw closure")
    residual = abs(stage["body_fx"] - params.mass * native[1])
    require(residual <= FORCE_TOL_N, "Mode A native body-force target")
    spread = max(abs(fx[0] - fx[1]), abs(fx[2] - fx[3]))
    if not any(stage["saturated"]):
        require(spread <= ALG_TOL, "Unsaturated open differential did not split torque equally")
    return dict(
        max_wheel_utilization=float(max(utilization)), force_residual_n=float(residual),
        max_open_axle_fx_difference_n=float(spread), max_slip_closure_n=float(slip_closure),
        width_yaw_moment_nm=float(-wheel_y @ body_x),
        front_lateral_yaw_moment_nm=float(axle_x[:2] @ body_y[:2]),
        rear_lateral_yaw_moment_nm=float(axle_x[2:] @ body_y[2:]),
        min_wheel_load_n=float(min(loads)),
        saturated_wheel_flags=sum(stage["saturated"]),
    )


def recorded_plant(kind, vehicle, track, step_ns):
    events = []
    plant = make_plant(kind, vehicle, track, lambda event, **fields: events.append(dict(event=event, **fields)),
                       max_step_ns=step_ns)
    return plant, events


def exact_receipt(plant, native, time_ns):
    """Use the real frozen port with one deterministic permit fixture.

    The permit fixture isolates the plant/port boundary without an optimizer
    or a synthetic claim about planner admission. The port validates the
    receipt and constructs the native latch for its session.
    """
    history = []
    permit = SimpleNamespace(native=native, application_ns=time_ns,
                             proposal=SimpleNamespace(stamp_ns=0))

    def check_application(now):
        require(now == time_ns, "Qualification permit application time")
        return permit

    def observe_latch(latch, now):
        require(now == time_ns, "Acknowledged latch timestamp")
        history.append(latch)
        return True

    session = SimpleNamespace(session_id="hf-final-preflight", check_application=check_application,
                              observe_latch=observe_latch)
    port = ExactNativeSimulationPort(session, clock="nominal-simulation", frame="map",
                                     track_id="hf-final-preflight", producer="ideal-latch",
                                     epoch="synthetic", endpoint_id="exact-native")
    proposal = port.prepare_application(time_ns)
    command = tuple(proposal["command"][key] for key in ("delta", "a_cmd"))
    old_hold = plant.held
    trial = plant.prepare_latch(command, time_ns)
    require(plant.held == old_hold, "Native preflight modified the prior hold")
    plant.commit_latch(trial)
    receipt = {key: value for key, value in proposal.items() if key not in ("command", "time")}
    receipt.update(application_time=proposal["time"], disposition="exact_native_latch",
                   native_latched=dict(zip(("delta", "a_cmd"), plant.held, strict=True)))
    port.acknowledge(receipt, valid_until_ns=time_ns + 50_000_000)
    require(len(history) == 1 and plant.held == native, "Exact application not acknowledged")
    try:
        port.acknowledge(receipt, valid_until_ns=time_ns + 50_000_000)
    except ValueError as error:
        require(str(error) == "NO_PENDING_APPLICATION", "Unexpected duplicate receipt disposition")
    else:
        raise ValueError("Exact-native receipt was reusable")
    require(len(history) == 1, "Duplicate receipt changed the acknowledged history")
    return receipt


def startup_witness(plant, initial):
    first = plant.reset(initial)
    require(tuple(first) == tuple(initial), "External reset changed the shared canonical state")
    neutral = plant._diagnostic_stage
    params = plant.model.params
    wheel_checks(neutral, params, NEUTRAL)
    require(max(abs(fx) for fx in neutral["fx"]) <= ALG_TOL and
            max(abs(fz - 4.903325) for fz in neutral["fz"]) <= ALG_TOL and
            np.max(abs(np.array(neutral["alpha_lag"]) - neutral["alpha"])) <= ALG_TOL and
            abs(neutral["body_fy"]) <= ALG_TOL,
            "Neutral reset load, geometric lag or open-axle longitudinal force")
    projection = plant._project(plant._state, first[4])
    require(np.max(abs(np.array(projection) - first)) <= 1e-6, "Actual reset pose projection")

    after = plant.step(first, NEUTRAL, EVENT_NS / NS)
    try:
        plant.prepare_latch((.010, 0.), EVENT_NS)
    except PlantFailure as error:
        require(error.reason == "native_sampled_steering_increment" and plant.held == NEUTRAL,
                "Exceeded increment modified the active hold")
    else:
        raise ValueError("Increment beyond the frozen steering rate admitted")

    native = (.005, .1)
    receipt = exact_receipt(plant, native, EVENT_NS)
    endpoint = plant.step(after, native, OFF_GRID_NS / NS)
    return endpoint, receipt


def combined_witness(plant, initial, sign):
    """Ramp sampled steer at the frozen rate and apply a diagnostic ±1.2 m/s²."""
    x = plant.reset(initial)
    x = plant.step(x, NEUTRAL, EVENT_NS / NS)
    for index in range(1, 29):
        at_ns = index * EVENT_NS
        native = (sign * .005 * index, sign * 1.2)
        plant.latch(native, at_ns)
        x = plant.step(x, native, (OFF_GRID_NS if index == 28 else EVENT_NS) / NS)
    stage = plant._diagnostic_stage
    require(abs(abs(stage["steer"]) - .14) <= ALG_TOL and max(abs(v) for v in stage["fy"]) > 0.1 and
            max(abs(v) for v in stage["kappa"]) > .001, "Combined-slip witness did not engage both axes")
    return x


def measured_slopes(plant, initial):
    samples = []
    for alpha in (-1e-7, 1e-7):
        vector = initial.copy()
        vector[:3] = 3.0, 3.0 * np.tan(alpha), 0.0
        plant.reset(vector)
        fy = plant._diagnostic_stage["fy"]
        samples.append(np.array([sum(fy[:2]), sum(fy[2:])]))
    measured = -(samples[1] - samples[0]) / 2e-7
    require(np.max(abs(measured - 45)) <= 1e-7, "Loaded nominal axle cornering slope")
    return measured.tolist()


def seam_witness(plant, ref):
    s = ref.length - .002
    target = ref.sample(s)
    x = np.array([target["v_ref_mps"], 0, target["v_ref_mps"] * target["kappa_ref_1pm"],
                  target["e_psi_ref_rad"], s, target["e_y_ref_m"]])
    plant.reset(x)
    after = plant.step(x, NEUTRAL, EVENT_NS / NS)
    require(s < ref.length < after[4] < ref.length + .1, "Actual unwrapped plant lap-seam continuity")
    return [s, float(after[4])]


def evaluate(kind, vehicle, ref, initial):
    coarse, coarse_events = recorded_plant(kind, vehicle, ref.track, 1_000_000)
    fine, fine_events = recorded_plant(kind, vehicle, ref.track, 500_000)
    coarse_initial, coarse_receipt = startup_witness(coarse, initial)
    fine_initial, fine_receipt = startup_witness(fine, initial)
    neutral = coarse_events[0]["stage"]
    require(coarse_receipt == fine_receipt, "Exact-native receipt differs by plant integration size")
    require(coarse_events[1]["event"] == fine_events[1]["event"] == "slipx_initial",
            "Missing reproducible hidden initial state")
    for key in ("state", "alpha_lag", "omega_w"):
        require(coarse_events[1][key] == fine_events[1][key], f"Hidden reset reproducibility: {key}")
    params = coarse.model.params
    require(np.max(abs(np.array(coarse_events[1]["omega_w"]) -
                       np.array(neutral["vx_wheel"]) / params.wheel_radius)) <= ALG_TOL,
            "Reset wheel speeds do not use the effective radius")
    refinement = {"startup": abs(coarse_initial - fine_initial).tolist()}
    for label, sign in (("positive", 1), ("negative", -1)):
        coarse_state = combined_witness(coarse, initial, sign)
        fine_state = combined_witness(fine, initial, sign)
        refinement[label] = abs(coarse_state - fine_state).tolist()
    require(max(map(max, refinement.values())) <= REFINE_TOL, "Component-wise plant refinement")
    slopes = measured_slopes(coarse, initial)
    seam = seam_witness(coarse, ref)
    audits = []
    for row in coarse_events + fine_events:
        if row["event"] == "slipx_latch_preflight":
            audits.append(wheel_checks(row["stage"], params, row["native"]))
        if row["event"] == "slipx_interval":
            for substep in row["substeps"]:
                for stage in substep["stages"]:
                    audits.append(wheel_checks(stage, params, row["command"]))
    peaks = {key: max(row[key] for row in audits) for key in (
        "max_wheel_utilization", "force_residual_n", "max_open_axle_fx_difference_n",
        "max_slip_closure_n",
    )}
    return dict(
        axle_slope_n_per_rad=slopes, reset=coarse_events[1], neutral_stage=neutral,
        neutral_moments=wheel_checks(neutral, params, NEUTRAL), exact_receipt=coarse_receipt,
        seam_progress_m=seam, refinement_max_abs_component_si=refinement, stages_checked=len(audits),
        wheel_audit=peaks | dict(
            min_wheel_load_n=min(row["min_wheel_load_n"] for row in audits),
            saturated_wheel_flags=sum(row["saturated_wheel_flags"] for row in audits),
        ),
    )


def qualify():
    ref = source_inputs()
    reference_hashes = installed_reference_identity()
    vehicle, *_ = load_configuration(installed_assets() / profile.VEHICLE)
    initial = starting_state(ref)
    return dict(
        passed=True, graph=profile.GRAPH, slipx_reference_sha256=reference_hashes,
        initial=initial.tolist(), configurations=effective_identities(vehicle, ref.track),
        trials={kind: evaluate(kind, vehicle, ref, initial) for kind in (OPEN, FINAL)},
        component_refinement_tolerance_si=REFINE_TOL, force_tolerance_n=FORCE_TOL_N,
        inherited_frame_and_frozen_modes="HF-W3 qualification on identical reference and controller",
        body_geometry=dict(
            upstream_overall_length_m=.550, upstream_overall_width_m=.300,
            role="Source schema metadata, absent from L2 model parameters and HF-W3 clearance metric",
        ),
    )


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2, allow_nan=False))
