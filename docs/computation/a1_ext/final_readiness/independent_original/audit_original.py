"""Immutable original-candidate review: stdlib retained-data audit, no imported controller."""
import ast
import bisect
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import subprocess
import tarfile
import time
import traceback

REV = "ffe3174e2e1f9c663c116d78b44ab7876b0d630d"
RUN = "625009831a9abd1f4dbfdc19507eda7ee4802070"
FINAL = "e26dbc3cc000d7047be27134b70d1dae78684e70"
ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
started = time.perf_counter()
report = {"reviewed_revision": REV, "executed_revision": RUN, "final_implementation": FINAL,
          "numerical_imports": False, "tests_or_optimizer_or_plant_executed": False}
cache = {}
sha = lambda b: hashlib.sha256(b).hexdigest()

def blobs(rev, paths):
    missing = sorted(set(p for p in paths if (rev, p) not in cache))
    if not missing:
        return
    raw = subprocess.check_output(["git", "cat-file", "--batch"], cwd=ROOT,
                                  input="".join(rev+":"+p+"\n" for p in missing).encode())
    offset = 0
    for p in missing:
        end = raw.index(b"\n", offset)
        header = raw[offset:end].split()
        assert len(header) == 3 and header[1] == b"blob", (rev, p, header)
        size = int(header[2]); offset = end+1
        cache[rev, p] = raw[offset:offset+size]; offset += size+1

def blob(p, rev=REV):
    blobs(rev, [p]); return cache[rev, p]

def obj(p, rev=REV):
    return json.loads(blob(p, rev))

def close(a, b, tol=2e-11):
    if isinstance(a, (list, tuple)):
        assert len(a) == len(b), (len(a),len(b))
        for x,y in zip(a,b): close(x,y,tol)
    else:
        assert math.isfinite(a) and math.isfinite(b) and abs(a-b) <= tol, (a,b,tol)

def flat(v):
    if isinstance(v, list):
        return [x for a in v for x in flat(a)]
    if isinstance(v, dict) and "nonfinite" in v:
        return [float(v["nonfinite"])]
    return [v]

