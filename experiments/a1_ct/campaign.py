"""Run the prospective local A1-CT matrix as bounded sequential subprocesses."""

import argparse
import json
import os
import sys
from time import monotonic

from physics_refinement_v2.evidence import atomic_json
from physics_refinement_v2.run import preflight
from threading_study.config import configure_accelerate

from experiments.a1.supervision import supervise
from experiments.a1_ext.cli import environment
from experiments.a1_ext.target import runtime_versions

from .contract import (
    DOC,
    HISTORICAL_PROGRESS,
    LIMITS,
    NOMINAL,
    OUT,
    RESERVE_S,
    ROOT,
    Blocked,
    diagnostic,
    disk,
    require,
    sha,
    source_check,
    worker_claim,
)


def read(path):
    return json.loads(path.read_bytes())


def history(folder):
    from physics_refinement_v2.evidence import inspect_journal

    journal = inspect_journal(folder)
    rows, completions, handoffs = {}, {}, []
    for record in journal["records"]:
        kind, payload = record["kind"], record["payload"]
        if kind == "checkpoint":
            for name, data in payload["records"].items():
                rows.setdefault(name, []).extend(data)
        elif kind == "preparation_completion":
            completions[payload["plan_id"]] = payload
        elif kind == "handoff":
            handoffs.append(payload["event"])
    if "plans" in rows:
        rows["plans"] = [completions.get(plan["plan_id"], plan) for plan in rows["plans"]]
    last = journal["last_confirmed_physical_time"]
    return rows, handoffs, last, journal


def perturbation_selection(completed, jit_unavailable):
    from experiments.a1.runtime import inputs

    _, _, track, *_ = inputs("G2G10")
    affected = "C" if jit_unavailable else "C-JIT"
    for hz in (10, 5):
        pair, proposal = (f"A{hz}", f"{affected}{hz}"), {}
        if not all(completed.get(case) == "lap_completed" for case in pair):
            continue
        for case in pair:
            rows, _, _, _ = history(OUT / case)
            region = [
                row
                for row in rows["states"]
                if abs(row["s_abs"] - HISTORICAL_PROGRESS) <= 0.10
                and abs(row["time"] / 0.01 - round(row["time"] / 0.01)) > 0.45
                and max(row["front_utilization"], row["rear_utilization"]) < 0.95
                and track.sample(row["s_abs"]).left_width - row["e_y"] - 0.025 > 0.05
            ]
            if not region:
                break
            anchor = min(region, key=lambda row: abs(row["s_abs"] - HISTORICAL_PROGRESS))
            proposal[case] = dict(
                time_s=round(anchor["time"], 3),
                nominal_progress_m=anchor["s_abs"],
                nominal_state=anchor,
                prior_case=case,
                target_progress_m=HISTORICAL_PROGRESS,
                delta_ey_m=0.025,
                width=track.sample(anchor["s_abs"]).left_width,
            )
        if len(proposal) == 2:
            return proposal
    return {}


