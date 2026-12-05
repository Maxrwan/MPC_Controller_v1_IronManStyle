"""Optimizer-denied mathematical/contract gate, before any numerical dispatch."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.sirl.execution import producer_hashes  # noqa: E402
from experiments.sirl.history import write  # noqa: E402
from experiments.sirl.source import bootstrap, sha  # noqa: E402


def main(output, gate_path, amendment=False, offline=False):
    output = Path(output).resolve()
    guard, native = bootstrap(output / "runtime")
    import casadi as ca
    import pytest

    def deny(*args, **kwargs):
        raise AssertionError("Stage A forbids NMPC/optimizer construction")

    ca.nlpsol = deny
    selection = [
        "experiments/sirl/tests",
        "tests/unit/test_planning_reference.py",
        "tests/unit/test_async_chronology.py",
        "tests/unit/test_latency.py",
        "tests/unit/test_diagnostic_timing.py",
    ]
    inherited = None
    if amendment or offline:
        from experiments.sirl.amendment import inherited_contracts

        inherited = inherited_contracts()
        selection = [
            "experiments/sirl/tests/test_amendment.py",
            "experiments/sirl/tests/test_metrics.py",
        ]
        if offline:
            selection.append("experiments/sirl/tests/test_offline.py")
    status = pytest.main(
        [
            "-q",
            *[str(ROOT / p) for p in selection],
            "--durations=8",
            "-k",
            "not test_offline_generator_reproduces_committed_fixture",
        ]
    )
    gate = dict(
        schema="apex-sirl-stage-a/1",
        passed=status == 0,
        optimizer_construction="denied",
        selection=selection,
        native_control=native,
        producer_sha256=producer_hashes(),
        runtime_manifest_sha256=sha(output / "runtime/source.json"),
        loaded_source=guard.audit(),
        inherited_prerequisites=inherited,
    )
    write(gate_path, gate)
    return status


if __name__ == "__main__":
    raise SystemExit(
        main(
            sys.argv[1],
            sys.argv[2],
            "--amendment-w1-a" in sys.argv[3:],
            "--amendment-w1-b" in sys.argv[3:],
        )
    )
