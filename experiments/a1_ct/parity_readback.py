"""Exact-clock C/C-JIT command and constraint-activity readback without solves."""

import json

import numpy as np
from physics_refinement_v2.evidence import atomic_json

from .contract import OUT, diagnostic
from .verification import deserialize


def vector(record):
    return np.asarray(deserialize(record)).ravel()


def records(folder):
    applied, result, status = {}, {}, {}
    terminal = None
    with (folder / "execution.jsonl").open() as stream:
        for line in stream:
            entry = json.loads(line)
            payload = entry["payload"]
            if entry["kind"] == "checkpoint":
                for command in payload["records"]["controls"]:
                    applied[round(command["application_time"], 7)] = (
                        command["delta"],
                        command["a_cmd"],
                        command["plan_id"],
                    )
            if entry["kind"] == "failed_preparation":
                terminal = {
                    key: payload.get(key)
                    for key in (
                        "plan_id",
                        "release_time",
                        "status",
                        "iterations",
                        "max_slack",
                        "primal_infeasibility",
                        "optimizer_stage_success",
                        "solution_ready_wall_s",
                        "gain_time",
                    )
                }
                terminal["backend_wall_s"] = (payload.get("original_backend_invocation") or {}).get(
                    "wall_s"
                )
                terminal["disposition"] = "failed scientific gate before publication"
            if entry["kind"] == "optimizer_output":
                stats = payload["diagnostics"]
                status[payload["plan_id"]] = (
                    round(payload["time"], 7),
                    stats["status"],
                    stats.get("iterations"),
                    stats.get("max_slack"),
                )
            if entry["kind"] != "original_backend" or payload["answer"] is None:
                continue
            raw, request = payload["answer"], payload["request"]
            g = vector(raw["g"])
            lower, upper = vector(request["lbg"]), vector(request["ubg"])
            fixed = lower == upper
            near_lower = np.flatnonzero(~fixed & (g - lower <= 1e-6))
            near_upper = np.flatnonzero(~fixed & (upper - g <= 1e-6))
            result[payload["plan_id"]] = (near_lower.tolist(), near_upper.tolist())
    return (
        applied,
        {value[0]: (value[1:], result.get(pid)) for pid, value in status.items()},
        terminal,
    )


def pair(hz):
    c, sc, terminal_c = records(OUT / f"C{hz}")
    j, sj, terminal_jit = records(OUT / f"C-JIT{hz}")
    clock = sorted(c.keys() & j.keys())
    delta = np.array([np.array(j[t][:2]) - np.array(c[t][:2]) for t in clock])
    solves = sorted(sc.keys() & sj.keys())
    activity = [t for t in solves if sc[t][1] != sj[t][1]]
    worst = clock[int(np.argmax(np.abs(delta[:, 0])))]
    return dict(
        common_application_records=len(clock),
        unmatched_application_records=len(c.keys() ^ j.keys()),
        mismatched_packet_authorities=sum(c[t][2] != j[t][2] for t in clock),
        common_application_rms=np.sqrt(np.mean(delta**2, axis=0)),
        common_application_absolute_max=np.max(np.abs(delta), axis=0),
        largest_steer_difference_case=dict(time_s=worst, c=c[worst], c_jit=j[worst]),
        matched_preparation_times=len(solves),
        differing_solver_status=sum(sc[t][0][0] != sj[t][0][0] for t in solves),
        differing_iterations=sum(sc[t][0][1] != sj[t][0][1] for t in solves),
        differing_constraint_activity_count=len(activity),
        different_constraint_activity_time_s=activity,
        terminal_preparation_c=terminal_c,
        terminal_preparation_c_jit=terminal_jit,
        final_observed_c=sc[solves[-1]][0],
        final_observed_c_jit=sj[solves[-1]][0],
    )


def main():
    ledger = json.loads((OUT / "ledger.json").read_bytes())
    configurations = {}
    oracle = {}
    for claim in ledger["cases"]:
        folder = OUT / claim["case"]
        cfg = json.loads((folder / "configuration.json").read_bytes())
        config = {k: cfg[k] for k in ("graph_sha256", "tracker", "nmpc", "initial")}
        configurations[claim["case"]] = config
        if claim["claim"]["method"] == "C-JIT":
            native = json.loads((folder / "oracle_parity.json").read_bytes())
            oracle[claim["case"]] = (
                native["passed"] and native["graph_sha256"] == cfg["graph_sha256"]
            )
    identical = all(cfg == configurations["A10"] for cfg in configurations.values())
    passed = identical and all(oracle.values()) and len(oracle) == 3
    issues = (
        []
        if passed
        else [
            diagnostic(
                "CT-ORACLE-VERIFY-01",
                "retained JIT oracle check",
                "common graph and admitted oracle parity",
                "all source-bound configurations equal and three passed native oracle claims",
                dict(common_configuration=identical, native_oracles=oracle),
                case="campaign",
                operation="interpret sustained native experiment",
                disposition="verification blocker",
            )
        ]
    )
    result = dict(
        common_configuration=identical,
        jit_parity=oracle,
        passed=passed,
        comparisons={str(hz): pair(hz) for hz in (10, 5)},
        diagnostics=issues,
        constraint_activity=(
            "Non-equality NLP bounds within 1e-6 in the originally returned g. "
            "Diagnostic threshold only."
        ),
        observation=(
            "Common actual command application timestamps in the recorded deterministic chronology."
        ),
    )
    atomic_json(OUT / "parity_readback.json", result)


if __name__ == "__main__":
    main()
