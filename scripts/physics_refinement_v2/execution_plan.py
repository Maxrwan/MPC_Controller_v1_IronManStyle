"""Prepared scientific plan and one pinned Primary conservative execution authorization."""

import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = "configs/physics_refinement_v2/corrective_execution_plan.json"
AUTHORIZATION = "configs/physics_refinement_v2/conservative_execution_authorization.json"


def load_plan(root=ROOT):
    root = Path(root)
    plan = json.loads((root / PLAN).read_text())
    if (
        plan["schema"] != "apex.physics-v2.corrective-execution-plan/1"
        or plan["execution_authorized"] is not False
    ):
        raise ValueError("This corrective preset is preparation-only")
    for name, digest in plan["preserved_sources_sha256"].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Prepared scientific source changed: " + name)
    initial = dict(plan["common_initial"])
    digest = initial.pop("id")
    if (
        hashlib.sha256(
            json.dumps(initial, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        != digest
    ):
        raise ValueError("Common physical initial-state identity changed")
    if initial["progress_m"] != 0 or initial["state"][4] != 0:
        raise ValueError("The preserved zero-progress launch must not change")
    if {case["id"] for case in plan["cases"]} != {"G5", "E5", "G10", "D5", "M5"}:
        raise ValueError("Unexpected corrective execution cases")
    if any(case["common_initial_id"] != digest for case in plan["cases"]):
        raise ValueError("Prepared cases do not share one physical initial state")
    return plan


def require_case_execution(root=ROOT, *, case_id=None, output=None, phase=None):
    """One fixed Primary authorization; all scientific implementation remains pinned."""
    denial = "Independent Engineering Review / Primary replacement-execution authorization"
    root = Path(root)
    try:
        plan = load_plan(root)
        authorization = json.loads((root / AUTHORIZATION).read_text())
        if (
            authorization["reviewed_revision"] != "94d339ab277e32355bb88546f683a64813c71f6a"
            or authorization["execution_authorized"] is not True
            or list(authorization["outputs"]) != ["G5", "E5", "G10", "D5", "M5"]
            or case_id not in authorization["outputs"]
            or output is None
            or phase not in ("supervisor", "worker")
        ):
            raise ValueError(
                "case or execution context is outside the approved conservative program"
            )
        expected = (root / authorization["outputs"][case_id]).resolve()
        if Path(output).resolve() != expected or not expected.is_relative_to(
            (root / "results/physics_refinement_v2").resolve()
        ):
            raise ValueError("output identity is outside the monitored, authorized results tree")
        for name, digest in authorization["source_sha256"].items():
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError("authorized source/configuration/review changed: " + name)
        cache = plan["enriched_cache"]
        if hashlib.sha256((root / cache["path"]).read_bytes()).hexdigest() != cache["file_sha256"]:
            raise ValueError("the admitted reference_final cache is unavailable or changed")
        preceding = list(authorization["outputs"])
        for predecessor in preceding[: preceding.index(case_id)]:
            folder = root / authorization["outputs"][predecessor]
            summary = json.loads((folder / "summary.json").read_text())
            completed = json.loads((folder / "completed.json").read_text())
            reconciled = json.loads((folder / "evidence_reconciliation.json").read_text())
            supervised = json.loads(folder.with_name(folder.name + ".supervisor.json").read_text())
            if not (
                summary["pass_gate"] is True
                and completed["summary"]["pass_gate"] is True
                and reconciled["passed"] is True
                and supervised["returncode"] == 0
                and supervised["reason"] == "worker_exit"
            ):
                raise ValueError("scientific predecessor did not pass: " + predecessor)
        if phase == "supervisor":
            if expected.exists() or any(
                expected.with_name(expected.name + suffix).exists()
                for suffix in (".worker.log", ".supervisor.json")
            ):
                raise ValueError("authorized case identity is already consumed; no retry")
        else:
            owner = str(os.getppid())
            guard = root / "results/physics_refinement_v2/MEASURED_ACTIVE"
            if (
                os.environ.get("APEX_PHYSICS_V2_GUARD_OWNER") != owner
                or guard.read_text() != f"owner_pid={owner}\n"
            ):
                raise ValueError("worker requires the original bounded supervisor and owned guard")
        return authorization
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise PermissionError(denial + " does not cover this invocation: " + str(error)) from error


def prepared_case(case_id, *, root=ROOT):
    for case in load_plan(root)["cases"]:
        if case["id"] == case_id:
            return case
    raise ValueError("An explicit prepared G5/E5/G10/D5/M5 identity is required")


def admitted_cache(source, parameters, tire, *, root=ROOT, selected_path=None):
    """Select the retained admitted cache explicitly, never regenerate it here."""
    from apex.physics_v2.reference import load_cache

    spec = load_plan(root)["enriched_cache"]
    path = Path(root) / spec["path"]
    if selected_path is not None and Path(selected_path).resolve() != path.resolve():
        raise ValueError("Cache selection differs from the identity-bound prepared cache")
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != spec["file_sha256"]:
        raise ValueError("Missing, stale or changed prepared enriched cache")
    reference = load_cache(path, source, parameters, tire)
    if (
        reference.payload["sha256"] != spec["payload_sha256"]
        or not reference.payload["mathematical_gate_pass"]
    ):
        raise ValueError("Prepared cache identity or mathematical prerequisite failed")
    return reference


def common_initial_state(source, parameters, *, root=ROOT):
    """Resolve from Planning only, independent of the chosen tracking reference."""
    import numpy as np

    from apex.physics_v2.reference import reference_state

    expected = np.array(load_plan(root)["common_initial"]["state"], dtype=float)
    actual, _ = reference_state(source, parameters, 0.0)
    if not np.array_equal(expected, actual):
        raise ValueError("Planning no longer reproduces the prepared common physical state")
    return expected.copy()


if __name__ == "__main__":
    print(json.dumps(load_plan(), indent=2))
