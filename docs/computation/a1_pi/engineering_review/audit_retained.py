"""Independent stdlib-only retained-data arithmetic and provenance audit; no simulation."""
import ast
import bisect
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tarfile
from time import perf_counter

start = perf_counter()
ROOT = Path(__file__).resolve().parents[4]
DOC = ROOT / "docs/computation/a1_pi"
OUT = Path(__file__).resolve().parent
digest = lambda b: hashlib.sha256(b).hexdigest()
read = lambda p: json.loads(p.read_text())
report = {"scope": "Read-only stdlib raw-data audit; no optimizer, forecast, plant or numerical-library import", "assumptions": ["Use recorded original-to-active-suffix mapping, not historical wall-time packet trimming", "Absolute progress is canonical unwrapped s_abs; no modulo alignment", "Four chronology cases are inherited controlled software checks, not new scientific evidence"]}

def close(a, b, tol=1e-12):
    if isinstance(a, (list, tuple)):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            close(x, y, tol)
    else:
        assert math.isfinite(a) and math.isfinite(b) and abs(a-b) <= tol, (a, b)

def sample(p, t):
    times = p["timestamps"]
    assert times[0] - 1e-10 <= t <= times[-1] + 1e-10
    t = min(max(t, times[0]), times[-1])
    i = min(bisect.bisect_right(times, t + 1e-10)-1, len(p["controls"])-1)
    alpha = min(1, max(0, (t-times[i])/(times[i+1]-times[i])))
    x = [(1-alpha)*a + alpha*b for a,b in zip(p["states"][i], p["states"][i+1])]
    j = max(0, min(bisect.bisect_right(p["gain_times"], t+1e-10)-1, len(p["gains"])-1))
    return x, p["controls"][i], p["gains"][j]

