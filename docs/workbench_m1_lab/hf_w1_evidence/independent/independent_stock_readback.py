"""Read HF-W1 supplemental retained journals without any simulation imports."""
import argparse
import json
import math
from pathlib import Path

from independent_readback import advance, max_error, read, stage_physics


REVIEWED = "0b5300e5b06df9101537e541e82ef0a1e87f4941"
ORIGINAL = "b722267abd2175932e1f269143700c2444b8789e"
BREACH_NS = 21_375_351
FIXTURES = (("b_stock_limit", 1_000_000), ("b_stock_limit_half", 500_000))
LIMITS = [.002, .002, .008, .001, .001, .001]


def examine(journal, cap_ns):
    rows = read(journal)
    first, final = rows[0], rows[-1]
    assert first["mode"] == "B_stock_drivetrain" and first["scenario"] == "straight_stock_limit"
    assert first["event"] == "initial" and first["max_step_ns"] == cap_ns
    assert first["commands"] == [[0, 0, 0], [BREACH_NS, 0, -3]]
    assert final["event"] == "final" and final["status"] == "ok" and final["time_ns"] == 130_000_000
    seen_command_times = []
    t_ns = 0
    truth = {0: first["state"]}
    before = first["state"][:3]
    substeps = 0
    n_braking = 0
    gaps, realized, torque, resistance = [], [], [], []
    max_grip = 0.0
    max_motion_error = 0.0
    remainders = []
    wheelbase = 0.32
    static_front_load = 3.5 * 9.80665 / 2
    for row in rows[1:-1]:
        if row["event"] == "scripted_command_hold":
            assert row["t_ns"] == t_ns
            seen_command_times.append(t_ns)
            command = row["command"]
            continue
        assert row["event"] == "plant_interval" and row["start_ns"] == t_ns
        assert row["command"] == command and row["mode"] == first["mode"]
        brake = t_ns >= BREACH_NS
        assert command == ([0, -3] if brake else [0, 0])
        assert row["requested_body_force_n"] == (-10.5 if brake else 0.0)
        assert row["end_ns"] - t_ns <= 5_000_000
        if not brake:
            assert row["end_ns"] <= BREACH_NS
        for substep in row["substeps"]:
            dt_ns = substep["duration_ns"]
            assert substep["start_ns"] == t_ns and 0 < dt_ns <= cap_ns
            dt = dt_ns / 1e9
            t_ns += dt_ns
            substeps += 1
            if dt_ns < cap_ns:
                remainders.append(dt_ns)
            assert substep["esc_saturated"] == brake and substep["status"] == "ok"
            if brake:
                n_braking += 1
                torque.append(substep["drive_torque_nm"])
                assert abs(torque[-1] + 0.4) <= 1e-12
            else:
                assert substep["drive_torque_nm"] == 0.0
            samples = substep["stages"]
            assert [s["fraction"] for s in samples] == [0, .5, .5, 1, 1]
            slopes = []
            for stage in samples:
                assert stage["steer"] == 0.0 and stage["status"] == "ok" and stage["force_evaluated"]
                body_force, derivative, _, grip = stage_physics(stage)
                slopes.append(derivative)
                assert not any(stage["saturated"])
                assert stage["resistance"] > 0 and stage["dvx"] < 0
                assert stage["fy"] == [0.] * 4 and stage["yaw_moment"] == 0.0
                if brake:
                    assert abs(body_force + 8.0) <= 1e-10
                    assert abs(stage["demand"] - torque[-1] / .05) <= 1e-10
                    assert abs(body_force - torque[-1] / .05) <= 1e-10
                    assert abs(math.fsum(stage["fx"][:2])) <= 1e-10
                    expected_front = static_front_load - ((body_force - stage["resistance"]) * .06 / wheelbase)
                    assert abs(math.fsum(stage["fz"][:2]) - expected_front) <= 1e-10
                    max_grip = max(max_grip, grip)
                    gaps.append(body_force - row["requested_body_force_n"])
                    realized.append(body_force)
                    resistance.append(stage["resistance"])
                else:
                    assert abs(body_force) <= 1e-10
            predicted = (
                before,
                advance(before, slopes[0], dt / 2),
                advance(before, slopes[1], dt / 2),
                advance(before, slopes[2], dt),
                advance(before, [math.fsum((a, 2*b, 2*c, d))/6 for a,b,c,d in
                                 zip(*slopes[:4], strict=True)], dt),
            )
            for prediction, stage in zip(predicted, samples, strict=True):
                error = max_error(prediction, stage["motion"])
                max_motion_error = max(max_motion_error, error)
                assert error <= 1e-12
            before = samples[-1]["motion"]
        assert row["end_ns"] == t_ns and row["truth"][:3] == before
        truth[t_ns] = row["truth"]
    assert seen_command_times == [0, BREACH_NS] and t_ns == final["time_ns"] and truth[t_ns] == final["truth"]
    assert remainders and len(gaps) == 5 * n_braking
    assert all(abs(gap - 2.5) <= 1e-10 for gap in gaps)
    result = {
        "step_ns": cap_ns, "intervals": len(truth) - 1, "total_substeps": substeps,
        "braking_substeps": n_braking, "braking_stage_and_endpoint_samples": len(gaps),
        "braking_tire_saturated_stage_count": 0,
        "braking_peak_tire_utilization": max_grip,
        "braking_torque_nm_range": [min(torque), max(torque)],
        "requested_braking_force_n": -10.5, "realized_braking_force_n_range": [min(realized), max(realized)],
        "realized_minus_requested_n_range": [min(gaps), max(gaps)],
        "braking_resistance_n_range": [min(resistance), max(resistance)],
        "off_grid_substep_remainders_ns": remainders, "reconstructed_stage_motion_error": max_motion_error,
    }
    return truth, result


def audit(folder):
    ledger = [json.loads(row) for row in (folder / "ledger.jsonl").read_text().splitlines()]
    assert ledger[0] == {"event": "stock_supplement", "original_revision": ORIGINAL, "revision": REVIEWED}
    assert len(ledger) == 7
    assert {p.name for p in folder.glob("*.jsonl.gz")} == {f"{name}.jsonl.gz" for name, _ in FIXTURES}
    truths, results = [], {}
    for (name, step), consumption, outcome, audit_row in zip(
        FIXTURES, ledger[1::3], ledger[2::3], ledger[3::3], strict=True
    ):
        assert consumption == {"event": "consumed", "trace": name, "max_step_ns": step}
        assert outcome == {"event": "outcome", "trace": name, "status": "ok"}
        assert audit_row["event"] == "readback_passed" and audit_row["trace"] == name
        events, result = examine(folder / f"{name}.jsonl.gz", step)
        truths.append(events)
        results[name] = result
    coarse, fine = truths
    assert coarse.keys() == fine.keys()
    difference = [max(abs(coarse[t][i] - fine[t][i]) for t in coarse) for i in range(6)]
    assert all(value <= limit for value, limit in zip(difference, LIMITS, strict=True))
    return {"result": "PASS", "reviewed_revision": REVIEWED, "traces": results,
            "refinement_component_max_difference": difference,
            "refinement_component_limits": LIMITS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
