"""Bounded append-only execution evidence, independent of numerical imports."""

import json
import math
import os
from pathlib import Path
from time import perf_counter

MAX_OUTPUT_BYTES = 512 * 2**20


def json_value(value):
    """Retain nonfinite diagnostics explicitly without inventing numeric observations."""
    if isinstance(value, dict):
        return {key: json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return {"nonfinite": repr(value)}
    if hasattr(value, "tolist"):
        return json_value(value.tolist())
    return value


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + ".partial")
    with temporary.open("w") as stream:
        json.dump(json_value(value), stream, allow_nan=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def inspect_journal(folder):
    """Read complete records only; a torn final write is unavailable, never repaired."""
    path = Path(folder) / "execution.jsonl"
    records, torn = [], False
    if path.exists():
        with path.open("rb") as stream:
            for line in stream:
                if not line.endswith(b"\n"):
                    torn = True
                    break
                record = json.loads(line)
                if record["sequence"] != len(records):
                    raise ValueError("Discontinuous execution evidence journal")
                records.append(record)
    checkpoints = [r for r in records if r["kind"] == "checkpoint"]
    last = checkpoints[-1] if checkpoints else None
    return dict(
        records=records,
        last_complete_sequence=len(records) - 1 if records else None,
        last_persisted_checkpoint_sequence=None if last is None else last["sequence"],
        last_confirmed_physical_time=None if last is None else last["payload"]["physical_time"],
        torn_final_record=torn,
        unavailable_in_flight_data=True,
    )


class ExecutionEvidence:
    """Structural records sync immediately; physical deltas arrive at most every 0.25 s.

    A process kill can lose work after the last persisted checkpoint. The supervisor
    reports that boundary explicitly instead of reconstructing missing observations.
    """

    def __init__(self, folder, identity):
        self.folder = Path(folder)
        self.path = self.folder / "execution.jsonl"
        self.path.touch(exist_ok=False)
        self.sequence, self.write_wall_s = 0, 0.0
        self.append("identity", identity)

    def append(self, kind, payload):
        start = perf_counter()
        data = (
            json.dumps(
                json_value(dict(sequence=self.sequence, kind=kind, payload=payload)),
                allow_nan=False,
                separators=(",", ":"),
            )
            + "\n"
        ).encode()
        if self.path.stat().st_size + len(data) > MAX_OUTPUT_BYTES:
            raise OSError("Execution journal output budget exceeded")
        with self.path.open("ab", buffering=0) as stream:
            if stream.write(data) != len(data):
                raise OSError("Incomplete execution evidence write")
            os.fsync(stream.fileno())
        self.sequence += 1
        self.write_wall_s += perf_counter() - start

    def optimizer(self, plan_id, release_time, diagnostics):
        # Called immediately after compute_control, before packet construction/gains.
        self.append(
            "optimizer_output",
            dict(
                plan_id=plan_id,
                release_time=release_time,
                diagnostics=diagnostics,
            ),
        )

    def finish(self, reason, *, reconciled=False, **observations):
        self.append("worker_exit", dict(reason=reason, reconciled=reconciled, **observations))
        status = inspect_journal(self.folder)
        status.pop("records")
        status.update(
            reason=reason,
            raw_result_reconciled=reconciled,
            unavailable_in_flight_data=not reconciled,
            evidence_write_wall_s=self.write_wall_s,
            **observations,
        )
        atomic_json(self.folder / "evidence_status.json", status)
        return status


def reconcile(folder, result):
    """Compare persisted deltas and completion updates with the returned raw history."""
    journal = inspect_journal(folder)
    saved, completions = {}, {}
    for record in journal["records"]:
        if record["kind"] == "checkpoint":
            for name, rows in record["payload"]["records"].items():
                saved.setdefault(name, []).extend(rows)
        elif record["kind"] == "preparation_completion":
            event = record["payload"]
            completions[event["plan_id"]] = event
    if "plans" in saved:
        saved["plans"] = [completions.get(p["plan_id"], p) for p in saved["plans"]]
    mismatches = [key for key, rows in saved.items() if rows != json_value(result.get(key))]
    if not saved:
        mismatches.append("no_persisted_checkpoint")
    endpoint = result.get("terminal_state", {})
    if journal["last_confirmed_physical_time"] != endpoint.get("time"):
        mismatches.append("terminal_timestamp")
    checkpoints = [r for r in journal["records"] if r["kind"] == "checkpoint"]
    if checkpoints and checkpoints[-1]["payload"]["physical_state"] != json_value(
        endpoint.get("state")
    ):
        mismatches.append("terminal_physical_state")
    return dict(
        passed=not mismatches and not journal["torn_final_record"],
        mismatches=mismatches,
        counts={key: len(rows) for key, rows in saved.items()},
    )


def run_recorded(runner, initial, evidence):
    """No execution gate is opened here; caller supplies an authorized runner or test double."""
    runner.execution_observer = evidence.append
    try:
        result = runner.run(initial)
        atomic_json(evidence.folder / "raw.json", result)
        checked = reconcile(evidence.folder, result)
        atomic_json(evidence.folder / "evidence_reconciliation.json", checked)
        if not checked["passed"]:
            raise ValueError("Returned raw result does not reconcile with persisted evidence")
    except BaseException as error:
        evidence.finish(
            "worker_interrupted_or_failed", error_type=type(error).__name__, error=str(error)
        )
        raise
    evidence.finish("runner_returned", reconciled=True)
    return result
