"""Fresh isolated software WORK checks. No numerical racing dispatch or ledger mutation."""

import argparse
import contextlib
import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.sirl.history import write  # noqa: E402
from experiments.sirl.source import sha  # noqa: E402

PINS = {
    "legacy": "48adbdf64d492592d15e23c917aca71fa58aa8a5",
    "v2": "2d8697ed5ccb0decc8ec02979328808ae48e1c74",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pin", choices=PINS, default="legacy")
    parser.add_argument("selection", nargs="*")
    args = parser.parse_args()
    output = ROOT / "results/sirl_w2_b1"
    output.mkdir(exist_ok=True)
    runtime = output / ("runtime_" + args.pin)
    retained_legacy = ROOT / "results/sirl_w2_a/runtime"
    if args.pin == "legacy" and retained_legacy.exists():
        runtime = retained_legacy
    revision = PINS[args.pin]
    if not runtime.exists():
        archive = subprocess.check_output(
            [
                "git",
                "archive",
                revision,
                "src",
                "scripts/threading_study/config.py",
                "configs/vehicles",
                "configs/planning/task007b/gamma_1p000",
                "configs/planning/synthetic_grand_prix_v1",
            ],
            cwd=ROOT,
        )
        runtime.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
            stream.extractall(runtime, filter="data")
        hashes = {str(p.relative_to(runtime)): sha(p) for p in runtime.rglob("*") if p.is_file()}
        write(runtime / "source.json", dict(revision=revision, hashes=hashes))
    authority = json.loads((runtime / "source.json").read_text())
    assert authority["revision"] == revision
    assert all(sha(runtime / n) == h for n, h in authority["hashes"].items())
    common = Path(
        subprocess.check_output(
            ["git", "rev-parse", "--git-common-dir"], cwd=ROOT, text=True
        ).strip()
    ).resolve()
    ledgers = {
        str(p): sha(p)
        for p in (common.parent / "results").glob("sirl_*")
        if p.is_file() and any(n in p.name for n in ["budget", "allocation", "preparation_costs"])
    }
    protected = {
        str(p.relative_to(ROOT)): sha(p)
        for name in ["sirl_w1", "sirl_w1_a", "sirl_w1_b", "sirl_w2", "sirl_w2_a", "sirl_w2_b0"]
        for p in (ROOT / "docs" / name).rglob("*")
        if p.is_file()
    }
    before = {str(p.relative_to(ROOT)): sha(p) for p in (ROOT / "experiments/sirl").rglob("*.py")}
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(runtime / "src"), str(runtime / "scripts")]
    os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
    os.environ["SIRL_TEST_PIN"] = args.pin
    os.environ["SIRL_TEST_RUNTIME"] = str(runtime)
    from threading_study.config import configure_accelerate

    native = configure_accelerate(1)
    import casadi as ca
    import pytest

    from apex.control.mpc.controller import MPCController
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.simulation.asynchronous import AsyncRunner

    def deny(*a, **k):
        raise AssertionError("B1 software stage forbids NMPC and controller-in-loop execution")

    ca.nlpsol = deny
    MPCController.compute_control = deny
    DynamicBicycle.step = deny
    AsyncRunner.run = deny
    if args.pin == "v2":
        import apex.physics_v2.reference as v2ref
        from apex.physics_v2.plant import DynamicBicycleV2

        v2ref.preprocess = deny
        v2ref.defects = deny
        DynamicBicycleV2.step = deny
    attempts = output / "software_attempts"
    attempts.mkdir(exist_ok=True)
    attempt = attempts / str(len(list(attempts.iterdir())) + 1)
    attempt.mkdir()
    selection = args.selection or (
        ["experiments/sirl/tests/test_acceleration_reference.py"]
        if args.pin == "v2"
        else [
            "experiments/sirl/tests/test_acceleration_math.py",
            "experiments/sirl/tests/test_acceleration_reference.py",
            "experiments/sirl/tests/test_acceleration_session.py",
            "experiments/sirl/tests/test_acceleration_runner.py",
            "experiments/sirl/tests/test_math.py",
            "experiments/sirl/tests/test_velocity_math.py",
            "experiments/sirl/tests/test_velocity_signal.py",
        ]
    )
    with (
        (attempt / "pytest.log").open("x") as log,
        contextlib.redirect_stdout(log),
        contextlib.redirect_stderr(log),
    ):
        result = pytest.main(["-q", *selection, "--durations=8"])
    loaded = {}
    for name, module in list(sys.modules.items()):
        if name.split(".")[0] in ("apex", "threading_study") and getattr(module, "__file__", None):
            p = Path(module.__file__).resolve()
            assert p.is_relative_to(runtime)
            relative = str(p.relative_to(runtime))
            assert sha(p) == authority["hashes"][relative]
            loaded[name] = relative
    assert all(sha(runtime / n) == h for n, h in authority["hashes"].items())
    assert all(sha(Path(n)) == h for n, h in ledgers.items())
    assert all(sha(ROOT / n) == h for n, h in protected.items())
    assert before == {
        str(p.relative_to(ROOT)): sha(p) for p in (ROOT / "experiments/sirl").rglob("*.py")
    }
    record = dict(
        passed=result == 0,
        pin=args.pin,
        controller_revision=revision,
        selection=selection,
        producer_sha256=before,
        ledger_sha256=ledgers,
        historical_evidence_sha256=protected,
        native=native,
        scientific_modules=loaded,
        nmpc_execution="denied",
        physical_stepping="denied",
        cache_generation="denied",
        new_controller_trials=0,
        new_numerical_budget_spending=0,
    )
    write(attempt / "gate.json", record)
    print(json.dumps(dict(passed=result == 0, pin=args.pin, log=str(attempt / "pytest.log"))))
    return result


if __name__ == "__main__":
    raise SystemExit(main())
