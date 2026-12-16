"""Reconstruct the prospective comparisons from sealed raw histories."""

import json
from itertools import groupby

import numpy as np

from apex.models.vehicle.parameters import VehicleParameters
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.reference import reference_state
from apex.state import STATE_NAMES
from experiments.a1.runtime import inputs
from experiments.a1_closure.analysis import mapped
from experiments.a1_ext.authority import ROOT, digest, write
from experiments.cr_niq.metrics import aligned, contrast, recovery

RESULTS = ROOT / "results"
STUDY = ROOT / "docs/computation/cr_niq"
SCALE = np.array([0.5, 0.5, 1, 0.1, 0.75, 0.1])
LIMIT = np.array([0.5, 0.5, 1, 0.2, 0.75, 0.15])


def read(p):
    return json.loads(p.read_bytes())


def data(name):
    path = RESULTS / ("retained" if name in ("NP", "EP", "IP") else "cr_niq") / name
    return path, read(path / "raw.json")


def history(name, context):
    p, tire, track, ref, *_ = context
    path, r = data(name)
    states = r["states"]
    x = mapped(states, STATE_NAMES)
    t = mapped(states, ["time"]).ravel()
    s = x[:, 4]
    cfg = read(path / "configuration.json")
    target = np.array([reference_state(ref, p, v)[0] for v in s])
    errs = (x - target)[:, [5, 3, 0]]
    errs[:, 1] = np.arctan2(np.sin(errs[:, 1]), np.cos(errs[:, 1]))
    end = r["lap_times"][0] if r["lap_times"] else r["end_time"]
    dt = np.maximum(0, np.diff(np.r_[t, end]))
    weights = np.average(errs**2, axis=0, weights=dt) ** 0.5
    geom = [track.sample(v % track.length) for v in s]
    clearance = np.array([min(g.left_width - y, g.right_width + y) for g, y in zip(geom, x[:, 5])])
    uses = mapped(states, ["front_utilization", "rear_utilization"])
    gain = cfg.get("steering_gain", 1.0)
    if gain != 1:
        plant = DynamicBicycleV2(VehicleParameters(**cfg["plant"]), track, tire_physics=tire)
        for i, row in enumerate(states):
            d = plant.diagnostics(x[i], [row["delta"] * gain, row["a_cmd"]])
            uses[i] = [d.front_combined_utilization, d.rear_combined_utilization]
    controls = r["controls"]
    times = mapped(controls, ["time"]).ravel()
    err = aligned(t, x, times) - mapped(controls, ["reference_" + k for k in STATE_NAMES])
    reported = mapped(controls, ["error_" + k for k in STATE_NAMES])
    if name.startswith("B"):
        reported[times >= 2 - 1e-10, 5] -= 0.01
        reported[times >= 2 - 1e-10, 3] -= 0.01
    np.testing.assert_allclose(err, reported, atol=1e-8)
    energy = ((err / SCALE) ** 2).sum(axis=1)
    hands = r["handoffs"]
    errors = [
        h["physical_error"] if name[1] == "P" else [h["error_" + k] for k in STATE_NAMES]
        for h in hands
        if "physical_error" in h or "error_r" in h
    ]
    if isinstance(r["failure"], dict) and r["failure"]["id"] == "AC-ASAP-HANDOFF-01":
        errors.append(r["failure"]["observed"]["error"])
    margin = LIMIT - np.max(np.abs(errors), axis=0)
    before = [h for h in hands if h["accepted"] and "state_jump" in h]
    jumps = []
    for h in before:
        new = np.array(h["physical_error"])
        old = new + h["state_jump"]
        jumps.append(np.sum((new / SCALE) ** 2) - np.sum((old / SCALE) ** 2))
    plans = [q for q in r["plans"] if not q["startup"]]
    ready = [q["solution_ready_wall_s"] for q in plans]
    delta = np.r_[states[0]["delta"], [q["delta"] for q in controls]]
    diff = np.abs(np.diff(delta))
    slew = np.diff(np.r_[0, [q["application_time"] for q in controls]]) - diff
    intervention = np.array(
        [q["requested_delta"] - q.get("ungoverned_request", q["requested_delta"]) for q in controls]
    )
    count = abs(intervention) > 1e-8
    reserve = min(q["reserve"] for q in r.get("reserves", states))
    slack = min((q["deadline_slack_s"] for q in plans if "deadline_slack_s" in q), default=None)
    raw = dict(
        width=min(clearance),
        tire=1 - uses.max(),
        authority=reserve,
        magnitude=0.4 - max(abs(delta)),
        slew=min(slew),
        handoff=margin,
        commit=slack,
    )
    norm = dict(
        width=raw["width"] / 0.08,
        tire=raw["tire"],
        authority=reserve / 0.8,
        magnitude=raw["magnitude"] / 0.4,
        slew=raw["slew"] / 0.01,
        handoff=margin / LIMIT,
        commit=None if slack is None else slack / 0.04,
    )
    retained = name in ("NP", "EP", "IP")
    complete = read(path / "summary.json")["passed" if retained else "complete"]
    assert complete == (
        r["failure"] is None
        and r["startup_packet_accepted"]
        and r["stop_reason"] == ("target_laps" if name[0] == "N" else "duration")
        and not r["codriver_misses"]
        and not r["fallbacks"]
        and all(h["accepted"] for h in r["handoffs"])
    )
    meta = dict(
        sha256=digest(path / "raw.json"),
        end=end,
        progress=s[-1],
        complete=complete,
        reason=r["stop_reason"],
        time_rms=weights,
        headroom=raw,
        normalized=norm,
        actual_tire_max=uses.max(axis=0),
        realized_delta_max=gain * max(abs(delta)),
        active_rms=np.mean(err**2, axis=0) ** 0.5,
        active_peak=np.max(abs(err), axis=0),
        active_bias_last_s=err[times >= end - 1].mean(axis=0),
        normalized_energy_peak=energy.max(),
        normalized_energy_final=energy[-1],
        switch_energy_change_max=max(jumps, default=None),
        activations=sum(h["accepted"] for h in hands),
        missed=len(r["misses"]),
        urgent=sum(q.get("urgent", False) for q in plans),
        busy_rate=len(r["misses"]) / end,
        tracker_misses=len(r["codriver_misses"]),
        median_ready=np.median(ready),
        ready_per_sim_s=sum(ready) / end,
        over_5ms=sum(q["total_time"] > 0.005 for q in controls),
        slew_ticks=sum(slew < 1e-8),
        changed=sum(count),
        max_projection=max(abs(intervention)),
        longest_s=0.01 * max((len(list(g)) for key, g in groupby(count) if key), default=0),
    )
    return dict(meta=meta, x=x, s=s, t=t, errs=errs, energy=energy, times=times)


