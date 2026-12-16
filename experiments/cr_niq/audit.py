"""Independent evidence reconstruction. No planner calls, solver or native load."""

from dataclasses import asdict

import numpy as np
from physics_refinement_v2.evidence import reconcile

from docs.computation.architecture_closure.preview_stress.audit import check_preview
from experiments.a1_closure import steering_time
from experiments.a1_closure.analysis import record_groups
from experiments.a1_closure.asap_s import SEAL
from experiments.a1_closure.asap_s_readback import audit_requests, finite_or_inf
from experiments.a1_closure.preview_stress import IRREGULAR
from experiments.a1_closure.qualification import DOC, configured_controller
from experiments.a1_ext.authority import digest, write
from experiments.cr_niq.report import RESULTS, SCALE, STUDY, data, read


def audit_a(groups, problem):
    results = groups["optimizer_output"]
    for i, (row, out) in enumerate(zip(groups["original_backend"], results, strict=True)):
        assert row["plan_id"] == out["plan_id"] == i
        req = row["request"]
        for key in ("lbg", "ubg", "lbx", "ubx"):
            np.testing.assert_array_equal(finite_or_inf(req[key]), getattr(problem, key))
        original = np.array(row["answer"]["x"]).ravel()
        admission = out["diagnostics"]["optimizer_output_admission"]
        assert admission["accepted"]
        np.testing.assert_array_equal(original, admission["original_decision"])
        for v in (original, problem.pack(*out["admitted"])):
            _, g = problem.evaluate(v, req["p"])
            g = np.array(g).ravel()
            assert np.max(np.maximum(problem.lbg - g, g - problem.ubg)) <= 1e-6
            assert np.max(np.maximum(problem.lbx - v, v - problem.ubx)) <= 1e-8
    return len(results)


def audit():
    ledger = read(RESULTS / "cr_niq/ledger.json")
    matrix = read(STUDY / "matrix.json")
    summary = {}
    c, _, _ = configured_controller("shared")
    problem = c.problem
    base = steering_time.LOGICAL_PREPARATION_S
    for name, meta in matrix["records"].items():
        case, method = name
        folder, r = data(name)
        cfg = read(folder / "configuration.json")
        if name in ledger:
            receipt = read(folder.parent / (name + ".supervisor.json"))
            assert (
                receipt["wall_s"] == ledger[name]["wall_s"] and receipt["reason"] == "worker_exit"
            )
            assert receipt["returncode"] == ledger[name]["exit"] == (0 if meta["complete"] else 2)
            assert cfg["controller"] == asdict(c.parameters)
            assert cfg["native_manifest_sha256"] == SEAL
            assert not (folder / "toolchain-denied.jsonl").exists()
            assert ledger[name]["raw"] == meta["sha256"]
        else:
            prefix = (
                "lap/"
                if case == "N"
                else "stress_complete/" + ("irregular/" if case == "I" else "early/")
            )
            manifest = read(
                DOC / ("tracking_recovery" if case == "N" else "preview_stress") / "manifest.json"
            )
            for f in (
                "summary.json",
                "configuration.json",
                "execution.jsonl",
                "raw.json",
                "reconciliation.json",
            ):
                assert digest(folder / f) == manifest["members"][prefix + f]
        assert digest(folder / "raw.json") == meta["sha256"] and reconcile(folder, r)["passed"]
        groups, torn = record_groups(folder)
        assert not torn
        assert all(
            0 < b["time"] - a["time"] <= 0.005 + 1e-9 for a, b in zip(r["states"], r["states"][1:])
        )
        assert min(meta["headroom"]["handoff"]) >= 0
        if case in "EDH":
            assert meta["recovery"]["covered"]
            expected = {"E": [0.025, 0, 0], "D": [-0.025, 0, 0], "H": [0.015, 0.03, 0.15]}[case]
            np.testing.assert_allclose(meta["recovery"]["initial"], expected, atol=1e-7, rtol=0)
        if method == "P":
            assert meta["headroom"]["commit"] >= 0
        seq = IRREGULAR if case == "I" else base
        controls = r["controls"]
        intervals = []
        jump = []
        if method == "P":
            steering_time.LOGICAL_PREPARATION_S = seq
            n = audit_requests(groups, problem, "s2")["raw_and_restored_admissions"]
            intervals = check_preview(r, groups["original_candidate"])
            for h in r["handoffs"]:
                if h["accepted"]:
                    q = r["plans"][h["plan_id"]]
                    assert (
                        q["commit_time"] <= h["time"] + 1e-10
                        and abs(q["intended_stitch_time"] - h["time"]) < 1e-9
                    )
                    assert max(abs(np.array(h["state_jump"]))) < 1e-6
        else:
            n = audit_a(groups, problem)
            packets = {q["plan_id"]: q for q in r["packets"]}
            old = packets[0]
            for h in r["handoffs"]:
                if not h["accepted"]:
                    continue
                t = h["time"]
                new = packets[h["plan_id"]]
                assert t >= max(new["timestamps"][0], new["actual_completion_time"]) - 1e-9
                assert old["timestamps"][-1] >= t - 1e-10
                before = np.array(
                    [np.interp(t, old["timestamps"], v) for v in np.array(old["states"]).T]
                )
                x = np.array(h["physical_state"])
                jump.append(
                    sum(((x - h["nominal_state"]) / SCALE) ** 2) - sum(((x - before) / SCALE) ** 2)
                )
                old = new
            for q in r["plans"][1:]:
                assert q["physical_delay"] == seq[(q["plan_id"] - 1) % 8]
        assert all(q["diagnostics"]["max_slack"] <= 1e-6 for q in groups["optimizer_output"])
        previous = r["states"][0]["delta"]
        for i, q in enumerate(controls):
            assert (
                abs(q["time"] - 0.01 * i) < 1e-9
                and abs(q["application_time"] - 0.01 * i - 0.005) < 1e-9
            )
            if method == "A":
                d = np.clip(q["nominal_delta"] + q["delta_correction"], -0.4, 0.4)
                assert (
                    abs(np.clip(d, previous - 0.01, previous + 0.01) - q["requested_delta"]) < 1e-9
                )
            assert abs(q["delta"] - previous) <= (0.01 if i else 0.005) + 1e-9
            previous = q["delta"]
        assert not r["fallbacks"] and not r["codriver_misses"]
        assert min(meta["headroom"]["width"], meta["headroom"]["authority"]) > 0
        assert min(meta["headroom"][k] for k in ("magnitude", "slew", "tire")) >= -1e-9
        conflicts = 0
        for t, _, _, knots, *_ in intervals:
            ticks = [
                max(0, int(np.floor(((a + b) / 2 - t - 0.005 + 1e-10) / 0.01)))
                for a, b, *_ in knots
            ]
            conflicts += any(
                abs(v[2] - u[2]) > 0.01 * (j - i) + 1e-9
                for u, v, i, j in zip(knots, knots[1:], ticks, ticks[1:])
            )
        summary[name] = dict(
            admissions=n,
            latches=len(controls),
            max_slack=max(q["diagnostics"]["max_slack"] for q in groups["optimizer_output"]),
            switch_energy_change_max=max(jump, default=meta["switch_energy_change_max"]),
            target_pair_conflicts=conflicts,
            empty_intersections=sum(k[6] > 1e-9 for k in intervals),
        )
        print(name, summary[name], flush=True)
    write(STUDY / "checks.json", summary)


if __name__ == "__main__":
    audit()
