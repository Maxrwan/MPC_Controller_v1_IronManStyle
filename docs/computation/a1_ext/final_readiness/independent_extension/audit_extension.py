"""Immutable extension/source and retained failure audit; no numerical/compiler imports."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import time
import traceback

ROOT=Path(__file__).resolve().parents[5]
OUT=Path(__file__).resolve().parent
REV="9d2214c00dc3700b5036b35af15a87df8ef6d10a"
CODE="ad5e07c7268fb4c796463e98b22cd5262c4fd27e"
JIT="c5fc7dadb3cb3abf990a971c262a91d9a01d7cec"
BASE="ffe3174e2e1f9c663c116d78b44ab7876b0d630d"
RAW=ROOT/"results/computational_a1_ext"
start=time.perf_counter();cache={};sha=lambda b:hashlib.sha256(b).hexdigest()
report={"reviewed_candidate":REV,"implementation":CODE,"baseline":BASE,"numerical_imports_tests_compiler_optimizer_or_plant_execution":False}

def fetch(rev,paths):
    paths=sorted(p for p in set(paths) if (rev,p) not in cache)
    if not paths:return
    data=subprocess.check_output(["git","cat-file","--batch"],cwd=ROOT,input="".join(rev+":"+p+"\n" for p in paths).encode());o=0
    for p in paths:
        e=data.index(b"\n",o);h=data[o:e].split();assert h[1]==b"blob";n=int(h[2]);o=e+1;cache[rev,p]=data[o:o+n];o+=n+1
def blob(p,rev=REV):fetch(rev,[p]);return cache[rev,p]
def obj(p,rev=REV):return json.loads(blob(p,rev))
def read(p):return json.loads(p.read_text())
def identity(p):return dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
try:
    manifest=obj("docs/computation/a1_ext/source_manifest.json")
    freeze=obj("docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json")["execution_source_sha256"]
    pi=obj("docs/computation/a1_pi/source_manifest.json")["files"]
    a1=obj("docs/computation/a1/campaign_20261208/readiness/receipt.json")["execution_source_sha256"]
    fetch(REV,[*manifest["files"],*freeze,*pi,*a1])
    for label,entries in [("EXT",manifest["files"]),("science",freeze),("A1",a1),("historicalPi",pi)]:
        for p,h in entries.items():
            if label=="historicalPi" and p=="experiments/a1_pi/benchmark.py":continue
            assert sha(blob(p))==h,(label,p)
    report["bindings"]={"EXT":len(manifest["files"]),"scientific":len(freeze),"A1":len(a1),"historicalPi_unchanged":len(pi)-1}
    assert report["bindings"]==dict(EXT=24,scientific=467,A1=8,historicalPi_unchanged=28)
    report["source_manifest_sha256"]=sha(blob("docs/computation/a1_ext/source_manifest.json"))
    report["candidate_source_bindings"]=manifest["files"]
    assert obj("docs/computation/a1_ext/source_manifest.json",CODE)==manifest
    assert not subprocess.check_output(["git","diff","--name-only",BASE,REV,"--","src","scripts","configs","experiments/a1","experiments/a1_pi"],cwd=ROOT,text=True).strip()
    for p in ["experiments/a1_ext/continuity.py","experiments/a1_ext/screen.py","experiments/a1_ext/analysis.py"]:
        assert blob(p)==blob(p,BASE)
    report["mathematics_defaults_and_original_evidence_unchanged"]=True
    report["test_receipts"]={}
    for n in ("03","04"):
        folder=RAW/("final_software"+n);test=read(folder/"test_result.json");inv=read(folder/"invocation.json")
        assert test["exit_code"]==0 and test["observed_threads"]==1 and test["native"]["blas_threading_mode"]==1 and inv["preflight"]["passed"]
        report["test_receipts"][n]={"result":test,"files":{p.name:identity(p) for p in folder.iterdir() if p.is_file()},"log":(RAW/("final_software"+n+".worker.log")).read_text()}
    assert report["test_receipts"]["04"]["result"]["source"]["manifest_sha256"]==report["source_manifest_sha256"]
    # Recover the dirty37-pass seal from exact immutable file contents. The only
    # later changes were the target version gate and its added test.
    recovered=copy.deepcopy(manifest)
    recovered["files"]["experiments/a1_ext/target.py"]=sha(blob("experiments/a1_ext/target.py",JIT))
    text=blob("tests/unit/test_a1_final.py").decode()
    tree=ast.parse(text);last=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="test_target_dependency_gate_rejects_version_drift")
    prefix="\n".join(text.splitlines()[:last.lineno-1]).rstrip()
    matches=[]
    for test_newlines in range(3):
        trial=copy.deepcopy(recovered)
        trial["files"]["tests/unit/test_a1_final.py"]=sha((prefix+"\n"*test_newlines).encode())
        for manifest_newlines in range(2):
            body=json.dumps(trial,indent=2)+"\n"*manifest_newlines
            if sha(body.encode())==report["test_receipts"]["03"]["result"]["source"]["manifest_sha256"]:
                matches.append(dict(test_newlines=test_newlines,manifest_newlines=manifest_newlines,files=trial["files"],sha256=sha(body.encode())))
    assert len(matches)==1,"Earlier test seal could not be recovered exactly"
    report["recovered37_pass_seal"]=matches[0]
    assert matches[0]["files"]["tests/unit/test_a1_ext.py"]==manifest["files"]["tests/unit/test_a1_ext.py"]
    report["test_applicability"]="37-pass bytes recovered exactly by seal;16-pass final selection binds exact24-file candidate seal. Original22EXT test bytes are unchanged; final dependency guard/test addition covered by16-pass selection. No new test run."
    folder=RAW/"final_jit01";parity=read(folder/"parity.json");inv=read(folder/"invocation.json");exit=read(folder/"exit.json")
    assert parity["rows"]==[] and parity["viable"] is False and parity.get("unavailable")
    assert parity["source"]["revision"]==JIT and parity["source"]["manifest_sha256"]==sha(blob("docs/computation/a1_ext/source_manifest.json",JIT))
    for p in ("jit.py","jit_cc.py","final_check.py"):
        assert blob("experiments/a1_ext/"+p)==blob("experiments/a1_ext/"+p,JIT)
    receipts=[read(p) for p in (folder/"compilation").glob("compiler-*.json")]
    assert len(receipts)==1
    cc=receipts[0];assert cc["reason"]=="compiler_timeout" and cc["returncode"]==-9 and 35<=cc["wall_s"]<36
    flags=cc["command"];assert all(x in flags for x in ("-O2","-fno-fast-math","-ffp-contract=off"))
    assert not any(x in flags for x in ("-Ofast","-ffast-math","-ffp-contract=fast"))
    assert inv["preflight"]["passed"] and parity["native"]["blas_threading_mode"]==1
    report["JIT_retained"]={"source":JIT,"parity":parity,"compiler":cc,"exit":exit,"all_files":{str(p.relative_to(folder)):identity(p) for p in sorted(folder.rglob('*')) if p.is_file()},"solver_calls":0,"reason_no_calls":"final_check constructs compiled solver before entering its solve loop; retained compilation failed and returned unavailable with empty rows.","parity_available":False,"viability":"UNAVAILABLE","retry_performed":False}
    pi_manifest=obj("docs/computation/a1_ext/pi_manifest.json")
    auth=obj("docs/computation/a1_ext/final_readiness/authorization.template.json")
    assert pi_manifest["configurations"]==["A","B","C"] and not pi_manifest["optional_jit"]["selected"]
    assert not pi_manifest["optional_jit"]["locally_viable"] and not pi_manifest["compiler_required_for_selected_configurations"]
    assert pi_manifest["source_manifest_sha256"]==report["source_manifest_sha256"]
    assert auth["manifest_sha256"]==sha(blob("docs/computation/a1_ext/pi_manifest.json"))
    assert auth["resource_limits"]==pi_manifest["proposed_future_resource_limits"]
    assert auth["status"]=="PREPARED_NOT_AUTHORIZED"
    report["Pi_gate"]=dict(selected=pi_manifest["configurations"],authorization_template_bound=True,compiler_required=False,resource_limits=auth["resource_limits"])
    report["findings"]=[
        {"id":"R1","consequential":True,"source":"experiments/a1_ext/benchmark.py::complete","finding":"invocation_counts increments even when prepare fails before any backend call. A later actual first solver invocation is mislabeled same_retained_warm_seed.","requested_correction":"Use a monotonic actual backend-call count to partition real invocations, and explicitly label failures with no backend call."},
        {"id":"R2","consequential":True,"source":"experiments/a1_ext/benchmark.py::complete","finding":"Per-fixture pid reuse plus plan_id-only failure lookup can attach an earlier fixture cost to a current failure (for example repetitions=1).","requested_correction":"Use a per-attempt preparation-list boundary or unique identity, keeping cost absent if that attempt did not append a cost."}
    ]
    report["audit_passed"]=True;report["review_disposition"]="REQUIRES_CORRECTION"
except BaseException:
    report["audit_passed"]=False;report["failure"]=traceback.format_exc()
finally:
    report["wall_s"]=time.perf_counter()-start
    (OUT/"audit_initial_result.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("audit_passed","wall_s")}))
    if "failure" in report:print(report["failure"])
raise SystemExit(0 if report["audit_passed"] else 1)
