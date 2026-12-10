"""Resolve exact physical release authority and every prospective quality comparison."""
import io
import json
import math
from pathlib import Path
import subprocess
import tarfile
import time
import traceback

start=time.perf_counter()
ROOT=Path(__file__).resolve().parents[5]
OUT=Path(__file__).resolve().parent
REV="ffe3174e2e1f9c663c116d78b44ab7876b0d630d"
report={"reviewed_revision":REV,"numerical_imports_or_execution":False}
def close(a,b):
    assert len(a)==len(b) and all(abs(x-y)<2e-11 for x,y in zip(a,b)),(a,b)
def rms(v):return math.sqrt(sum(x*x for x in v)/len(v))
try:
    archive=subprocess.check_output(["git","show",REV+":docs/computation/a1_ext/evidence/retained_work.tar.gz"],cwd=ROOT)
    prior=json.loads((OUT/"audit_result.json").read_text())
    assert prior["passed"]
    rows=[]
    with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
        load=lambda n:json.load(tf.extractfile("computational_a1_ext/"+n))
        analysis=load("screen_20261210/analysis.json")
        for name in sorted(analysis["cases"]):
            base="screen_20261210/"+name+"/"
            raw=load(base+"raw.json")
            journal=[json.loads(l) for l in tf.extractfile("computational_a1_ext/"+base+"execution.jsonl")]
            contexts={r["payload"]["context"]["plan_id"]:r["payload"] for r in journal if r["kind"]=="release_context"}
            count=0
            for p in raw["plans"]:
                state=next(r for r in raw["states"] if abs(r["time"]-p["release_time"])<1e-10)
                close(p["source_state"],[state[k] for k in ("vx","vy","r","e_psi","s_abs","e_y")])
                if p["plan_id"]:
                    context=contexts[p["plan_id"]]
                    close(context["context"]["state"],p["source_state"])
                    close(context["tracker_previous"],context["context"]["prefix"]["applied_control"])
                    if name[-1] in "CEFG":close(p["predicted_previous_control"],context["context"]["prefix"]["applied_control"])
                    during=[r for r in raw["states"] if p["release_time"]<=r["time"]<p["completion_time"]-1e-10]
                    assert during and all(r["plan_id"]==p["plan_id"]-1 for r in during)
                    if p["completed"]:assert p["actual_state"][4]>p["source_state"][4]
                else:close(p["predicted_previous_control"],[0,0])
                count+=1
            rows.append({"case":name,"authoritative_source_states":count,"applied_input_chronology":True,"prior_plan_active_during_solve":True,"initial_state":raw["initial_state"]})
        for segment in ("G2G10_straight","G2G10_braking"):
            initials=[r["initial_state"] for r in rows if r["case"].startswith(segment)]
            assert len(initials)==6 and all(x==initials[0] for x in initials)
    metrics=prior["case_metrics"]
    comparisons={}
    for variant in "EFG":
        report_rows={}
        for metric in ("state_jump","input_jump","desired_jump","applied_jump","mean_iterations","mean_ready_s"):
            vals=lambda v:[metrics[s+"-"+v][metric] for s in ("G2G10_straight","G2G10_braking")]
            pool=(lambda v:sum(v)/len(v)) if metric.startswith("mean_") else rms
            a,b=pool(vals("C")),pool(vals(variant));ok=b<=1.1*a if a>0 else b==0
            assert ok and analysis["initial_scores"][variant]["comparisons"][metric]["status"]=="PASS"
            report_rows[metric]={"baseline":a,"candidate":b,"passed":ok}
        for channel in ("vx","vy","r","e_psi","e_y"):
            vals=lambda v:[metrics[s+"-"+v]["tracking_rms"][channel] for s in ("G2G10_straight","G2G10_braking")]
            a,b=rms(vals("C")),rms(vals(variant));ok=b<=1.1*a if a>0 else b==0
            assert ok and analysis["initial_scores"][variant]["comparisons"]["tracking_"+channel]["status"]=="PASS"
            report_rows["tracking_"+channel]={"baseline":a,"candidate":b,"passed":ok}
        comparisons[variant]=report_rows
    report.update(passed=True,authority=rows,quality_comparisons=comparisons)
except BaseException:
    report.update(passed=False,failure=traceback.format_exc())
finally:
    report["wall_s"]=time.perf_counter()-start
    (OUT/"audit_authority_result.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("passed","wall_s")}))
    if "failure" in report:print(report["failure"])
raise SystemExit(0 if report["passed"] else 1)
