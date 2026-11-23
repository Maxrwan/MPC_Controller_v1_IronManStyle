"""Dispatch this assignment's fixed one-use offline case after independent review."""

import argparse
import json
import runpy
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "results/sim_ready_v1/closure_offline_2s"


def execute(bundle_path, manifest_sha, review, review_sha, packaged):
    docker = runpy.run_path(str(ROOT / "scripts/sim_ready/docker.py"))
    gate = runpy.run_path(str(ROOT / "scripts/sim_ready/closure_gate.py"))
    bundle = docker["inspect_bundle"](bundle_path, manifest_sha)
    docker["image_admission"]()
    started = time.monotonic()
    claim = gate["claim_once"](LEDGER, bundle, review, review_sha, packaged)
    name = "apex-control-offline-" + uuid4().hex[:12]
    worker = [
        "scripts/sim_ready/offline_launch.py",
        "--revision",
        bundle["source_revision"],
        "--source-manifest-sha",
        bundle["source_manifest_sha256"],
    ]
    command = docker["docker_command"](bundle_path, LEDGER, bundle, name=name, worker=worker)
    deployment = docker["run_container"](command, LEDGER, name=name, started=started)
    result_file = LEDGER / "output/worker_result.jsonl"
    result = (
        json.loads(result_file.read_text().splitlines()[-1])
        if result_file.exists()
        else {
            "status": "FAIL" if (LEDGER / "output/numerical_start.jsonl").exists() else "BLOCKED",
            "termination_reason": "WORKER_RESULT_MISSING",
        }
    )
    if not deployment["complete"]:
        if result["status"] != "BLOCKED":
            result["status"] = "FAIL"
        result["deployment_failure"] = deployment
    if result["status"] == "PASS":
        try:
            checks = runpy.run_path(str(ROOT / "scripts/sim_ready/offline_audit.py"))
            audit = checks["audit"](LEDGER, claim)
            (LEDGER / "post_exit_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
        except Exception as error:
            result["status"], result["integrity_failure"] = "FAIL", str(error)
    if time.monotonic() - started > 180:
        result["status"], result["finalization_failure"] = "FAIL", "FINALIZATION_WALL_LIMIT"
    result.update(attempt_key=claim["attempt_key"], claim_consumed=True, retry_allowed=False)
    (LEDGER / "final_result.json").write_text(json.dumps(result, indent=2) + "\n")
    final_index = {
        str(p.relative_to(LEDGER)): gate["sha"](p) for p in sorted(LEDGER.rglob("*")) if p.is_file()
    }
    (LEDGER / "final_index.json").write_text(json.dumps(final_index, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha", required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--review-sha", required=True)
    parser.add_argument("--packaged-verification", type=Path, required=True)
    args = parser.parse_args()
    result = execute(
        args.bundle, args.manifest_sha, args.review, args.review_sha, args.packaged_verification
    )
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
