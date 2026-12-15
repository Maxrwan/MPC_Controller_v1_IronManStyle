"""Read retained ASAP-S histories without invoking IPOPT or propagating the plant."""

import argparse
from pathlib import Path

import numpy as np
from physics_refinement_v2.evidence import reconcile

from apex.physics_v2.plant import DynamicBicycleV2
from experiments.a1_closure.analysis import record_groups
from experiments.a1_closure.asap_s_readback import audit_requests, track_trace
from experiments.a1_closure.followup_diagnose import integral, records, sample_rows
from experiments.a1_closure.qualification import configured_controller
from experiments.a1_closure.stitch import dense, dense_step
from experiments.a1_ext.authority import digest, write

CASES = {"control": "control-relocated", "s1": "s1", "s2": "s2"}
START_M = 19.52


def compare(traces):
    progress = [np.array([row["progress_m"] for row in rows]) for rows in traces.values()]
    assert all(np.all(np.diff(s) > 0) for s in progress)
    end_m = min(s[-1] for s in progress)
    grid = np.unique(
        np.concatenate([[START_M, end_m], *(s[(s > START_M) & (s < end_m)] for s in progress)])
    )
    results = {}
    for (policy, rows), s in zip(traces.items(), progress, strict=True):
        inside = [row for row in rows if START_M <= row["progress_m"] <= end_m]
        yaw = np.interp(grid, s, [row["actual_minus_nominal_yaw_rad_s"] for row in rows])
        gap = np.interp(grid, s, [row["desired_steering_rad"] - row["applied_rad"] for row in rows])
        results[policy] = dict(
            minimum_yaw_rad_s=float(min(yaw)),
            maximum_yaw_rad_s=float(max(yaw)),
            steering_gap_rms_rad=float(np.sqrt(np.trapezoid(gap**2, grid) / (end_m - START_M))),
            tracker_rate_clamped=sum(row["tracker_rate_saturated"] for row in inside),
            amplitude_clamped=sum(row["amplitude_saturated"] for row in inside),
            samples=len(inside),
        )
    return dict(progress_window_m=[START_M, end_m], cases=results)


def run(root):
    import json

    def read(path):
        return json.loads(path.read_text())

    c, track, _ = configured_controller("shared")
    model = c.problem.model
    plant = DynamicBicycleV2(c.parameters, track, tire_physics=model.tire_physics)
    step = dense_step(model, track)

    def as_dense(packet):
        return dense(packet, step, c.config.dt / c.config.substeps, c.parameters.maximum_speed)

    schedules, traces, cases = {}, {}, {}
    ledger = read(root / "ledger.json")
    for policy, name in CASES.items():
        folder = root / name
        raw, cfg = read(folder / "raw.json"), read(folder / "configuration.json")
        assert digest(folder / "raw.json") == ledger["attempts"][name]["raw_sha256"]
        assert reconcile(folder, raw)["passed"]
        groups, torn = record_groups(folder)
        assert not torn and not (folder / "toolchain-denied.jsonl").exists()
        assert raw["failure"]["id"] == "AC-ASAP-HANDOFF-01"
        audited = audit_requests(groups, c.problem, policy)
        assert audited == read(folder / "summary.json")["request_audit"]
        schedules[policy] = [
            [r[k] for k in ("time", "stitch_s", "scheduled_available_s")]
            for r in groups["asap_release"]
        ]
        trace = track_trace(raw, cfg)
        assert trace["rows"] == read(folder / "steering_trace.json")["rows"]
        traces[policy] = [dict(zip(trace["columns"], row, strict=True)) for row in trace["rows"]]
        data = records(root, name, as_dense)
        _, physical, rating = sample_rows(name, data, plant, model)
        assert not rating["mismatched_rate_reconstructions"]
        moments = {"common_reversal_rad_s": integral(physical, data[3], plant, 4.32, 4.40)}
        if policy != "control":
            moments["through_final_tracker_tick_rad_s"] = integral(
                physical, data[3], plant, 4.32, 4.57
            )
        cases[policy] = dict(
            audited=audited,
            moment_attribution=moments,
            largest_accepted_state_stitch_difference=max(
                abs(x) for h in raw["handoffs"] for x in h["state_jump"]
            ),
            stop_error=raw["failure"]["observed"]["error"],
            rejected_stitch_plan=raw["failure"]["observed"]["plan_id"],
            latest_released_plan=raw["failure"]["plan_id"],
            preceding_authority_reserve_s=raw["failure"]["active_reserve_s"],
        )
    overlap = min(map(len, schedules.values()))
    for schedule in schedules.values():
        np.testing.assert_allclose(
            schedule[:overlap], schedules["control"][:overlap], atol=1e-10, rtol=0
        )
    return dict(
        matched_prospective_schedule_common_releases=overlap,
        comparable_progress=compare(traces),
        cases=cases,
        moment_term_order=["state", "steering", "longitudinal command"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.output, run(args.evidence))
