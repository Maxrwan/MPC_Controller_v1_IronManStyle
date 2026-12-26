"""HF-W1 supplemental stock-coverage pair and readback."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess

from .__main__ import _write, run_trace
from .cases import CAMPAIGN
from .check_evidence import _compare, check_trace, read, REFINEMENT_LIMITS, require
from .plant import MODE_B

ORIGINAL = "b722267abd2175932e1f269143700c2444b8789e"
FIXTURE = "straight_stock_limit"
PAIR = (("b_stock_limit", 1_000_000), ("b_stock_limit_half", 500_000))


def audit(folder):
    ledger = [json.loads(line) for line in (folder / "ledger.jsonl").read_text().splitlines()]
    require([row["trace"] for row in ledger if row["event"] == "consumed"] ==
            [name for name, _ in PAIR], "stock supplement trace count")
    stats = defaultdict(float)
    traces = []
    gaps = []
    for name, _ in PAIR:
        rows = read(folder / f"{name}.jsonl.gz")
        require(rows[0]["mode"] == MODE_B and rows[0]["scenario"] == FIXTURE, "stock fixture identity")
        accepted = check_trace(rows, stats)
        traces.append(accepted)
        for row in accepted.values():
            if row["command"][1] != -3:
                continue
            for substep in row["substeps"]:
                require(substep["esc_saturated"] and abs(substep["drive_torque_nm"] + 0.4) <= 1e-12,
                        "stock braking torque cap")
                for stage in substep["stages"]:
                    require(abs(stage["body_fx"] + 8.0) <= 1e-10, "stock realized body force")
                    gaps.append(stage["body_fx"] - row["requested_body_force_n"])
    require(gaps and all(abs(gap - 2.5) <= 1e-10 for gap in gaps), "straight stock force gap")
    refinement = _compare(*traces, (1,) * 6)
    require(all(v <= limit for v, limit in zip(refinement, REFINEMENT_LIMITS, strict=True)),
            "stock supplement refinement")
    return dict(stats, traces=len(PAIR), total_traces=len(CAMPAIGN) + len(PAIR),
                original_revision=ledger[0]["original_revision"], revision=ledger[0]["revision"],
                braking_force_gap_n=[min(gaps), max(gaps)], refinement=refinement)


def supplement(original, output):
    previous = [json.loads(line) for line in (original / "ledger.jsonl").read_text().splitlines()]
    require(previous[0]["revision"] == ORIGINAL and
            [row["trace"] for row in previous if row["event"] == "outcome"] ==
            [item[0] for item in CAMPAIGN] and len(CAMPAIGN) + len(PAIR) <= 20,
            "original HF-W1 trace identity or budget")
    output.mkdir()
    with (output / "ledger.jsonl").open("x") as stream:
        _write(stream, "stock_supplement", original_revision=ORIGINAL,
               revision=subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                cwd=Path(__file__).parent, text=True).strip())
        for identity, substep_ns in PAIR:
            _write(stream, "consumed", trace=identity, max_step_ns=substep_ns)
            status = run_trace(output / f"{identity}.jsonl.gz", MODE_B, FIXTURE, substep_ns)
            _write(stream, "outcome", trace=identity, status=status)
            require(status == "ok", "stock supplement trace stopped")
    return audit(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--original", type=Path, help="Execute the prospective pair against the original ledger")
    args = parser.parse_args()
    summary = supplement(args.original, args.output) if args.original else audit(args.output)
    print(json.dumps(summary, indent=2, allow_nan=False))
