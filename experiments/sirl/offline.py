"""W1-B controlled-offline assessment; never runtime or physical command authority."""

import copy
import gzip
import json
import subprocess
import tarfile
from dataclasses import replace
from types import SimpleNamespace

from .config import SOURCE
from .execution import ROOT
from .source import sha

MODE = "controlled_offline_w1_b"
REVIEW = "74307082e3ad35f8113c9629cd645a73d0e1f3ce"
HOST_REASON = "host_codriver_deadline_exceeded"
TIMING_COMPARISONS = {"preparation_time_s_review_required", "tracker_time_s_review_required"}


def controlled_proof(raw, segments, composition):
    """Check that authoritative modeled times/holds follow controlled replay, not host time."""
    import numpy as np

    from .alignment import native_samples

    try:
        sim, timing = composition["simulation"], composition["timing"]
        if (
            composition["source"] != SOURCE
            or sim["latency_mode"] != "injected"
            or sim["tracker_dt"] != 0.01
            or sim["planner_dt"] != 0.1
            or sim["codriver_delay"] != 0.005
            or timing["mode"] != "replay"
            or any(v != 0.005 for v in timing["codriver"])
        ):
            raise ValueError("Not the approved controlled offline timing composition")
        pattern = (0.035, 0.055, 0.045, 0.025)
        if not timing["planner"] or any(
            v != pattern[i % 4] for i, v in enumerate(timing["planner"])
        ):
            raise ValueError("Controlled planner schedule changed")
        if not raw["controls"] or not raw["plans"]:
            raise ValueError("Missing actual application/preparation history")
        native_samples(segments)
        if raw["misses"] or raw.get("codriver_misses"):
            raise ValueError("Modeled deadline miss")
        for plan in raw["plans"]:
            if plan.get("startup"):
                continue
            delay = timing["planner"][plan["plan_id"] - 1]
            if (
                abs(plan["physical_delay"] - delay) > 1e-12
                or abs(plan["completion_time"] - plan["release_time"] - delay) > 1e-9
            ):
                raise ValueError("Host-dependent or invalid modeled planner availability")
        initial = raw["plans"][0]["prepositioned_control"]
        times, commands = [0.0], [initial]
        rate = composition["controller_configuration"]["steering_rate"]
        p = composition["nominal_parameters"]
        for row in raw["controls"]:
            t, applied = row["time"], row["application_time"]
            command = [row["delta"], row["a_cmd"]]
            if (
                row["mode"] != "trajectory"
                or abs(row["physical_latency"] - 0.005) > 1e-12
                or abs(applied - t - 0.005) > 1e-9
                or applied <= times[-1]
                or row["reserve"] < 0.005 - 1e-10
            ):
                raise ValueError("Invalid application timing, freshness or authority")
            expected = np.clip(
                row["requested_delta"],
                commands[-1][0] - rate * (applied - times[-1]),
                commands[-1][0] + rate * (applied - times[-1]),
            )
            if (
                not np.isfinite(command).all()
                or abs(command[0] - expected) > 1e-12
                or command[1] != row["requested_a_cmd"]
                or abs(command[0]) > p["maximum_steering_angle"] + 1e-12
                or command[1] > p["maximum_acceleration"] + 1e-12
                or command[1] < -p["maximum_braking_deceleration"] - 1e-12
            ):
                raise ValueError("Actual modeled command validity failed")
            times.append(applied)
            commands.append(command)
        times = np.asarray(times)
        commands = np.asarray(commands)
        for segment in segments:
            index = np.searchsorted(times, segment["start"] + 1e-10, side="right") - 1
            if not np.array_equal(segment["control"], commands[index]):
                raise ValueError("Physics hold differs from actual modeled application history")
        return dict(
            passed=True,
            scope=MODE,
            applications=len(commands) - 1,
            physics_segments=len(segments),
            modeled_codriver_latency_s=0.005,
            source=SOURCE,
            mechanism="Pinned replay availability and verified actual holds",
        )
    except (ValueError, KeyError, IndexError, TypeError) as error:
        return dict(passed=False, scope=MODE, reason=str(error))


def assess(report, raw, segments, composition):
    """Keep legacy disposition/flags; expose a separately scoped scientific assessment."""
    proof = controlled_proof(raw, segments, composition)
    events = []
    for row in raw.get("controls", []):
        if row.get("computational_deadline_exceeded") or row.get("total_time", 0) > 0.01:
            events.append(dict(channel="codriver_path", deadline_s=0.01, **copy.deepcopy(row)))
    for plan in raw.get("plans", []):
        if plan.get("planner_total_time", 0) > 0.1:
            events.append(
                dict(channel="planner_preparation", deadline_s=0.1, **copy.deepcopy(plan))
            )
    reasons = list(report["reasons"])
    if proof["passed"]:
        reasons = [reason for reason in reasons if reason != HOST_REASON]
    else:
        reasons.append("controlled_timing_scope_or_chronology_not_proven")
    result = copy.deepcopy(report)
    result.update(
        assessment_scope=MODE,
        historical_combined_eligibility=dict(
            eligible=report["eligible"], reasons=report["reasons"]
        ),
        offline_scientific_eligibility=dict(
            eligible=not reasons, reasons=reasons, timing_independence=proof
        ),
        host_computational_observations=dict(
            deadline_exceedances=events, exceedance_count=len(events)
        ),
        real_time_assessment=dict(
            codriver_requirement_s=0.01,
            planner_requirement_s=0.1,
            observed_deadline_compliance=not events,
            qualification="FAILED_OBSERVED_DEADLINE"
            if events
            else "NOT_QUALIFIED_OBSERVATIONS_ONLY",
            physical_deployment_authorized=False,
        ),
        eligible=not reasons,
        reasons=reasons,
    )
    return result


