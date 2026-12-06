"""Isolated upstream actuator function checks; no vehicle motion or APEX optimizer.

Requires a separate Python environment with numpy2.2.6, numba0.61.2, llvmlite0.44.0.
The frozen numerical runtime is never used or changed by this tool.
"""

import argparse
import ast
import copy
import hashlib
import importlib.metadata as metadata
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))


def characterize(directory):
    import numpy as np

    from apex.sim_ready.v2.gym_adapter import (
        KNOWN_HASHES,
        UPSTREAM,
        GymProfile,
        UpstreamGymAdapter,
        verify_upstream_source,
    )
    from apex.sim_ready.v2.gym_conversion import (
        SteeringTargetBuffer,
        constrained_acceleration,
        constrained_steering,
        pid_request,
    )

    expected = {"numpy": "2.2.6", "numba": "0.61.2", "llvmlite": "0.44.0"}
    if any(metadata.version(name) != version for name, version in expected.items()):
        raise ValueError("SEPARATE_PINNED_CHARACTERIZATION_RUNTIME_REQUIRED")
    for name, module in tuple(sys.modules.items()):
        if name == "apex" or name.startswith("apex."):
            if not Path(module.__file__).resolve().is_relative_to(ROOT / "src"):
                raise ValueError("FOREIGN_APEX_IMPORT")
    if any(name in sys.modules for name in ("casadi", "scipy", "apex.control.mpc.controller")):
        raise ValueError("NUMERICAL_CONTROLLER_IMPORT_PROHIBITED")
    source = ROOT / "resources/sim_ready_v2/upstream_f1tenth" / UPSTREAM
    verify_upstream_source(source)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    dynamic_path = source / "gym/f110_gym/envs/dynamic_models.py"
    spec = importlib.util.spec_from_file_location("pinned_upstream_dynamic_models", dynamic_path)
    dynamic = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = dynamic
    spec.loader.exec_module(dynamic)
    message = json.loads(
        (ROOT / "configs/sim_ready/v2/corrective/upstream_reference_profile.json").read_text()
    )
    profile = GymProfile.from_message(message)
    default = profile.parameters
    rows = []
    # Predeclared floating-point identity criterion, not a physical performance tolerance.
    epsilon = 64 * np.finfo(np.float64).eps

    def compare(kind, predicted, actual, context):
        predicted, actual = np.asarray(predicted), np.asarray(actual)
        error = float(np.max(np.abs(predicted - actual)))
        scale = max(1.0, float(np.max(np.abs(actual))), float(np.max(np.abs(predicted))))
        passed = bool(error <= epsilon * scale)
        rows.append(
            {
                "kind": kind,
                "predicted": predicted.tolist(),
                "upstream": actual.tolist(),
                "absolute_error": error,
                "signed_error": (predicted - actual).tolist(),
                "allowed_roundoff": epsilon * scale,
                "passed": passed,
                "context": context,
            }
        )
        if not passed:
            raise ValueError("UPSTREAM_FUNCTION_MISMATCH:" + kind)

    for parameters in (default, {**default, "a_max": 4.0, "v_max": 8.0, "v_min": -3.0}):
        for speed in (-1.0, 0.0, 1.0, 8.0):
            for error in (-0.5, 0.0, 0.5):
                for target in (-0.2, -1e-4, 0.0, 1e-4, 0.2):
                    compare(
                        "pid",
                        pid_request(speed + error, target, speed, 0.0, parameters),
                        dynamic.pid(
                            speed + error,
                            target,
                            speed,
                            0.0,
                            parameters["sv_max"],
                            parameters["a_max"],
                            parameters["v_max"],
                            parameters["v_min"],
                        ),
                        {
                            "speed": speed,
                            "target_error": error,
                            "steer_target": target,
                            "parameters": parameters,
                        },
                    )
    for speed in (-6.0, -5.0, 0.0, 0.5, 7.319, 8.0, 20.0, 21.0):
        for acceleration in (-20.0, -3.0, 0.0, 2.0, 20.0):
            compare(
                "acceleration_constraint",
                constrained_acceleration(speed, acceleration, default),
                dynamic.accl_constraints(
                    speed,
                    acceleration,
                    default["v_switch"],
                    default["a_max"],
                    default["v_min"],
                    default["v_max"],
                ),
                {"speed": speed, "requested_acceleration": acceleration},
            )
    for angle in (-0.42, -0.4189, -0.2, 0.0, 0.2, 0.4189, 0.42):
        for rate in (-5.0, -3.2, 0.0, 3.2, 5.0):
            compare(
                "steering_constraint",
                constrained_steering(angle, rate, default),
                dynamic.steering_constraint(
                    angle,
                    rate,
                    default["s_min"],
                    default["s_max"],
                    default["sv_min"],
                    default["sv_max"],
                ),
                {"angle": angle, "requested_rate": rate},
            )
    adapter = UpstreamGymAdapter(profile)
    arguments = [
        default[key]
        for key in (
            "mu",
            "C_Sf",
            "C_Sr",
            "lf",
            "lr",
            "h",
            "m",
            "I",
            "s_min",
            "s_max",
            "sv_min",
            "sv_max",
            "v_switch",
            "a_max",
            "v_min",
            "v_max",
        )
    ]
    states = [
        (1.0, 0.0, 0.0, 0.0),
        (1.0, 0.03, 0.2, 0.1),
        (1.0, -0.03, -0.2, -0.1),
        (2.0, 0.1, 0.2, 0.08),
        (8.0, 0.03, 0.1, 0.05),
        (20.0, 0.0, 0.0, 0.0),
        (10.0, 0.2, 0.4, 0.1),
    ]
    for speed, beta, yaw, angle in states:
        for native in (-3.0, 0.0, 2.0):
            observation = {
                "schema": "apex.gym.actuator-observation/1",
                "time": 0.0,
                "event_time": 0.0,
                "scalar_speed_mps": speed,
                "beta_rad": beta,
                "yaw_rate_radps": yaw,
                "physical_steering_rad": angle,
                "provenance": "UPSTREAM_SOURCE_FUNCTION_PRESTATE",
                "role": "actuator_conversion_only",
                "clock_id": "characterization-clock",
                "sample_id": 0,
                "frame_id": "cg_body",
                "origin": "upstream_high_speed_cg",
            }
            result = adapter.preview({"delta": 0.1, "a_cmd": native}, observation)
            target = result["gym_action"][1]
            acceleration, rate = dynamic.pid(
                target,
                0.1,
                speed,
                angle,
                default["sv_max"],
                default["a_max"],
                default["v_max"],
                default["v_min"],
            )
            derivative = dynamic.vehicle_dynamics_st(
                np.array([0.0, 0.0, angle, speed, 0.0, yaw, beta]),
                np.array([rate, acceleration]),
                *arguments,
            )
            effect = derivative[3] * np.cos(beta) - speed * np.sin(beta) * (derivative[6] + yaw)
            compare(
                "body_scalar_conversion",
                result["instantaneous_predicted_native_equivalent_mps2"],
                effect,
                {
                    "state_v_beta_r_delta": [speed, beta, yaw, angle],
                    "requested_native": native,
                    "candidate": result,
                    "instantaneous_only": True,
                },
            )

    # Execute unmodified queue statements from the pinned method, without its plant/sensor code.
    base_path = source / "gym/f110_gym/envs/base_classes.py"
    base = ast.parse(base_path.read_text())
    car_class = next(
        node for node in base.body if isinstance(node, ast.ClassDef) and node.name == "RaceCar"
    )
    update = next(
        node
        for node in car_class.body
        if isinstance(node, ast.FunctionDef) and node.name == "update_pose"
    )
    queue_statements = copy.deepcopy(update.body[1:3])
    assert isinstance(queue_statements[0], ast.Assign) and isinstance(queue_statements[1], ast.If)
    queue_function = ast.FunctionDef(
        name="queue_only",
        args=copy.deepcopy(update.args),
        body=queue_statements + [ast.Return(value=ast.Name(id="steer", ctx=ast.Load()))],
        decorator_list=[],
    )
    reset = copy.deepcopy(
        next(
            node
            for node in car_class.body
            if isinstance(node, ast.FunctionDef) and node.name == "reset"
        )
    )
    namespace = {"np": np}
    exec(
        compile(
            ast.fix_missing_locations(ast.Module(body=[queue_function, reset], type_ignores=[])),
            str(base_path),
            "exec",
        ),
        namespace,
    )
    car = SimpleNamespace(seed=12345, steer_buffer=np.empty(0), steer_buffer_size=2)
    mirror = SteeringTargetBuffer(2)
    queue_rows = []
    for target in (0.1, 0.1, 0.2, -0.2, 0.0, 0.4):
        actual = float(namespace["queue_only"](car, target, 1.0))
        predicted = mirror.update(target)
        compare("steering_queue_source_statements", predicted, actual, {"target": target})
        queue_rows.append(
            {"target": target, "post_buffer": actual, "buffer": car.steer_buffer.tolist()}
        )
    namespace["reset"](car, np.array([1.0, 2.0, 0.3]))
    assert car.steer_buffer.size == 0 and np.array_equal(
        car.state, [1.0, 2.0, 0.0, 0.0, 0.3, 0.0, 0.0]
    )

    # Full upstream Env.reset method, with an explicitly non-driving coordinator stub.
    env_tree = ast.parse((source / "gym/f110_gym/envs/f110_env.py").read_text())
    env_class = next(
        node for node in env_tree.body if isinstance(node, ast.ClassDef) and node.name == "F110Env"
    )
    env_reset = copy.deepcopy(
        next(
            node
            for node in env_class.body
            if isinstance(node, ast.FunctionDef) and node.name == "reset"
        )
    )
    env_namespace = {"np": np}
    exec(
        compile(
            ast.fix_missing_locations(ast.Module(body=[env_reset], type_ignores=[])),
            "pinned_env_reset_fixture",
            "exec",
        ),
        env_namespace,
    )
    env = SimpleNamespace(
        num_agents=1,
        ego_idx=0,
        sim=SimpleNamespace(reset=lambda poses: namespace["reset"](car, poses[0])),
    )

    def no_driving_step(action):
        namespace["queue_only"](car, float(action[0, 0]), float(action[0, 1]))
        env.current_time += 0.01
        return (
            {
                "ego_idx": 0,
                "poses_x": [1.0],
                "poses_y": [2.0],
                "poses_theta": [0.3],
                "lap_times": [0.0],
                "lap_counts": [0],
            },
            0.01,
            False,
            {},
        )

    env.step = no_driving_step
    env_namespace["reset"](env, np.array([[1.0, 2.0, 0.3]]))
    assert env.current_time == 0.01 and car.steer_buffer.tolist() == [0.0]
    steering_history = []
    angle = 0.384
    for _ in range(6):
        _, rate = dynamic.pid(
            1.0,
            0.4,
            1.0,
            angle,
            default["sv_max"],
            default["a_max"],
            default["v_max"],
            default["v_min"],
        )
        angle += 0.01 * dynamic.steering_constraint(
            angle, rate, default["s_min"], default["s_max"], default["sv_min"], default["sv_max"]
        )
        steering_history.append(float(angle))
    raw = directory / "function_rows.jsonl"
    raw.write_text("".join(json.dumps(row, allow_nan=False) + "\n" for row in rows))
    distributions = {}
    for name in expected:
        dist = metadata.distribution(name)
        record = next(file for file in dist.files if str(file).endswith(".dist-info/RECORD"))
        distributions[name] = {
            "version": dist.version,
            "RECORD_sha256": hashlib.sha256(
                Path(dist.locate_file(record)).read_bytes()
            ).hexdigest(),
        }
    metrics = {}
    for kind in sorted({row["kind"] for row in rows}):
        selected = [row for row in rows if row["kind"] == kind]
        values = np.asarray([row["signed_error"] for row in selected]).reshape(len(selected), -1)
        channels = (
            ["acceleration_mps2", "steering_rate_radps"]
            if kind == "pid"
            else ["body_native_equivalent_mps2"]
            if kind == "body_scalar_conversion"
            else ["steering_rate_radps"]
            if kind == "steering_constraint"
            else ["steering_target_rad"]
            if "queue" in kind
            else ["acceleration_mps2"]
        )
        metrics[kind] = {
            name: {
                "bias": float(values[:, i].mean()),
                "rms": float(np.sqrt(np.mean(values[:, i] ** 2))),
                "peak_abs": float(np.max(np.abs(values[:, i]))),
            }
            for i, name in enumerate(channels)
        }
    result = {
        "function_error_metrics": metrics,
        "schema": "apex.gym.characterization/1",
        "status": "PASS_UPSTREAM_FUNCTION_CHARACTERIZATION",
        "qualification": "UPSTREAM_SOURCE_VERIFIED_CONVERSION",
        "profile_sha256": profile.sha256,
        "upstream_revision": UPSTREAM,
        "source_files": dict(KNOWN_HASHES),
        "conversion_source_sha256": hashlib.sha256(
            (ROOT / "src/apex/sim_ready/v2/gym_conversion.py").read_bytes()
        ).hexdigest(),
        "adapter_source_sha256": hashlib.sha256(
            (ROOT / "src/apex/sim_ready/v2/gym_adapter.py").read_bytes()
        ).hexdigest(),
        "characterization_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "checks": len(rows),
        "all_checks_passed": all(row["passed"] for row in rows),
        "roundoff_criterion": "64*float64_epsilon*max(1,abs(actual),abs(predicted)); "
        "arithmetic identity, not physical performance acceptance",
        "max_absolute_error": max(row["absolute_error"] for row in rows),
        "steering_queue_rows": queue_rows,
        "reset_fixture": {
            "RaceCar": "exact source reset method; queue empty",
            "F110Env": "exact source reset method with non-driving step stub; time0.01, queue[0]",
            "full_Gym_runtime": "NOT_INSTALLED_NOT_EXECUTED",
        },
        "steering_only_Euler_fixture": {
            "dt": 0.01,
            "target": 0.4,
            "initial_angle": 0.384,
            "angles": steering_history,
            "physical_driving": False,
            "meaning": "source-defined actuator-only discrete response; "
            "target oscillation is retained",
        },
        "runtime": {
            "python": sys.version,
            "executable_sha256": hashlib.sha256(
                Path(sys.executable).resolve().read_bytes()
            ).hexdigest(),
            "distributions": distributions,
        },
        "function_rows_sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
        "plant_stepped": False,
        "APEX_optimizer_executed": False,
        "actual_target_qualified": False,
        "physical_performance_tolerances": (
            "PENDING owner envelope, sensor accuracy and numerical fidelity; "
            "no invented physical acceptance values"
        ),
    }
    (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {
                key: result[key]
                for key in (
                    "status",
                    "checks",
                    "max_absolute_error",
                    "plant_stepped",
                    "actual_target_qualified",
                )
            }
        )
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    characterize(parser.parse_args().output)
