"""W2 focused WORK checks; NMPC construction and all simulated vehicle execution denied."""

import contextlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from experiments.sirl.execution import producer_hashes  # noqa: E402
from experiments.sirl.source import bootstrap, export, sha  # noqa: E402


def main(selection=None):
    output = ROOT / "results/sirl_w2"
    output.mkdir(exist_ok=True)
    export(ROOT, output / "runtime")
    guard, native = bootstrap(output / "runtime")
    import casadi as ca
    import pytest

    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.simulation.asynchronous import AsyncRunner

    def deny(*args, **kwargs):
        raise AssertionError("W2 WORK forbids NMPC construction and controller-in-loop execution")

    ca.nlpsol = deny
    DynamicBicycle.step = deny
    AsyncRunner.run = deny
    budget = ROOT / "results/sirl_w1_execution_budget.json"
    before_budget = sha(budget)
    protected = {
        str(p.relative_to(ROOT)): sha(p)
        for d in ("sirl_w1", "sirl_w1_a", "sirl_w1_b")
        for p in (ROOT / "docs" / d).rglob("*")
        if p.is_file()
    }
    attempts = output / "software_attempts"
    attempts.mkdir(exist_ok=True)
    attempt = attempts / str(len(list(attempts.iterdir())) + 1)
    attempt.mkdir()
    selection = selection or [
        "experiments/sirl/tests/test_velocity_math.py",
        "experiments/sirl/tests/test_velocity_reference.py",
        "experiments/sirl/tests/test_velocity_signal.py",
        "experiments/sirl/tests/test_velocity_prepare.py",
        "experiments/sirl/tests/test_math.py",
        "experiments/sirl/tests/test_contracts.py",
        "experiments/sirl/tests/test_metrics.py",
        "experiments/sirl/tests/test_offline.py",
    ]
    with (
        (attempt / "pytest.log").open("x") as log,
        contextlib.redirect_stdout(log),
        contextlib.redirect_stderr(log),
    ):
        result = pytest.main(["-q", *selection, "--durations=8"])
    assert before_budget == sha(budget), "W1 numerical budget changed"
    assert all(sha(ROOT / p) == digest for p, digest in protected.items()), (
        "Historical evidence changed"
    )
    record = dict(
        status="PASS" if result == 0 else "FAIL",
        selection=selection,
        nmpc_construction="denied",
        physical_stepping="denied",
        simulation_execution="denied",
        new_controller_trials=0,
        budget_sha256=before_budget,
        prior_evidence_sha256=protected,
        producer_sha256=producer_hashes(),
        source_runtime=guard.audit(),
        native_control=native,
    )
    (attempt / "gate.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(dict(status=record["status"], log=str(attempt / "pytest.log"))))
    return result


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] or None))
