"""Bounded local comparison after both graph-specific persistent load gates."""

import argparse
import json
import os
import shutil
import sys
import traceback
from pathlib import Path
from time import monotonic

from physics_refinement_v2.run import preflight

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, write
from experiments.a1_ext.cli import environment

from .persistent import check
from .qualification import DOC, LIMITS, OUT, read, source_gate
from .recovery import RECOVERY, block_toolchain, existing

CANDIDATES = ("A-JIT", "ASAP-JIT", "ASAP-R-JIT")


def blocked_environment(folder):
    env = environment()
    env.update(
        TMPDIR=str(folder),
        MPLCONFIGDIR=str(OUT / "mpl"),
        XDG_CACHE_HOME=str(OUT / "cache"),
        APEX_CLOSURE_NATIVE_PHASE="load-only",
    )
    block_toolchain(env, folder)
    return env


def carried_boundaries():
    prior, historical = existing()
    recovery = read(RECOVERY / "ledger.json")
    passed = recovery["status"] == "reserve_artifact_qualified"
    check(
        recovery["status"] in ("reserve_artifact_qualified", "reserve_unavailable")
        and historical == recovery["original_ledgers_sha256"],
        "AC-STUDY-QUAL-01",
        "scientific prerequisites",
        "closed reserve disposition and unchanged history",
        recovery["status"],
        "dispatch individually qualified racing",
    )
    if passed:
        expected = read(RECOVERY / "seal.json")["manifest_sha256"]
        actual = digest(RECOVERY / "build" / "artifact" / "artifact.json")
        check(
            expected == actual,
            "AC-STUDY-QUAL-02",
            "ASAP-R installation integrity",
            expected,
            actual,
            "qualify only native reserve racing",
        )
    checks = read(DOC / "RUNTIME_CHECKS.json")
    return prior + recovery["charged_s"] + checks["wall_s"], passed


def perturbations(outcomes):
    """Read the retained nominal samples only, with original A1-CT selection margins."""
    from experiments.a1.runtime import inputs

    _, _, track, *_ = inputs("G2G10")
    select = {}
    for case in ("ASAP-JIT", "ASAP-R-JIT", "A-JIT"):
        if outcomes.get(case) != "lap_completed":
            continue
        raw = read(OUT / case / "raw.json")
        rows = [
            s
            for s in raw["states"]
            if abs(s["s_abs"] - 23.117573633192276) <= 0.10
            and abs(s["time"] / 0.01 - round(s["time"] / 0.01)) > 0.45
            and max(s["rear_utilization"], s["front_utilization"]) < 0.95
            and track.sample(s["s_abs"]).left_width - s["e_y"] - 0.025 > 0.05
        ]
        if rows:
            target = min(rows, key=lambda row: abs(row["s_abs"] - 23.117573633192276))
            select[case] = {
                "time_s": round(target["time"], 3),
                "position_m": target["s_abs"],
                "nominal_row": target,
                "delta_ey_m": 0.025,
                "tolerance_ey_m": 0.010,
                "tolerance_epsi_rad": 0.02,
                "dwell_s": 0.3,
                "window_s": 2.0,
            }
    return select


