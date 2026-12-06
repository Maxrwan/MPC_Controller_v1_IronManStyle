"""Formal identity/reconstruction/reuse audit; no numerical imports or execution."""

import ast
import hashlib
import io
import json
import platform
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
REVIEW = ROOT / "docs/physics_refinement_v2/final_review_20261206/continued_independent"
SCIENCE = "2d8697ed5ccb0decc8ec02979328808ae48e1c74"
DELIVERY = "6014c1b147c2b318fa23445df9d9bb49be8d775f"


def read(path):
    return json.loads(path.read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def identity(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def function(text, name):
    node = next(
        n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name
    )
    return ast.dump(node, include_attributes=False)


def main():
    review = read(REVIEW / "receipt.json")
    assert review["disposition"] == "PASS" and not review["blockers"]
    assert review["reviewed_delivery"] == DELIVERY
    assert review["reviewed_scientific_source"] == SCIENCE
    assert review["all_reviewer_subprocesses_exited"]
    for name, expected in review["artifact_sha256"].items():
        assert sha(REVIEW / name) == expected, name
    for name, expected in review["authorization_sha256"].items():
        assert sha(ROOT / name) == expected, name

    proposal_path = ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
    proposal = read(proposal_path)
    bindings = proposal["execution_source_sha256"]
    assert proposal["source_revision"] == SCIENCE and len(bindings) == 467
    assert not proposal["scientific_freeze_applied"]
    subprocess.run(
        [
            "git",
            "diff",
            "--exit-code",
            SCIENCE,
            DELIVERY,
            "--",
            "src",
            "scripts",
            "configs",
            "tests",
            "pyproject.toml",
            "uv.lock",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    exported = subprocess.check_output(
        ["git", "archive", "--format=tar", SCIENCE, "--", *sorted(bindings)], cwd=ROOT
    )
    syntax_count = 0
    reconstructed = {}
    with tarfile.open(fileobj=io.BytesIO(exported)) as archive:
        members = [m for m in archive if m.isfile()]
        assert len(members) == len(bindings)
        for member in members:
            data = archive.extractfile(member).read()
            assert digest(data) == bindings[member.name] == sha(ROOT / member.name)
            if member.name.endswith(".py"):
                compile(data, member.name, "exec")  # Syntax only; never execute the compiled code.
                syntax_count += 1
            reconstructed[member.name] = dict(bytes=len(data), sha256=digest(data))

    support = HERE / "support"
    prepared = read(support / "reuse_preparation.json")
    old_env = read(support / "retained_numerical_environment.json")
    actual_versions = {
        k: metadata.version({"yaml": "PyYAML"}.get(k, k)) for k in old_env["versions"]
    }
    assert actual_versions == old_env["versions"]
    assert sys.version == old_env["python"] and platform.platform() == old_env["platform"]
    assert all(
        sha(Path(path)) == expected for path, expected in old_env["loaded_libraries"].items()
    )
    for group in prepared["reuse_groups"].values():
        for name, expected in group["static_import_closure_and_declared_configuration"].items():
            assert sha(ROOT / name) == expected, name
    assert prepared["reuse_groups"]["math_reference_from_d0bfe9b"]["unchanged"]
    assert prepared["reuse_groups"]["scheduler_from_94d339a"]["unchanged"]
    callable_checks = {}
    for path, name in [
        ("scripts/physics_refinement_v2/worker.py", "load"),
        ("scripts/physics_refinement_v2/execution_plan.py", "load_plan"),
    ]:
        old = subprocess.check_output(
            ["git", "show", "94d339ab277e32355bb88546f683a64813c71f6a:" + path],
            cwd=ROOT,
            text=True,
        )
        assert function(old, name) == function((ROOT / path).read_text(), name)
        callable_checks[path + "::" + name] = "AST_IDENTICAL; unchanged called behavior"

    gamma = ROOT / "docs/physics_refinement_v2/gamma2_20261205"
    thirty = read(gamma / "final_focused_manifest.json")
    prefix = (support / "recovered_30_snapshot_gamma2_tests.py").read_bytes()
    assert digest(prefix) == thirty["source_sha256"]["tests/unit/test_physics_v2_gamma2.py"]
    assert (ROOT / "tests/unit/test_physics_v2_gamma2.py").read_bytes().startswith(prefix)
    for path, expected in thirty["source_sha256"].items():
        if path not in (
            "scripts/physics_refinement_v2/gamma2.py",
            "tests/unit/test_physics_v2_gamma2.py",
        ):
            assert sha(ROOT / path) == expected
    eleven = read(gamma / "observer_correction_manifest.json")
    assert all(sha(ROOT / path) == expected for path, expected in eleven["source_sha256"].items())
    assert "30 passed" in (gamma / "final_focused.log").read_text()
    assert "11 passed" in (gamma / "observer_correction_checks.log").read_text()
    reproduced = read(support / "94d339a_test-reproduction-receipt.json")
    for name in ["focused-tests.log", "gui-test.log", "source.json", "identity-audit.json"]:
        assert sha(support / ("94d339a_" + name)) == reproduced["file_sha256"][name]
    assert "203 passed" in (support / "d0bfe9b_203_tests.log").read_text()

    old_helper = subprocess.check_output(
        [
            "git",
            "show",
            "94d339ab277e32355bb88546f683a64813c71f6a:scripts/task007c_resume/physics.py",
        ],
        cwd=ROOT,
        text=True,
    )
    expected_helper = old_helper.replace(
        "actual = states[list(STATE_NAMES)].to_numpy()",
        "actual = states[list(STATE_NAMES)].to_numpy(copy=True)",
    )
    assert expected_helper == (ROOT / "scripts/task007c_resume/physics.py").read_text()
    recovery = ROOT / "docs/physics_refinement_v2/recovery_20261205/independent"
    assert read(recovery / "receipt.json")["disposition"] == "PASS"
    assert read(recovery / "tabular_probe.json")["classification"]
    fidelity = read(support / "retained_integration_fidelity.json")
    assert fidelity["pass_gate"] and fidelity["samples"] == 32
    assert fidelity["max_scaled"] <= 1.0

    conservative = read(
        ROOT / "configs/physics_refinement_v2/conservative_execution_authorization.json"
    )
    cache_binding = conservative["cache"]
    assert sha(ROOT / cache_binding["archive"]) == cache_binding["archive_sha256"]
    with tarfile.open(ROOT / cache_binding["archive"]) as archive:
        cached = archive.extractfile(cache_binding["archive_member"]).read()
    assert digest(cached) == cache_binding["file_sha256"]
    payload = json.loads(cached)
    assert payload["sha256"] == cache_binding["payload_sha256"]
    assert identity({k: v for k, v in payload.items() if k != "sha256"}) == payload["sha256"]
    for path, expected in payload["binding"]["model"]["sha256"].items():
        assert sha(ROOT / "src/apex" / path) == expected, path
    registry = read(ROOT / "configs/vehicles/physics_refinement_v2.json")
    vehicle = {k: v["value"] for k, v in registry["parameters"].items()}
    vehicle["name"] = registry["name"]
    assert identity(vehicle) == payload["binding"]["vehicle"]
    assert identity(registry["tire"]) == payload["binding"]["tire"]
    assert not registry["assumptions"]["measured"]
    assert vehicle["vehicle_width"] is None and vehicle["vehicle_length"] is None

    gamma_record = read(gamma / "validation_record.json")
    assert sha(ROOT / gamma_record["archive"]["path"]) == gamma_record["archive"]["sha256"]
    assert all(
        sha(ROOT / item["path"]) == item["sha256"] for item in gamma_record["output_inventory"]
    )
    assert (
        read(ROOT / "results/physics_refinement_v2/gamma2_20261205/CACHE/assessment.json")[
            "pass_gate"
        ]
        is False
    )
    assert not (ROOT / "results/physics_refinement_v2/gamma2_20261205/P4").exists()
    assert not (ROOT / "results/physics_refinement_v2/MEASURED_ACTIVE").exists()
    aggregate = sum(
        p.stat().st_size for p in (ROOT / "results/physics_refinement_v2").rglob("*") if p.is_file()
    )
    assert aggregate < 2**30 and shutil.disk_usage(ROOT).free >= 2**30
    assert not any(name in sys.modules for name in ["numpy", "scipy", "pandas", "casadi"])

    result = dict(
        stage="FORMAL_VERIFICATION",
        disposition="PASS",
        status="VERIFIED_AWAITING_ACCEPTANCE",
        completed_at_utc=datetime.now(timezone.utc).isoformat(),
        reviewed_delivery=DELIVERY,
        verified_scientific_source=SCIENCE,
        independent_review_receipt_sha256=sha(REVIEW / "receipt.json"),
        source_manifest_sha256=sha(proposal_path),
        reconstructed_source_members=reconstructed,
        reconstruction=dict(
            method="git archive exact scientific source and all467bound paths",
            tar_sha256=digest(exported),
            bytes=len(exported),
            syntax_checked_python_files=syntax_count,
        ),
        callable_applicability=callable_checks,
        numerical_environment=dict(
            python=sys.version,
            platform=platform.platform(),
            versions=actual_versions,
            archived_native_libraries_rehashed=len(old_env["loaded_libraries"]),
        ),
        cache=dict(
            file_sha256=digest(cached),
            payload_sha256=payload["sha256"],
            source_binding_unchanged=True,
        ),
        resource=dict(
            aggregate_results_bytes=aggregate,
            approved_ceiling_bytes=2**30,
            free_disk_bytes=shutil.disk_usage(ROOT).free,
        ),
        evidence_policy=(
            "Reuse individually applicable retained checks and complete independent data audit; "
            "counts overlap"
        ),
        blanket_250_or_30_reuse_claim=False,
        new_pytest_runs=0,
        new_scientific_experiments=0,
        numerical_imports=False,
        scientific_source_changes=False,
        scientific_acceptance=False,
        freeze_applied=False,
        promotion_applied=False,
        A1_started=False,
    )
    (HERE / "verification_record.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {k: v for k, v in result.items() if k != "reconstructed_source_members"}, indent=2
        )
    )


if __name__ == "__main__":
    main()
