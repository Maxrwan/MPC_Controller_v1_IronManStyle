"""Reconcile shared-graph backend requests, admissions and steer/yaw histories."""

import numpy as np

from experiments.a1.runtime import constraint_labels

from .steering_time import protocol
from .stitch import TOL


def finite_or_inf(values):
    return np.array(
        [
            float(value["nonfinite"]) if isinstance(value, dict) else value
            for value in np.asarray(values, dtype=object).ravel()
        ]
    )


def audit_requests(groups, problem, policy):
    """Read request values and independently evaluate the frozen graph and bounds."""
    timing = protocol()
    sequence = timing["logical_duration_sequence_s"]
    previous = []
    releases = {}
    packets = {row["plan_id"]: row for row in groups["original_candidate"]}
    for index, row in enumerate(groups["asap_release"]):
        pid = row["plan_id"]
        assert pid == index + 1
        estimate = float(np.median(previous[-5:])) if previous else timing["initial_estimate_s"]
        stitch = row["time"] + estimate + timing["timing_margin_s"]
        duration = sequence[index % len(sequence)]
        np.testing.assert_allclose(row["estimator_samples_s"], previous[-5:], atol=TOL, rtol=0)
        np.testing.assert_allclose(row["stitch_s"], stitch, atol=TOL, rtol=0)
        np.testing.assert_allclose(
            row["scheduled_available_s"], row["time"] + duration, atol=TOL, rtol=0
        )
        assert row["logical_preparation_s"] == duration
        if index:
            np.testing.assert_allclose(
                row["time"], releases[pid - 1]["scheduled_available_s"], atol=TOL, rtol=0
            )
        prior = max(
            p for p, packet in packets.items() if p < pid and packet["timestamps"][0] < stitch - TOL
        )
        packet = packets[prior]
        j = int(np.searchsorted(packet["timestamps"], stitch - TOL)) - 1
        assert 0 <= j < len(packet["controls"])
        assert row["previous_nominal_knot_packet_id"] == prior
        assert row["previous_nominal_knot_s"] == packet["timestamps"][j]
        np.testing.assert_array_equal(row["previous_nominal_command"], packet["controls"][j])
        assert 0 < stitch - packet["timestamps"][j] <= problem.config.dt + TOL
        previous.append(row["scheduled_available_s"] - row["time"])
        releases[pid] = row

    admitted = {r["plan_id"]: r for r in groups.get("optimizer_output", ())}
    records = groups["original_backend"]
    assert len({row["plan_id"] for row in records}) == len(records)
    assert {row["plan_id"] for row in records} == {0, *releases}
    indices = [
        i
        for i, label in enumerate(constraint_labels(problem))
        if label.endswith(".steering_increment")
    ]
    assert len(indices) == problem.config.horizon
    bounds, joint_admissions, raw_bound_residuals = [], 0, []
    for row in records:
        pid, request = row["plan_id"], row["request"]
        lo, hi = problem.lbg.copy(), problem.ubg.copy()
        if policy == "s2":
            hi[indices] = 0.9 * problem.config.steering_rate * problem.config.dt
            lo[indices] = -hi[indices]
        parameter = np.asarray(request["p"]).ravel()
        assert parameter.size == problem.nlp["p"].numel()
        if pid:
            release = releases[pid]
            if policy != "control":
                rate = (0.9 if policy == "s2" else 1.0) * problem.config.steering_rate
                elapsed = release["stitch_s"] - release["previous_nominal_knot_s"]
                hi[indices[0]] = rate * elapsed
                lo[indices[0]] = -hi[indices[0]]
            assert release["first_steering_bound_rad"] == hi[indices[0]]
            np.testing.assert_array_equal(
                parameter[:8],
                [*release["anchor"]["nominal_state"], *release["previous_nominal_command"]],
            )
            bounds.append(hi[indices[0]])
        for key, expected in (
            ("lbg", lo),
            ("ubg", hi),
            ("lbx", problem.lbx),
            ("ubx", problem.ubx),
        ):
            np.testing.assert_array_equal(finite_or_inf(request[key]), expected)
        if row["answer"] is None or pid not in admitted:
            continue
        admission = admitted[pid]["diagnostics"].get("optimizer_output_admission")
        if not admission or not admission["accepted"]:
            continue
        raw = np.asarray(row["answer"]["x"]).ravel()
        np.testing.assert_array_equal(raw, admission["original_decision"])
        objective, constraint = problem.evaluate(raw, parameter)
        np.testing.assert_allclose(
            float(objective), float(np.asarray(row["answer"]["f"]).item()), atol=1e-8, rtol=1e-10
        )
        np.testing.assert_allclose(
            np.asarray(constraint).ravel(), finite_or_inf(row["answer"]["g"]), atol=1e-8, rtol=0
        )
        restored = problem.pack(*admitted[pid]["admitted"])
        for phase, decision in (("raw_feasibility", raw), ("restored_feasibility", restored)):
            _, g = problem.evaluate(decision, parameter)
            g = np.asarray(g).ravel()
            violation = max(0.0, np.max(lo - g), np.max(g - hi))
            variable = max(0.0, np.max(problem.lbx - decision), np.max(decision - problem.ubx))
            assert admission[phase]["passed"]
            np.testing.assert_allclose(
                violation, admission[phase]["constraint_violation"], atol=1e-12, rtol=0
            )
            np.testing.assert_allclose(
                variable, admission[phase]["variable_violation"], atol=1e-12, rtol=0
            )
            assert violation <= 1e-6 and variable <= 1e-8
            raw_bound_residuals.append(float(violation))
        joint_admissions += 1

    assert set(packets) <= admitted.keys()
    assert joint_admissions == len(packets)
    return {
        "backend_requests": len(records),
        "raw_and_restored_admissions": joint_admissions,
        "first_recurring_bound_range_rad": [min(bounds), max(bounds)] if bounds else None,
        "max_constraint_violation": max(raw_bound_residuals, default=None),
        "steering_rows": indices,
    }


