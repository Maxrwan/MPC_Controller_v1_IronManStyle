"""Read the original retained records and verify projections without starting the controller."""

import argparse
import json
from collections import Counter
from hashlib import file_digest
from pathlib import Path

from apex.supervision.retained import observations, optimizer_observations

ROOT = Path(__file__).resolve().parents[2]
CLOSURE = ROOT / "docs/computation/architecture_closure"


def checked(path, receipt):
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    if digest != receipt["sha256"] or path.stat().st_size != receipt["bytes"]:
        raise ValueError(f"retained file identity mismatch: {path}")
    return digest


def verify(parent, case, manifest, label):
    receipts = json.loads(manifest.read_text())["files"]
    files = {}
    for leaf in ("raw.json", "execution.jsonl"):
        relative = case + "/" + leaf
        files[leaf] = checked(parent / relative, receipts[relative])
    raw = json.loads((parent / case / "raw.json").read_text())
    counts = Counter()
    failure = None
    for item in observations(raw, label, case):
        counts[item.kind] += 1
        if item.kind == "failure":
            failure = {q.name: q.value for q in item.quantities}
            failure.update(original_time_s=item.stamp, rejected_plan_id=item.plan_id)
    with (parent / case / "execution.jsonl").open() as stream:
        for item in optimizer_observations(map(json.loads, stream), label, case):
            counts[item.kind] += 1
    assert counts["tracking"] == len(raw["controls"])
    assert counts["handoff"] == len(raw["handoffs"])
    assert counts["optimizer_output"] > 0
    if raw["failure"]:
        assert failure["reason"] == raw["failure"]["id"]
        assert failure["rejected_plan_id"] == raw["failure"]["observed"]["plan_id"]
    return {"file_sha256": files, "observations": counts, "failure": failure}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("closure", type=Path)
    parser.add_argument("time_aware", type=Path)
    args = parser.parse_args()
    manifest = CLOSURE / "retained_recovery_manifest.json"
    evidence = {name: verify(args.closure, name, manifest, name) for name in ("A-JIT", "ASAP-JIT")}
    evidence["time-aware ASAP-R"] = verify(
        args.time_aware,
        "lap",
        CLOSURE / "asap_followup/steering_time/manifest.json",
        "time-aware ASAP-R",
    )
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
