"""Verify retained one-use reserve outcomes without solver or plant propagation."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from physics_refinement_v2.evidence import atomic_json, inspect_journal, reconcile

from apex.physics_v2.plant import DynamicBicycleV2
from experiments.a1_closure import followup_diagnose as diagnosis
from experiments.a1_closure.qualification import configured_controller
from experiments.a1_closure.stitch import dense, dense_step
from experiments.a1_ct.linear import wrapped_error
from experiments.a1_ext.authority import digest


def progress(rows, s, key):
    progress_m = np.array([r["s"] for r in rows])
    assert np.all(np.diff(progress_m) > 0)
    assert np.all((s >= progress_m[0]) & (s <= progress_m[-1]))
    u = np.stack([r[key] for r in rows])
    if len(u.shape) == 1:
        return np.interp(s, progress_m, u)
    return np.stack([np.interp(s, progress_m, col) for col in u.T], axis=-1)


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retained", type=Path)
    parser.add_argument("followup", type=Path)
    parser.add_argument("result", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    p = args.followup / "short"
    raw = diagnosis.read(p / "raw.json")
    receipt = diagnosis.read(p / "summary.json")
    ledger = diagnosis.read(args.followup / "ledger.json")
    assert set(ledger["attempts"]) == {"fixtures", "short"}
    assert ledger["attempts"]["fixtures"]["passed"]
    assert not ledger["attempts"]["short"]["passed"]
    assert not receipt["passed"] and receipt["reach"]
    verified = reconcile(p, raw)
    assert verified == diagnosis.read(p / "reconciliation.json") and verified["passed"]
    assert 0.79999 < max(receipt["stage_and_endpoint_tire_max"]) <= 0.8
    journal = inspect_journal(p)
    assert not journal["torn_final_record"]
    record_groups = {}
    for row in journal["records"]:
        record_groups.setdefault(row["kind"], []).append(row["payload"])
    originals = record_groups["original_candidate"]
    solver, admitted = record_groups["original_backend"], record_groups["optimizer_output"]
    assert len(solver) == len(admitted) == len(originals) == 37
    assert len({x["plan_id"] for x in solver}) == 37
    assert all(r["diagnostics"]["status"] == "Solve_Succeeded" for r in admitted)
    primal = max(r["diagnostics"]["primal_infeasibility"] for r in admitted)
    assert primal <= 1e-6
    rates, bound_lower, bound_upper = [], [], []
    for r, candidate in zip(solver, originals):
        assert r["plan_id"] == candidate["plan_id"]
        v = np.array(candidate["controls"])
        prev = np.array(r["request"]["p"]).ravel()[6:8]
        rates.append(max(abs(np.diff(np.r_[prev[0], v[:, 0]]))))
        bound_lower.append(v.min(axis=0))
        bound_upper.append(v.max(axis=0))
    assert max(rates) <= 0.09 + 1e-6
    assert (np.min(bound_lower, axis=0) >= [-0.36 - 1e-6, -2.7 - 1e-6]).all()
    assert (np.max(bound_upper, axis=0) <= [0.36 + 1e-6, 1.8 + 1e-6]).all()
    assert not (args.followup / "short/toolchain-denied.jsonl").exists()
    assert all(
        abs(row["application_time"] - row["time"] - 0.005) < 1e-10 for row in raw["controls"]
    )

    c, track, initial = configured_controller("shared")
    np.testing.assert_array_equal(raw["initial_state"], initial)
    plant = DynamicBicycleV2(c.parameters, track, tire_physics=c.problem.model.tire_physics)
    step = dense_step(c.problem.model, track)

    def as_dense(packet):
        return dense(packet, step, c.config.dt / c.config.substeps, c.parameters.maximum_speed)

    data = diagnosis.records(args.followup, "short", as_dense)
    end = raw["end_time"]
    x = raw["terminal_state"]["state"]
    last = raw["failure"]
    assert last["observed"]["plan_id"] == 35 and last["active_plan_id"] == 34
    old, proposed = data[2][34], data[2][35]
    nom = proposed.states[0]
    error = wrapped_error(x, nom)
    np.testing.assert_allclose(error, last["observed"]["error"], atol=1e-10, rtol=0)
    difference = wrapped_error(old.sample(end)[0], nom)
    assert np.max(abs(difference)) <= 1e-6 and abs(error[2]) > 1.0
    assert len(raw["handoffs"]) == 34 and all(r["accepted"] for r in raw["handoffs"])
    assert raw["failure"] in record_groups["diagnostic"]
    window = diagnosis.read(args.result)
    original_stop = diagnosis.TERMINAL
    # Extend only the comparative window, with no simulated rollouts.
    diagnosis.TERMINAL = x[4]
    r_ticks, r_rows, r_audit = diagnosis.sample_rows(
        "ASAP-R-symbolic", data, plant, c.problem.model
    )
    _, a_rows, _ = diagnosis.sample_rows(
        "A-JIT", diagnosis.records(args.retained, "A-JIT", None), plant, c.problem.model
    )
    assert not r_audit["mismatched_rate_reconstructions"]
    end_b = float(x[4])
    a_original = window["a_physical"]
    b_original = window["asap_physical"]
    s = np.linspace(
        max(min(p["s"] for p in rows) for rows in (a_original, b_original, r_rows)),
        original_stop,
        181,
    )
    comparison = {}
    for name, rows in zip(
        ("A-JIT", "ASAP-JIT", "ASAP-R-symbolic"), (a_original, b_original, r_rows)
    ):
        observed = progress(rows, s, "state")
        errors = progress(rows, s, "error")
        arrival = progress(rows, original_stop, "t")
        comparison[name] = {
            "peak_error": np.max(np.abs(errors), axis=0),
            "rms": np.sqrt(np.mean(errors**2, axis=0)),
            "error_at_original_stop": errors[-1],
            "measured_state_at_original_stop": observed[-1],
            "time_at_original_stop": arrival,
            "mean_planar_speed_common_progress_mps": float(
                np.mean(np.hypot(observed[:, 0], observed[:, 1]))
            ),
        }
    tail = [row for row in r_ticks if row["t"] >= 4.85]
    result = {
        "processed_without_solve_or_plant_step": True,
        "admitted_solves": len(admitted),
        "max_primal_infeasibility": primal,
        "max_nominal_steering_increment_rad": max(rates),
        "minimum_nominal_commands": np.min(bound_lower, axis=0),
        "maximum_nominal_commands": np.max(bound_upper, axis=0),
        "common_progress_m": [float(s[0]), original_stop],
        "comparison": comparison,
        "a_jit_error_at_reserve_stop_progress": progress(a_rows, end_b, "error"),
        "reserve_stop_error": error,
        "reserve_stop_progress_m": end_b,
        "reserve_stop_stitch_state_max_difference": max(abs(difference)),
        "reserve_stop_count_from_terminal_diagnostic": 1,
        "reserve_retained_active": last["active_plan_id"],
        "reserve_last_450_ms_steering": {
            "samples": len(tail),
            "rate_limited": sum(row["rate_limited"] for row in tail),
            "amplitude_limited": sum(row["amplitude_limited"] for row in tail),
            "maximum_desired_minus_applied_rad": max(
                abs(row["desired"] - row["applied"]) for row in tail
            ),
        },
        "raw_sha256": digest(p / "raw.json"),
        "journal_sha256": digest(p / "execution.jsonl"),
        "charged_before_readback_s": ledger["cumulative_charged_s"],
    }
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout="constrained")
    for label, rows in (("A-JIT", a_rows), ("ASAP-JIT", b_original), ("ASAP-R symbolic", r_rows)):
        progress_m = [row["s"] for row in rows]
        e = np.stack([row["error"] for row in rows])
        top.plot(progress_m, e[:, 2], label=label)
        bottom.plot(progress_m, 100 * e[:, 5], label=label)
    top.axhline(1, color="#666", ls=":", lw=1)
    top.axhline(-1, color="#666", ls=":", lw=1)
    for ax in (top, bottom):
        ax.axvline(original_stop, color="#555", ls="--", lw=1)
        ax.axvline(end_b, color="#555", ls="--", lw=1)
        ax.grid(alpha=0.22)
    top.set(ylabel="Yaw-rate tracking error (rad/s)")
    top.legend()
    bottom.set(ylabel="Lateral tracking error (cm)", xlabel="Measured track progress (m)")
    fig.suptitle("Tightening moved the observed yaw-rate stop farther along the track")
    fig.savefig(args.output.with_name("reserve_comparison.png"), dpi=165)
    plt.close(fig)
    result["internal_wall_s"] = perf_counter() - started
    atomic_json(args.output, result)
    print(
        json.dumps({"reconciled": verified["passed"], "internal_wall_s": result["internal_wall_s"]})
    )


if __name__ == "__main__":
    main()