def track_trace(raw, config):
    columns = (
        "request_s",
        "application_s",
        "progress_m",
        "active_plan",
        "nominal_steering_rad",
        "desired_steering_rad",
        "amplitude_limited_rad",
        "rate_limited_rad",
        "applied_rad",
        "amplitude_saturated",
        "tracker_rate_saturated",
        "application_rate_saturated",
        "actual_minus_nominal_yaw_rad_s",
        "active_lateral_error_m",
        "active_heading_error_rad",
        "plant_front_utilization",
        "plant_rear_utilization",
        "active_reserve_s",
    )
    states = raw["states"]
    times = [row["time"] for row in states]
    rows = []
    for control, index in zip(
        raw["controls"],
        np.searchsorted(times, [r["time"] - TOL for r in raw["controls"]]),
        strict=True,
    ):
        state = states[index]
        assert abs(state["time"] - control["time"]) <= TOL
        nominal = control["nominal_delta"]
        desired = nominal + control["delta_correction"]
        bounded = float(
            np.clip(desired, config["actual_control_lower"][0], config["actual_control_upper"][0])
        )
        rate_limited = control["requested_delta"]
        rows.append(
            [
                control["time"],
                control["application_time"],
                state["s_abs"],
                control["plan_id"],
                nominal,
                desired,
                bounded,
                rate_limited,
                control["delta"],
                abs(desired - bounded) > 1e-8,
                abs(rate_limited - bounded) > 1e-8,
                abs(rate_limited - control["delta"]) > 1e-8,
                control["error_r"],
                control["error_e_y"],
                control["error_e_psi"],
                state["front_utilization"],
                state["rear_utilization"],
                control["reserve"],
            ]
        )
    return {"columns": columns, "rows": rows}
