"""Independent readback of the recovery claims, constrained requests and authority."""

import argparse
from copy import copy
from pathlib import Path

import numpy as np
from physics_refinement_v2.evidence import reconcile

from apex.state import STATE_NAMES
from experiments.a1_closure.analysis import disturbance, mapped, record_groups
from experiments.a1_closure.asap_s_readback import audit_requests
from experiments.a1_closure.qualification import configured_controller, read
from experiments.a1_closure.tracking_recovery import CASES
from experiments.a1_ext.authority import digest, write


def check_preview(raw, packets):
    by_id = {r["plan_id"]: r for r in packets}
    committed = [p for p in raw["plans"] if not p["startup"]]
    command = raw["plans"][0]["prepositioned_control"][0]
    changed = 0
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
        for start, end, target in knots:
            available = max(0, int(np.floor(((start + end) / 2 - t - 0.005 + 1e-10) / 0.01)))
            reach = available * 0.01
            low, high = np.clip([target - reach, target + reach], low, high)
        expected = np.clip(intended, low, high)
        assert abs(expected - row["requested_delta"]) < 1e-9
        assert abs(row["delta"] - command) <= 0.01 + 1e-9
        assert abs(row["delta"] - expected) < 1e-9
        command = row["delta"]
        changed += int(abs(expected - ungoverned) > 1e-8)
    return changed


def audit(root):
    ledger = read(root / "ledger.json")
    assert sum(a["wall_s"] for a in ledger["attempts"].values()) == ledger["charged_s"] <= 500
    assert ledger["prior_s"] + ledger["charged_s"] <= 3000
    base = configured_controller("shared")[0].problem
    result = {}
    for name, entry in ledger["attempts"].items():
        p = copy(base)
        folder = root / name
        assert digest(folder / "raw.json") == entry["raw_sha256"]
        receipt = read(root / (name + ".supervisor.json"))
        assert receipt["wall_s"] == entry["wall_s"] and receipt["reason"] == "worker_exit"
        assert receipt["returncode"] == (0 if entry["passed"] else 2)
        assert read(folder / "claim.json")["source"]["revision"] == entry["revision"]
        cfg = read(folder / "configuration.json")
        assert cfg["actual_control_lower"] == [-0.4, -3.0] and cfg["actual_control_upper"] == [
            0.4,
            2.0,
        ]
        p.lbx, p.ubx = base.lbx.copy(), base.ubx.copy()
        if name in ("amplitude", "actuators"):
            for bound in (p.lbx, p.ubx):
                bound[p.nx : p.nx + p.nu : 2] *= 0.9
                if name == "actuators":
                    bound[p.nx + 1 : p.nx + p.nu : 2] *= 0.9
        if name == "smooth":
            CASES[name].set_objective(p)
        raw = read(folder / "raw.json")
        assert reconcile(folder, raw)["passed"]
        groups, torn = record_groups(folder)
        assert not torn
        summary = read(folder / "summary.json")
        checks = audit_requests(groups, p, "s2")
        assert checks == summary["request_audit"]
        assert checks["backend_requests"] == checks["raw_and_restored_admissions"]
        assert all(h["accepted"] for h in raw["handoffs"])
        assert not raw["fallbacks"] and not raw["codriver_misses"]
        metrics = read(folder / "metrics.json")
        assert metrics["maximum_slack"] <= 1e-6
        assert max(metrics["max_actual_axle_utilization"]) <= 1 + 1e-9
        assert metrics["peak_stitch_difference"] <= 1e-6
        if entry["passed"]:
            assert raw["failure"] is None
            changes = check_preview(raw, groups["original_candidate"])
            assert metrics["preview_changes"] == changes
        else:
            assert raw["failure"]["id"] == "AC-ASAP-HANDOFF-01"
            assert abs(raw["failure"]["observed"]["error"][2]) > 1
        result[name] = dict(
            requests=checks["backend_requests"],
            passed=entry["passed"],
            activations=len(raw["handoffs"]),
            verified_preview_changes=metrics.get("preview_changes"),
        )

    def trace(key):
        raw = read(root / key / "raw.json")
        return dict(
            raw=raw,
            time=mapped(raw["states"], ["time"]).ravel(),
            x=mapped(raw["states"], STATE_NAMES),
        )

    nominal = trace("lap")
    disturbed = trace("disturbance")
    rec = disturbance(nominal, disturbed)
    assert rec["status"] == "recovered" and rec["recorded_window_s"] >= 1.99
    assert rec["recovery_s"] == read(root / "disturbance/recovery.json")["recovery_s"]
    np.testing.assert_allclose(
        np.subtract(rec["injection"]["after"], rec["injection"]["before"]),
        [0, 0, 0, 0, 0, 0.025],
        rtol=0,
        atol=1e-12,
    )
    assert all(q["passed"] for q in read(root / "lap/quality.json").values())
    assert len(nominal["raw"]["lap_times"]) == len(disturbed["raw"]["lap_times"]) == 1
    result["recovery_dwell_start_s"] = rec["recovery_s"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.output, audit(args.root))
