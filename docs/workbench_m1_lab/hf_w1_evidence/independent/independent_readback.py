"""Independent stdlib-only readback of retained HF-W1 JSONL.gz journals."""
import argparse
import gzip
import json
import math
from pathlib import Path


def read(path):
    with gzip.open(path, mode="rt") as stream:
        return [json.loads(line) for line in stream]


def max_error(a, b):
    return max(abs(x - y) for x, y in zip(a, b, strict=True))


def advance(motion, derivative, dt):
    return [x + dt * dx for x, dx in zip(motion, derivative, strict=True)]


def stage_physics(stage):
    angle = [stage["steer"]] * 2 + [0.0] * 2
    force_x, force_y, utilization = [], [], []
    for i, (fx, fy, fz, fxmax, fymax) in enumerate(
        zip(*(stage[key] for key in ("fx", "fy", "fz", "fx_max", "fy_max")), strict=True)
    ):
        assert fz > 0.0 and min(fxmax, fymax) > 0.0 and not stage["unloaded"][i]
        assert all(map(math.isfinite, (fx, fy, fz, fxmax, fymax)))
        force_x.append(fx * math.cos(angle[i]) - fy * math.sin(angle[i]))
        force_y.append(fx * math.sin(angle[i]) + fy * math.cos(angle[i]))
        utilization.append(math.hypot(fx / fxmax, fy / fymax))
    body_x, body_y = math.fsum(force_x), math.fsum(force_y)
    moment = math.fsum(
        x * fy - y * fx for x, y, fx, fy in zip(
            (.16, .16, -.16, -.16), (.12, -.12, .12, -.12), force_x, force_y, strict=True
        )
    )
    vx, vy, r = stage["motion"]
    derivative = [
        (body_x - stage["resistance"]) / 3.5 + r * vy,
        body_y / 3.5 - r * vx,
        moment / .05,
    ]
    assert max_error((stage["body_fx"], stage["body_fy"], stage["yaw_moment"]),
                     (body_x, body_y, moment)) <= 1e-10
    assert max_error((stage["dvx"], stage["dr"]), (derivative[0], derivative[2])) <= 1e-10
    assert max_error(stage["utilization"], utilization) <= 1e-12
    balance = abs(math.fsum(stage["fz"]) - 3.5 * 9.80665)
    assert balance <= 1e-10 and max(utilization) <= 1 + 1e-12
    return body_x, derivative, balance, max(utilization)


