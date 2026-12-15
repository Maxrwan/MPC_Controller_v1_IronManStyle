"""Independent readback of the recovery claims, constrained requests and authority."""

import sys
from itertools import groupby
from pathlib import Path

import numpy as np
from physics_refinement_v2.evidence import reconcile

from apex.state import STATE_NAMES
from experiments.a1_closure import steering_time
from experiments.a1_closure.analysis import disturbance, mapped, record_groups
from experiments.a1_closure.asap_s_readback import audit_requests
from experiments.a1_closure.preview_stress import ORDER
from experiments.a1_closure.qualification import configured_controller, read
from experiments.a1_ext.authority import write


def check_preview(raw, packets):
    by_id = {r["plan_id"]: r for r in packets}
    committed = [p for p in raw["plans"] if not p["startup"]]
    command = raw["plans"][0]["prepositioned_control"][0]

    trace = []
    for index, row in enumerate(raw["controls"]):
        t = row["time"]
        assert abs(t - index * 0.01) < 1e-9
        assert abs(row["application_time"] - t - 0.005) < 1e-9
        latest = max([0] + [r["plan_id"] for r in committed if r["commit_time"] <= t + 1e-10])
        active = max(i for i in range(latest + 1) if by_id[i]["timestamps"][0] <= t + 1e-10)
        assert active == row["plan_id"]
        intended = row["nominal_delta"] + row["delta_correction"]
        low, high = max(-0.4, command - 0.01), min(0.4, command + 0.01)
        ungoverned = np.clip(intended, low, high)
        assert abs(ungoverned - row["ungoverned_request"]) < 1e-10
        knots = []
        for i in range(active, latest + 1):
            pkt = by_id[i]
            end = by_id[i + 1]["timestamps"][0] if i < latest else pkt["timestamps"][-1]
            for j, delta in enumerate(pkt["controls"]):
                start = pkt["timestamps"][j]
                if t + 1e-10 < start < end - 1e-10 and start <= t + 0.205:
                    knots.append((start, min(end, pkt["timestamps"][j + 1]), delta[0]))
        lower0, upper0 = low, high
        intervals = []
        conflict = False
        for start, end, target in knots:
            available = max(0, int(np.floor(((start + end) / 2 - t - 0.005 + 1e-10) / 0.01)))
            reach = available * 0.01
            intervals.append([start, end, target, target - reach, target + reach])
            conflict |= target - reach > high or target + reach < low
            low, high = np.clip([target - reach, target + reach], low, high)
        expected = np.clip(intended, low, high)
        assert abs(expected - row["requested_delta"]) < 1e-9
        assert abs(row["delta"] - command) <= 0.01 + 1e-9
        assert abs(row["delta"] - expected) < 1e-9
        gap = max([lower0] + [x[-2] for x in intervals]) - min(
            [upper0] + [x[-1] for x in intervals]
        )
        trace.append(
            [t, latest, active, intervals, low, high, gap, bool(conflict), expected - ungoverned]
        )
        command = row["delta"]

    return trace


def trace(path):
    raw = read(path / "raw.json")
    return dict(
        raw=raw, time=mapped(raw["states"], ["time"]).ravel(), x=mapped(raw["states"], STATE_NAMES)
    )


def audit(root, baseline):
    problem = configured_controller("shared")[0].problem
    total = 0
    for name in ORDER:
        folder = root / name
        raw = read(folder / "raw.json")
        assert reconcile(folder, raw)["passed"]
        groups, torn = record_groups(folder)
        assert not torn
        config = read(folder / "configuration.json")
        seq = config["timing"]["logical_duration_sequence_s"]
        assert seq == read(folder / "claim.json")["sequence"]
        steering_time.LOGICAL_PREPARATION_S = seq
        assert (
            audit_requests(groups, problem, "s2") == read(folder / "summary.json")["request_audit"]
        )
        rows = check_preview(raw, groups["original_candidate"])
        write(folder / "intervals.json", rows)
        assert all(h["accepted"] for h in raw["handoffs"])
        if name == "late":
            f = raw["failure"]
            assert (
                f["id"] == "AC-ASAP-DEADLINE-01"
                and f["discarded_future_plan_ids"] == [28]
                and f["active_plan_id"] == 27
                and max(r[1] for r in rows) == 27
            )
        else:
            assert read(folder / "summary.json")["passed"]
        print("gaps", sum(r[-3] > 1e-9 for r in rows), max(r[-3] for r in rows))
        du = np.array([r[-1] for r in rows])
        lengths = [len(list(v)) for k, v in groupby(abs(du) > 1e-8) if k]
        plans = raw["plans"][1:]
        m = read(folder / "metrics.json")
        print(
            name,
            len(rows),
            sum(lengths),
            max(lengths, default=0),
            abs(du).max(),
            sum(r[-2] for r in rows),
            np.percentile([u["projection_s"] * 1e6 for u in raw["controls"]], [50, 95, 100]),
        )
        print(
            "authority",
            len(raw["handoffs"]),
            min(r["reserve"] for r in raw["states"]),
            m["peak_stitch_difference"],
            m["max_actual_axle_utilization"],
            m["active_tracking"]["maximum_absolute"],
            m["tracker_rate_clamp_count"],
            m["saturation_count"],
            m["apply_rate_clamp_count"],
        )
        for k in ["deadline_slack_s", "steering_elapsed_s"]:
            print(k, np.percentile([r[k] for r in plans], [0, 100]))
        print("spacing", np.percentile(np.diff([r["time"] for r in raw["handoffs"]]), [0, 100]))
        print(
            "clocks", *[q["median_s"] for q in [m["backend"], m["complete_compute"], m["tracker"]]]
        )
        print(
            "window",
            [
                (round(r[0], 3), round(r[-1], 5))
                for r in rows
                if 4.09 < r[0] < 4.26 and abs(r[-1]) > 1e-8
            ],
        )
        total += read(root / (name + ".supervisor.json"))["wall_s"]
    rec = disturbance(trace(baseline), trace(root / "early"))
    write(root / "recovery.json", rec)
    print(total, rec["status"], rec["recovery_s"], rec["excess"]["maximum_absolute"])


if __name__ == "__main__":
    audit(Path(sys.argv[1]), Path(sys.argv[2]))
