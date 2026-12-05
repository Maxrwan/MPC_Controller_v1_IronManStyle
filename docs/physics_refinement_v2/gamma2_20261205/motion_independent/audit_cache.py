"""Independent actual-cache outcome audit; standard library and retained data only."""
import hashlib
import json
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
REV = "5736dfc605b32c6e628b337b9fbca2186fa31776"
READY = "1bf5e1aa797ddc172fba506b833cdeef611ae51a"
BASE = ROOT / "results/physics_refinement_v2/gamma2_20261205"
DOC = "docs/physics_refinement_v2/gamma2_20261205/"


def sha(data): return hashlib.sha256(data).hexdigest()
def load(path): return json.loads(Path(path).read_text())
def git(*args): return subprocess.check_output(["git", *args],cwd=ROOT)
def pinned(path): return git("show",REV+":"+path)


def audit():
    assert git("rev-parse","HEAD").decode().strip() == REV
    ready = json.loads(pinned(DOC+"readiness_independent/receipt.json"))
    assert ready["disposition"] == "PASS" and ready["reviewed_revision"] == READY
    snapshot = ready["execution_source_sha256"]
    assert len(snapshot) == 467
    data = subprocess.run(["git","cat-file","--batch"],cwd=ROOT,
        input="".join(REV+":"+p+"\n" for p in snapshot).encode(),
        stdout=subprocess.PIPE,check=True).stdout
    pos = 0
    for path,expected in snapshot.items():
        end = data.index(b"\n",pos); header = data[pos:end].split()
        assert header[1] == b"blob",path
        length = int(header[2]); pos = end+1
        assert sha(data[pos:pos+length]) == expected == sha((ROOT/path).read_bytes()),path
        pos += length+1
    assert not git("diff","--name-only",READY,REV,"--","src","scripts","tests").strip()
    plan_bytes = pinned("configs/physics_refinement_v2/gamma2_execution_plan.json")
    plan = json.loads(plan_bytes)
    for item in plan["authority"].values(): assert sha(pinned(item["path"])) == item["sha256"]
    assessment = load(BASE/"CACHE/assessment.json")
    completed = load(BASE/"CACHE/completed.json")
    coverage = load(BASE/"CACHE/reference_coverage.json")
    attempts = load(BASE/"CACHE/location_attempts.json")
    provenance = load(BASE/"CACHE/provenance.json")
    supervisor = load(BASE/"CACHE.supervisor.json")
    preflight = load(BASE/"CACHE.preflight.json")
    invocation = load(BASE/"preparation/CACHE_invocation.json")
    assert invocation["revision"] == REV and invocation["readiness_revision"] == READY
    assert invocation["plan_sha256"] == sha(plan_bytes)
    assert provenance["source_sha256"] == snapshot == plan["source_sha256"]
    assert provenance["common_initial"] == plan["common_initial"]
    assert provenance["native"]["mode_name"] == "single" and provenance["native"]["set_status"] == 0
    assert preflight["passed"] and not preflight["competing_processes"]
    assert preflight["free_bytes"] >= 5*2**30
    assert preflight["aggregate_output_limit_bytes"] == 2**30
    assert preflight["task_output_bytes"] < 2**30
    assert supervisor["reason"] == "worker_exit" and supervisor["returncode"] == 2
    assert not supervisor["forced_kill"] and supervisor["error"] is None
    assert supervisor["wall_limit_s"] == 180 and supervisor["wall_s"] < 180
    assert supervisor["aggregate_output_limit_bytes"] == 2**30
    assert supervisor["minimum_free_disk_bytes"] == 2**30
    disk = supervisor["disk_free_observations"]
    assert min(x["free_bytes"] for x in disk) == supervisor["minimum_observed_free_disk_bytes"] >= 2**30
    assert all(a["wall_s"] < b["wall_s"] for a,b in zip(disk,disk[1:]))
    assert completed["summary"] == assessment and completed["wall_s"] <= supervisor["wall_s"]
    assert assessment["pass_gate"] is False and assessment["status"] == "NOT_RUN_INFEASIBLE"
    assert assessment["error_type"] == "ModelValidationError"
    assert assessment["error"] == "a_cmd exceeds maximum_acceleration"
    assert coverage["coverage"] == assessment["location_coverage"]
    assert coverage["failures"] == assessment["infeasible_locations"]
    assert coverage["phase"] == assessment["terminal_observation_phase"] == "generation"
    assert len(attempts) == assessment["attempted_locations"] == 7
    manifest = load(ROOT/plan["planning_package"]/"planning_manifest.json")
    track_length = manifest["closed_track_length_m"]
    n = max(8,math.ceil(track_length/.1))
    assert n == 1548
    assert assessment["location_coverage"]["generation"] == dict(expected=n,started=7,completed=6,admissible=6)
    for name in ("enriched_defects","geometric_defects","post_return_feasibility"):
        assert assessment["location_coverage"][name] == dict(expected=2*n,started=0,completed=0)
    assert assessment["unattempted_grid_locations_censored"] is True
    assert assessment["unattempted_diagnostic_locations_censored"] is True
    assert attempts[0]["initial_guess"] == [0.,0.]
    for i,row in enumerate(attempts):
        assert abs(row["s_m"]-i*(track_length/n)) < 1e-14
        if i: assert row["initial_guess"] == attempts[i-1]["solution"]
        if i < 6:
            assert row["success"] and max(map(abs,row["residual"])) <= 1e-7
            assert -.3 <= row["solution"][0] <= .3 and abs(row["solution"][1]) <= .4
    failure = assessment["infeasible_locations"][0]
    assert len(assessment["infeasible_locations"]) == 1
    assert failure["s_m"] == attempts[-1]["s_m"] == coverage["s_m"]
    assert failure["phase"] == "generation"
    for key,value in attempts[-1].items(): assert failure[key] == value
    config = load(ROOT/"configs/vehicles/physics_refinement_v2.json")
    acceleration_limit = config["parameters"]["maximum_acceleration"]["value"]
    demand = failure["trial_control"][1]
    assert acceleration_limit == 2 and demand > acceleration_limit
    beta,delta = failure["initial_guess"]
    state = failure["trial_state"]
    assert abs(state[1]-state[0]*math.tan(beta)) < 1e-12
    assert failure["trial_control"][0] == delta
    assert all(not (BASE/key).exists() for key in ("P1","P2","P3","P4"))
    assert not (BASE/"CACHE/cache.json").exists() and not (BASE/"CACHE/failure.json").exists()
    assert plan["motion_review_revision"] is None and plan["cache_assessment_sha256"] is None
    artifacts = list((BASE/"CACHE").iterdir())+[BASE/"CACHE.supervisor.json",BASE/"CACHE.preflight.json",BASE/"CACHE.worker.log",BASE/"preparation/CACHE_invocation.json"]
    evidence = {str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(artifacts)}
    return dict(disposition="PASS",reviewed_revision=REV,source_readiness_revision=READY,
        execution_source_sha256=snapshot,cache_assessment_sha256=sha((BASE/"CACHE/assessment.json").read_bytes()),
        cache_observation_accepted=True,permitted_moving_cases=["P1","P2","P3"],P4_permitted=False,
        source_members_verified=467,actual_cache_outcome="NOT_RUN_INFEASIBLE_UNCHANGED_FAIL_FAST_METHOD",
        original_worker_returncode=2,original_supervisor_reason="worker_exit",retry_permitted=False,
        actual_constraint=dict(phase="generation",s_m=failure["s_m"],trial_a_cmd_mps2=demand,original_maximum_acceleration_mps2=acceleration_limit,exceedance_mps2=demand-acceleration_limit),
        generation_coverage=assessment["location_coverage"]["generation"],unattempted_generation_locations=n-7,
        diagnostic_coverage=assessment["location_coverage"],all_cache_phase_records_reconciled=True,
        maximum_completed_root_residual=max(abs(x) for row in attempts[:6] for x in row["residual"]),
        minimum_observed_free_disk_bytes=supervisor["minimum_observed_free_disk_bytes"],supervisor_wall_s=supervisor["wall_s"],
        cache_file_present=False,no_moving_case_run=True,no_rerun_or_numerical_imports_by_reviewer=True,
        limitation="One inadmissible trial terminated the unchanged fail-fast method; no proof that every admissible root is absent, no global infeasibility map, and no completed mathematical/cache prerequisite.",
        evidence_inventory=evidence,recorded_at_utc=datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    result = audit()
    (OUT/"audit.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("execution_source_sha256","evidence_inventory","diagnostic_coverage")},indent=2))