def audit(folder):
    ledger = [json.loads(row) for row in (folder / "ledger.jsonl").read_text().splitlines()]
    revision = "b722267abd2175932e1f269143700c2444b8789e"
    assert ledger[0] == {"event": "campaign", "revision": revision, "trace_limit": 20}
    claims, outcomes = ledger[1::2], ledger[2::2]
    assert len(claims) == len(outcomes) == 17
    filenames = {row["trace"] + ".jsonl.gz" for row in claims}
    assert len(filenames) == 17
    assert {p.name for p in folder.glob("*.jsonl.gz")} == filenames
    comparisons = {}
    rejected = {}
    force_residual = [0.] * 5
    stage_count = [0] * 5
    budget = [0, 0]
    remainder_summary = {"count": 0, "shortest_ns": 1_000_000}
    straight_stock = {"max_abs_tire_force_gap_n": 0.0, "min_delivered_torque_nm": 0.0,
                      "esc_saturated_substeps": 0}
    physical_limits = {"reconstructed_motion_error": 0., "load_balance_error_n": 0., "utilization": 0.}
    for claim, outcome in zip(claims, outcomes, strict=True):
        name = claim["trace"]
        assert claim["event"] == "consumed" and outcome["event"] == "outcome"
        assert outcome["trace"] == name and outcome["status"] == outcome["expected"]
        rows = read(folder / (name + ".jsonl.gz"))
        start, final = rows[0], rows[-1]
        assert start["event"] == "initial" and final["event"] == "final"
        assert all(start[key] == claim[key] for key in ("mode", "scenario", "max_step_ns"))
        assert start["event_ceiling_ns"] == 5_000_000
        assert start["upstream"] == "468490f5cf46386ad9fce463336deedd559b6912"
        assert final["status"] == outcome["status"]
        assert start["end_ns"] <= 2_000_000_000
        history = {0: start["state"]}
        expected_commands = list(start["commands"])
        time = 0
        steer = start["steer_rad"]
        previous = start["state"][:3]
        for row in rows[1:-1]:
            if row["event"] == "scripted_command_hold":
                head = expected_commands.pop(0)
                assert row["t_ns"] == time == head[0] and row["command"] == head[1:]
                command = row["command"]
                continue
            target = 3.5 * command[1]
            assert row["command"] == command and row["requested_body_force_n"] == target
            if row["event"] == "rejected_interval":
                assert time == row["t_ns"] == 0 and len(history) == 1
                assert row["last_committed_truth"] == final["truth"] == history[0]
                assert len(row["trial_substeps"]) == len(row["trial_substeps"][0]["stages"]) == 1
                failed = row["trial_substeps"][0]["stages"][0]
                reason = final["status"]
                assert reason == row["status"] == failed["status"]
                rejection = {"status": reason, "committed_ns": time, "evaluations": failed["evaluations"]}
                if reason == "force_unavailable":
                    body_x, *_ = stage_physics(failed)
                    assert abs(target - body_x) > 1e-6 and any(failed["saturated"])
                    rejection.update(target_n=target, best_trial_body_force_n=body_x)
                else:
                    assert reason == "domain" and failed["motion"][0] < 0.5
                    assert not failed["force_evaluated"] and failed["evaluations"] == 0
                rejected[name] = rejection
                continue
            assert row["event"] == "plant_interval"
            assert row["start_ns"] == time and time < row["end_ns"] <= time + 5_000_000
            if expected_commands:
                assert row["end_ns"] <= expected_commands[0][0]
            for substep in row["substeps"]:
                ns = substep["duration_ns"]
                assert substep["start_ns"] == time and 0 < ns <= start["max_step_ns"]
                if ns < start["max_step_ns"]:
                    remainder_summary["count"] += 1
                    remainder_summary["shortest_ns"] = min(remainder_summary["shortest_ns"], ns)
                time += ns
                if name == "b_straight":
                    straight_stock["min_delivered_torque_nm"] = min(
                        straight_stock["min_delivered_torque_nm"], substep["drive_torque_nm"]
                    )
                    straight_stock["esc_saturated_substeps"] += int(substep["esc_saturated"])
                samples = substep["stages"]
                assert [s["fraction"] for s in samples] == [0, .5, .5, 1, 1]
                assert all(s["status"] == "ok" and s["force_evaluated"] for s in samples)
                dt = ns * 1e-9
                slopes = []
                for i, sample in enumerate(samples):
                    body_x, derivative, balance, utilization = stage_physics(sample)
                    physical_limits["load_balance_error_n"] = max(physical_limits["load_balance_error_n"], balance)
                    physical_limits["utilization"] = max(physical_limits["utilization"], utilization)
                    if name == "b_straight":
                        straight_stock["max_abs_tire_force_gap_n"] = max(
                            straight_stock["max_abs_tire_force_gap_n"], abs(body_x - target)
                        )
                    slopes.append(derivative)
                    ideal = name.startswith("a_")
                    budget[not ideal] += 1
                    if ideal:
                        assert sample["resistance"] == 0 and 1 <= sample["evaluations"] <= 66
                        error = abs(body_x - target)
                        assert error <= 1e-6
                        force_residual[i] = max(force_residual[i], error)
                        stage_count[i] += 1
                        slew = sample["fraction"] * dt
                        assert abs(sample["steer"] - steer - max(-slew, min(slew, command[0] - steer))) <= 1e-12
                # Recover the three integrated rigid-body velocities directly from
                # logged contact forces, then compare all three stage iterates.
                expected_motion = [
                    previous,
                    advance(previous, slopes[0], dt / 2),
                    advance(previous, slopes[1], dt / 2),
                    advance(previous, slopes[2], dt),
                    advance(previous, [math.fsum((a, 2*b, 2*c, d))/6 for a,b,c,d in
                                       zip(*slopes[:4], strict=True)], dt),
                ]
                error = max(max_error(x, y["motion"]) for x, y in zip(expected_motion, samples, strict=True))
                physical_limits["reconstructed_motion_error"] = max(physical_limits["reconstructed_motion_error"], error)
                assert error <= 1e-12
                previous = samples[-1]["motion"]
                next_steer = samples[-1]["steer"]
                assert abs(next_steer) <= .4 + 1e-12
                assert abs(next_steer - steer) <= (1.0 if name.startswith("a_") else 10.0) * dt + 1e-12
                steer = next_steer
            assert time == row["end_ns"]
            assert row["truth"][:3] == previous and row["steer_rad"] == [steer] * 2 + [0., 0.]
            assert all(map(math.isfinite, row["truth"] + row["world"]))
            history[time] = row["truth"]
        assert final["time_ns"] == time and final["truth"] == history[time] and not expected_commands
        if final["status"] == "ok":
            assert time == start["end_ns"]
        comparisons[name] = history
    assert set(rejected) == {"a_unavailable", "a_low_speed"}
    assert (folder / "a_straight.jsonl.gz").read_bytes() == (folder / "a_straight_repeat.jsonl.gz").read_bytes()
    refinements = {}
    tolerances = (.002, .002, .008, .001, .001, .001)
    for mode in ("a", "b"):
        for scenario in ("straight", "left", "combined"):
            case = f"{mode}_{scenario}"
            full, half = comparisons[case], comparisons[case + "_half"]
            assert full.keys() == half.keys()
            differences = [max(abs(full[t][i] - half[t][i]) for t in full) for i in range(6)]
            assert all(err <= tol for err, tol in zip(differences, tolerances, strict=True))
            refinements[case] = {"max_component_difference": differences, "event_count": len(full)}
    left, right = comparisons["a_left"], comparisons["a_right"]
    assert left.keys() == right.keys()
    signs = (1, -1, -1, -1, 1, -1)
    mirror = max(max_error(left[t], [s * x for s, x in zip(signs, right[t], strict=True)]) for t in left)
    assert mirror <= 1e-8
    seam = [row[4] for row in comparisons["a_seam"].values()]
    assert all(end > begin for begin, end in zip(seam, seam[1:]))
    assert seam[0] < read(folder / "a_seam.jsonl.gz")[0]["track_length"] < seam[-1]
    return {
        "reviewed_revision": revision,
        "trace_count": len(claims),
        "accepted_trace_count": len(claims) - len(rejected),
        "accepted_stage_counts_a_b": budget,
        "mode_a_stage_order": ["k1", "k2", "k3", "k4", "endpoint"],
        "mode_a_stage_counts": stage_count,
        "max_mode_a_force_residual_n": force_residual,
        "physical_limits": physical_limits,
        "original_straight_stock_coverage": {
            **straight_stock,
            "prospective_criterion": "max_abs_tire_force_gap_n > 1e-6",
            "pass": straight_stock["max_abs_tire_force_gap_n"] > 1e-6,
        },
        "off_grid_remainders": remainder_summary,
        "rejections": rejected,
        "byte_equal_same_build_mode_a_repeat": True,
        "refinements": refinements,
        "mirror_max_absolute_difference": mirror,
        "lap_seam_advance_m": seam[-1] - seam[0],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.raw), indent=2))