def run():
    prior, reserve = carried_boundaries()
    source = source_gate()
    ledger_path = OUT / "study-ledger.json"
    check(
        not ledger_path.exists(),
        "AC-STUDY-ONCE-01",
        "one-use matrix",
        "fresh ledger",
        str(ledger_path),
        "claim study",
    )
    pre = preflight(ROOT, aggregate_limit=3 * 2**30)
    clock = monotonic()
    with (OUT / "MEASURED_ACTIVE").open("x") as handle:
        json.dump({"owner": os.getpid(), "source": source}, handle)
    ledger = {
        "source": source,
        "protocol_sha256": digest(DOC / "CORRESPONDENCE.md"),
        "reserve_sha256": digest(DOC / "RESERVE_PROFILE.json"),
        "earlier_charged_s": prior,
        "order": CANDIDATES,
        "prior_preflight": pre,
        "attempts": [],
        "omissions": [],
    }
    write(ledger_path, ledger)
    outcomes = {}
    eligible = CANDIDATES if reserve else CANDIDATES[:2]
    if not reserve:
        ledger["omissions"].append({"case": "ASAP-R-JIT", "reason": "reserve artifact unavailable"})

    def dispatch(case, disturbance=None):
        folder = OUT / (case if disturbance is None else case + "-D")
        free = shutil.disk_usage(ROOT).free
        remaining = LIMITS["aggregate_s"] - prior - (monotonic() - clock) - 350
        if free < LIMITS["initial_free_bytes"] or remaining < 150:
            ledger["omissions"].append(
                {
                    "id": "AC-STUDY-RESOURCE-01",
                    "case": folder.name,
                    "expected": {
                        "free_bytes": LIMITS["initial_free_bytes"],
                        "remaining_s": 150,
                    },
                    "observed": {"free_bytes": free, "remaining_s": remaining},
                    "operation": "dispatch case",
                    "disposition": "omit under authorized bounds",
                }
            )
            return False
        check(
            len(ledger["attempts"]) < LIMITS["attempts"] and not folder.exists(),
            "AC-STUDY-ATTEMPT-01",
            "trial identity",
            "fresh case within six attempts",
            str(folder),
            "claim simulation",
        )
        wall = min(LIMITS["per_sim_s"], remaining)
        folder.mkdir()
        graph = "reserve" if case == "ASAP-R-JIT" else "shared"
        claim = {
            "case": case,
            "id": folder.name,
            "graph": graph,
            "source": source,
            "disturbance": disturbance,
            "supervisor_wall_s": wall,
        }
        write(folder / "claim.json", claim)
        ledger["attempts"].append({"id": folder.name, "status": "claimed", "wall_limit_s": wall})
        write(ledger_path, ledger)
        status = supervise(
            [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_closure.study",
                "worker",
                str(folder),
            ],
            folder=folder,
            timeout=wall,
            cwd=ROOT,
            env=blocked_environment(folder),
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        summary = read(folder / "summary.json") if (folder / "summary.json").is_file() else {}
        outcome = summary.get("outcome", "supervisor_abort")
        charge = dict(
            outcome=outcome,
            **{
                k: status[k]
                for k in (
                    "wall_s",
                    "reason",
                    "returncode",
                    "minimum_observed_free_disk_bytes",
                )
            },
        )
        ledger["attempts"][-1].update(status="closed", **charge)
        write(ledger_path, ledger)
        if disturbance is None:
            outcomes[case] = outcome
        print(folder.name, outcome, round(status["wall_s"], 1), flush=True)
        return (status["reason"] == "worker_exit" and status["returncode"] in (0, 2)) or status[
            "reason"
        ] == "supervisor_timeout"

    try:
        for case in eligible:
            if not dispatch(case):
                ledger["status"] = "BLOCKED_STOP_FOR_PRIMARY"
                return 4
        # Selection uses no optimizer or plant step and is accounted in the same wall allocation.
        select_out = OUT / "disturbance-selection"
        select_out.mkdir()
        selector = supervise(
            [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_closure.study",
                "select",
                str(select_out),
            ],
            folder=select_out,
            timeout=60,
            cwd=ROOT,
            env=blocked_environment(select_out),
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        ledger["selection_wall_s"] = selector["wall_s"]
        check(
            selector["returncode"] == 0 and selector["reason"] == "worker_exit",
            "AC-DIST-SELECT-01",
            "disturbance selection",
            "retained data selection exit 0",
            {"code": selector["returncode"], "reason": selector["reason"]},
            "claim disturbance",
        )
        select = read(select_out / "result.json")
        ledger["disturbance_selection"] = select
        for omitted in sorted(set(eligible) - set(select)):
            ledger["omissions"].append(
                {
                    "case": omitted + "-D",
                    "reason": "no full-lap nominal qualification or eligible injection",
                }
            )
        for case, descriptor in select.items():
            if not dispatch(case, descriptor):
                ledger["status"] = "BLOCKED_STOP_FOR_PRIMARY"
                return 4
        ledger["status"] = "bounded_racing_complete"
    finally:
        ledger["elapsed_s"] = monotonic() - clock
        write(ledger_path, ledger)
        (OUT / "MEASURED_ACTIVE").unlink()
    return 0


def worker(folder):
    from threading_study.config import configure_accelerate

    claim = read(folder / "claim.json")
    source = source_gate()
    check(
        str(os.getppid()) == os.environ.get("APEX_A1_EXT_OWNER") and source == claim["source"],
        "AC-STUDY-WORKER-01",
        "bounded worker",
        "matching owner and source",
        claim,
        "instantiate retained solver and plant",
    )
    native = configure_accelerate(1)
    from threadpoolctl import threadpool_limits

    from .trial import execute

    with threadpool_limits(limits=1):
        return execute(folder, claim, native)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "worker", "select"))
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        if args.action == "run":
            return run()
        if args.action == "worker":
            return worker(args.folder)
        check(
            str(os.getppid()) == os.environ.get("APEX_A1_EXT_OWNER"),
            "AC-SELECT-WORKER-01",
            "disturbance selector",
            "bounded parent",
            os.environ.get("APEX_A1_EXT_OWNER"),
            "inspect retained nominal evidence",
        )
        from threading_study.config import configure_accelerate

        configure_accelerate(1)
        recent = read(OUT / "study-ledger.json")
        outcomes = {entry["id"]: entry.get("outcome") for entry in recent["attempts"]}
        write(args.folder / "result.json", perturbations(outcomes))
        return 0
    except Exception as error:  # noqa: BLE001 - retain the original worker fault
        record = getattr(
            error,
            "record",
            {
                "id": "AC-STUDY-UNHANDLED-01",
                "operation": args.action,
                "subsystem": "local campaign",
                "expected": "completed bounded checks",
                "observed": repr(error),
                "disposition": "blocked",
            },
        )
        report = dict(**record, traceback=traceback.format_exc())
        if args.folder and args.folder.parent == OUT and args.folder.is_dir():
            write(args.folder / "failure.json", report)
        print(json.dumps(report, indent=2, default=str), file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
