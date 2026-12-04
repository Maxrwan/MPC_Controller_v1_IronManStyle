"""Prepared cases and common state; this corrective revision authorizes no case."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = "configs/physics_refinement_v2/corrective_execution_plan.json"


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


def require_case_execution(root=ROOT):
    raise PermissionError(load_plan(root)["execution_gate"])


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
