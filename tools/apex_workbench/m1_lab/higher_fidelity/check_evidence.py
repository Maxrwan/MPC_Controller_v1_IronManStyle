"""Reconstruct HF-W1 physics and chronology from retained stage records."""

import argparse
import gzip
import json
from math import cos, hypot, isfinite, sin
from pathlib import Path

from .cases import CAMPAIGN
from .plant import FORCE_TOL_N, MODE_A, NS

MASS = 3.5
INERTIA = 0.05
WEIGHT = MASS * 9.80665
WHEEL_X = (0.16, 0.16, -0.16, -0.16)
WHEEL_Y = (0.12, -0.12, 0.12, -0.12)
REFINEMENT_LIMITS = (0.002, 0.002, 0.008, 0.001, 0.001, 0.001)
PAIRS = (
    ("a_straight", "a_straight_half"), ("a_left", "a_left_half"),
    ("a_combined", "a_combined_half"), ("b_straight", "b_straight_half"),
    ("b_left", "b_left_half"), ("b_combined", "b_combined_half"),
)


def read(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_stage(stage, request, ideal, stats):
    stats["stages"] += 1
    require(all(map(isfinite, [*stage["motion"], stage["steer"]])), "nonfinite stage state")
    if not stage["force_evaluated"]:
        require(stage["status"] in ("domain", "invalid"), "missing force evaluation")
        return
    fx_body, fy_body = [], []
    for index, (fx, fy, fz, cap_x, cap_y) in enumerate(
        zip(*(stage[key] for key in ("fx", "fy", "fz", "fx_max", "fy_max")), strict=True)
    ):
        require(all(map(isfinite, (fx, fy, fz, cap_x, cap_y))), "nonfinite contact value")
        require(min(fz, cap_x, cap_y) >= 0, "negative load or limit")
        if fz > 0:
            utilization = hypot(fx / cap_x, fy / cap_y)
            require(utilization <= 1 + 1e-12 and abs(utilization - stage["utilization"][index]) <= 1e-12,
                    "individual tire constraint")
            stats["max_utilization"] = max(stats["max_utilization"], utilization)
        else:
            require(fx == fy == 0 and stage["utilization"][index] is None
                    and stage["unloaded"][index], "unloaded wheel")
        angle = stage["steer"] if index < 2 else 0.0
        fx_body.append(fx * cos(angle) - fy * sin(angle))
        fy_body.append(fx * sin(angle) + fy * cos(angle))
    x_force, y_force = sum(fx_body), sum(fy_body)
    moment = sum(x * fy - y * fx for x, y, fx, fy in zip(WHEEL_X, WHEEL_Y, fx_body, fy_body, strict=True))
    err = max(abs(x_force - stage["body_fx"]), abs(y_force - stage["body_fy"]))
    stats["max_body_rotation_error_n"] = max(stats["max_body_rotation_error_n"], err)
    load_error = abs(sum(stage["fz"]) - WEIGHT)
    stats["max_load_balance_error_n"] = max(stats["max_load_balance_error_n"], load_error)
    require(err <= 1e-10 and load_error <= 1e-10, "body force or load balance")
    require(abs(moment - stage["yaw_moment"]) <= 1e-10 and abs(moment / INERTIA - stage["dr"]) <= 1e-10,
            "yaw moment or yaw acceleration")
    _, vy, yaw_rate = stage["motion"]
    require(abs((x_force - stage["resistance"]) / MASS + yaw_rate * vy - stage["dvx"]) <= 1e-10,
            "CG acceleration")
    residual = abs(x_force - request)
    stats["max_evaluations"] = max(stats["max_evaluations"], stage["evaluations"])
    require(0 < stage["evaluations"] <= 66, "force-map evaluation bound")
    if ideal:
        require(stage["resistance"] == 0, "Mode A resistance leak")
        if stage["status"] == "ok":
            stats["max_accepted_force_residual_n"] = max(stats["max_accepted_force_residual_n"], residual)
            require(residual <= FORCE_TOL_N + 1e-13, "Mode A force residual")
        elif stage["status"] == "force_unavailable":
            require(residual > FORCE_TOL_N and any(stage["saturated"]), "invalid force rejection evidence")
            stats["unavailable_residual_n"] = residual
    else:
        stats["max_stock_force_gap_n"] = max(stats["max_stock_force_gap_n"], residual)
    if any(stage["saturated"]):
        stats["saturated_stages"] += 1


def check_trace(rows, stats):
    initial, final = rows[0], rows[-1]
    case = initial["scenario"]
    ideal = initial["mode"] == MODE_A
    command_schedule = {t: [delta, a] for t, delta, a in initial["commands"]}
    time, steer = 0, initial["steer_rad"]
    accepted, rejected = {}, []
    remainder = False
    for row in rows[1:-1]:
        event = row["event"]
        if event == "scripted_command_hold":
            require(row["t_ns"] == time and row["command"] == command_schedule.pop(time), "command chronology")
            command = row["command"]
            continue
        require(row["requested_body_force_n"] == MASS * command[1], "force-request units and mass")
        if event == "rejected_interval":
            require(row["t_ns"] == time and row["command"] == command, "rejection chronology")
            require(row["last_committed_truth"] == (accepted[time]["truth"] if time else initial["state"]),
                    "rollback truth")
            for substep in row["trial_substeps"]:
                for stage in substep["stages"]:
                    check_stage(stage, row["requested_body_force_n"], ideal, stats)
            rejected.append(row)
            continue
        require(event == "plant_interval" and row["start_ns"] == time and row["command"] == command,
                "held-command interval")
        require(row["end_ns"] - time <= initial["event_ceiling_ns"], "outer event ceiling")
        require(all(map(isfinite, [*row["truth"], *row["world"], *row["steer_rad"]])), "nonfinite truth")
        for substep in row["substeps"]:
            duration = substep["duration_ns"]
            require(substep["start_ns"] == time and 0 < duration <= initial["max_step_ns"], "substep tiling")
            remainder |= duration < initial["max_step_ns"]
            stages = substep["stages"]
            require([s["fraction"] for s in stages] == [0, .5, .5, 1, 1], "RK4 readback shape")
            for stage in stages:
                require(stage["status"] == "ok" and stage["force_evaluated"], "invalid accepted stage")
                check_stage(stage, row["requested_body_force_n"], ideal, stats)
                if ideal:
                    travel = stage["fraction"] * duration / NS
                    expected = steer + min(travel, max(-travel, command[0] - steer))
                    require(abs(stage["steer"] - expected) <= 1e-12, "Mode A steer ramp")
            following_steer = stages[-1]["steer"]
            max_rate = 1.0 if ideal else 10.0
            require(abs(following_steer) <= 0.4 + 1e-12
                    and abs(following_steer - steer) <= max_rate * duration / NS + 1e-12,
                    "steering envelope")
            steer = following_steer
            time += duration
        require(time == row["end_ns"] and row["steer_rad"] == [steer, steer, 0, 0], "plant endpoint")
        if not ideal:
            require(row["pack_v"] > 0 and 0 <= row["soc"] <= 1 and
                    all(s["drive_torque_nm"] is not None for s in row["substeps"]), "stock actuator telemetry")
        accepted[time] = row
    require(time == final["time_ns"], "final event clock")
    if case in ("unavailable", "low_speed"):
        expected = "force_unavailable" if case == "unavailable" else "domain"
        require(final["status"] == expected and time == 0 and len(rejected) == 1
                and rejected[0]["trial_substeps"][-1]["stages"][-1]["status"] == expected, "expected rejection")
    else:
        require(final["status"] == "ok" and time == initial["end_ns"] and not command_schedule
                and not rejected, "complete trace")
    if case == "straight":
        require(remainder, "missing off-grid remainder")
        if ideal:
            for acceleration, sign in ((1.5, -1), (-2.2, 1)):
                row = next(row for row in accepted.values() if row["command"][1] == acceleration)
                stage = row["substeps"][0]["stages"][0]
                require(sign * (sum(stage["fz"][:2]) - WEIGHT / 2) > 0, "longitudinal load transfer sign")
                require(acceleration * stage["dvx"] > 0, "straight force and motion sign")
        else:
            require(any(
                abs(row["substeps"][-1]["stages"][-1]["body_fx"] - MASS * row["command"][1]) > FORCE_TOL_N
                for row in accepted.values()
            ), "straight stock force gap")
    if case == "combined" and ideal:
        require(any(s["body_fx"] < 0 and any(s["saturated"]) for row in accepted.values()
                    for substep in row["substeps"] for s in substep["stages"]), "combined braking saturation")
    if case == "seam":
        require(final["truth"][4] > initial["track_length"] and
                list(row["truth"][4] for row in accepted.values()) ==
                sorted(row["truth"][4] for row in accepted.values()), "canonical lap seam")
    return accepted


def _compare(left, right, signs):
    require(left.keys() == right.keys(), "comparison event timestamps")
    return [max(abs(left[t]["truth"][i] - signs[i] * right[t]["truth"][i]) for t in left)
            for i in range(6)]


def audit(folder):
    ledger = [json.loads(line) for line in (folder / "ledger.jsonl").read_text().splitlines()]
    consumed = [row["trace"] for row in ledger if row["event"] == "consumed"]
    require(consumed == [item[0] for item in CAMPAIGN] and len(consumed) <= 20, "campaign budget or identity")
    stats = dict(stages=0, saturated_stages=0, max_utilization=0.0, max_evaluations=0,
                 max_accepted_force_residual_n=0.0, max_body_rotation_error_n=0.0,
                 max_load_balance_error_n=0.0, max_stock_force_gap_n=0.0)
    traces = {name: check_trace(read(folder / f"{name}.jsonl.gz"), stats) for name in consumed}
    require((folder / "a_straight.jsonl.gz").read_bytes() ==
            (folder / "a_straight_repeat.jsonl.gz").read_bytes(), "repeatability")
    mirrored = _compare(traces["a_left"], traces["a_right"], (1, -1, -1, -1, 1, -1))
    require(max(mirrored) <= 1e-8, "left/right mirror")
    left_final = list(traces["a_left"].values())[-1]
    require(left_final["truth"][2] > 0 and left_final["truth"][5] > 0, "positive-left motion")
    require(any(s["yaw_moment"] > 0 for row in traces["a_left"].values()
                for sub in row["substeps"] for s in sub["stages"]), "positive-left yaw moment")
    require(stats["max_stock_force_gap_n"] > FORCE_TOL_N and any(
        abs(row["steer_rad"][0] - row["command"][0]) > 0.01 for row in traces["b_left"].values()
    ), "stock realization distinction")
    refinement = {coarse: _compare(traces[coarse], traces[fine], (1,) * 6) for coarse, fine in PAIRS}
    for name, values in refinement.items():
        require(all(v <= limit for v, limit in zip(values, REFINEMENT_LIMITS, strict=True)),
                f"refinement {name}: {values}")
    return dict(stats, traces=len(consumed), revision=ledger[0]["revision"], refinement=refinement, mirror=mirrored)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder), indent=2, allow_nan=False))
