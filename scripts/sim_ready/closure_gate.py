"""Source-bound, one-use authority for this newly approved offline case only."""

import hashlib
import json
import os
from pathlib import Path
from uuid import uuid4

KEY = "primary-sim-ready-v1-final-closure-offline-2s-2026-11-23"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def claim_once(ledger, bundle, review_path, review_sha, packaged_path):
    review_path, packaged_path = Path(review_path), Path(packaged_path)
    review, packaged = json.loads(review_path.read_text()), json.loads(packaged_path.read_text())
    if sha(review_path) != review_sha or review.get("status") != "ENGINEERING_REVIEW_PASS":
        raise ValueError("Exact independent review PASS required")
    if (
        review.get("revision") != bundle["source_revision"]
        or packaged.get("source_revision") != bundle["source_revision"]
        or packaged.get("source_manifest_sha256") != bundle["source_manifest_sha256"]
        or packaged.get("status") != "PACKAGED_INTERFACE_PASS"
        or not packaged.get("complete")
    ):
        raise ValueError("Reviewed package verification identity mismatch")
    ledger = Path(ledger)
    ledger.mkdir(parents=True, exist_ok=False)  # Fixed host path; never reset or resume.
    record = {
        "schema": "apex.sim-ready.closure-claim/1",
        "attempt_key": KEY,
        "nonce": uuid4().hex,
        "source_revision": bundle["source_revision"],
        "source_manifest_sha256": bundle["source_manifest_sha256"],
        "image_id": bundle["image_id"],
        "review_sha256": review_sha,
        "packaged_verification_sha256": sha(packaged_path),
        "status": "CONSUMED_NO_RETRY",
        "authority": "Primary final closure section 5; independent NumPy plant only",
        "historical_or_external_allowance": False,
    }
    for source, name in [
        (review_path, "review.json"),
        (packaged_path, "packaged_verification.json"),
    ]:
        (ledger / name).write_bytes(source.read_bytes())
    with (ledger / "claim.json").open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    return record


def enter_worker(ledger, revision, manifest_sha):
    ledger = Path(ledger)
    record = json.loads((ledger / "claim.json").read_text())
    if (
        record.get("attempt_key") != KEY
        or record.get("status") != "CONSUMED_NO_RETRY"
        or record.get("source_revision") != revision
        or record.get("source_manifest_sha256") != manifest_sha
        or record.get("historical_or_external_allowance") is not False
    ):
        raise ValueError("Wrong or unapproved numerical claim")
    if sha(ledger / "review.json") != record["review_sha256"]:
        raise ValueError("Independent review changed")
    if sha(ledger / "packaged_verification.json") != record["packaged_verification_sha256"]:
        raise ValueError("Packaged prerequisite changed")
    with (ledger / "worker_started.json").open("x") as handle:
        json.dump({"pid": os.getpid(), "nonce": record["nonce"], "resume_allowed": False}, handle)
        handle.flush()
        os.fsync(handle.fileno())
    return record
