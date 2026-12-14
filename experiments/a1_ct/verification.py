"""Independently read source, timing, raw optimizer admission and journal lineage."""

import json
from collections import Counter

import numpy as np
from physics_refinement_v2.evidence import atomic_json, inspect_journal

from .contract import APPLY, DELAY, LIMITS, NOMINAL, OUT, diagnostic, sha, source_check


def deserialize(value):
    if isinstance(value, list):
        return [deserialize(entry) for entry in value]
    if isinstance(value, dict) and "nonfinite" in value:
        return float(value["nonfinite"])
    return value


def audit_case(folder):
    claim = json.loads((folder / "claim.json").read_bytes())
    evidence = inspect_journal(folder)
    records = evidence["records"]
    raw_bounds = {}
    opt = {}
    checkpoints = []
    completions = {}
    handoffs = []
    reconciliation = folder / "reconciliation.json"
    outcome = folder / "summary.json"
    result = json.loads(outcome.read_bytes()) if outcome.is_file() else {}
    warnings = []
    historical_packets = set()
    iterations = []
    for record in records:
        kind, row = record["kind"], record["payload"]
        if kind == "original_backend":
            raw_bounds[row["plan_id"]] = row
        elif kind == "optimizer_output":
            opt[row["plan_id"]] = row
            if row["diagnostics"].get("iterations") is not None:
                iterations.append(row["diagnostics"]["iterations"])
        elif kind == "checkpoint":
            checkpoints.append(row)
            historical_packets.update(packet["plan_id"] for packet in row["records"]["packets"])
        elif kind == "preparation_completion":
            completions[row["plan_id"]] = row
        elif kind == "handoff":
            handoffs.append(row)
    for pid, record in raw_bounds.items():
        answer = record["answer"]
        if answer is None:
            if pid in opt and opt[pid].get("admitted") is not None:
                warnings.append(dict(condition="backend exception cannot admit result", packet=pid))
            continue
        values = np.array(deserialize(answer["x"])).ravel()
        constraints = np.array(deserialize(answer["g"])).ravel()
        request = {
            name: np.asarray(deserialize(value)).ravel()
            for name, value in record["request"].items()
        }
        original_violation = max(
            np.max(request["lbg"] - constraints),
            np.max(constraints - request["ubg"]),
            np.max(request["lbx"] - values),
            np.max(values - request["ubx"]),
            0.0,
        )
        admitted = opt.get(pid, {}).get("admitted")
        if admitted is not None:
            if not np.isfinite(original_violation) or original_violation > 1e-6:
                warnings.append(
                    dict(
                        condition="raw feasible before admission",
                        packet=pid,
                        violation=original_violation,
                    )
                )
            repaired = np.asarray(admitted[0])[:, 0]
            request_x = request["p"][:6]
            if len(repaired) != 6 or not np.array_equal(repaired[[4]], request_x[[4]]):
                warnings.append(
                    dict(
                        condition="admitted initial progress equals requested",
                        packet=pid,
                        actual=repaired[4],
                        expected=request_x[4],
                    )
                )
    for pid, row in completions.items():
        if abs(row["completion_time"] - row["release_time"] - DELAY) > 1e-8:
            warnings.append(
                dict(
                    condition="constant logical availability",
                    packet=pid,
                    time_s=row["completion_time"],
                    expected_delay_s=DELAY,
                )
            )
    for checkpoint in checkpoints:
        for command in checkpoint["records"]["controls"]:
            delay = command["application_time"] - command["time"]
            if abs(delay - APPLY) > 1e-8:
                warnings.append(
                    dict(
                        condition="constant tracker application delay",
                        packet=command["plan_id"],
                        time_s=command["time"],
                        observed_delay_s=delay,
                    )
                )
    for row in handoffs:
        event, packet = row["event"], row.get("candidate")
        if not event["accepted"]:
            continue
        if event["plan_id"] not in historical_packets or packet is None:
            warnings.append(
                dict(condition="accepted packet present in causal history", packet=event["plan_id"])
            )
        elif claim["method"] in ("C", "C-JIT") and not packet.get("alignment"):
            warnings.append(
                dict(condition="original-to-suffix mapping recorded", packet=event["plan_id"])
            )
    if result.get("outcome") == "lap_completed":
        if len(result["lap_times"]) != 1 or not result["startup_packet_accepted"]:
            warnings.append(dict(condition="qualified lap and startup recorded"))
        if not reconciliation.is_file() or not json.loads(reconciliation.read_bytes())["passed"]:
            warnings.append(dict(condition="successful runner and durable checkpoint reconcile"))
    if evidence["torn_final_record"]:
        warnings.append(dict(condition="partial last record", disposition="censored"))
    if result.get("outcome") == "scientific_stop" and not any(
        r["kind"] == "diagnostic" for r in records
    ):
        warnings.append(dict(condition="scientific stop preserves original diagnostic"))
    return dict(
        case=folder.name,
        source_revision=claim["revision"],
        outcome=result.get("outcome"),
        status_sha256=sha(outcome) if outcome.is_file() else None,
        journal_sha256=sha(folder / "execution.jsonl"),
        solver_invocations=len(raw_bounds),
        optimizer_observations=len(opt),
        acceptances=sum(r["event"]["accepted"] for r in handoffs),
        rejections=sum(not r["event"]["accepted"] for r in handoffs),
        endpoint_s=evidence["last_confirmed_physical_time"],
        issues=warnings,
    )


def audit():
    source = source_check()
    ledger = json.loads((OUT / "ledger.json").read_bytes())
    result = json.loads((OUT / "analysis.json").read_bytes())
    checks = [audit_case(OUT / entry["case"]) for entry in ledger["cases"]]
    unexpected = [issue for row in checks for issue in row["issues"]]
    derived = [
        issue
        for case in result["cases"].values()
        for issue in case.get("analysis_diagnostics", [])
        if issue.get("disposition") != "censored"
    ]
    bytes_ = sum(path.stat().st_size for path in OUT.rglob("*") if path.is_file())
    consumed = [entry["case"] for entry in ledger["cases"]]
    nominal = [c for c in consumed if not c.endswith("-D")]
    protected = (
        len(consumed) <= LIMITS["attempts"]
        and len(consumed) == len(set(consumed))
        and nominal == [c for c in NOMINAL if c in nominal]
        and bytes_ <= LIMITS["output_bytes"]
        and all(c["source_revision"] == ledger["revision"] for c in checks)
    )
    if not protected:
        unexpected.append(
            diagnostic(
                "CT-VERIFY-BOUND-01",
                "campaign verification",
                "ordered exact-source attempts within byte cap",
                dict(
                    ceiling=LIMITS["attempts"], bytes=LIMITS["output_bytes"], nominal_order=NOMINAL
                ),
                dict(consumed=consumed, bytes=bytes_),
                case="campaign",
                operation="verify run scope",
                disposition="verification_blocker",
            )
        )
    report = dict(
        scientific_bindings=source["scientific"],
        run_revision=ledger["revision"],
        audit_revision=source["revision"],
        audited_attempts=checks,
        cases_by_outcome=Counter(c["outcome"] for c in checks),
        simulation_wall_s=ledger["simulation_phase_wall_s"],
        additional_raw_bytes=bytes_,
        evidence_issues=unexpected,
        analysis_issues=derived,
        passed=not unexpected and not derived and protected,
        no_numerical_reexecution=True,
    )
    atomic_json(OUT / "verification.json", report)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    audit()