def assess_record(folder, report_name="report.json"):
    with gzip.open(folder / "native.json.gz", "rt") as stream:
        native = json.load(stream)
    return assess(
        json.loads((folder / report_name).read_text()),
        native["raw"],
        native["segments"],
        json.loads((folder / "composition.json").read_text()),
    )


def compare_scientific(previous, candidate, protocol, repeatability=0.0):
    from .metrics import compare

    legacy = compare(previous, candidate, protocol, repeatability)
    if any(r.get("assessment_scope") != MODE for r in (previous, candidate)):
        return dict(retain=False, reasons=["offline_comparison_scope_not_established"])
    computational = [r for r in legacy["reasons"] if r in TIMING_COMPARISONS]
    reasons = [r for r in legacy["reasons"] if r not in TIMING_COMPARISONS]
    deadline_compliance = all(
        r.get("real_time_assessment", {}).get("observed_deadline_compliance", False)
        for r in (previous, candidate)
    )
    return dict(
        **{k: v for k, v in legacy.items() if k not in ("retain", "reasons")},
        retain=not reasons,
        reasons=reasons,
        legacy_combined_comparison=legacy,
        computational_comparison=dict(
            promotion_eligible=not computational and deadline_compliance,
            observed_deadline_compliance=deadline_compliance,
            qualification="OBSERVATIONS_ONLY_NOT_REAL_TIME_QUALIFIED",
            review_reasons=computational,
        ),
        physical_deployment_authorized=False,
    )


def verify_prior_campaigns(records):
    for record in records:
        for name, entry in record["inventory"].items():
            path = record["root"] / name
            if path.stat().st_size != entry["bytes"] or sha(path) != entry["sha256"]:
                raise ValueError("Prior stopped evidence changed: " + str(path))


def reuse_baselines(execution, target, basis):
    import numpy as np

    from .amendment import reuse_selected, verify_dependencies

    proxy = SimpleNamespace(
        learning=execution.learning,
        protocol=replace(execution.protocol, assessment_mode="legacy"),
        ledger=execution.ledger,
        runtime=execution.runtime,
    )
    first_folder, _, first_index, reused = reuse_selected(proxy, target, basis)
    root = ROOT / "results/sirl_w1_a"
    metadata = json.loads(
        subprocess.check_output(["git", "show", REVIEW + ":docs/sirl_w1_a/evidence.json"], cwd=ROOT)
    )
    archive = ROOT / "docs/sirl_w1_a" / metadata["archive"]
    if sha(archive) != metadata["sha256"]:
        raise ValueError("Reviewed W1-A archive changed")
    with tarfile.open(archive, "r:gz") as stream:
        second_index = json.load(stream.extractfile("delivery_inventory.json"))
    preservation = [
        dict(root=ROOT / "results/sirl_w1", inventory=first_index),
        dict(root=root, inventory=second_index),
    ]
    verify_prior_campaigns(preservation)
    prefix = json.loads((root / "budget_snapshot.json").read_text())
    if execution.ledger()[: len(prefix)] != prefix or sum(v["wall_s"] for v in prefix) < 240.044014:
        raise ValueError("W1-B shared budget lost prior consumption")
    second_folder = root / "trials/B_repeat"
    request = json.loads((second_folder / "request.json").read_text())
    second_comp = json.loads((second_folder / "composition.json").read_text())
    first_comp = json.loads((first_folder / "composition.json").read_text())
    first_request = json.loads((first_folder / "request.json").read_text())
    verify_dependencies(second_comp["dependencies"])
    if (
        request["reduction"] != 0.15
        or any(request["weights_m"])
        or request["learning"] != first_request["learning"]
    ):
        raise ValueError("Invalid retained repeat")
    for key in (
        "target_sha256",
        "basis_id",
        "controller_configuration",
        "nominal_parameters",
        "plant_parameters",
        "backup_parameters",
        "initial_state",
        "simulation",
        "timing",
    ):
        if second_comp[key] != first_comp[key]:
            raise ValueError("Retained baseline composition differs: " + key)
    first = assess_record(first_folder, "audit_report.json")
    second = assess_record(second_folder)
    a, b = np.load(first_folder / "spatial.npz"), np.load(second_folder / "spatial.npz")
    if any(not np.array_equal(a[k], b[k]) for k in a.files):
        raise ValueError("Retained spatial repeatability no longer reconciles")
    scatter = float(np.sqrt(np.mean((a["target_error_m"] - b["target_error_m"]) ** 2)))
    record = {
        **reused,
        "amendment": "SIRL-W1-B",
        "review": REVIEW,
        "repeat_folder": str(second_folder),
        "original_records_immutable": True,
        "repeatability_scatter_m": scatter,
        "additional_baseline_repetitions": 0,
        "baseline_offline_assessments": [first, second],
        "original_budget_prefix": prefix,
        "distinction": "Offline admission only; no physical or real-time qualification",
    }
    return first_folder, first, second_folder, second, scatter, preservation, record
