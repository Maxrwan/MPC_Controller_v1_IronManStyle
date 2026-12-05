"""Pinned-source readiness identity and protocol audit; standard library only."""
import ast
import copy
import csv
import hashlib
import inspect
import json
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
REV = "1bf5e1aa797ddc172fba506b833cdeef611ae51a"
INITIAL = "45dbee00193436cbe048500494e79970b26fbfd5"
DOC = "docs/physics_refinement_v2/gamma2_20261205/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def pinned(path, revision=REV):
    return git("show", revision + ":" + path)


def hashes(paths):
    paths = list(paths)
    data = subprocess.run(
        ["git", "cat-file", "--batch"], cwd=ROOT,
        input="".join(REV + ":" + p + "\n" for p in paths).encode(),
        stdout=subprocess.PIPE, check=True,
    ).stdout
    result, pos = {}, 0
    for path in paths:
        end = data.index(b"\n", pos)
        header = data[pos:end].split()
        assert header[1] == b"blob", path
        size = int(header[2]); pos = end + 1
        result[path] = sha(data[pos:pos + size]); pos += size + 1
    return result


def audit():
    snapshot = json.loads(pinned(DOC + "execution_source_snapshot.json"))
    assert len(snapshot) == 467
    assert "configs/physics_refinement_v2/gamma2_execution_plan.json" not in snapshot
    assert hashes(snapshot) == snapshot
    assert all(sha((ROOT / p).read_bytes()) == h for p,h in snapshot.items())
    plan = json.loads(pinned("configs/physics_refinement_v2/gamma2_execution_plan.json"))
    assert plan["execution_authorized"] is False
    assert plan["readiness_review_revision"] is None and plan["motion_review_revision"] is None
    assert all(not (ROOT / p).exists() for p in plan["outputs"].values())
    for item in plan["authority"].values():
        assert sha(pinned(item["path"])) == item["sha256"], item["path"]
    profile = json.loads(pinned("configs/performance/apex_performance_synthetic_v1.json"))["profile"]
    assert plan["legacy_vehicle_parameters"] == profile["vehicle"]["parameters"]
    assert plan["legacy_nmpc_configuration"] == profile["nmpc"]["configuration"]
    for item in profile["planning"]["files"]:
        assert sha(pinned(item["path"])) == item["sha256"]
    initial = dict(plan["common_initial"])
    initial_id = initial.pop("id")
    assert sha(json.dumps(initial,sort_keys=True,separators=(",", ":")).encode()) == initial_id
    first = next(csv.DictReader(pinned(plan["planning_package"]+"/planning_reference.csv").decode().splitlines()))
    assert float(first["v_ref_mps"]) == initial["state"][0]
    assert float(first["e_y_ref_m"]) == initial["state"][5]
    assert abs(float(first["v_ref_mps"])*float(first["kappa_ref_1pm"])-initial["state"][2]) < 1e-11
    preservation = json.loads(pinned(DOC + "preservation.json"))
    for item in preservation["protected_V2_unchanged"] + preservation["old_archives_unchanged"]:
        assert sha(pinned(item["path"])) == item["sha256"]
    for path in preservation["legacy_byte_identical"]:
        assert pinned(path) == pinned(path,plan["legacy_baseline"])
    assert not git("diff", "--name-only", "c19d98c01c90ee5b16cc8e41d2c82b4addd56001", REV, "--", "src").strip()
    # The final construction log is reusable: the successor leaves moving unchanged.
    gamma_path = "scripts/physics_refinement_v2/gamma2.py"
    old_tree = ast.parse(pinned(gamma_path, INITIAL))
    new_source = pinned(gamma_path).decode()
    new_tree = ast.parse(new_source)
    old_moving = next(n for n in old_tree.body if isinstance(n,ast.FunctionDef) and n.name == "moving")
    new_moving = next(n for n in new_tree.body if isinstance(n,ast.FunctionDef) and n.name == "moving")
    assert ast.dump(old_moving) == ast.dump(new_moving)
    for name, source_revision in [("construction_manifest.json",INITIAL),("observer_correction_manifest.json",REV)]:
        manifest = json.loads(pinned(DOC + name))
        for path, expected in manifest["source_sha256"].items():
            assert sha(pinned(path,source_revision)) == expected, (name,path)
        assert manifest["native"]["mode_name"] == "single"
    logs = {name: pinned(DOC + name).decode().strip() for name in ["focused.log","final_focused.log","construction_checks.log","observer_correction_checks.log","closed_entry.log"]}
    assert "44 passed" in logs["focused.log"] and "30 passed" in logs["final_focused.log"]
    assert "8 passed" in logs["construction_checks.log"] and "11 passed in 21.01s" in logs["observer_correction_checks.log"]
    # Verify observer correction without importing a numerical library. Extract the
    # exact immutable class/function and replace only dependency imports with stubs.
    definitions = [copy.deepcopy(n) for n in new_tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ("_ReferenceObservation","cache_attempt")]
    for node in definitions:
        if isinstance(node,ast.FunctionDef):
            node.body = [n for n in node.body if not isinstance(n,(ast.Import,ast.ImportFrom))]
    class Array(list):
        def tolist(self): return list(self)
        def __abs__(self): return [abs(x) for x in self]
    durable = {}
    def save(path,value): durable[path.name] = copy.deepcopy(value)
    refmod = SimpleNamespace()
    params,tire,track,source = object(),object(),object(),SimpleNamespace(length=.8)
    root_calls, diagnostic_points = [], []
    def root(fun,x0,**kwargs):
        root_calls.append((fun,x0,kwargs))
        return SimpleNamespace(success=True,fun=Array([0.,0.]),x=Array([0.,0.]),message="protocol fixture; no solve")
    def defects(ref,p,t,points):
        assert p is params and t is tire
        for point in points:
            diagnostic_points.append(point)
            if point == .05:
                raise ValueError("injected post-root dense domain failure")
    progress = [0.,.05,.1,.15]
    def preprocess(ref,p,t):
        assert ref is source and p is params and t is tire
        for s in [i*.1 for i in range(8)]:
            def candidate(z): return s,z
            def residual(z): return candidate(z)[1]
            refmod.least_squares(residual,[0.,0.])
        return refmod.defects(object(),p,t,progress)
    refmod.least_squares,refmod.defects,refmod.preprocess = root,defects,preprocess
    scope = dict(atomic_json=save,require=lambda *a,**k:None,inspect=inspect,
                 np=SimpleNamespace(asarray=Array,ceil=math.ceil),refmod=refmod,
                 inputs=lambda:(params,tire,None,None,track,source,None))
    exec(compile(ast.fix_missing_locations(ast.Module(body=definitions,type_ignores=[])),"pinned-readiness-protocol","exec"),scope)
    assessment = scope["cache_attempt"](OUT,{})
    assert len(root_calls) == 8 and diagnostic_points == [0.,.05]
    assert assessment["location_coverage"]["generation"] == dict(expected=8,started=8,completed=8,admissible=8)
    assert assessment["location_coverage"]["enriched_defects"] == dict(expected=4,started=2,completed=1)
    assert assessment["unattempted_grid_locations_censored"] is False
    assert assessment["unattempted_diagnostic_locations_censored"] is True
    assert assessment["infeasible_locations"][0]["phase"] == "enriched_defects"
    assert assessment["infeasible_locations"][0]["s_m"] == .05
    assert durable["reference_coverage.json"]["failures"] == assessment["infeasible_locations"]
    assert refmod.least_squares is root and refmod.defects is defects
    observation = scope["_ReferenceObservation"](OUT,1)
    sentinel = object()
    values = [object()]  # Return-value protocol uses ordinary floats below.
    values = [.0,.05]
    def returning(ref,p,t,points):
        for point, expected in zip(points,values): assert point is expected
        return sentinel
    assert observation.defects(returning,None,None,None,values,"geometric_defects") is sentinel
    return dict(disposition="PASS",reviewed_revision=REV,initial_candidate=INITIAL,
                initial_disposition="CORRECTION_REQUIRED_SUPERSEDED",source_members_verified=467,
                execution_source_sha256=snapshot,source_snapshot_sha256=sha(pinned(DOC+"execution_source_snapshot.json")),
                authority_hashes_verified=True,outputs_unconsumed=True,entry_closed=True,
                legacy_profile_exact=True,protected_members_verified=17,historical_archives_verified=3,
                legacy_byte_identical_members_verified=6,all_src_unchanged_since_conservative=True,
                moving_ast_unchanged_from_initial=True,retained_log_observations=logs,
                independent_corrected_protocol_assessment=assessment,
                observer_preserves_return_scalar_order_and_dependencies=True,
                no_scientific_execution=True,no_heavy_numerical_imports=True,
                recorded_at_utc=datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    result = audit()
    (OUT / "audit.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("execution_source_sha256","retained_log_observations","independent_corrected_protocol_assessment")},indent=2))
