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


def check_stock_trace(path, max_step_ns, stats):
    rows = read(path)
    require(rows[0]["mode"] == MODE_B and rows[0]["scenario"] == FIXTURE and
            rows[0]["max_step_ns"] == max_step_ns, "stock fixture identity")
    accepted = check_trace(rows, stats)
    require(any(substep["duration_ns"] < max_step_ns
                for row in accepted.values() for substep in row["substeps"]), "missing off-grid remainder")
    gaps = []
    for row in accepted.values():
        if row["command"][1] != -3:
            continue
        for substep in row["substeps"]:
            require(substep["esc_saturated"] and abs(substep["drive_torque_nm"] + 0.4) <= 1e-12,
                    "stock braking torque cap")
            for stage in substep["stages"]:
                require(abs(stage["body_fx"] + 8.0) <= 1e-10 and stage["dvx"] < 0
                        and not any(stage["saturated"]), "stock realized force in unsaturated grip")
                gaps.append(stage["body_fx"] - row["requested_body_force_n"])
    require(gaps and all(abs(gap - 2.5) <= 1e-10 for gap in gaps), "straight stock force gap")
    return accepted, [min(gaps), max(gaps)]


def audit(folder):
    ledger = [json.loads(line) for line in (folder / "ledger.jsonl").read_text().splitlines()]
    require([(row["trace"], row["max_step_ns"]) for row in ledger if row["event"] == "consumed"] ==
            list(PAIR), "stock supplement trace identity")
    stats = defaultdict(int)
    (coarse, coarse_gap), (fine, fine_gap) = [
        check_stock_trace(folder / f"{name}.jsonl.gz", step, stats) for name, step in PAIR
    ]
    refinement = _compare(coarse, fine, (1,) * 6)
    require(all(v <= limit for v, limit in zip(refinement, REFINEMENT_LIMITS, strict=True)),
            "stock supplement refinement")
    return dict(stats, traces=len(PAIR), total_traces=len(CAMPAIGN) + len(PAIR),
                original_revision=ledger[0]["original_revision"], revision=ledger[0]["revision"],
                braking_force_gap_n=[min(coarse_gap + fine_gap), max(coarse_gap + fine_gap)], refinement=refinement)


def supplement(original, output):
    previous = [json.loads(line) for line in (original / "ledger.jsonl").read_text().splitlines()]
    require(previous[0]["revision"] == ORIGINAL and
            [row["trace"] for row in previous if row["event"] == "outcome" and row["status"] == row["expected"]] ==
            [item[0] for item in CAMPAIGN] and len(CAMPAIGN) + len(PAIR) <= 20,
            "original HF-W1 trace identity or budget")
    output.mkdir()
    with (output / "ledger.jsonl").open("x") as stream:
        _write(stream, "stock_supplement", original_revision=ORIGINAL,
               revision=subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                cwd=Path(__file__).parent, text=True).strip())
        for identity, substep_ns in PAIR:
            _write(stream, "consumed", trace=identity, max_step_ns=substep_ns)
            path = output / f"{identity}.jsonl.gz"
            status = run_trace(path, MODE_B, FIXTURE, substep_ns)
            _write(stream, "outcome", trace=identity, status=status)
            try:
                require(status == "ok", "stock supplement trace stopped")
                _, gap = check_stock_trace(path, substep_ns, defaultdict(int))
            except ValueError as error:
                _write(stream, "readback_failed", trace=identity, error=str(error))
                raise
            _write(stream, "readback_passed", trace=identity, braking_force_gap_n=gap)
    return audit(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--original", type=Path, help="Execute the prospective pair against the original ledger")
    args = parser.parse_args()
    summary = supplement(args.original, args.output) if args.original else audit(args.output)
    print(json.dumps(summary, indent=2, allow_nan=False))
