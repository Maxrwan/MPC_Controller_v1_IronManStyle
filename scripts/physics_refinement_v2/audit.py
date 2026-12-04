"""Post-exit reconciliation only: no solves, forecasts or physical propagation."""

import hashlib
import json
from pathlib import Path

ROOT = Path("results/physics_refinement_v2")
DOC = Path("docs/physics_refinement_v2/validation_record.json")


def main():
    record = json.loads(DOC.read_text())
    audit = {}
    for path in sorted(ROOT.glob("*/raw.json")):
        raw = json.loads(path.read_text())
        if not raw["states"]:
            audit[path.parent.name] = dict(
                physical_coverage=False, stop=raw["stop_reason"], failure=raw["failure"]
            )
            continue
        states = raw["states"]

        def at(t):
            row = min(states, key=lambda s: abs(s["time"] - t))
            return row if abs(row["time"] - t) <= 1e-10 else None

        motion = []
        missing = 0
        for event in raw["plans"]:
            if event.get("startup") or event["completion_time"] > raw["end_time"]:
                continue
            actual = at(event["completion_time"])
            if actual is None:
                missing += 1
                continue
            motion.append(
                dict(
                    plan_id=event["plan_id"],
                    delay_s=event["completion_time"] - event["release_time"],
                    stale_source_progress_m=actual["s_abs"] - event["source_state"][4],
                    state_records_inside_latency=sum(
                        event["release_time"] < s["time"] < event["completion_time"] for s in states
                    ),
                )
            )
        application = []
        for control in raw["controls"]:
            start, end = at(control["time"]), at(control["application_time"])
            if start is not None and end is not None:
                application.append(
                    dict(
                        delay_s=control["application_time"] - control["time"],
                        progress_drift_m=end["s_abs"] - start["s_abs"],
                    )
                )
        audit[path.parent.name] = dict(
            physical_coverage=True,
            completed_preparation_observations=motion,
            unmatched_completion_timestamps=missing,
            matched_application_states=len(application),
            max_application_staleness_s=max((v["delay_s"] for v in application), default=None),
            max_progress_during_application_staleness_m=max(
                (v["progress_drift_m"] for v in application), default=None
            ),
            method="Exact retained timestamps only; no off-event reconstruction or new dynamics",
        )
    record["post_exit_chronology_audit"] = audit
    record["artifacts"] = {
        str(p.relative_to(ROOT)): dict(
            bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest()
        )
        for p in sorted(ROOT.rglob("*"))
        if p.is_file()
    }
    record["artifact_index_finalized_after_worker_and_report_exit"] = True
    DOC.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                k: {x: y for x, y in v.items() if x != "completed_preparation_observations"}
                for k, v in audit.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
