"""Extract bounded parity fixtures and replay inputs from accepted evidence."""

import argparse
from pathlib import Path

import numpy as np

from experiments.a1_ext.authority import ROOT, digest, write

from .analysis import record_groups
from .prepi_contract import DOC, EXPERIMENT, require
from .qualification import read

HISTORY = ROOT / "docs/computation/architecture_closure"
CORNER_M = 23.117573633192276
SHORT_REGION_END_M = 25.0904794678376
WINDOW_S = 12.0
FIXTURE_PLAN = (
    ("startup", 0, None),
    ("ordinary_fraction", 8, None),
    ("ordinary_exact_node", 15, 2),
    ("first_failure_fraction", 31, None),
    ("second_failure_fraction", 34, None),
)


def retained_inputs(old, timed, output):
    accepted = read(HISTORY / "retained_recovery_manifest.json")["files"]
    reserve = read(HISTORY / "asap_followup/steering_time/manifest.json")["files"]

    def held(folder, name, manifest):
        observed = digest(folder / name)
        require(observed == manifest[name]["sha256"], f"retained {name} changed")
        return observed

    hashes = {
        name: held(timed, name, reserve)
        for name in ("lap/raw.json", "lap/execution.jsonl", "lap/claim.json")
    }
    hashes.update(
        {
            name: held(old, name, accepted)
            for name in ("A-JIT.target_states.json", "A-JIT-D/raw.json")
        }
    )
    require(
        read(timed / "lap/claim.json")["source"]["revision"] == EXPERIMENT,
        "wrong accepted reserve nominal executable",
    )
    raw = read(timed / "lap/raw.json")
    original, torn = record_groups(timed / "lap")
    require(not torn and raw["stop_reason"] == "target_laps", "missing nominal qualification")
    plans = {p["plan_id"]: p for p in raw["plans"]}
    packets = {p["plan_id"]: p for p in original["original_candidate"]}
    seeds = {p["plan_id"]: p["admitted"] for p in original["optimizer_output"]}
    fixtures = []
    for name, plan_id, exact_node in FIXTURE_PLAN:
        plan = plans[plan_id]
        fixture = {
            "name": name,
            "plan_id": plan_id,
            "time_s": plan["release_time"],
            "state": plan["source_state"],
            "track_prev": raw["plans"][0]["predicted_previous_control"],
        }
        if plan_id:
            source = packets[plan["anchor"]["source_plan_id"]]
            fixture.update(
                previous_packet=source,
                warm_seed=seeds[plan_id - 1],
                stitch_s=source["timestamps"][exact_node]
                if exact_node is not None
                else plan["intended_stitch_time"],
                retained_anchor=None if exact_node is not None else plan["anchor"],
                exact_node=exact_node,
            )
        fixtures.append(fixture)
    write(output / "parity_fixtures.json", {"retained_hashes": hashes, "fixtures": fixtures})
    a_windows = read(old / "A-JIT.target_states.json")
    times = np.asarray([row["time"] for row in raw["states"]])
    index = np.searchsorted(times, np.arange(0, WINDOW_S, 0.01) + 1e-12, side="right") - 1
    require(np.all(index >= 0), "missing causal reserve replay origin")
    from apex.state import STATE_NAMES

    r_windows = {
        "source_revision": EXPERIMENT,
        "times_s": times[index],
        "states": [[raw["states"][i][k] for k in STATE_NAMES] for i in index],
    }
    for method, data in (("A-JIT", a_windows), ("ASAP-R-JIT", r_windows)):
        require(data["states"][-1][4] > SHORT_REGION_END_M, "replay lacks previous failure region")
        write(output / (method + ".json"), data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accepted", type=Path)
    parser.add_argument("timed", type=Path)
    parser.add_argument("--output", type=Path, default=DOC)
    args = parser.parse_args()
    retained_inputs(args.accepted, args.timed, args.output)


if __name__ == "__main__":
    main()
