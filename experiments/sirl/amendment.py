"""Prospective W1-A eligibility and preservation of reviewed W1 evidence."""

import hashlib
import importlib.metadata
import json
import subprocess
import tarfile
from dataclasses import asdict

from .config import SOURCE, LearningConfig, Protocol
from .execution import ROOT
from .source import sha

REVIEW = "900290cc76f7aa5985b990cf07b832804bc56da3"
ORIGINAL_OUTPUT = ROOT / "results/sirl_w1"
SELECTED_NAME = "B15_stiffness_pilot"


def verify_dependencies(expected):
    actual = {name: importlib.metadata.version(name) for name in expected}
    if actual != expected:
        raise ValueError("Retained numerical environment is not comparable")
    return actual


def pilot_eligibility(report, scatter, protocol):
    """No matched-RMS comparison: the amendment changes this criterion prospectively."""
    import math

    reasons = list(report["reasons"])
    if not report["eligible"]:
        reasons.append("baseline_health")
    if not math.isfinite(scatter) or scatter < 0:
        reasons.append("invalid_repeatability")
    rms = report["target_error"]["rms"]
    if rms < protocol.headroom_rms_m:
        reasons.append("target_rms_below_2mm")
    if rms < 5 * scatter:
        reasons.append("insufficient_repeatability")
    if report["basis_fit_residual_rms_m"] > 0.3 * rms:
        reasons.append("insufficient_basis_representation")
    return dict(
        eligible=not reasons,
        reasons=reasons,
        scatter_rms_m=scatter,
        policy="repeatable_target_error",
        matched_rms_comparison_required=False,
    )


def signed_response(baseline, positive, negative, scatter, protocol):
    resolution = max(protocol.measurement_floor_m, 2 * scatter)
    before, plus, minus = [r["target_error"]["rms"] for r in (baseline, positive, negative)]
    reasons = []
    if any(not r["eligible"] for r in (baseline, positive, negative)):
        reasons.append("response_health")
    if before - plus <= resolution or minus - plus <= resolution:
        reasons.append("unfavorable_or_unresolved_signed_response")
    return dict(
        eligible=not reasons,
        reasons=reasons,
        baseline_rms_m=before,
        positive_rms_m=plus,
        negative_rms_m=minus,
        resolution_m=resolution,
    )


def original_inventory():
    """Read the already reviewed archive; do not reseal or rewrite the original campaign."""
    metadata = json.loads(
        subprocess.check_output(["git", "show", REVIEW + ":docs/sirl_w1/evidence.json"], cwd=ROOT)
    )
    archive = ROOT / "docs/sirl_w1" / metadata["archive"]
    if sha(archive) != metadata["sha256"]:
        raise ValueError("Reviewed W1 archive changed")
    with tarfile.open(archive, "r:gz") as stream:
        return json.load(stream.extractfile("delivery_inventory.json"))


def verify_original(inventory):
    for name, value in inventory.items():
        path = ORIGINAL_OUTPUT / name
        if path.stat().st_size != value["bytes"] or sha(path) != value["sha256"]:
            raise ValueError("Original stopped evidence changed: " + name)


def inherited_contracts():
    """Unchanged mathematical/worker leaves inherit the reviewed optimizer-denied gate."""
    names = (
        "alignment.py",
        "basis.py",
        "reference.py",
        "metrics.py",
        "worker.py",
        "source.py",
        "history.py",
        "tests/test_math.py",
        "tests/test_contracts.py",
        "tests/test_metrics.py",
    )
    records = {}
    for name in names:
        path = "experiments/sirl/" + name
        expected = hashlib.sha256(
            subprocess.check_output(["git", "show", REVIEW + ":" + path], cwd=ROOT)
        ).hexdigest()
        if sha(ROOT / path) != expected:
            raise ValueError("Reviewed prerequisite leaf changed: " + path)
        records[path] = expected
    gate = json.loads((ORIGINAL_OUTPUT / "stage_a.json").read_text())
    for path, expected in records.items():
        if gate["producer_sha256"].get(path) != expected:
            raise ValueError("Inherited prerequisite gate does not bind the reviewed source")
    if not gate["passed"]:
        raise ValueError("Original software prerequisites did not pass")
    return dict(
        review=REVIEW,
        prior_gate_sha256=sha(ORIGINAL_OUTPUT / "stage_a.json"),
        unchanged_sha256=records,
        inherited_passes=85,
        inherited_deselected=1,
    )