def impulse(hist, nom, name):
    path, r = data(name)
    if name == "EP":
        start = r["triggers"][0]["time"]
    else:
        start = read(path / "claim.json")["impulse"]["time"]
    i = np.searchsorted(hist["t"], start - 1e-9)
    if i == len(hist["t"]):
        return None, None
    np.testing.assert_allclose(hist["x"][:i], nom["x"][:i], atol=1e-7, rtol=0)
    time = hist["t"][i:] - start
    idx = time <= 2 + 1e-9
    x = hist["x"][i:][idx]
    t = time[idx]
    excess = (x - aligned(nom["s"], nom["x"], x[:, 4]))[:, [5, 3, 2]]
    excess[:, 1] = np.arctan2(np.sin(excess[:, 1]), np.cos(excess[:, 1]))
    result = recovery(t, excess)
    result.update(time=start, pre=nom["x"][i], initial=excess[0])
    return result, np.column_stack([t, excess])


def pair(name, a, p):
    lap = name == "N"
    lo, hi = (0, min(a["s"][-1], p["s"][-1])) if lap else ((31, 39) if name == "H" else (19, 26))
    start = max(lo, a["s"][0], p["s"][0])
    end = min(hi, a["s"][-1], p["s"][-1])
    good = a["meta"]["complete"] and p["meta"]["complete"] and end >= hi - 1e-9
    measures = []
    for h in (a, p):
        m = h["meta"]
        row = {}
        if end > start:
            grid = np.arange(start, end + 1e-10, 0.01)
            vals = aligned(h["s"], h["errs"], grid)
            row["peak"] = np.max(abs(vals), axis=0)
            row["rms"] = m["time_rms"] if lap else np.sqrt(np.mean(vals**2, axis=0))
            row["time"] = m["end"] if lap else np.diff(np.interp([start, end], h["s"], h["t"]))[0]
            row["mean"] = vals.mean(axis=0)
        row.update(
            width=m["headroom"]["width"],
            tire=m["headroom"]["tire"],
            authority=m["headroom"]["authority"],
        )
        measures.append(row)
    u, v = measures
    rules = dict(
        width=0.020,
        tire=0.05,
        authority=0.10,
        peak=np.array([0.02, 0.04, 0.2]),
        rms=np.maximum(0.1 * u["rms"], [0.005, 0.01, 0.05])
        if lap and "rms" in u
        else np.array([0.01, 0.02, 0.1]),
        time=max(0.02 * u["time"], 0.1) if lap and "time" in u else 0.1,
    )
    if name in "EDH":
        ra, rp = [h["meta"].get("recovery") for h in (a, p)]
        if ra and rp:
            for row, item in zip(measures, (ra, rp)):
                row["excess"] = item["peak"]
                if item["start"] is not None:
                    row["dwell"] = item["start"]
            rules.update(dwell=0.2, excess=np.array([0.01, 0.02, 0.20]))
            good = bool(
                good
                and all(item["covered"] for item in (ra, rp))
                and abs(ra["pre"][0] - rp["pre"][0]) <= 0.5
                and abs(ra["pre"][2] - rp["pre"][2]) <= 1
            )
        else:
            good = False
    table = {}
    for k, lim in rules.items():
        if k not in u or k not in v:
            continue
        row = contrast(u[k], v[k], lim)
        if k in ("width", "tire", "authority"):
            row["margin"] = lim + row["difference"]
        row["normalized"] = row["margin"] / lim
        table[k] = row
    return dict(
        support=[start, end],
        complete_comparison=good,
        metrics=table,
        exceeded=[k for k, row in table.items() if np.min(row["margin"]) < -1e-9],
    )


def run(cases):
    context = inputs("G2G10")
    records = {}
    comparisons = {}
    charts = {}
    nominal = {}
    for case in cases:
        pair_data = []
        for method in "AP":
            name = case + method
            hist = history(name, context)
            meta = hist["meta"]
            if case == "N":
                nominal[method] = hist
            if case in "EDH":
                meta["recovery"], charts[name] = impulse(hist, nominal[method], name)
            records[name] = meta
            pair_data.append(hist)
        comparisons[case] = pair(case, *pair_data)
        print(
            case,
            [h["meta"]["complete"] for h in pair_data],
            comparisons[case]["exceeded"],
            flush=True,
        )
    write(STUDY / "matrix.json", dict(records=records, pairs=comparisons))
    write(RESULTS / "traces.json", charts)


if __name__ == "__main__":
    import sys

    run(sys.argv[1])
