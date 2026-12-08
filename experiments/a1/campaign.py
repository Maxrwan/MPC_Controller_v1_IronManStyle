"""Primary's six one-shot A1 cases; stdlib gate before numerical imports."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/computation/a1/campaign_20261208"
OUTPUT = ROOT / "results/computational_a1/numerical_20261208"
PROPOSAL = ROOT / "docs/computation/a1/execution_proposal.json"
SOURCES = [
    "experiments/__init__.py",
    "experiments/a1/__init__.py",
    "experiments/a1/predictors.py",
    "experiments/a1/campaign.py",
    "experiments/a1/runtime.py",
    "experiments/a1/analysis.py",
    "experiments/a1/metrics.py",
    "experiments/a1/supervision.py",
]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def plan():
    """Approved protocol/configuration remain their original reviewed bytes."""
    binding = json.loads((DOC / "binding.json").read_text())
    for path, expected in binding["approved_files"].items():
        if digest(ROOT / path) != expected:
            raise PermissionError("Approved A1 source/protocol/authority changed: " + path)
    frozen = json.loads(
        (ROOT / "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json").read_text()
    )["execution_source_sha256"]
    if len(frozen) != 467 or any(digest(ROOT / p) != h for p, h in frozen.items()):
        raise PermissionError("Accepted scientific bindings changed")
    value = json.loads(PROPOSAL.read_text())
    if [c["id"] for c in value["cases"]] != [
        "CE5-A",
        "CE5-B",
        "CE5-C",
        "G2G10-A",
        "G2G10-B",
        "G2G10-C",
    ]:
        raise PermissionError("Only the six approved cases are admitted")
    return value


def readiness():
    import importlib.metadata
    import platform

    p = plan()
    receipt = json.loads((DOC / "readiness/receipt.json").read_text())
    if digest(DOC / "binding.json") != receipt["execution_binding_sha256"]:
        raise PermissionError("Readiness execution configuration binding changed")
    if receipt["disposition"] != "PASS" or set(receipt["execution_source_sha256"]) != set(SOURCES):
        raise PermissionError("Independent readiness has not passed the complete executable")
    expected = receipt["environment_versions"]
    actual = {name: importlib.metadata.version(name) for name in expected if name != "python"}
    actual["python"] = platform.python_version()
    if actual != expected:
        raise PermissionError("Readiness dependency/Python versions changed")
    if any(digest(ROOT / f) != h for f, h in receipt["execution_source_sha256"].items()):
        raise PermissionError("Independent readiness execution bindings changed")
    revision = receipt["reviewed_revision"]
    if git(
        "diff",
        revision,
        "--",
        "src",
        "scripts",
        "configs",
        "experiments",
        "tests",
        "pyproject.toml",
        "uv.lock",
    ):
        raise PermissionError("Executable differs from the exact readiness revision")
    for path in SOURCES:
        blob = subprocess.check_output(["git", "show", revision + ":" + path], cwd=ROOT)
        if hashlib.sha256(blob).hexdigest() != receipt["execution_source_sha256"][path]:
            raise PermissionError("Readiness revision and source hashes disagree")
    return p, receipt


def bytes_used():
    return sum(p.stat().st_size for p in OUTPUT.rglob("*") if p.is_file())


def remaining(limit, used):
    value = limit - used
    if value <= 0:
        raise OSError("Authorized wall allocation exhausted; no dispatch")
    return value


def continuation_allowed(outcome):
    return outcome["reason"] == "supervisor_timeout" or (
        outcome["reason"] == "worker_exit" and outcome["returncode"] in (0, 2)
    )


def require_worker(case):
    p, receipt = readiness()
    owner = str(os.getppid())
    guard = ROOT / "results/computational_a1/MEASURED_ACTIVE"
    if os.environ.get("APEX_A1_OWNER") != owner or guard.read_text() != f"owner_pid={owner}\n":
        raise PermissionError("A1 worker lacks its bounded supervisor")
    claim = OUTPUT / (case + ".claim.json")
    if (
        not claim.exists()
        or json.loads(claim.read_text())["executable_revision"] != receipt["reviewed_revision"]
    ):
        raise PermissionError("A1 worker lacks an exact one-shot claim")
    return p


def run():
    from physics_refinement_v2.evidence import atomic_json
    from physics_refinement_v2.run import preflight
    from threading_study.config import environment

    from experiments.a1.supervision import supervise

    p, receipt = readiness()
    if OUTPUT.exists():
        raise PermissionError("Consumed A1 campaign identity; no retry")
    resource = p["resources"]
    checked = preflight(ROOT, aggregate_limit=3 * 2**30)
    if checked["free_bytes"] < resource["dispatch_free_reservation_bytes"]:
        raise OSError("A1 8GiB pre-dispatch reservation unavailable")
    OUTPUT.mkdir(parents=True)
    guard = ROOT / "results/computational_a1/MEASURED_ACTIVE"
    with guard.open("x") as stream:
        stream.write(f"owner_pid={os.getpid()}\n")
    start = monotonic()
    outcomes = {}
    case_analysis_wall = 0.0
    try:
        atomic_json(
            OUTPUT / "identity.json",
            dict(
                executable_revision=receipt["reviewed_revision"],
                delivery_revision=git("rev-parse", "HEAD"),
                readiness=receipt,
                binding_sha256=digest(DOC / "binding.json"),
                proposal_sha256=digest(PROPOSAL),
                resources=resource,
                initial_preflight=checked,
            ),
        )
        env = {
            **environment(1),
            "PYTHONPATH": os.pathsep.join(map(str, [ROOT, ROOT / "scripts", ROOT / "src"])),
            "APEX_A1_OWNER": str(os.getpid()),
            "MPLCONFIGDIR": str(OUTPUT / "cache/matplotlib"),
            "XDG_CACHE_HOME": str(OUTPUT / "cache/xdg"),
            "TMPDIR": str(OUTPUT / "temporary"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        (OUTPUT / "temporary").mkdir()
        for case in p["cases"]:
            remaining(
                1200, case_analysis_wall + 1.0
            )  # Cleanup/metadata reserve inside shared pool.
            name, point = case["id"], p["points"][case["point"]]
            baseline = case["point"] + "-A"
            if case["method"] != "A" and not outcomes.get(baseline, {}).get("pass_gate"):
                outcomes[name] = dict(disposition="NOT_RUN_BASELINE_FAILED", pass_gate=False)
                atomic_json(OUTPUT / (name + ".skipped.json"), outcomes[name])
                continue
            # Own guard is the sole exception: remove only during same-owner preflight,
            # restore before dispatch. No worker exists during this bounded interval.
            guard.unlink()
            try:
                checked = preflight(ROOT, aggregate_limit=3 * 2**30)
            finally:
                with guard.open("x") as stream:
                    stream.write(f"owner_pid={os.getpid()}\n")
            if (
                checked["free_bytes"] < resource["dispatch_free_reservation_bytes"]
                or bytes_used() >= resource["aggregate_bytes"]
            ):
                raise OSError("A1 resource pre-dispatch stop")
            atomic_json(OUTPUT / (name + ".preflight.json"), checked)
            atomic_json(
                OUTPUT / (name + ".claim.json"),
                dict(executable_revision=receipt["reviewed_revision"], case=name),
            )
            print("Dispatch " + name, flush=True)
            supervise_start = monotonic()
            outcome = supervise(
                [sys.executable, "-m", "experiments.a1.campaign", "worker", "--case", name],
                folder=OUTPUT / name,
                timeout=min(point["wall_ceiling_s"], remaining(4500, monotonic() - start)),
                cwd=ROOT,
                env=env,
                output_root=OUTPUT,
                aggregate_limit=resource["aggregate_bytes"],
                export_allowance_s=remaining(1200, case_analysis_wall),
            )
            summary_path = OUTPUT / name / "summary.json"
            summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
            if (
                outcome["reason"] == "worker_exit"
                and outcome["returncode"] in (0, 2)
                and not summary
            ):
                raise RuntimeError("Worker exit lacks its required scientific disposition")
            if outcome["reason"] == "worker_exit" and outcome["returncode"] == 0:
                reconciled = OUTPUT / name / "evidence_reconciliation.json"
                if (
                    not summary.get("pass_gate")
                    or not reconciled.exists()
                    or not json.loads(reconciled.read_text())["passed"]
                ):
                    raise RuntimeError("Successful worker lacks complete reconciled evidence")
            boundary = OUTPUT / name / "export_boundary.json"
            if boundary.exists():
                export_start = json.loads(boundary.read_text())["monotonic_start_s"]
                if not supervise_start <= export_start <= monotonic():
                    raise RuntimeError("Export cost boundary outside worker lifetime")
            else:
                observations = outcome.get("disk_free_observations", [])
                export_start = supervise_start + (observations[-1]["wall_s"] if observations else 0)
            charge = monotonic() - export_start
            case_analysis_wall += charge
            atomic_json(
                OUTPUT / (name + ".export_budget.json"),
                dict(
                    charged_wall_s=charge,
                    shared_used_s=case_analysis_wall,
                    meaning=(
                        "Upper bound through worker exit and supervisor inspection; "
                        "all export/reconcile/summary work included"
                    ),
                ),
            )
            outcomes[name] = dict(
                pass_gate=bool(
                    summary.get("pass_gate")
                    and outcome["returncode"] == 0
                    and outcome["reason"] == "worker_exit"
                ),
                supervisor=outcome["reason"],
                returncode=outcome["returncode"],
            )
            atomic_json(OUTPUT / "progress.json", outcomes)
            print(name + " " + str(outcomes[name]), flush=True)
            if not continuation_allowed(outcome):
                raise RuntimeError("Shared runtime/resource/integrity stop; see " + name)
        guard.unlink()
        try:
            checked = preflight(ROOT, aggregate_limit=3 * 2**30)
        finally:
            with guard.open("x") as stream:
                stream.write(f"owner_pid={os.getpid()}\n")
        atomic_json(OUTPUT / "analysis.preflight.json", checked)
        if checked["free_bytes"] < resource["dispatch_free_reservation_bytes"]:
            raise OSError("A1 analysis pre-dispatch reservation unavailable")
        atomic_json(
            OUTPUT / "analysis.claim.json", dict(executable_revision=receipt["reviewed_revision"])
        )
        outcome = supervise(
            [sys.executable, "-m", "experiments.a1.campaign", "analysis"],
            folder=OUTPUT / "analysis",
            timeout=min(remaining(1200, case_analysis_wall), remaining(5700, monotonic() - start)),
            cwd=ROOT,
            env=env,
            output_root=OUTPUT,
            aggregate_limit=resource["aggregate_bytes"],
        )
        atomic_json(
            OUTPUT / "campaign_exit.json",
            dict(
                cases=outcomes,
                analysis=outcome,
                wall_s=monotonic() - start,
                output_bytes=bytes_used(),
                case_export_analysis_charged_s=case_analysis_wall,
                total_analysis_export_charged_s=case_analysis_wall + outcome["wall_s"],
            ),
        )
        if outcome["returncode"] != 0 or outcome["reason"] != "worker_exit":
            raise RuntimeError("A1 analysis incomplete; retained output is not a pass")
    except BaseException as error:
        atomic_json(
            OUTPUT / "campaign_failure.json",
            dict(
                error_type=type(error).__name__,
                error=str(error),
                cases=outcomes,
                wall_s=monotonic() - start,
                case_export_analysis_charged_s=case_analysis_wall,
            ),
        )
        raise
    finally:
        if guard.exists() and guard.read_text() == f"owner_pid={os.getpid()}\n":
            guard.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run", "worker", "analysis"])
    parser.add_argument("--case")
    args = parser.parse_args()
    if args.action == "run":
        run()
        return
    p = require_worker(args.case if args.action == "worker" else "analysis")
    from threading_study.config import configure_accelerate

    native = configure_accelerate(1)  # Before NumPy/CasADi imports.
    if args.action == "worker":
        if args.case not in [c["id"] for c in p["cases"]]:
            raise PermissionError("Unknown A1 case")
        from experiments.a1.runtime import execute

        raise SystemExit(execute(args.case, p, native))
    from experiments.a1.analysis import analyze

    analyze(p, native)


if __name__ == "__main__":
    main()