def launch():
    source = source_check()
    require(
        not OUT.exists(),
        "CT-LEDGER-01",
        "campaign",
        "one-use campaign identity",
        "fresh output root",
        str(OUT),
        case="campaign",
        operation="claim campaign",
    )
    require(
        disk() >= LIMITS["dispatch_bytes"],
        "CT-DISK-01",
        "storage",
        "dispatch free space",
        LIMITS["dispatch_bytes"],
        disk(),
        case="campaign",
        unit="B",
        operation="claim campaign",
    )
    runtime = runtime_versions()
    checked = preflight(ROOT)
    OUT.mkdir(parents=True, exist_ok=False)
    guard = OUT / "MEASURED_ACTIVE"
    guard.write_text(json.dumps(dict(owner_pid=os.getpid(), revision=source["revision"])))
    ledger = dict(
        revision=source["revision"],
        source=source,
        runtime=runtime,
        preflight=checked,
        protocol_sha256=sha(DOC / "PROTOCOL.md"),
        limits=LIMITS,
        cases=[],
        omissions=[],
    )
    atomic_json(OUT / "ledger.json", ledger)
    start = monotonic()
    env = environment()
    env.update(
        APEX_A1_CT_OWNER=str(os.getpid()),
        TMPDIR=str(OUT),
        MPLCONFIGDIR=str(OUT / "mpl-cache"),
        XDG_CACHE_HOME=str(OUT / "xdg-cache"),
    )
    completed = {}
    jit_unavailable = False
    shared_stop = False

    def dispatch(case, disturbance=None):
        nonlocal shared_stop, jit_unavailable
        if shared_stop or (jit_unavailable and case.startswith("C-JIT")):
            ledger["omissions"].append(
                dict(
                    case=case,
                    reason=(
                        "shared execution failure"
                        if shared_stop
                        else "prior native backend unavailable"
                    ),
                )
            )
            return
        wall = min(LIMITS["per_worker_s"], LIMITS["total_s"] - (monotonic() - start) - RESERVE_S)
        required = 150 + (LIMITS["compile_s"] if case.startswith("C-JIT") else 0)
        if wall < required or disk() < LIMITS["dispatch_bytes"]:
            ledger["omissions"].append(
                diagnostic(
                    "CT-DISPATCH-01",
                    "campaign",
                    "prospective wall and disk dispatch reserves",
                    dict(time_s=required, disk_bytes=LIMITS["dispatch_bytes"]),
                    dict(time_s=wall, disk_bytes=disk()),
                    case=case,
                    operation="claim a case",
                )
            )
            shared_stop = True
            return
        require(
            len(ledger["cases"]) < LIMITS["attempts"],
            "CT-ATTEMPT-01",
            "campaign",
            "attempt ceiling before dispatch",
            LIMITS["attempts"],
            len(ledger["cases"]),
            case=case,
            operation="claim case",
        )
        folder = OUT / case
        nominal = case.removesuffix("-D")
        hz = 10 if nominal.endswith("10") else 5
        method = nominal.removesuffix(str(hz))
        config = next(
            (
                OUT / name / "configuration.json"
                for name in (f"A{hz}", "A10")
                if (OUT / name / "configuration.json").is_file()
            ),
            None,
        )
        claim = dict(
            case=case,
            revision=source["revision"],
            method=method,
            hz=hz,
            disturbance=disturbance,
            reserve_worker_wall_s=wall,
            comparator_graph=None if config is None else read(config)["graph_sha256"],
            protocol_sha256=ledger["protocol_sha256"],
        )
        folder.mkdir()
        atomic_json(folder / "claim.json", claim)
        ledger["cases"].append(dict(case=case, claim=claim, outcome="claimed"))
        atomic_json(OUT / "ledger.json", ledger)
        result = supervise(
            [sys.executable, "-B", "-m", "experiments.a1_ct.campaign", "worker", "--case", case],
            folder=folder,
            timeout=wall,
            cwd=ROOT,
            env=env,
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["floor_bytes"],
        )
        summary = read(folder / "summary.json") if (folder / "summary.json").is_file() else {}
        outcome = summary.get("outcome", "supervisor_abort")
        completed[case] = outcome
        ledger["cases"][-1].update(
            outcome=outcome,
            supervisor=result["reason"],
            returncode=result["returncode"],
            wall_s=result["wall_s"],
        )
        jit_unavailable = jit_unavailable or outcome == "jit_unavailable"
        shared_stop = result["reason"] != "worker_exit" or result["returncode"] not in (0, 2, 3)
        if shared_stop:
            ledger["cases"][-1]["diagnostic"] = diagnostic(
                "CT-SUPERVISOR-01",
                "bounded worker",
                "normal worker exit with retained scientific disposition",
                dict(reason="worker_exit", allowed_codes=[0, 2, 3]),
                dict(
                    reason=result["reason"],
                    code=result["returncode"],
                    error=result["error"],
                    wall_s=result["wall_s"],
                    free_bytes=result["minimum_observed_free_disk_bytes"],
                ),
                case=case,
                operation="continue campaign",
                disposition="shared_stop",
            )
        atomic_json(OUT / "ledger.json", ledger)
        print(case, outcome, round(result["wall_s"], 1), "s", flush=True)

    try:
        for case in NOMINAL:
            dispatch(case)
        # Run selection with the same startup thread controls as analysis and no controller solve.
        if not shared_stop:
            python = [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_ct.campaign",
                "select-disturbance",
            ]
            selection_result = supervise(
                python,
                folder=OUT / "selection",
                timeout=40,
                cwd=ROOT,
                env=env,
                output_root=OUT,
                aggregate_limit=LIMITS["output_bytes"],
                minimum_free_bytes=LIMITS["floor_bytes"],
            )
            ledger["selection_wall_s"] = selection_result["wall_s"]
            if selection_result["reason"] == "worker_exit" and selection_result["returncode"] == 0:
                proposed = read(OUT / "disturbance_selection.json")
                for nominal, proposal in proposed.items():
                    dispatch(nominal + "-D", proposal)
                if not proposed:
                    ledger["omissions"].append(
                        dict(
                            case="matched disturbance pair",
                            reason="no qualified health/location pair",
                        )
                    )
            else:
                ledger["omissions"].append(
                    diagnostic(
                        "CT-DIST-01",
                        "analysis",
                        "eligible paired perturbation selection",
                        "selection worker exited normally",
                        selection_result,
                        case="disturbance",
                        operation="claim disturbance pair",
                    )
                )
        else:
            ledger["omissions"].append(
                dict(case="matched disturbance pair", reason="shared execution failure")
            )
    finally:
        ledger["simulation_phase_wall_s"] = monotonic() - start
        ledger["consumed_attempts"] = len(ledger["cases"])
        atomic_json(OUT / "ledger.json", ledger)
        guard.unlink()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "worker", "select-disturbance", "analyze"))
    parser.add_argument("--case")
    args = parser.parse_args()
    if args.action == "run":
        launch()
        return 0
    native = configure_accelerate(1)
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        if args.action == "select-disturbance":
            ledger = read(OUT / "ledger.json")
            outcomes = {row["case"]: row["outcome"] for row in ledger["cases"]}
            atomic_json(
                OUT / "disturbance_selection.json",
                perturbation_selection(outcomes, "jit_unavailable" in outcomes.values()),
            )
            return 0
        if args.action == "analyze":
            from .analysis import analyze

            analyze()
            return 0
        folder = OUT / args.case
        claim = worker_claim(folder)
        from .run import execute

        return execute(folder, claim, native)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Blocked as error:
        print(json.dumps(error.record, indent=2, default=str), file=sys.stderr)
        raise SystemExit(4)
