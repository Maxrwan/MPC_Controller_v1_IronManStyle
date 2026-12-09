"""Independent source/test/environment applicability audit using only the standard library."""
from pathlib import Path
import hashlib
import json
import subprocess
import tarfile
from time import perf_counter

start = perf_counter()
ROOT = Path(__file__).resolve().parents[4]
DOC = ROOT / "docs/computation/a1_pi"
OUT = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
read = lambda p: json.loads(p.read_text())
current = read(DOC/"source_manifest.json")
prior = read(ROOT/"docs/computation/a1/campaign_20261208/verification/verification_record.json")
readiness = read(ROOT/"docs/computation/a1/campaign_20261208/readiness/receipt.json")
report = {"frozen_tags": {}, "original_A1_sources": {}, "scope": "No numerical import or execution"}
for tag, expected in prior["source_preservation"]["tags"].items():
    actual = [subprocess.check_output(["git", "rev-parse", tag], cwd=ROOT, text=True).strip(), subprocess.check_output(["git", "rev-parse", tag+"^{}"], cwd=ROOT, text=True).strip()]
    assert actual == expected
    report["frozen_tags"][tag] = actual
for relative, expected in readiness["execution_source_sha256"].items():
    blob = subprocess.check_output(["git", "show", "27fb682c3b7bfb98a6e8d376e3d275f39bc916d8:"+relative], cwd=ROOT)
    assert blob == (ROOT/relative).read_bytes() and sha(blob) == expected
    report["original_A1_sources"][relative] = expected
assert len(report["original_A1_sources"]) == 8
with tarfile.open(DOC/"evidence/retained_work_final.tar.gz") as tf:
    invocation = json.load(tf.extractfile("smoke_20261209_execution/invocation.json"))
    original_manifest = subprocess.check_output(["git", "show", "d5b0992597ce6b1444c7b86c298270a89119c1fd:docs/computation/a1_pi/source_manifest.json"], cwd=ROOT)
    assert sha(original_manifest) == invocation["source_manifest_sha256"]
    assert json.loads(original_manifest) == invocation["source_manifest"]
    report["smoke_manifest"] = {"revision":invocation["revision"], "sha256":sha(original_manifest), "files":invocation["source_manifest"]["files"]}
    report["smoke_to_current_binding_changes"] = [n for n,h in invocation["source_manifest"]["files"].items() if h != current["files"].get(n)]
fresh = read(OUT/"audit_current_result.json")
retained = read(OUT/"audit_retained_result.json")
old_versions = retained["retained_environment"]["versions"]
assert all(fresh["versions"][n] == v for n,v in old_versions.items())
report["numerical_versions"] = {"current":fresh["versions"], "retained_smoke":old_versions, "all_common_versions_equal":True, "accepted_prior_readiness":readiness["environment_versions"]}
receipt2 = read(DOC/"checks/software02_result.json")
relevant = ["experiments/a1_pi/handoff.py", "docs/computation/a1_pi/fixtures/snapshots.json", "docs/computation/a1_pi/fixtures/reference_final.json"]
assert all(sha((ROOT/n).read_bytes()) == receipt2["source_sha256"][n] for n in relevant)
report["dependency_applicability"] = {
    "receipt02_hash_matches_current": relevant,
    "exact_test_snapshot": "cd4961fad949dce072cdc73f3064105f8b388b5f",
    "chronology_body_and_guard": "Exact AST comparison preserved in audit_retained_result.json",
    "changed_preparation_module": "Earlier receipt02 differs in benchmark measurement/profiling; those functions are not called by chronology, which builds its own controller directly. Current preparation tests independently reproduced.",
    "transitive_dependencies": "All src, scripts, configs and tests/conftest.py unchanged from prior A1 base. Check current467 hashes plus audit_retained_result dependency list.",
    "post_smoke_changes": "CLI task-disposition adapter and added tests/documents only; C, planner, preparation and backend benchmark computations unchanged."
}
assert not subprocess.check_output(["git", "diff", "--name-only", "27fb682c3b7bfb98a6e8d376e3d275f39bc916d8", "HEAD", "--", "src", "scripts", "configs", "tests/conftest.py"], cwd=ROOT, text=True).strip()
paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "ae3444e82cb98489412868e8c705eddd6322e32f"], cwd=ROOT, text=True).splitlines()
report["established_Pi_lock_matches"] = []
for p in (p for p in paths if p.endswith("requirements.lock")):
    blob = subprocess.check_output(["git", "show", "ae3444e82cb98489412868e8c705eddd6322e32f:"+p], cwd=ROOT)
    if blob == (DOC/"requirements.lock").read_bytes():
        report["established_Pi_lock_matches"].append({"revision":"ae3444e82cb98489412868e8c705eddd6322e32f", "path":p, "sha256":sha(blob)})
assert report["established_Pi_lock_matches"]
report["elapsed_s"] = perf_counter()-start
with (OUT/"audit_applicability.json").open("x") as stream:
    json.dump(report,stream,indent=2);stream.write("\n")
print(json.dumps({"passed":True,"original_A1_sources":len(report["original_A1_sources"]),"smoke_to_current_binding_changes":report["smoke_to_current_binding_changes"],"elapsed_s":report["elapsed_s"]}))
