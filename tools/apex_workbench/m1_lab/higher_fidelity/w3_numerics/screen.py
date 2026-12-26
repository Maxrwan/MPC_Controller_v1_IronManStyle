"""Fixed-resolution map probes using the frozen independent V2 derivative."""

from dataclasses import replace
from hashlib import sha256
import json
from math import atan
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from types import SimpleNamespace

import casadi as ca
import numpy as np

from apex.control.m1.assets import installed_assets
from apex.control.m1 import profile
from apex.control.trajectory.prediction import ActuationPredictor
from apex.control.trajectory.tracker import TVLQR
from apex.physics_v2.config import load_configuration
from apex.physics_v2.symbolic import SymbolicBicycleV2
from tools.apex_workbench.m1_lab.higher_fidelity.w2.reference import load_reference

ROOT = Path(__file__).resolve().parents[5]
EVIDENCE = ROOT / "docs/workbench_m1_lab/hf_w2_evidence"
ROOT_EVIDENCE = ROOT / "docs/workbench_m1_lab/hf_w3_numerics"
RESOLUTIONS = (32, 40, 64)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fixture():
    retained = json.loads((EVIDENCE / "qualification.json").read_text())
    base, tire, *_ = load_configuration(installed_assets() / profile.VEHICLE)
    p = replace(base, **retained["parameter_matching"]["effective_vehicle"])
    ref = load_reference(EVIDENCE / "reference")
    model = SymbolicBicycleV2(p, tire)
    inputs = {"startup": (np.array(retained["initial"]["state"]), np.zeros(2), ref.track.sample(0).curvature)}
    for name, selector, a in (("tight", min, -1.0), ("fast", max, 1.0)):
        row = selector(retained["modes"], key=lambda x: x["speed_mps"])
        s, v = row["s_m"], row["speed_mps"]
        knot = ref.sample(s)
        kr = knot["kappa_ref_1pm"]
        x = np.array([v, 0, v * kr, knot["e_psi_ref_rad"], s, knot["e_y_ref_m"]])
        inputs[name] = x, np.array([atan(p.wheelbase * kr), a]), ref.track.sample(s).curvature
    return p, tire, ref, model, inputs


def maps(model, duration, substeps):
    advance = model.rk4(duration, substeps)
    x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), ca.SX.sym("k")
    y, stages = advance(x, u, k)
    jac = ca.Function("sensitivities", [x, u, k], [ca.jacobian(y, x), ca.jacobian(y, u)])
    return advance, jac


def norm(matrix):
    return float(np.linalg.norm(matrix, ord=np.inf))


def evaluate_pair(pair, args):
    end, stages = map(np.asarray, pair[0](*args))
    state_dx, input_du = map(np.asarray, pair[1](*args))
    return end.ravel(), stages, state_dx, input_du


def numerical_result(trial, reference, curvature):
    y, stages, dx, du = trial
    all_states = np.column_stack((stages, y))
    v = all_states[0]
    denominator = 1 - curvature * all_states[5]
    return dict(
        state_error=norm(y - reference[0]),
        state_dx_relative_error=norm(dx - reference[2]) / max(1, norm(reference[2])),
        input_du_relative_error=norm(du - reference[3]) / max(1, norm(reference[3])),
        state_dx_condition=float(np.linalg.cond(dx)),
        domain_valid=bool(np.isfinite(all_states).all() and min(v) >= 0.5 and max(v) <= 6 and min(denominator) >= 0.01),
        minimum_speed=float(min(v)), minimum_denominator=float(min(denominator)),
        endpoint=y.tolist(),
    )


def timing(function, repeats=5, evaluations=300):
    function()
    observations = []
    for _ in range(repeats):
        started = perf_counter_ns()
        for _ in range(evaluations):
            function()
        observations.append((perf_counter_ns() - started) / evaluations / 1e3)
    return dict(median_us=median(observations), observations_us=observations, evaluations_per_block=evaluations)


def screen():
    p, _, ref, model, inputs = fixture()
    reference = maps(model, 0.1, 800)
    crosscheck = maps(model, 0.1, 400)
    results = dict(protocol_sha256=digest(ROOT_EVIDENCE / "PROTOCOL.md"),
                   retained_qualification_sha256=digest(EVIDENCE / "qualification.json"),
                   cases={name: dict(state=x.tolist(), control=u.tolist(), curvature=k)
                          for name, (x, u, k) in inputs.items()},
                   shooting={}, feedback={}, handoff={}, dense={})
    results["reference_crosscheck"] = {
        name: numerical_result(evaluate_pair(crosscheck, args), evaluate_pair(reference, args), args[2])
        for name, args in inputs.items()
    }
    for count in RESOLUTIONS:
        pair = maps(model, 0.1, count)
        results["shooting"][count] = {
            "cases": {name: numerical_result(evaluate_pair(pair, args), evaluate_pair(reference, args), args[2])
                      for name, args in inputs.items()},
            "advance_timing": timing(lambda: pair[0](*inputs["startup"])),
            "sensitivity_timing": timing(lambda: pair[1](*inputs["startup"])),
        }
    startup, held, curvature = inputs["startup"]
    reference_update = maps(model, 0.01, 80)
    for count in (2, 4):
        update = maps(model, 0.01, count)
        tracker = TVLQR(model, ref.track, 0.01)
        if count == 4:
            tracker.jacobian = update[1]
        state, cmd, k = inputs["tight"]
        packet = SimpleNamespace(timestamps=[0], horizon_end_time=0.8, curvatures=[k],
                                 sample=lambda t: (state, cmd, None), curvature=lambda t: k)
        _, gains = tracker.compute(packet)
        results["feedback"][count] = dict(
            cases={name: numerical_result(evaluate_pair(update, args), evaluate_pair(reference_update, args), args[2])
                   for name, args in inputs.items()},
            gain_max=float(np.max(abs(gains))),
            gain_vector_at_start=gains[0].tolist(),
            gain_timing=timing(lambda: tracker.compute(packet), evaluations=20),
        )

    predictor = ActuationPredictor(model, ref.track)
    for horizon in (0.05, 0.12, 0.30):
        def forecast(step):
            end = startup.copy()
            t = 0.0
            while t < horizon - 1e-13:
                h = min(step, horizon - t)
                end = predictor._propagate(end, held, h)
                t += h
            return end
        truth = forecast(0.0005)
        results["handoff"][horizon] = {
            ceiling: dict(state_error=norm(forecast(ceiling) - truth),
                          timing=timing(lambda: forecast(ceiling), evaluations=10))
            for ceiling in (0.005, 0.0025)
        }
    for n in RESOLUTIONS:
        def reconstruct(duration):
            end = startup.copy()
            t = 0.0
            while t < duration - 1e-13:
                h = min(0.1 / n, duration - t)
                step, domains = predictor.step(end, held, curvature, h)
                if not np.isfinite(np.asarray(domains)).all():
                    raise ValueError("Nonfinite dense state")
                end = np.asarray(step).ravel()
                t += h
            return end
        node = maps(model, 0.1, n)[0]
        end = np.asarray(node(startup, held, curvature)[0]).ravel()
        results["dense"][n] = dict(
            endpoint_difference=norm(reconstruct(0.1) - end),
            interior_57ms_error=norm(reconstruct(0.057) - np.asarray(model.rk4(0.057, 456)(startup, held, curvature)[0]).ravel()),
            interior_57ms_timing=timing(lambda: reconstruct(0.057), evaluations=20),
        )
    return results


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2, allow_nan=False))
