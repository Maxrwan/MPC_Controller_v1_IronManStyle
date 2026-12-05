"""One explicit Primary gamma-2 contract; no generic experiment admission."""

import hashlib
import json
import os
from pathlib import Path

from threading_study.config import ROOT

PLAN = "configs/physics_refinement_v2/gamma2_execution_plan.json"
ACTIONS = ("CACHE", "P1", "P2", "P3", "P4")
AGGREGATE_LIMIT = 2**30
JOURNAL_LIMIT = 512 * 2**20
EXECUTION_FILES = {
    "scripts/physics_refinement_v2/gamma2.py",
    "scripts/physics_refinement_v2/gamma2_contract.py",
    "scripts/physics_refinement_v2/gamma2_metrics.py",
    "scripts/physics_refinement_v2/run.py",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_plan():
    p = json.loads((ROOT / PLAN).read_text())
    if p["schema"] != "apex.physics-v2.gamma2/1" or list(p["outputs"]) != list(ACTIONS):
        raise ValueError("Unexpected gamma-2 case identities")
    if p["outputs"] != {k: "results/physics_refinement_v2/gamma2_20261205/" + k for k in ACTIONS}:
        raise ValueError("Gamma-2 consumed identities cannot be relocated")
    if (
        p["resource"]["aggregate_bytes"] != AGGREGATE_LIMIT
        or p["resource"]["journal_bytes"] != JOURNAL_LIMIT
        or p["resource"]["minimum_free_bytes"] != 2**30
        or p["resource"]["wall_limit_cache_s"] != 180
        or p["resource"]["wall_limit_moving_s"] != 600
        or p["resource"]["dispatch_free_reservation_bytes"] < 5 * 2**30
    ):
        raise ValueError("Only the explicitly approved resource amendment is admitted")
    if p["physical"] != dict(
        ceiling_s=80,
        required_crossings=2,
        planner_hz=dict(P1=10, P2=10, P3=5, P4=5),
        delay_pattern_s=[0.035, 0.055, 0.045, 0.025],
        tracker_latency_s=0.005,
        history_size=8001,
        slack_gate_m=1e-6,
    ):
        raise ValueError("Approved gamma-2 scientific/timing conditions changed")
    if p["planning_package"] != "configs/planning/task007b/gamma_2p000":
        raise ValueError("Different Planning package is not authorized")
    profile = json.loads(
        (ROOT / "configs/performance/apex_performance_synthetic_v1.json").read_text()
    )["profile"]
    if (
        p["legacy_vehicle_parameters"] != profile["vehicle"]["parameters"]
        or p["legacy_nmpc_configuration"] != profile["nmpc"]["configuration"]
    ):
        raise ValueError("Historical Performance V1 parameters/configuration changed")
    for item in profile["planning"]["files"]:
        if digest(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("Original gamma-2 Planning constituent changed")
    initial = dict(p["common_initial"])
    expected = initial.pop("id")
    if (
        hashlib.sha256(
            json.dumps(initial, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        != expected
    ):
        raise ValueError("Common gamma-2 initial identity changed")
    for name, expected in p["source_sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError("Gamma-2 input/source changed: " + name)
    for item in p["authority"].values():
        if digest(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("Gamma-2 authority changed")
    return p


def receipt(p, key):
    if key not in p["authority"]:
        raise PermissionError(key + " has not been bound")
    item = p["authority"][key]
    value = json.loads((ROOT / item["path"]).read_text())
    if value["disposition"] != "PASS":
        raise ValueError(key + " has not independently passed")
    if value["reviewed_revision"] != p[key + "_revision"]:
        raise ValueError(key + " is for a different reviewed revision")
    if key != "conservative_review":
        sources = value["execution_source_sha256"]
        if not EXECUTION_FILES <= sources.keys():
            raise ValueError("Readiness receipt lacks the exact execution source snapshot")
        for path, expected in sources.items():
            if digest(ROOT / path) != expected:
                raise ValueError("Independently reviewed execution source changed: " + path)
    if key == "motion_review" and value["cache_assessment_sha256"] != p["cache_assessment_sha256"]:
        raise ValueError("Motion readiness does not cover this offline cache assessment")
    if key == "motion_review" and value["cache_observation_accepted"] is not True:
        raise ValueError("Offline cache outcome has not been independently dispositioned")
    return value


def require(action, output, *, worker=False):
    p = load_plan()
    if p["execution_authorized"] is not True or action not in ACTIONS:
        raise PermissionError("Gamma-2 independent readiness remains closed")
    receipt(p, "conservative_review")
    receipt(p, "readiness_review")
    expected = (ROOT / p["outputs"][action]).resolve()
    if Path(output).resolve() != expected or not expected.is_relative_to(
        (ROOT / "results/physics_refinement_v2").resolve()
    ):
        raise PermissionError("Gamma-2 output identity is not authorized")
    if action != "CACHE":
        receipt(p, "motion_review")
        cache_result = json.loads((ROOT / p["cache_assessment_path"]).read_text())
        if digest(ROOT / p["cache_assessment_path"]) != p["cache_assessment_sha256"]:
            raise PermissionError("Gamma-2 offline prerequisite evidence changed")
        cache_supervisor = json.loads(
            (ROOT / p["outputs"]["CACHE"]).with_name("CACHE.supervisor.json").read_text()
        )
        if cache_result["pass_gate"]:
            if cache_supervisor["reason"] != "worker_exit" or cache_supervisor["returncode"] != 0:
                raise PermissionError("Successful cache lacks its original successful worker exit")
        elif cache_result["status"] not in (
            "NOT_RUN_INFEASIBLE",
            "NOT_RUN_PREREQUISITE_INCONCLUSIVE",
        ):
            raise PermissionError("Optional cache outcome lacks an explicit blocking disposition")
        for predecessor in ACTIONS[1 : ACTIONS.index(action)]:
            folder = ROOT / p["outputs"][predecessor]
            s = json.loads((folder / "summary.json").read_text())
            completed = json.loads((folder / "completed.json").read_text())
            q = json.loads(folder.with_name(predecessor + ".supervisor.json").read_text())
            if (
                not s["pass_gate"]
                or not completed["summary"]["pass_gate"]
                or not json.loads((folder / "evidence_reconciliation.json").read_text())["passed"]
                or q["returncode"] != 0
                or q["reason"] != "worker_exit"
            ):
                raise PermissionError("Gamma-2 predecessor failed: " + predecessor)
        if action == "P4":
            if (
                not cache_result["pass_gate"]
                or digest(ROOT / p["outputs"]["CACHE"] / "cache.json") != p["cache_file_sha256"]
            ):
                raise PermissionError("P4 cache was not admitted")
    if worker:
        owner = str(os.getppid())
        if (
            os.environ.get("APEX_PHYSICS_V2_GUARD_OWNER") != owner
            or (ROOT / "results/physics_refinement_v2/MEASURED_ACTIVE").read_text()
            != f"owner_pid={owner}\n"
        ):
            raise PermissionError("Fresh worker lacks its bounded supervisor guard")
    elif expected.exists() or any(
        expected.with_name(action + s).exists()
        for s in [".worker.log", ".supervisor.json", ".preflight.json"]
    ):
        raise PermissionError("Consumed gamma-2 identity; no retry")
    return p
