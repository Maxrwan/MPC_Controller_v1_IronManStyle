"""Bounded A1-CT identities, source checks and structured diagnostic records."""

import hashlib
import json
import os
import shutil
import traceback
from pathlib import Path

from experiments.a1_ext.authority import ROOT, git
from experiments.a1_ext.authority import verify as verify_accepted

ACCEPTED = "c4976f8b94eb28d651d95522d8dc8afdb42a6097"
DOC = ROOT / "docs/computation/a1_ct"
OUT = ROOT / "results/computational_a1_ct"
NOMINAL = ("A10", "B10", "C10", "C-JIT10", "A5", "C-JIT5", "B5", "C5")
LIMITS = dict(
    per_worker_s=900,
    total_s=5400,
    compile_s=300,
    dispatch_bytes=4 * 2**30,
    floor_bytes=2**30,
    output_bytes=2**30,
    attempts=10,
)
RESERVE_S = 480
DURATION = 40.0
DELAY = 0.060
TRACKER = 0.010
APPLY = 0.005
HISTORICAL_PROGRESS = 23.117573633192276
CONTINUITY_LIMITS = (0.5, 0.5, 1.0, 0.20, 0.75, 0.15)


class Blocked(RuntimeError):
    def __init__(self, record):
        self.record = record
        super().__init__(json.dumps(record, default=str))


def diagnostic(
    check_id,
    module,
    condition,
    expected,
    actual,
    *,
    case,
    unit=None,
    time=None,
    packet=None,
    operation,
    disposition="blocked",
    remedy=None,
    error=None,
):
    return dict(
        id=check_id,
        module=module,
        condition=condition,
        expected=expected,
        actual=actual,
        units=unit,
        experiment=case,
        configuration=case.removesuffix("-D"),
        simulated_time_s=time,
        packet_id=packet,
        operation=operation,
        disposition=disposition,
        original_exception=None if error is None else repr(error),
        traceback=None if error is None else "".join(traceback.format_exception(error)),
        suggested_corrective_action=remedy,
    )


def require(beyond, check_id, module, condition, expected, actual, **context):
    if not beyond:
        raise Blocked(diagnostic(check_id, module, condition, expected, actual, **context))


def source_check():
    result = verify_accepted()
    changed = git("diff", "--name-only", ACCEPTED, "HEAD").splitlines()
    allowed = (
        "docs/computation/a1_ct/",
        "experiments/a1_ct/",
        "tests/unit/test_a1_ct.py",
        "docs/CODEX_HANDOFF.md",
        "docs/DECISIONS.md",
    )
    illegal = [name for name in changed if not name.startswith(allowed)]
    require(
        not illegal,
        "CT-SOURCE-01",
        "source gate",
        "accepted files outside the A1-CT scope",
        [],
        illegal,
        case="campaign",
        operation="dispatch",
    )
    require(
        not git("status", "--porcelain", "--untracked-files=normal"),
        "CT-SOURCE-02",
        "source gate",
        "checkout status",
        "clean pinned revision",
        git("status", "--porcelain", "--untracked-files=normal"),
        case="campaign",
        operation="dispatch",
    )
    return result


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def disk():
    return shutil.disk_usage(OUT.parent if OUT.parent.exists() else ROOT).free


def worker_claim(folder):
    claim = json.loads((folder / "claim.json").read_bytes())
    require(
        str(os.getppid()) == os.environ.get("APEX_A1_CT_OWNER"),
        "CT-OWNER-01",
        "worker",
        "bounded parent's PID",
        os.getppid(),
        os.environ.get("APEX_A1_CT_OWNER"),
        case=folder.name,
        operation="run worker",
    )
    pinned = source_check()
    require(
        claim["revision"] == pinned["revision"] and claim["case"] == folder.name,
        "CT-CLAIM-01",
        "worker",
        "exact source and case identity",
        [pinned["revision"], folder.name],
        [claim["revision"], claim["case"]],
        case=folder.name,
        operation="run worker",
    )
    return claim
