"""Corner attribution on retained histories and fixed-state TVLQR demand estimates."""

import json

import numpy as np
from task007d.forensics import packet_from_record

from apex.control.trajectory.tracker import LATERAL, TVLQR
from apex.physics_v2.plant import DynamicBicycleV2
from apex.state import STATE_NAMES
from experiments.a1_ext.authority import ROOT, write

from .followup_diagnose import moments
from .qualification import configured_controller, read
from .stitch import dense, dense_step

CASES = ("control-relocated", "s1", "s2", "A-JIT", "short")


def reweight(builder):
    # Double the normalized control cost scale (fourfold quadratic penalty).
    builder.r = 4 * builder.r


def study(root, case, plant, model, track, step):
    raw = read(root / case / "raw.json")
    original = raw.get("packets", [])
    if case != "A-JIT":
        with (root / case / "execution.jsonl").open() as stream:
            original = [
                r["payload"] for r in map(json.loads, stream) if r["kind"] == "original_candidate"
            ]
    packets = {p["plan_id"]: packet_from_record(p) for p in original}
    active = {0: packets[0]}
    for event in raw["handoffs"]:
        pid = event["plan_id"]
        active[pid] = (
            packets[pid].trim(event["time"])
            if case == "A-JIT"
            else dense(packets[pid], step, 0.025, model.parameters.maximum_speed)
        )
    states = raw["states"]
    times = np.array([row["time"] for row in states])
    rows, gains, transitions = [], {}, []
    builder = TVLQR(model, track)
    reweight(builder)
    for u in raw["controls"]:
        t, pid = u["time"], u["plan_id"]
        row = states[np.searchsorted(times, t - 1e-10)]
        if not 19.52 <= row["s_abs"] <= 25.10:
            continue
        assert abs(row["time"] - t) < 1e-9
        x = np.array([row[k] for k in STATE_NAMES])
        ref, nominal, k = active[pid].sample(t)
        err = np.array([u["error_" + name] for name in STATE_NAMES])[LATERAL]
        terms = -k * err
        np.testing.assert_allclose(terms.sum(), u["delta_correction"], atol=1e-10)
        np.testing.assert_allclose(nominal[0], u["nominal_delta"], atol=1e-10)
        desired = nominal[0] + terms.sum()
        applied = [row["delta"], row["a_cmd"]]
        mismatch, attribution = moments(plant, x, applied, ref, nominal)
        alt = None
        if case == "s2":
            if pid not in gains:
                gains[pid] = builder.compute(active[pid])
            grid, ks = gains[pid]
            alt_k = ks[np.searchsorted(grid, t + 1e-10, side="right") - 1]
            alt = dict(gain=alt_k, correction=-alt_k @ err)
        rows.append(
            dict(
                t=t,
                s=row["s_abs"],
                pid=pid,
                nominal=nominal[0],
                terms=terms,
                correction=terms.sum(),
                desired=desired,
                applied=u["delta"],
                gain=k,
                rate=abs(u["requested_delta"] - np.clip(desired, -0.4, 0.4)) > 1e-8,
                mismatch_accel=mismatch,
                attribution=attribution,
                moment_difference=plant.parameters.yaw_inertia * mismatch,
                yaw_error=u["error_r"],
                alternative=alt,
            )
        )
    for a, b in zip(rows, rows[1:]):
        if a["pid"] == b["pid"]:
            continue
        t = float(active[b["pid"]].timestamps[0])
        _, before, k0 = active[a["pid"]].sample(t - 4e-10)
        _, after, k1 = active[b["pid"]].sample(t)
        transitions.append(dict(t=t, steering_jump=after[0] - before[0], gain_jump=k1 - k0))
    return rows, transitions


def summary(rows, transitions, end):
    selected = [r for r in rows if r["s"] <= end]

    def values(key):
        return np.array([r[key] for r in selected])

    n, d, f = (values(k) for k in ("nominal", "desired", "correction"))
    changes = np.diff(n)
    keep = [v for v in transitions if v["t"] <= selected[-1]["t"]]
    out = dict(
        samples=len(n),
        peak_terms=np.max(abs(values("terms")), axis=0),
        nominal_range=[n.min(), n.max()],
        desired_range=[d.min(), d.max()],
        peak_feedback=max(abs(f)),
        peak_knot_step=max(abs(changes)),
        total_variation=[sum(abs(np.diff(x))) for x in (n, f, d)],
        peak_handoff_jump=max(abs(v["steering_jump"]) for v in keep),
        peak_gain_change=np.max(abs(np.array([v["gain_jump"] for v in keep])), axis=0),
        peak_moment_gap=max(abs(values("moment_difference"))),
        peak_yaw_error=max(abs(values("yaw_error"))),
        rate_clamps=sum(values("rate")),
        gap_rms=np.sqrt(np.mean((d - values("applied")) ** 2)),
    )
    if selected[0]["alternative"]:
        alt = np.array([r["alternative"]["correction"] for r in selected])
        out.update(
            alt_peak_feedback=max(abs(alt)),
            alt_peak_gain=np.max(
                abs(np.array([r["alternative"]["gain"] for r in selected])), axis=0
            ),
            peak_gain=np.max(abs(values("gain")), axis=0),
            alt_gap_fixed_applications=np.sqrt(np.mean((n + alt - values("applied")) ** 2)),
        )
    return out


if __name__ == "__main__":
    c, track, _ = configured_controller("shared")
    model = c.problem.model
    plant = DynamicBicycleV2(c.parameters, track, tire_physics=model.tire_physics)
    step = dense_step(model, track)
    base = ROOT / "results/reversal_inputs"
    traces = {case: study(base, case, plant, model, track, step) for case in CASES}
    result = {}
    for case, (rows, handoffs) in traces.items():
        write(base / (case + ".json"), dict(ticks=rows, handoffs=handoffs))
        result[case] = {
            "common": summary(rows, handoffs, 22.68702),
            "observed": summary(rows, handoffs, 25.10),
        }
    write(base / "diagnosis.json", result)