with tarfile.open(DOC / "evidence/retained_work_final.tar.gz") as tf:
    load = lambda n: json.load(tf.extractfile(n))
    prefix = "smoke_20261209_execution/"
    raw = load(prefix + "evidence/raw.json")
    summary = load(prefix + "segment_summary.json")
    invocation = load(prefix + "invocation.json")
    original_exit_bytes = tf.extractfile(prefix+"exit.json").read()
    original_exit = json.loads(original_exit_bytes)
    status = load(prefix+"evidence/evidence_status.json")
    journal = [json.loads(line) for line in tf.extractfile(prefix+"evidence/execution.jsonl")]
    failed_setup_log = tf.extractfile("smoke_20261209/worker.worker.log").read().decode()
    assert "FileNotFoundError" in failed_setup_log and "execution.jsonl" in failed_setup_log
    assert load("smoke_20261209/invocation.json")["revision"] == "cd4961fad949dce072cdc73f3064105f8b388b5f"
    assert load("smoke_20261209/exit.json")["returncode"] == 1
    report["setup_failure"] = {"revision": "cd4961fad949dce072cdc73f3064105f8b388b5f", "phase": "ExecutionEvidence construction before runner.run", "optimizer_invocations": 0, "physical_steps": 0, "preserved": True}
    assert invocation["revision"] == "d5b0992597ce6b1444c7b86c298270a89119c1fd"
    assert [r["sequence"] for r in journal] == list(range(len(journal)))
    assert status["raw_result_reconciled"] and not status["unavailable_in_flight_data"] and not status["torn_final_record"]
    saved, completions = {}, {}
    for row in journal:
        if row["kind"] == "checkpoint":
            for name, rows in row["payload"]["records"].items():
                saved.setdefault(name, []).extend(rows)
        elif row["kind"] == "preparation_completion":
            event = row["payload"]
            completions[event["plan_id"]] = event
    saved["plans"] = [completions.get(p["plan_id"], p) for p in saved["plans"]]
    assert all(rows == raw[key] for key, rows in saved.items())
    checkpoints = [r["payload"] for r in journal if r["kind"] == "checkpoint"]
    assert checkpoints[-1]["physical_time"] == raw["terminal_state"]["time"] == .65
    assert checkpoints[-1]["physical_state"] == raw["terminal_state"]["state"]
    assert raw["failure"] is None and raw["stop_reason"] == "duration" and raw["pending_at_end"]
    assert len(raw["plans"]) == 4 and len(raw["handoffs"]) == 2 and all(h["accepted"] for h in raw["handoffs"])
    assert not any(raw[k] for k in ("fallbacks", "misses", "codriver_misses"))
    packets = {p["plan_id"]: p for p in raw["packets"]}
    suffixes = read(DOC / "evidence/derived_active_suffixes.json")
    active = {0: packets[0]}
    alignment_rows = []
    for row, handoff in zip(suffixes, raw["handoffs"]):
        p, mapping, q = row["original_packet"], row["alignment"], row["derived_active_suffix"]
        assert p == packets[row["plan_id"]]
        s = handoff["physical_state"][4]
        progress = [x[4] for x in p["states"]]
        assert all(b > a for a,b in zip(progress, progress[1:]))
        i = bisect.bisect_right(progress, s)-1
        fraction = (s-progress[i])/(progress[i+1]-progress[i])
        tau = p["timestamps"][i] + fraction*(p["timestamps"][i+1]-p["timestamps"][i])
        offset = handoff["time"]-tau
        assert i == mapping["original_segment"]
        close([fraction,tau,offset], [mapping["segment_fraction"],mapping["original_nominal_time"],mapping["retiming_offset_s"]])
        original_times = [tau] + [t for t in p["timestamps"] if t > tau+1e-12]
        close(q["timestamps"], [t+offset for t in original_times])
        close(q["states"], [sample(p,t)[0] for t in original_times])
        close(q["controls"], [sample(p,t)[1] for t in original_times[:-1]])
        gain_keep = [j for j,t in enumerate(p["gain_times"]) if t > tau+1e-10]
        close(q["gain_times"], [tau+offset]+[p["gain_times"][j]+offset for j in gain_keep])
        close(q["gains"], [sample(p,tau)[2]]+[p["gains"][j] for j in gain_keep])
        close(q["curvatures"], [p["curvatures"][max(0,min(bisect.bisect_right(p["timestamps"],t+1e-10)-1,len(p["curvatures"])-1))] for t in original_times])
        close(handoff["nominal_state"],q["states"][0])
        error = [a-b for a,b in zip(handoff["physical_state"],q["states"][0])]
        error[3] = math.atan2(math.sin(error[3]),math.cos(error[3]))
        close(error, [handoff["error_"+k] for k in ("vx","vy","r","e_psi","s_abs","e_y")])
        assert abs(error[4]) < 1e-12
        assert p["timestamps"][0] == p["planner_release_time"]
        active[row["plan_id"]] = q
        alignment_rows.append({"plan_id":row["plan_id"],"segment":i,"fraction":fraction,"clipped_duration_s":tau-p["timestamps"][0],"retained_horizon_s":q["timestamps"][-1]-handoff["time"],"six_channel_errors":error})
    for control in raw["controls"]:
        x, u, gains = sample(active[control["plan_id"]], control["time"])
        close(x,[control["reference_"+k] for k in ("vx","vy","r","e_psi","s_abs","e_y")])
        close(u,[control["nominal_delta"],control["nominal_a_cmd"]])
    backends = {r["payload"]["plan_id"]:r["payload"]["record"] for r in journal if r["kind"] == "original_backend"}
    plan_rows = []
    for plan in raw["plans"]:
        t = plan["release_time"]
        state = next(s for s in raw["states"] if abs(s["time"]-t)<1e-10)
        expected_state = [state[k] for k in ("vx","vy","r","e_psi","s_abs","e_y")]
        close(plan["source_state"], expected_state)
        close(plan["predicted_state"], expected_state)
        close(backends[plan["plan_id"]]["request"]["p"]["values"][:6], expected_state)
        if plan["plan_id"]:
            # The new zero-latency codriver request remains pending at release;
            # its same-timestamp latch occurs only in the next runner iteration.
            assert plan["release_command_pending"] and abs(plan["pending_application_time"]-t)<1e-10
            applied = [c for c in raw["controls"] if c["application_time"] < t-1e-10][-1]
            close(plan["predicted_previous_control"],[applied["delta"],applied["a_cmd"]])
            close(backends[plan["plan_id"]]["request"]["p"]["values"][6:8],plan["predicted_previous_control"])
            if plan["completed"]:
                assert plan["actual_state"][4] > plan["source_state"][4]
            during = [r for r in raw["states"] if t <= r["time"] < plan["completion_time"]-1e-10]
            assert during and all(r["plan_id"] == plan["plan_id"]-1 for r in during)
        plan_rows.append({"plan_id":plan["plan_id"],"release_time":t,"completion_time":plan["completion_time"],"completed":plan.get("completed"),"source_is_authoritative":True,"initial_request_is_source":True,"previous_input_is_applied":True})
    overlay = read(DOC/"evidence/supervisor_reconciliation.json")
    assert overlay["original_exit_sha256"] == digest(original_exit_bytes)
    disposition = overlay["disposition"]
    assert all(disposition[k] == v for k,v in original_exit.items())
    assert original_exit["scientific_pass"] is False
    assert disposition["task_disposition"]["scientific_pass"] is True
    assert disposition["task_disposition"]["evidence_status"] == status
    report["smoke"] = {"revision":invocation["revision"],"reconciled_counts":{k:len(v) for k,v in saved.items()},"journal_records":len(journal),"control_rows_reconciled":len(raw["controls"]),"plans":plan_rows,"alignments":alignment_rows,"resource_wrapper_original_false_preserved":True,"task_disposition_reconciled":True,"scope":"Mechanics only, low utilization, two handoffs, 0.65 s. No comparative/operational qualification."}
    report["retained_environment"] = load(prefix+"summary.json")["environment_before"]