def reuse_selected(execution, target, basis):
    if execution.learning != LearningConfig():
        raise ValueError("W1-A does not authorize learner retuning")
    if execution.protocol != Protocol(
        mismatch_levels=(0.15,), headroom_policy="repeatable_target_error"
    ):
        raise ValueError("W1-A must retain every other numerical/health/resource restriction")
    inventory = original_inventory()
    verify_original(inventory)
    prefix = json.loads((ORIGINAL_OUTPUT / "budget_snapshot.json").read_text())
    ledger = execution.ledger()
    if ledger[: len(prefix)] != prefix or sum(v["wall_s"] for v in prefix) < 191.045905:
        raise ValueError("Shared numerical budget lost the original consumption")
    folder = ORIGINAL_OUTPUT / "trials" / SELECTED_NAME
    request = json.loads((folder / "request.json").read_text())
    composition = json.loads((folder / "composition.json").read_text())
    dependencies = verify_dependencies(composition["dependencies"])
    report = json.loads((folder / "audit_report.json").read_text())
    if request["reduction"] != 0.15 or any(request["weights_m"]) or not report["eligible"]:
        raise ValueError("Selected pilot identity/eligibility failed")
    if request["learning"] != asdict(execution.learning) or composition["basis_id"] != basis.id:
        raise ValueError("Retained basis/learner is not comparable")
    for key, value in asdict(Protocol()).items():
        if key not in ("headroom_policy", "assessment_mode") and request["protocol"][key] != (
            list(value) if isinstance(value, tuple) else value
        ):
            raise ValueError("Retained pilot protocol is not comparable: " + key)
    from apex.planning_reference.track import load_track

    from .reference import package_identity

    runtime_target = execution.runtime / "configs/planning/task007b/gamma_1p000"
    _, _, track_id = load_track(runtime_target / "track_source.json")
    if package_identity(runtime_target) != composition["target_sha256"]:
        raise ValueError("Retained immutable target changed")
    if target.manifest["track_sha256"] != track_id:
        raise ValueError("Track identity failed")
    if (
        composition["source"] != SOURCE
        or composition["plant_parameters"]["front_cornering_stiffness"] != 38.25
        or composition["nominal_parameters"]["front_cornering_stiffness"] != 45.0
    ):
        raise ValueError("Retained nominal/plant composition failed")
    # The reviewed corrected report proves identical spatial errors after the reporting fix.
    if report["native_sha256"] != sha(folder / "native.json.gz"):
        raise ValueError("Retained native evidence changed")
    return (
        folder,
        report,
        inventory,
        dict(
            amendment="SIRL-W1-A",
            review=REVIEW,
            source=SOURCE,
            selected_reduction=0.15,
            selected_folder=str(folder),
            selected_native_sha256=report["native_sha256"],
            original_campaign_sha256=sha(ORIGINAL_OUTPUT / "campaign.json"),
            original_protocol_preserved=True,
            comparable_dependencies=dependencies,
            original_budget_prefix=prefix,
            inherited_prerequisites=inherited_contracts(),
            compatibility="Reviewed reporting/RSS corrections leave zero-weight dynamics, "
            "target errors, controller parameters and timing composition unchanged",
            inference_limit=(
                "Cannot isolate discrepancy compensation from nominal tracking compensation"
            ),
        ),
    )