def bits(v):
    original = bytes.fromhex(v["float64_le_hex"])
    values = list(struct.unpack("<"+"d"*(len(original)//8), original))
    displayed = flat(v["values"])
    assert len(values)==len(displayed)
    for a,b in zip(values,displayed):
        assert a==b or math.isnan(a) and math.isnan(b)
        if math.isfinite(a):assert struct.pack("<d",a)==struct.pack("<d",b)
    return values

def sample(p,t):
    ts=p["timestamps"]; assert ts[0]-1e-10 <= t <= ts[-1]+1e-10
    t=min(max(t,ts[0]),ts[-1]);i=min(bisect.bisect_right(ts,t+1e-10)-1,len(p["controls"])-1)
    f=min(1,max(0,(t-ts[i])/(ts[i+1]-ts[i])))
    j=max(0,min(bisect.bisect_right(p["gain_times"],t+1e-10)-1,len(p["gains"])-1))
    return [[(1-f)*a+f*b for a,b in zip(p["states"][i],p["states"][i+1])],p["controls"][i],p["gains"][j]]

def suffix(p,t,offset=0):
    ts=[t]+[v for v in p["timestamps"] if v>t+1e-12] if t>p["timestamps"][0] else p["timestamps"]
    gt=[t]+[v for v in p["gain_times"] if v>t+1e-10] if t>p["timestamps"][0] else p["gain_times"]
    return {**p,"timestamps":[v+offset for v in ts],"states":[sample(p,v)[0] for v in ts],
            "controls":[sample(p,v)[1] for v in ts[:-1]],"gain_times":[v+offset for v in gt],
            "gains":[sample(p,v)[2] for v in gt]}

def wrap(x): return math.atan2(math.sin(x),math.cos(x))
def rms(xs): return math.sqrt(sum(x*x for x in xs)/len(xs))
def integral(t,c,w=.2):
    u=(t-c)/w
    return 0 if u<=-1 else w*.5*(u+1)**2 if u<=0 else w*(.5+u-.5*u*u) if u<1 else w

def run():
    manifest=obj("docs/computation/a1_ext/source_manifest.json")
    freeze=obj("docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json")
    pi=obj("docs/computation/a1_pi/source_manifest.json")
    a1=obj("docs/computation/a1/campaign_20261208/readiness/receipt.json")
    sets={"science":freeze["execution_source_sha256"],"original_A1":a1["execution_source_sha256"],
          "historical_Pi":pi["files"],"EXT":manifest["files"]}
    blobs(REV,[p for entries in sets.values() for p in entries])
    for label,entries in sets.items():
        for p,h in entries.items():
            if label=="historical_Pi" and p=="experiments/a1_pi/benchmark.py": continue
            assert sha(blob(p))==h,(label,p)
    report["source_sets"]={k:len(v) for k,v in sets.items()}
    report["source_manifest_sha256"]=sha(blob("docs/computation/a1_ext/source_manifest.json"))
    report["candidate_source_bindings"]=manifest["files"]
    assert report["source_sets"]==dict(science=467,original_A1=8,historical_Pi=29,EXT=17)
    assert sha(blob("experiments/a1_pi/benchmark.py"))!=pi["files"]["experiments/a1_pi/benchmark.py"]
    plan=obj("docs/computation/a1_ext/PLAN.json")
    archive_manifest=obj("docs/computation/a1_ext/evidence/manifest.json")
    archive=blob("docs/computation/a1_ext/evidence/retained_work.tar.gz")
    assert sha(archive)==archive_manifest["archive"]["sha256"] and len(archive)==archive_manifest["archive"]["bytes"]
    with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
        files={m.name.split("/",1)[1]:tf.extractfile(m).read() for m in tf.getmembers() if m.isfile()}
    assert set(files)==set(archive_manifest["files"])
    for p,b in files.items():
        assert dict(sha256=sha(b),bytes=len(b))==archive_manifest["files"][p],p
    report["archive"]={"sha256":sha(archive),"bytes":len(archive),"members":len(files),"uncompressed_bytes":sum(map(len,files.values()))}
    load=lambda p:json.loads(files[p])
    analysis=load("screen_20261210/analysis.json")
    report["tests"]={}
    for num,rev in (("02",RUN),("03",FINAL)):
        test=load("software"+num+"/test_result.json")
        seal=load("source_manifests/"+rev+".json")
        assert seal==obj("docs/computation/a1_ext/source_manifest.json",rev)
        assert test["exit_code"]==0 and test["source"]["manifest_sha256"]==sha(files["source_manifests/"+rev+".json"])
        blobs(rev,seal["files"])
        for p,h in seal["files"].items(): assert sha(blob(p,rev))==h
        assert test["observed_threads"]==1 and test["native"]["blas_threading_mode"]==1
        report["tests"][num]={"revision":rev,"result":test,"log":files["software"+num+".worker.log"].decode(),"seal_sha256":sha(files["source_manifests/"+rev+".json"])}
    current_tests=blob("tests/unit/test_a1_ext.py")
    old_tests=blob("tests/unit/test_a1_ext.py",RUN)
    defs=lambda b:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(b).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    olddef,newdef=defs(old_tests),defs(current_tests)
    assert all(newdef[n]==v for n,v in olddef.items())
    assert blob("tests/unit/test_a1_pi.py")==blob("tests/unit/test_a1_pi.py",RUN)
    assert blob("tests/unit/test_a1_ext.py")==blob("tests/unit/test_a1_ext.py",FINAL)
    report["test_applicability"]={"old_test_bodies_unchanged":len(olddef),"added_test_bodies":sorted(set(newdef)-set(olddef)),
                                  "Pi_test_bytes_unchanged":True,"all_final_test_bytes_sealed":True}
    report["development_failure"]={"log_sha256":sha(files["software01/pytest.log"]),"log_tail":files["software01/pytest.log"].decode().splitlines()[-6:]}
    initial_analysis=load("analysis_initial/exit.json");recovered=load("analysis_recovered/exit.json")
    report["analysis_failure_and_recovery"]={"initial":initial_analysis,"recovered":recovered}
    assert initial_analysis["supervisor"]["reason"]=="supervisor_timeout"
    assert recovered["supervisor"]["returncode"]==0
    Q=[4,4,1,200,0,200];R=[25,1];names=["vx","vy","r","e_psi","s_abs","e_y"]
    allmetrics={};totals=dict(cases=0,backend=0,admitted=0,handoffs=0,states=0,controls=0)
    common={};native_imports={};maxraw=0;maxvar=0;maxresidual=0
    for segment in plan["initial_segments"]:
        for variant in plan["variants"]:
            case=segment+"-"+variant;base="screen_20261210/"+case+"/"
            rows=[json.loads(l) for l in files[base+"execution.jsonl"].splitlines()]
            assert [r["sequence"] for r in rows]==list(range(len(rows)))
            by={}
            for r in rows:by.setdefault(r["kind"],[]).append(r["payload"])
            raw=load(base+"raw.json");summary=load(base+"summary.json");ex=load(base+"exit.json")
            assert summary["pass_gate"] and ex["task_disposition"]["pass_gate"]
            assert load(base+"evidence_reconciliation.json")["passed"]
            assert raw["failure"] is None and raw["stop_reason"]=="duration" and abs(raw["end_time"]-.65)<1e-12
            assert raw["pending_at_end"] and raw["startup_packet_accepted"]
            assert not any(raw[k] for k in ("fallbacks","misses","codriver_misses"))
            assert len(raw["handoffs"])==5 and all(h["accepted"] for h in raw["handoffs"])
            saved={};completions={r["plan_id"]:r for r in by["preparation_completion"]}
            for c in by["checkpoint"]:
                for k,v in c["records"].items(): saved.setdefault(k,[]).extend(v)
            saved["plans"]=[completions.get(p["plan_id"],p) for p in saved["plans"]]
            assert all(v==raw[k] for k,v in saved.items())
            assert by["checkpoint"][-1]["physical_state"]==raw["terminal_state"]["state"]
            assert by["identity"][0]["plan"]==plan and by["identity"][0]["source"]["revision"]==RUN
            config=by["configuration"][0];native=config["native"]
            assert native["observed_threads"]==1 and native["native"]["blas_threading_mode"]==1
            common.setdefault(segment,{k:config[k] for k in ("parameters","config","solver_options","bounds")})
            assert common[segment]=={k:config[k] for k in ("parameters","config","solver_options","bounds")}
            for mod,entry in native["imported_repository_modules"].items():
                relative=entry["path"].split(str(ROOT)+"/",1)[-1]
                native_imports[relative]=entry["sha256"]
            costs={r["cost"]["plan_id"]:r for r in by["preparation_cost"]}
            contexts={r["context"]["plan_id"]:r for r in by["release_context"]}
            bindings={r["plan_id"]:r["binding"] for r in by.get("continuity_binding",[])}
            optimizers={r["plan_id"]:r for r in by["optimizer_output"]}
            backends={r["plan_id"]:r["record"] for r in by["original_backend"]}
            assert len(backends)==len(optimizers)==len(costs)==len(raw["plans"])==7
            for pid,b in backends.items():
                for v in b["request"].values():bits(v)
                for v in b["answer"].values():bits(v)
                p=bits(b["request"]["p"]);z=bits(b["answer"]["x"]);g=bits(b["answer"]["g"])
                o=optimizers[pid];a=o["diagnostics"]["optimizer_output_admission"]
                assert a["accepted"] and a["downstream_domain_passed"] and a["original_float64_le_hex"]==b["answer"]["x"]["float64_le_hex"]
                admitted=bits(o["admitted_decision"])
                assert all(admitted[i]==z[i] for i in range(len(z)) if i!=4)
                assert admitted[4]==p[4]
                close(z[:6],[p[i]+g[i] for i in range(6)])
                bounds={k:bits(config["bounds"][k]) for k in config["bounds"]}
                cv=max([0]+[max(lo-v,v-hi,0) for v,lo,hi in zip(g,bounds["lbg"],bounds["ubg"])])
                vv=max([0]+[max(lo-v,v-hi,0) for v,lo,hi in zip(z,bounds["lbx"],bounds["ubx"])])
                close(cv,a["raw_feasibility"]["constraint_violation"],1e-12);close(vv,a["raw_feasibility"]["variable_violation"],1e-12)
                maxraw=max(maxraw,cv);maxvar=max(maxvar,vv)
                assert cv<=1e-6 and vv<=1e-8 and a["restored_feasibility"]["passed"]
                close(p[:6],costs[pid]["cost"]["event"]["predicted_state"])
                close(p[6:8],costs[pid]["cost"]["event"]["predicted_previous_control"])
                if variant in "CEFG":close(p[:6],costs[pid]["cost"]["event"]["source_state"])
                c=costs[pid]["cost"]
                for clock in ("wall_s","cpu_s"):
                    close(c["solution_ready_controller"][clock],c["instrumented_ready"][clock]-c["evidence_only"][clock])
                    assert c["solution_ready_controller"][clock]>0 and b[clock]>=0
                if variant in "CEFG":assert c["forward_predictor_wall_s"]==0
                if pid and variant=="B":assert c["required_capture"]["wall_s"]>0 and c["forward_predictor_wall_s"]>=c["required_capture"]["wall_s"]
                if variant in "EFG":
                    binding=bindings[pid];estimate=costs[pid]["cost"]["event"]["estimated_delay"]
                    old=None if pid==0 else contexts[pid]["context"]["packet"]
                    expected_x=[[0.0]*6 for _ in range(9)];expected_u=[[0.0]*2 for _ in range(8)];wx=[0.0]*9;wu=[0.0]*8
                    t=costs[pid]["cost"]["release_time"]
                    for k in range(9):
                        sx=0 if k==0 else max(0,1-abs(k*.1-estimate)/.2)
                        su=(integral((k+1)*.1,estimate)-integral(k*.1,estimate))/.1 if k<8 else 0
                        if not sx and not su:continue
                        if old is None or t+k*.1<old["timestamps"][0]-1e-10 or t+k*.1>old["timestamps"][-1]+1e-10:continue
                        x,u,_=sample(old,t+k*.1);expected_x[k]=x;wx[k]=sx
                        if k<8:expected_u[k]=u;wu[k]=su
                    close(binding["old_states"],expected_x);close(binding["old_inputs"],expected_u);close(binding["state_weights"],wx);close(binding["input_weights"],wu)
                    payload=flat(expected_x)+flat(expected_u)+wx+wu;close(p[123:],payload)
                    jx=sum(wx[k]*sum(q*(wrap(admitted[k*6+i]-expected_x[k][i]) if i==3 else admitted[k*6+i]-expected_x[k][i])**2 for i,q in enumerate(Q)) for k in range(9))
                    ju=sum(wu[k]*sum(r*(admitted[54+k*2+i]-expected_u[k][i])**2 for i,r in enumerate(R)) for k in range(8))
                    scales=plan["settings"][variant];components=o["diagnostics"]["objective_components"]
                    close(components["inter_trajectory_state"],scales[0]*jx,2e-10);close(components["inter_trajectory_input"],scales[1]*ju,2e-10)
                    assert len(p)==210
                else:assert len(p)==123
            packets={p["plan_id"]:p for p in raw["packets"]};active={0:packets[0]};diags=by["handoff_diagnostics"]
            assert len(diags)==5 and all("unavailable" not in d for d in diags)
            for event,d,h in zip(by["handoff"],diags,raw["handoffs"]):
                candidate=event["candidate"];mapping=candidate.get("alignment");t=h["time"];pid=h["plan_id"]
                tau=t if mapping is None else mapping["original_nominal_time"]
                offset=0 if mapping is None else mapping["retiming_offset_s"]
                new=suffix(packets[pid],tau,offset);active[pid]=new
                old=active[d["old_plan_id"]];a,ua,ka=sample(old,t);b,ub,kb=sample(new,t)
                close(d["old_state"],a);close(d["new_state"],b);close(d["old_input"],ua);close(d["new_input"],ub);close(d["old_gain"],ka);close(d["new_gain"],kb)
                dx=[x-y for x,y in zip(b,a)];dx[3]=wrap(dx[3]);du=[x-y for x,y in zip(ub,ua)]
                close(d["nominal_state_jump"],dx);close(d["nominal_input_jump"],du)
                close(d["normalized_state_jump"],math.sqrt(sum(q*x*x for q,x in zip(Q,dx))));close(d["normalized_input_jump"],math.sqrt(sum(r*x*x for r,x in zip(R,du))))
                for i in range(2):
                    residual=d["desired_command_jump"][i]-du[i]-d["state_reference_effect"][i]-d["gain_effect"][i]
                    maxresidual=max(maxresidual,abs(residual));assert abs(residual)<1e-12
                if mapping:
                    assert all(y[4]>x[4] for x,y in zip(packets[pid]["states"],packets[pid]["states"][1:]))
                    close(sample(packets[pid],tau)[0][4],h["physical_state"][4])
                    close(mapping["retained_horizon_s"],new["timestamps"][-1]-t)
            for c in raw["controls"]:
                x,u,_=sample(active[c["plan_id"]],c["time"])
                close(x,[c["reference_"+n] for n in names]);close(u,[c["nominal_delta"],c["nominal_a_cmd"]])
            derived=analysis["cases"][case];m=derived["metrics"]
            metrics={k:rms([d[f] for d in diags]) for k,f in [("state_jump","normalized_state_jump"),("input_jump","normalized_input_jump"),("desired_jump","normalized_desired_jump")]}
            jumps=[]
            for h in diags:
                first=next(c for c in raw["controls"] if c["plan_id"]==h["plan_id"] and c["time"]>=h["time"]-1e-10)
                previous=[c for c in raw["controls"] if c["application_time"]<first["application_time"]-1e-10][-1]
                delta=[first[k]-previous[k] for k in ("delta","a_cmd")];jumps.append(math.sqrt(sum(r*v*v for r,v in zip(R,delta))))
            metrics["applied_jump"]=rms(jumps)
            metrics["mean_iterations"]=sum(c["cost"]["iterations"] for c in costs.values())/7
            metrics["mean_ready_s"]=sum(c["cost"]["solution_ready_controller"]["wall_s"] for c in costs.values())/7
            for k,v in metrics.items():close(m[k],v)
            assert len(derived["tracking_errors"])==len(raw["states"])
            metrics["tracking_rms"]={n:rms([r[n] for r in derived["tracking_errors"]]) for n in names}
            for n,v in metrics["tracking_rms"].items():close(m["tracking_rms"][n],v)
            assert all(not s["boundary_violation"] for s in raw["states"])
            assert max(max(s["front_utilization"],s["rear_utilization"]) for s in raw["states"])<=1+1e-9
            assert min(s["reserve"] for s in raw["reserves"])>0
            assert derived["diagnostic_coverage_complete"]
            allmetrics[case]=metrics
            for k,v in dict(cases=1,backend=7,admitted=7,handoffs=5,states=len(raw["states"]),controls=len(raw["controls"])).items():totals[k]+=v
    blobs(RUN,native_imports)
    for p,h in native_imports.items():assert sha(blob(p,RUN))==h,("import",p)
    report["actual_imported_sources"]=native_imports
    report["counts"]=totals;report["raw_constraint_violation_max"]=maxraw;report["raw_variable_violation_max"]=maxvar;report["decomposition_residual_max"]=maxresidual
    scores={}
    for v in "EFG":
        improvements={}
        for key in ("state_jump","input_jump"):
            base=rms([allmetrics[s+"-C"][key] for s in plan["initial_segments"]])
            candidate=rms([allmetrics[s+"-"+v][key] for s in plan["initial_segments"]])
            improvement=(base-candidate)/base;improvements[key]=improvement
            close(analysis["initial_scores"][v]["benefits"][key]["relative_improvement"],improvement)
        assert max(improvements.values())<.2 and not analysis["initial_scores"][v]["viable"]
        scores[v]=improvements
    assert analysis["requested_heldout"]==[] and analysis["pi_configurations"]==["A","B","C"]
    assert obj("docs/computation/a1_ext/pi_manifest.json")["configurations"]==["A","B","C"]
    report["negative_selection_independently_recomputed"]=scores
    report["case_metrics"]=allmetrics
    report["ledger"]=load("ledger.json")
    report["scope_limitations"]=["Full symbolic dynamics/admission and periodic reference interpolation were not numerically re-evaluated; exact unchanged implementation, retained domain records and sealed tests were audited.","Tracking RMS was recomputed from all source-bound recorded error rows; raw handoff/input/admission/timing/selection arithmetic was independently reconstructed.","Future launcher/JIT changes after original candidate are outside this review."]
    report["passed"]=True

try:
    run()
except BaseException:
    report["passed"]=False;report["failure"]=traceback.format_exc()
finally:
    report["wall_s"]=time.perf_counter()-started
    (OUT/"audit_result.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("passed","wall_s")}))
    if "failure" in report:print(report["failure"])
raise SystemExit(0 if report["passed"] else 1)