snapshots = read(DOC/"fixtures/snapshots.json")
old = ROOT/"docs/computation/a1/campaign_20261208/results"
old_manifest = read(old/"manifest.json")
fixture_rows=[]
for point in ("CE5","G2G10"):
    name=point+"-A"; archive=old/(name+"_evidence.tar.gz")
    assert digest(archive.read_bytes()) == old_manifest["artifacts"][archive.name]["sha256"] == snapshots["source_archives"][archive.name]
    with tarfile.open(archive) as tf:
        raw=json.load(tf.extractfile(name+"/raw.json"));contexts={};admitted={}
        for line in tf.extractfile(name+"/execution.jsonl"):
            row=json.loads(line);p=row["payload"]
            if row["kind"] == "release_context":contexts[p["context"]["plan_id"]]=p
            elif row["kind"] == "optimizer_output":admitted[p["plan_id"]]=p["admitted_states_controls_slacks"]
    packets={p["plan_id"]:p for p in raw["packets"]};handoffs={p["plan_id"]:p for p in raw["handoffs"] if p["accepted"]}
    for fixture in (s for s in snapshots["snapshots"] if s["point"]==point):
        pid=fixture["source_plan_id"]
        assert fixture["release"]==contexts[pid] and fixture["preceding_release"]==contexts[pid-1]
        assert fixture["warm_seed"]==[v["values"] for v in admitted[pid-1]]
        assert fixture["clip_solution"]==contexts[pid]["context"]["packet"] and fixture["gain_solution"]==packets[pid]
        assert fixture["clip_actual_state"]==handoffs[pid]["physical_state"] and fixture["clip_time"]==handoffs[pid]["time"]
        assert contexts[pid]["context"]["prefix"]["release_time"] < raw["lap_times"][0]
        fixture_rows.append({"id":fixture["id"],"source_case":name,"source_plan_id":pid,"context_seed_packet_handoff_equal_to_retained_source":True})
report["fixtures"]={"count":len(fixture_rows),"rows":fixture_rows,"selection":"A-only first-lap feature selection; no B/C outcome filtering, as implemented at fixtures.py:46-69"}

old_test = subprocess.check_output(["git","show","cd4961fad949dce072cdc73f3064105f8b388b5f:tests/unit/test_a1_pi.py"],cwd=ROOT)
receipt2=read(DOC/"checks/software02_result.json")
assert digest(old_test)==receipt2["source_sha256"]["tests/unit/test_a1_pi.py"]
node = lambda text,name:next(n for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
dump = lambda n:ast.dump(n,include_attributes=False)
names=["test_C_chronology_with_unchanged_runner","forbid_solver_and_plant"]
for name in names:assert dump(node(old_test,name))==dump(node((ROOT/"tests/unit/test_a1_pi.py").read_text(),name))
dependencies=["experiments/a1_pi/handoff.py","experiments/a1_pi/preparation.py","tests/conftest.py","src/apex/control/mpc/controller.py","src/apex/control/mpc/problem.py","src/apex/control/trajectory/planner.py","src/apex/control/trajectory/packet.py","src/apex/control/trajectory/tracker.py","src/apex/simulation/asynchronous.py","src/apex/physics_v2/plant.py","src/apex/physics_v2/symbolic.py","src/apex/physics_v2/tire.py","pyproject.toml","uv.lock"]
assert not subprocess.check_output(["git","diff","--name-only","cd4961fad949dce072cdc73f3064105f8b388b5f","HEAD","--",*dependencies],cwd=ROOT,text=True).strip()
report["inherited_chronology"]={"receipt":"checks/software02_result.json","exact_recovered_test_revision":"cd4961fad949dce072cdc73f3064105f8b388b5f","recovered_test_module_sha256":digest(old_test),"current_body_and_guard_equal":True,"current_body_sha256":digest(dump(node(old_test,names[0])).encode()),"unchanged_dependencies":dependencies,"native":receipt2["native"],"preflight_passed":receipt2["preflight"]["passed"],"current_versions_record":"audit_current_result.json", "scope":"Four inherited controlled chronology cases: zero/injected/measured latency and skipped fixed deadline. No fresh physical reproduction."}
report["elapsed_s"]=perf_counter()-start
with (OUT/"audit_retained_result.json").open("x") as stream:
    json.dump(report,stream,indent=2);stream.write("\n")
print(json.dumps({"passed":True,"elapsed_s":report["elapsed_s"],"fixture_count":len(fixture_rows),"control_rows":report["smoke"]["control_rows_reconciled"]}))
