"""Source gates and non-resettable A1-EXT subledger; no numerical imports."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/computation/a1_ext"
OUTPUT = ROOT / "results/computational_a1_ext"
BASE = "ddba668076656de56d70a39b80121091a47697ab"
RECORDING_DELTA = "experiments/a1_pi/benchmark.py"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    from physics_refinement_v2.evidence import atomic_json

    atomic_json(path, value)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def plan():
    return json.loads((DOC / "PLAN.json").read_text())


def build_manifest():
    paths = [
        *ROOT.glob("experiments/a1_ext/*.py"),
        ROOT / "experiments/a1_pi/benchmark.py",
        ROOT / "tests/unit/test_a1_ext.py",
        ROOT / "tests/unit/test_a1_final.py",
        ROOT / "tests/unit/test_a1_jit_recovery.py",
        ROOT / "tools/a1_ext.sh",
        *[
            DOC / n
            for n in (
                "PLAN.json",
                "MATH.md",
                "AUDIT.md",
                "RESEARCH_BACKLOG.md",
                "PRIMARY_AUTHORIZATION.md",
            )
        ],
    ]
    paths += [DOC / "final_readiness" / n for n in ("CHECK_PLAN.json", "RESOURCE_DISPOSITION.md")]
    paths.append(DOC / "JIT_RECOVERY_PLAN.md")
    files = {str(p.relative_to(ROOT)): digest(p) for p in sorted(paths)}
    payload = dict(
        schema="apex.a1-ext.source/1",
        accepted_parent=BASE,
        files=files,
        historical_pi_manifest_sha256=digest(ROOT / "docs/computation/a1_pi/source_manifest.json"),
        frozen_manifest_sha256=digest(
            ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
        ),
        authorized_existing_source_delta=RECORDING_DELTA,
    )
    write(DOC / "source_manifest.json", payload)
    return payload


def verify():
    m = json.loads((DOC / "source_manifest.json").read_text())
    freeze = ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
    pi = ROOT / "docs/computation/a1_pi/source_manifest.json"
    if (
        digest(freeze) != m["frozen_manifest_sha256"]
        or digest(pi) != m["historical_pi_manifest_sha256"]
    ):
        raise PermissionError("Historical manifests changed")
    frozen = json.loads(freeze.read_text())["execution_source_sha256"]
    previous = json.loads(pi.read_text())["files"]
    original = json.loads(
        (ROOT / "docs/computation/a1/campaign_20261208/readiness/receipt.json").read_text()
    )["execution_source_sha256"]
    if len(frozen) != 467 or len(previous) != 29 or len(original) != 8:
        raise PermissionError("Incomplete accepted binding sets")
    for source, hashes in [
        ("science", frozen),
        ("A1", original),
        ("Pi", previous),
        ("EXT", m["files"]),
    ]:
        for name, expected in hashes.items():
            if source == "Pi" and name == RECORDING_DELTA:
                continue
            if digest(ROOT / name) != expected:
                raise PermissionError(source + " source changed: " + name)
    if git("branch", "--show-current") != "codex/lightweight-handoff-prediction":
        raise PermissionError("Unexpected branch")
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], cwd=ROOT, check=True)
    for tag, sha in {
        "physics-refinement-v2": "6cda06648c240cd869eb7c0a7c09501713c75110",
        "performance-synthetic-v1": "76d9eaa65af02efb0263916adc75d5247a0e778f",
    }.items():
        if git("rev-parse", tag) != sha:
            raise PermissionError("Protected reference changed")
    return dict(
        scientific=467,
        original_a1=8,
        previous_pi_unchanged=28,
        authorized_recorder_delta=RECORDING_DELTA,
        ext=len(m["files"]),
        manifest_sha256=digest(DOC / "source_manifest.json"),
        revision=git("rev-parse", "HEAD"),
    )


def bytes_used():
    return sum(p.stat().st_size for p in OUTPUT.rglob("*") if p.is_file())


def load_ledger():
    path = OUTPUT / "ledger.json"
    if not path.exists():
        raise PermissionError("An initialized inherited resource ledger is required")
    return json.loads(path.read_text())


def check_budget(ledger, *, case_reserve=0.0, shared_reserve=0.0):
    r = plan()["resources"]
    case = sum(v["wall_s"] for v in ledger["cases"])
    shared = sum(v["wall_s"] for v in ledger["noncase"]) + sum(
        v.get("export_wall_s", 0.0) for v in ledger["cases"]
    )
    if (
        case + case_reserve > r["ext_max_case_wall_s"]
        or shared + shared_reserve > r["ext_nonnumerical_analysis_software_export_wall_s"]
    ):
        raise PermissionError("A1-EXT suballocation exhausted; Primary authorization required")
    if case + shared + case_reserve + shared_reserve > r["ext_total_wall_s"]:
        raise PermissionError("A1-EXT total allowance exhausted")
    if (
        r["inherited_total_used_s"] + case + shared + case_reserve + shared_reserve
        > r["inherited_total_limit_s"]
    ):
        raise PermissionError("Inherited A1 total exhausted")
    if r["inherited_shared_used_s"] + shared + shared_reserve > r["inherited_shared_limit_s"]:
        raise PermissionError("Inherited shared A1 allowance exhausted")
    if (
        bytes_used() > r["ext_raw_output_bytes"]
        or shutil.disk_usage(ROOT).free < r["minimum_free_bytes"]
    ):
        raise OSError("A1-EXT output or free-disk bound")
    # Source/archive/Git allowance is reserved separately, not reclaimed from history.
    if 2676460309 + r["ext_output_bytes"] > 3 * 2**30:
        raise OSError("Inherited aggregate cap")
    return dict(
        case_s=case,
        shared_s=shared,
        total_s=case + shared,
        remaining_shared_s=r["ext_nonnumerical_analysis_software_export_wall_s"] - shared,
        raw_bytes=bytes_used(),
        free_bytes=shutil.disk_usage(ROOT).free,
    )


def save_ledger(value):
    value["current"] = check_budget(value)
    write(OUTPUT / "ledger.json", value)


def owner_guard():
    if os.environ.get("APEX_A1_EXT_OWNER") != str(os.getppid()):
        raise PermissionError("Use the bounded parent launcher")


if __name__ == "__main__":
    print(json.dumps(build_manifest(), indent=2))
