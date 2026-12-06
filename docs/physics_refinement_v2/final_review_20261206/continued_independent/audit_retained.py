"""Independent continued Engineering Review: retained-data arithmetic only.

No numerical third-party imports, solver, preprocessing, dynamics propagation,
tests, or tracked-file mutations. Large evidence is read in place, never copied.
The cyclic spline implementation is reused from the prior independent review;
all populations and reconciliation below are rebuilt from original raw evidence.
"""
import ast
import bisect
import csv
import hashlib
import json
import math
import struct
import subprocess
import tarfile
import traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/private/tmp/apex-v2-final-contract-20261204')
DOC = ROOT / 'docs/physics_refinement_v2/gamma2_20261205'
RAW = ROOT / 'results/physics_refinement_v2/gamma2_20261205'
OUT = ROOT / 'results/physics_refinement_v2/final_review_20261206/continued_independent'
DELIVERY = '6014c1b147c2b318fa23445df9d9bb49be8d775f'
SOURCE = '2d8697ed5ccb0decc8ec02979328808ae48e1c74'
ORIGINAL = '48897b200e7218253b6cdd30527b9bcc4751844b'
CONSERVATIVE = 'c19d98c01c90ee5b16cc8e41d2c82b4addd56001'
BASELINE = '48adbdf64d492592d15e23c917aca71fa58aa8a5'
NAMES = ['vx','vy','r','e_psi','s_abs','e_y']
CHECKS = 0


def check(value, message):
    global CHECKS
    CHECKS += 1
    if not value:
        raise AssertionError(message)


def load(path):
    return json.loads(Path(path).read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(2**20), b''):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    return subprocess.check_output(['git',*args], cwd=ROOT)


def pinned(revision, paths):
    p = subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,
                         stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    result = {}
    for path in paths:
        p.stdin.write((revision + ':' + path + '\n').encode());p.stdin.flush()
        head = p.stdout.readline().split()
        check(len(head)==3 and head[1]==b'blob',f'Git blob {revision}:{path}')
        data = p.stdout.read(int(head[2]));check(p.stdout.read(1)==b'\n','Git blob delimiter')
        result[path] = digest(data)
    p.stdin.close();check(p.wait()==0,'Git batch process exited')
    return result


def close(a,b,tol=1e-11):
    return abs(a-b)<=tol


def wrap(value):
    return (value+math.pi)%(2*math.pi)-math.pi


def stats(values):
    a=sorted(values)
    if not a:return None
    def q(frac):
        x=(len(a)-1)*frac;i=int(x)
        return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
    return dict(count=len(a),mean=sum(a)/len(a),median=q(.5),p95=q(.95),
                maximum=a[-1],minimum=a[0],total=sum(a))


def equivalent(a,b,tol=1e-11):
    if isinstance(a,dict):
        return isinstance(b,dict) and a.keys()==b.keys() and all(equivalent(v,b[k],tol) for k,v in a.items())
    if isinstance(a,list):
        return isinstance(b,list) and len(a)==len(b) and all(equivalent(x,y,tol) for x,y in zip(a,b))
    if isinstance(a,(float,int)) and not isinstance(a,bool) and isinstance(b,(float,int)):
        return abs(a-b)<=tol
    return a==b


# Reuse only the independently established standard-library interpolation class.
prior_code=DOC/'conservative_independent/audit_source.py'
tree=ast.parse(prior_code.read_text())
klass=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='PeriodicSpline')
exec(compile(ast.Module(body=[klass],type_ignores=[]),str(prior_code),'exec'))


def archive_check(record, inventory):
    p=ROOT/record['path'];check(sha(p)==record['sha256'],f'archive checksum {p}')
    expected={item['path']:item for item in inventory};seen=[];total=0
    with tarfile.open(p,'r:gz') as archive:
        for member in archive:
            check(member.isfile() and member.name in expected,f'archive member {member.name}')
            item=expected[member.name];stream=archive.extractfile(member);h=hashlib.sha256()
            for chunk in iter(lambda:stream.read(2**20),b''):h.update(chunk)
            check(member.size==item['bytes'] and h.hexdigest()==item['sha256'],f'archive member identity {member.name}')
            original=ROOT/member.name
            check(original.stat().st_size==item['bytes'] and sha(original)==item['sha256'],f'original member identity {member.name}')
            seen.append(member.name);total+=member.size
    check(len(seen)==len(expected) and set(seen)==set(expected),'complete unique archive inventory')
    return dict(path=record['path'],sha256=record['sha256'],members=len(seen),uncompressed_bytes=total)


def identities():
    check(git('rev-parse','HEAD').decode().strip()==DELIVERY,'exact corrected reviewed delivery')
    check(git('branch','--show-current').decode().strip()=='codex/physics-refinement-v2','branch')
    check(git('remote','get-url','origin').decode().strip()=='https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git','repository')
    for rev in (SOURCE,ORIGINAL,DELIVERY,CONSERVATIVE,BASELINE):
        check(git('cat-file','-t',rev).decode().strip()=='commit','actual commit '+rev)
    subprocess.run(['git','merge-base','--is-ancestor',SOURCE,DELIVERY],cwd=ROOT,check=True)
    freeze=load(DOC/'FREEZE_PROPOSAL.json');bindings=freeze['execution_source_sha256']
    check(len(bindings)==467 and freeze['source_revision']==SOURCE,'exact science manifest')
    for rev in (SOURCE,ORIGINAL,DELIVERY):check(pinned(rev,bindings)==bindings,'all467 immutable bindings '+rev)
    check(all(sha(ROOT/p)==h for p,h in bindings.items()),'current467 bindings')
    runtime_diff=git('diff','--name-only',SOURCE,DELIVERY,'--','src','scripts','configs','tests','pyproject.toml','uv.lock').decode().splitlines()
    check(not runtime_diff,'science-to-delivery has no runtime/config/test/dependency changes')
    p=load(ROOT/'configs/physics_refinement_v2/gamma2_execution_plan.json')
    check(p['source_sha256']==bindings,'activation exact source map')
    record=load(DOC/'validation_record.json')
    check(sha(ROOT/'configs/physics_refinement_v2/gamma2_execution_plan.json')==record['plan_sha256'],'plan identity')
    check(sha(DOC/'execution_source_snapshot.json')==record['source_snapshot_sha256'],'source snapshot identity')
    for path,h in record['planning_file_hashes'].items():check(sha(ROOT/path)==h,'Planning '+path)
    initial=dict(p['common_initial']);iid=initial.pop('id')
    check(digest(json.dumps(initial,sort_keys=True,separators=(',',':')).encode())==iid=='dc47ced1cb8e6b01537b893877c33f89170317dc325b59f654420591a0160659','common initial identity')
    for item in p['authority'].values():check(sha(ROOT/item['path'])==item['sha256'],'authority '+item['path'])
    receipts={}
    for name,item in record['review_receipts'].items():
        check(sha(ROOT/item['path'])==item['sha256'],'review receipt '+name)
        receipt=load(ROOT/item['path']);check(receipt['disposition']=='PASS' and not receipt['producer_implementation_participation'],'prior independent PASS '+name)
        folder=(ROOT/item['path']).parent
        for name2,h in receipt.get('artifact_sha256',{}).items():check(sha(folder/name2)==h,'review artifact '+name2)
        for path,h in receipt.get('report_and_evidence_sha256',{}).items():check(sha(ROOT/path)==h,'prior evidence '+path)
        if 'execution_source_sha256' in receipt:check(receipt['execution_source_sha256']==bindings,'prior readiness/motion full source map')
        receipts[name]=dict(revision=receipt['reviewed_revision'],receipt_sha256=item['sha256'],independent=True)
    # Confirm correction and preserve original stopped finding bytes.
    old_receipt=load(ROOT/'results/physics_refinement_v2/final_review_20261206/independent/receipt.json')
    for name,h in old_receipt['artifact_sha256'].items():
        check(sha(ROOT/'results/physics_refinement_v2/final_review_20261206/independent'/name)==h,'original partial review preserved '+name)
    for path in ['docs/physics_refinement_v2/gamma2_20261205/RESULTS.md','docs/physics_refinement_v2/FORMULATION.md','docs/CODEX_HANDOFF.md']:
        text=(ROOT/path).read_text();check('six urgent releases' in text or 'six urgent\nreleases' in text,'corrected urgent count '+path)
    check(sha(DOC/'analysis.json')=='ee158199824106cd4a5718c8644a91ab8a834bd3180045ead5ee3f7c67606201','unchanged original analysis')
    note=(ROOT/'docs/physics_refinement_v2/DEFERRED_MODELS.md').read_text()
    check('Constrained offline reconstruction' in note and 'does not prove' in note and 'No such' in note and 'CACHE retry' in note,'future-only constrained reconstruction note')
    doc_amendment=git('diff','--name-only','b1b71d0e1e17ad3b21223630d63b176c72e508e0',DELIVERY).decode().splitlines()
    check(doc_amendment==['docs/physics_refinement_v2/DEFERRED_MODELS.md'],'final successor is deferred-modeling prose only')
    archive=archive_check(record['archive'],record['output_inventory'])
    check(archive['members']==83 and archive['uncompressed_bytes']==338175555,'gamma2 exact archive complete')
    preservation=load(DOC/'preservation.json')
    protected=preservation['protected_V2_unchanged']
    for item in protected:check(sha(ROOT/item['path'])==item['sha256'],'protected V2 '+item['path'])
    check(pinned(CONSERVATIVE,[i['path'] for i in protected])=={i['path']:i['sha256'] for i in protected},'protected17 exact conservative source')
    archives=[]
    for item in preservation['old_archives_unchanged']:
        check(sha(ROOT/item['path'])==item['sha256'],'historical archive unchanged '+item['path']);archives.append(dict(path=item['path'],sha256=item['sha256']))
    for path,h in pinned(BASELINE,preservation['legacy_byte_identical']).items():check(sha(ROOT/path)==h,'legacy frozen source '+path)
    check(not git('diff','--name-only',CONSERVATIVE,SOURCE,'--','src','configs/vehicles','configs/planning/synthetic_grand_prix_v1').strip(),'prior conservative mathematics/parameters/reference unchanged')
    old=load(ROOT/'docs/physics_refinement_v2/recovery_20261205/validation_record.json')
    # Reuse the established independent conservative numerical audit only after
    # independently rehashing its complete original and continuation archives.
    old_archives=[archive_check(old[k],old[k]['members']) for k in ['prior_complete_G5_archive','new_complete_evidence']]
    cache=freeze['operating_points']['conservative']['cache'];check(sha(ROOT/cache['path'])==cache['file_sha256'],'exact selected conservative cache')
    data=load(ROOT/cache['path']);payload={k:v for k,v in data.items() if k!='sha256'}
    check(digest(json.dumps(payload,sort_keys=True,separators=(',',':')).encode())==cache['payload_sha256']==data['sha256'],'selected conservative cache payload')
    conservative_receipt=load(DOC/'conservative_independent/receipt.json')
    check(conservative_receipt['adoption']['cache_file_sha256']==cache['file_sha256'],'independent adoption exact cache')
    check(old['original_G5_executable']=='223c32efc81289791639df33e0c5caf3c4a7aa29' and old['G5_rerun_count']==0,'G5 original no-rerun record')
    return dict(source_members=467,scientific_source=SOURCE,reviewed_delivery=DELIVERY,
                corrected_ER01=True,archive=archive,prior_independent_reviews=receipts,
                protected_members=len(protected),historical_archives=archives,
                conservative_archives=old_archives,conservative_cache=cache,
                conservative_reuse='Exact independent receipt/evidence/archive integrity and unchanged src/vehicle/reference establish applicability; no reexecution.'),p,record


def reference():
    folder=ROOT/'configs/planning/task007b/gamma_2p000';manifest=load(folder/'planning_manifest.json')
    length=manifest['closed_track_length_m']
    with (folder/'planning_reference.csv').open() as stream:
        rows=[{k:float(row[k]) for k in ['s_track_m','e_y_ref_m','e_psi_ref_rad','v_ref_mps']} for row in csv.DictReader(stream)]
    x=[row['s_track_m'] for row in rows];x[-1]=length
    splines=[PeriodicSpline(x,[r[k] for r in rows]) for k in ['e_y_ref_m','e_psi_ref_rad']]
    speed=load(folder/'speed_polynomial.json');knots=speed['knots_m'];coef=speed['coefficients']
    def sample(progress):
        s=progress%length;i=max(0,min(len(knots)-2,bisect.bisect_right(knots,s)-1));d=s-knots[i]
        v=((coef[0][i]*d+coef[1][i])*d+coef[2][i])*d+coef[3][i]
        return [splines[0](s),wrap(splines[1](s)),v]
    return length,manifest,sample


def reconcile(action,raw,journal):
    saved={};completions={};counts=Counter();contexts=[];optimizer={};first=None;last=None;last_exit=None
    for sequence,line in enumerate((RAW/action/'execution.jsonl').open('rb')):
        check(line.endswith(b'\n'),action+' no torn record');r=json.loads(line)
        check(r['sequence']==sequence,action+' continuous journal sequence');kind,payload=r['kind'],r['payload'];counts[kind]+=1
        if kind=='checkpoint':
            if first is None:first=payload
            last=payload
            for name,rows in payload['records'].items():saved.setdefault(name,[]).extend(rows)
        elif kind=='preparation_completion':completions[payload['plan_id']]=payload
        elif kind=='legacy_A_release_context':contexts.append(payload)
        elif kind=='optimizer_output':optimizer[payload['plan_id']]=payload['diagnostics']
        elif kind=='worker_exit':last_exit=payload
    saved['plans']=[completions.get(row['plan_id'],row) for row in saved['plans']]
    for name,rows in saved.items():check(rows==raw[name],action+' complete raw array '+name)
    check(journal==raw['plans'],action+' journal plans identity')
    check(first['physical_time']==0 and first['physical_state']==raw['initial_state'] and first['applied_control']==[0.,0.] and first['active_plan_id'] is None and first['pending_preparation'] is None and first['pending_actuator'] is None,action+' clean reset checkpoint')
    check(last['physical_time']==raw['end_time'] and last['physical_state']==raw['terminal_state']['state'],action+' confirmed final checkpoint')
    check(last_exit.get('reconciled') is True,action+' original reconciled exit')
    for p in journal:
        d=optimizer[p['plan_id']]
        check(d['optimizer_output_admission']==p['optimizer_output_admission'] and d['iterations']==p['iterations'],action+' original prepacket optimizer evidence')
    return dict(records=sequence+1,record_kinds=dict(counts),arrays={name:len(rows) for name,rows in saved.items()}),contexts


def case(action,plan,length,manifest,ref,analysis):
    folder=RAW/action;raw=load(folder/'raw.json');summary=load(folder/'summary.json');journal=load(folder/'preparation_journal.json');telemetry=load(folder/'physics_telemetry.json')
    completed=load(folder/'completed.json');supervisor=load(RAW/(action+'.supervisor.json'));preflight=load(RAW/(action+'.preflight.json'));provenance=load(folder/'provenance.json')
    check(completed['summary']==summary and summary['pass_gate'] and all(summary['criteria'].values()),action+' original complete summary')
    check(supervisor['returncode']==0 and supervisor['reason']=='worker_exit' and not supervisor['forced_kill'] and supervisor['error'] is None,action+' original worker exit')
    check(preflight['passed'] and not preflight['competing_processes'] and preflight['free_bytes']>=5*2**30,action+' successful mandatory preflight')
    check(supervisor['wall_s']<600 and supervisor['wall_limit_s']==600 and supervisor['aggregate_output_limit_bytes']==2**30 and supervisor['minimum_free_disk_bytes']==2**30 and supervisor['minimum_observed_free_disk_bytes']>2**30,action+' actual resource bounds')
    check(min(row['free_bytes'] for row in supervisor['disk_free_observations'])==supervisor['minimum_observed_free_disk_bytes'],action+' original disk observations reconcile')
    check(provenance['source_sha256']==plan['source_sha256'] and provenance['common_initial']==plan['common_initial'],action+' exact provenance')
    check(provenance['native']['mode_name']=='single' and provenance['native']['set_status']==0 and provenance['native']['blas_threading_mode']==1 and summary['observed_process_threads']==[1],action+' actual native readback and process observation')
    log,contexts=reconcile(action,raw,journal)
    states=raw['states'];times=[row['time'] for row in states];names=NAMES
    check(raw['initial_state']==plan['common_initial']['state']==[states[0][n] for n in names],action+' common physical initialization')
    check(not journal[0]['warm_start'] and all(p['warm_start'] for p in journal[1:]) and journal[0]['predicted_previous_control']==[0.,0.],action+' reset warm start/preceding command')
    check(len(states)==len(telemetry) and all(a<b for a,b in zip(times,times[1:])),action+' ordered full truth')
    check(all(all(math.isfinite(row[n]) for n in names) for row in states),action+' finite truth')
    check(raw['failure'] is None and not raw['fallbacks'] and not raw['codriver_misses'] and raw['stop_reason']=='target_laps' and not raw['pending_at_end'],action+' no physical/runtime failures and completed plan work')
    trace=[(r['time'],r['s_abs']) for r in states]+[(raw['end_time'],raw['terminal_state']['state'][4])]
    check(all(0<b[0]-a[0]<=.005+1e-8 and b[1]>=a[1] for a,b in zip(trace,trace[1:])),action+' physical continuity and forward progress')
    crossings=[];seam=length
    for (t0,s0),(t1,s1) in zip(trace,trace[1:]):
        while s0<seam<=s1:crossings.append(t0+(t1-t0)*(seam-s0)/(s1-s0));seam+=length
    check(len(crossings)==2 and raw['end_time']<=80,action+' two confirmed crossings within ceiling')
    check(equivalent(crossings,summary['completion']['reconciled_crossing_times_s']) and close(sum(raw['lap_times']),crossings[-1]),action+' independently reconciled laps')
    check(not any(r['boundary_violation'] for r in states),action+' zero recorded boundary violations')
    check(all(.5-1e-9<=r['vx']<=6+1e-9 and r['s_abs']>=0 and abs(r['delta'])<=.4+1e-12 and -3-1e-12<=r['a_cmd']<=2+1e-12 for r in states),action+' state/input physical domains')
    check(all(t['time']==r['time'] and t['frenet_denominator']>1e-3 and min(t['fzf'],t['fzr'])>1e-6 and max(t['front_combined_utilization'],t['rear_combined_utilization'])<=1+1e-9 for r,t in zip(states,telemetry)),action+' retained domain/tire/load telemetry')
    max_force=0.;max_lateral=0.
    for row,t in zip(states,telemetry):
        check(close(t['fzf']+t['fzr'],19.62) and close(t['body_ax'],row['a_cmd']) and close(t['beta'],math.atan2(row['vy'],row['vx'])),action+' load/body/beta diagnostics')
        if action!='P1':
            check(close(t['front_body_x'],t['fx_front']*math.cos(row['delta'])-t['fyf']*math.sin(row['delta'])) and close(t['front_body_y'],t['fx_front']*math.sin(row['delta'])+t['fyf']*math.cos(row['delta'])),action+' retained V2 full rotation bookkeeping')
        max_force=max(max_force,abs(t['force_balance_x_N']));max_lateral=max(max_lateral,abs(t['force_balance_y_mps2']))
    # Inspect every original decision's raw bits, feasibility and admitted packet.
    packets={p['plan_id']:p for p in raw['packets']};restored=0
    for p in journal:
        a=p['optimizer_output_admission'];original=a['original_decision'];packet=packets[p['plan_id']]
        bits=struct.pack('<'+'d'*len(original),*original).hex()
        check(bits==a['original_float64_le_hex'] and len(original)==88 and a['original_shape']==[88],action+' original float64 solver output preserved')
        check(p['success'] and p['optimizer_stage_success'] and p['original_solver_statistics']['success'] and p['status']=='Solve_Succeeded' and a['accepted'] and a['downstream_domain_passed'] and p['max_slack']<=1e-6,action+' every optimizer/admission/slack gate')
        for f in [a['raw_feasibility'],a['restored_feasibility']]:check(f['passed'] and f['constraint_violation']<=1e-6 and f['variable_violation']<=1e-8 and f['initial_equality_violation']<=1e-6,action+' raw/restored original NLP gate')
        decision=list(original);decision[4]=a['known_initial_progress'];restored+=a['restoration_applied']
        check(decision[:54]==[v for row in packet['states'] for v in row] and decision[54:70]==[v for row in packet['controls'] for v in row],action+' only initial-progress restoration before packet')
        check(all(.5-1e-9<=x[0]<=6+1e-9 and x[4]>=0 for x in packet['states']) and all(abs(u[0])<=.4 and -3<=u[1]<=2 for u in packet['controls']),action+' all packet nominal domains')
    check(restored==1 and journal[0]['optimizer_output_admission']['restoration_applied'],action+' startup-only restoration')
    # Confirm original nominal timestamp origin and actual acceptance authority.
    handoffs=raw['handoffs'];check(all(h['accepted'] for h in handoffs),action+' all actual handoffs accepted')
    ids=[h['plan_id'] for h in handoffs];check(ids==list(range(1,len(journal))),action+' monotonic complete packet authority')
    ht=[h['time'] for h in handoffs]
    for h in handoffs:
        p=journal[h['plan_id']];pk=packets[h['plan_id']]
        check(p['completed'] and h['time']>=p['completion_time']-1e-8 and h['time']>=p['predicted_completion_time']-1e-8 and close(pk['actual_completion_time'],p['completion_time']),action+' causal handoff completion')
    for channel in ['states','controls']:
        for row in raw[channel]:
            i=bisect.bisect_right(ht,row['time']+1e-8)-1;expected=0 if i<0 else ids[i]
            check(row['plan_id']==expected,action+' original '+channel+' packet authority')
    check(all(p['completion_time']<=q['release_time']+1e-8 for p,q in zip(journal,journal[1:])),action+' serialized preparations')
    recurring=journal[1:];pattern=[.035,.055,.045,.025]
    motion_during_preparation=min(p['actual_state'][4]-p['source_state'][4] for p in recurring)
    check(motion_during_preparation>0,action+' physical plant progresses during every recurring preparation')
    for i,p in enumerate(recurring):
        check(p['physical_delay']==pattern[i%4] and close(p['completion_time']-p['release_time'],pattern[i%4]) and p['prediction_architecture']=='A',action+' imposed availability separate from compute')
    controls=raw['controls'];rates=[]
    for a,b in zip(controls,controls[1:]):rates.append(abs(b['delta']-a['delta'])/(b['application_time']-a['application_time']))
    check(max(rates)<=1+1e-8 and all(close(c['application_time']-c['time'],.005) and c['physical_latency']==.005 for c in controls),action+' actual command rate and imposed tracker latency')
    # Release-known causal evidence; no forecast rerun is performed.
    check(len(contexts)==len(recurring) and all(summary['forecast_matches']),action+' original captured forecast reproduction evidence')
    for capture,p in zip(contexts,recurring):
        c=capture['context'];prefix=c['prefix']
        check(c['plan_id']==p['plan_id'] and c['state']==p['source_state'] and prefix['release_time']==p['release_time'] and c['packet']['plan_id']<c['plan_id'] and prefix['last_application_time']<=p['release_time']+1e-8,action+' detached release-known inputs')
        check(capture['tracker_previous']==prefix['applied_control'] and c['estimated_delay']==p['estimated_delay'],action+' actual held-command release identity')
    # Rebuild whole-run and clipped-lap quadrature and native named sectors.
    errors=[[r['e_y']-g[0],r['e_psi']-g[1],r['vx']-g[2]] for r,g in [(r,ref(r['s_abs'])) for r in states]]
    def window(start,end):
        squares=[0.,0.,0.];duration=0.
        for i,(r,e) in enumerate(zip(states,errors)):
            right=times[i+1] if i+1<len(times) else raw['end_time'];weight=max(0.,min(right,end)-max(r['time'],start))
            duration+=weight
            for j in range(3):squares[j]+=weight*e[j]*e[j]
        return [math.sqrt(s/duration) for s in squares]
    tracking=window(0,raw['end_time']);check(equivalent(tracking,summary['rms_ey_epsi_vx']),action+' independent whole-run tracking')
    # Interpolate six actual channels at original node4; never use endpoint beyond recorded truth.
    unwrapped=[states[0]['e_psi']]
    for a,b in zip(states,states[1:]):unwrapped.append(unwrapped[-1]+wrap(b['e_psi']-a['e_psi']))
    def observed(t):
        i=max(0,min(len(times)-2,bisect.bisect_right(times,t)-1));fraction=(t-times[i])/(times[i+1]-times[i])
        return [(unwrapped[i]+fraction*(unwrapped[i+1]-unwrapped[i])) if n=='e_psi' else states[i][n]+fraction*(states[i+1][n]-states[i][n]) for n in names]
    prediction=[];excluded=[];bins=[0]*8;lapbins={};max_difference=0.
    for pk in raw['packets']:
        stamps=pk['timestamps'];check(close(stamps[0],pk['intended_handoff_time']) and close(stamps[4]-stamps[0],.4),action+' original nominal fourth-step identity')
        t=stamps[4]
        if t>times[-1]:excluded.append(dict(plan_id=pk['plan_id'],packet_status='accepted',reason='post_termination_or_unrecorded_target',target_time=t));continue
        check(t>=times[0],action+' no backward extrapolation')
        actual=observed(t);error=[a-b for a,b in zip(actual,pk['states'][4])];error[3]=wrap(error[3])
        row=dict(plan_id=pk['plan_id'],time=t,actual_s_abs=actual[4],**dict(zip(names,error)));prediction.append(row)
        b=min(7,int((actual[4]%length)/length*8));bins[b]+=1;lapbins.setdefault(str(int(actual[4]//length)),[0]*8)[b]+=1
    reported=summary['prediction'];original_errors=reported['individual_six_channel_errors']
    check(len(prediction)==reported['eligible_fourth_step_count'] and len(raw['packets'])==reported['accepted_packet_count'] and excluded==reported['excluded_predictions'],action+' accepted/eligible/tail censoring populations')
    for a,b in zip(prediction,original_errors):
        check(a['plan_id']==b['plan_id'] and a['time']==b['time'],action+' exact prediction identities')
        max_difference=max(max_difference,max(abs(a[n]-b[n]) for n in names));check(all(close(a[n],b[n],1e-11) for n in names),action+' six-channel individual prediction reconstruction')
    rms={n:math.sqrt(sum(r[n]**2 for r in prediction)/len(prediction)) for n in names}
    check(equivalent(rms,reported['rms_by_channel']) and bins==reported['coverage']['eligible_counts_by_bin'] and lapbins==reported['coverage']['eligible_counts_by_lap_and_bin'] and all(all(v) for v in lapbins.values()),action+' six-channel RMS and native per-lap coverage')
    laps=[];start=0.
    for i,end in enumerate(crossings):
        pr=[p for p in prediction if start<=p['time']<end];work=[p for p in journal if start<=p['release_time']<end]
        item=dict(lap=i+1,duration=end-start,tracking_rms=window(start,end),prediction_eligible_count=len(pr),prediction_ey_rms=math.sqrt(sum(p['e_y']**2 for p in pr)/len(pr)),optimizer_iterations_mean=sum(p['iterations'] for p in work)/len(work))
        for k,v in item.items():check(equivalent(v,summary['laps'][i][k]),action+' independent lap '+k)
        laps.append(item);start=end
    starts=[s['start_s_m'] for s in manifest['sectors']];sector_names=[s['name'] for s in manifest['sectors']];groups={}
    for i,(row,e,tel) in enumerate(zip(states,errors,telemetry)):
        weight=(times[i+1] if i+1<len(times) else raw['end_time'])-row['time']
        if weight<=0:continue
        s=row['s_abs']%length;key=(int(row['s_abs']//length)+1,sector_names[max(0,bisect.bisect_right(starts,s)-1)])
        g=groups.setdefault(key,dict(lap=key[0],sector=key[1],samples=0,duration_s=0.,square=[0.,0.,0.],progress_min_m=row['s_abs'],progress_max_m=row['s_abs'],utilization_peak=0.,beta_peak_rad=0.,yaw_rate_peak_radps=0.,steering_peak_rad=0.))
        g['samples']+=1;g['duration_s']+=weight;g['progress_max_m']=row['s_abs']
        for k in range(3):g['square'][k]+=weight*e[k]*e[k]
        for k,v in [('utilization_peak',max(tel['front_combined_utilization'],tel['rear_combined_utilization'])),('beta_peak_rad',abs(tel['beta'])),('yaw_rate_peak_radps',abs(row['r'])),('steering_peak_rad',abs(row['delta']))]:g[k]=max(g[k],v)
    sectors=[]
    for g in groups.values():g['rms_ey_epsi_vx']=[math.sqrt(v/g['duration_s']) for v in g.pop('square')];sectors.append(g)
    check(equivalent(sectors,analysis['sectors']),action+' all original named-sector observations')
    # Cross-check every reported distribution from original timing/effort values.
    for population,work in [('startup',journal[:1]),('recurring',recurring)]:
        for k,v in analysis['computation'][population].items():check(equivalent(stats([p[k] for p in work]),v),action+' complete timing distribution '+population+' '+k)
    for k,v in analysis['computation']['codriver'].items():check(equivalent(stats([c[k] for c in controls]),v),action+' complete tracker timing '+k)
    check(sum(c['computational_deadline_exceeded'] for c in controls)==analysis['computation']['codriver_descriptive_compute_deadline_count'],action+' retained measured tracker outliers')
    check(close(sum(p['iterations'] for p in journal)/len(journal),summary['iterations_mean']),action+' all optimizer iterations mean')
    check(all(r['reserve']>0 for r in raw['reserves']) and close(min(r['reserve'] for r in raw['reserves']),summary['min_reserve_s']),action+' positive authority reserve')
    urgent=[r for r in raw['releases'] if r['urgent']];triggers=raw['triggers']
    check(len(urgent)==(6 if action=='P3' else 0) and len(triggers)==(6 if action=='P3' else 0) and sum(t.get('busy',False) for t in triggers)==(4 if action=='P3' else 0),action+' complete urgent release/trigger history')
    check(raw['misses']==([dict(time=54.,reason='planner_busy')] if action=='P3' else []),action+' retained nominal opportunities skipped')
    return dict(disposition='PASS',retained_journal=log,states=len(states),preparations=len(journal),lap_times_s=[crossings[0],crossings[1]-crossings[0]],confirmed_end_s=raw['end_time'],tracking_rms=tracking,laps=laps,prediction=dict(accepted=len(raw['packets']),eligible=len(prediction),excluded=excluded,rms_by_channel=rms,per_lap_eight_bin_counts=lapbins,max_individual_reconstruction_difference=max_difference),sectors=sectors,solver=dict(max_slack_m=max(p['max_slack'] for p in journal),max_constraint_violation=max(p['optimizer_output_admission']['raw_feasibility']['constraint_violation'] for p in journal),mean_iterations=summary['iterations_mean'],total_iterations=sum(p['iterations'] for p in journal),startup_restorations=restored),physical=dict(front_peak=max(t['front_combined_utilization'] for t in telemetry),rear_peak=max(t['rear_combined_utilization'] for t in telemetry),beta_peak=max(abs(t['beta']) for t in telemetry),min_center_clearance=min(.55-abs(s['e_y']) for s in states),min_frenet_denominator=min(t['frenet_denominator'] for t in telemetry),min_axle_load=min(min(t['fzf'],t['fzr']) for t in telemetry),max_force_balance_residual_N=max_force,max_lateral_balance_residual_mps2=max_lateral,max_moving_steering_rate=max(rates),minimum_motion_during_preparation_m=motion_during_preparation),authority=dict(min_reserve_s=summary['min_reserve_s'],recurring_releases=len(raw['releases']),urgent_releases=len(urgent),urgent_triggers=len(triggers),busy_triggers=sum(t.get('busy',False) for t in triggers),misses=raw['misses'],physical_codriver_misses=0),resources=dict(original_exit=supervisor['returncode'],worker= {k:v for k,v in completed.items() if k!='summary'},minimum_observed_free_disk_bytes=supervisor['minimum_observed_free_disk_bytes'],preflight_pass=True),computation=analysis['computation'])


def cache_audit():
    assessment=load(RAW/'CACHE/assessment.json');receipt=load(DOC/'motion_independent/receipt.json')
    check(sha(RAW/'CACHE/assessment.json')==receipt['cache_assessment_sha256'],'retained independently dispositioned CACHE assessment')
    check(load(RAW/'CACHE/completed.json')['summary']==assessment,'CACHE original completed summary')
    sup=load(RAW/'CACHE.supervisor.json');check(sup['returncode']==2 and sup['reason']=='worker_exit' and not sup['forced_kill'] and sup['wall_s']<180,'CACHE original failed exit2 retained')
    check(not assessment['pass_gate'] and assessment['location_coverage']==receipt['diagnostic_coverage'],'CACHE failed gate and phase censoring')
    bad=assessment['infeasible_locations'][0];check(close(bad['s_m'],.5998583524314349) and close(bad['trial_control'][1],2.3897631888914903) and bad['trial_control'][1]>2,'CACHE actual inadmissible trial')
    check(not (RAW/'P4').exists() and not (RAW/'CACHE/cache.json').exists(),'P4 unrun; no admitted gamma2 cache')
    return dict(original_exit=2,disposition='ACCEPT_RETAINED_FAILED_PREREQUISITE_ONLY',status=assessment['status'],coverage=assessment['location_coverage'],failure=bad,P4='BLOCKED_NOT_RUN_ADOPTION_INCONCLUSIVE',no_global_nonexistence_claim=True)


def prior_checks():
    preparation=ROOT/'results/physics_refinement_v2/final_review_20261206/preparation/reuse_preparation.json'
    data=load(preparation);groups={}
    for name,group in data['reuse_groups'].items():
        paths=group['static_import_closure_and_declared_configuration'];earlier=pinned(group['earlier_revision'],paths);current=pinned(SOURCE,paths)
        check(current==paths,'independently confirm candidate dependency closure '+name)
        changed=[path for path in paths if earlier[path]!=current[path]]
        check(changed==group['changed_members'],'independently confirm changed dependency set '+name)
        groups[name]=dict(earlier_revision=group['earlier_revision'],members=len(paths),changed_members=changed,full_group_byte_identity=not changed)
    libraries=[]
    for path,entry in data['native_libraries'].items():
        check(sha(path)==entry['expected']==entry['actual'],'native library integrity '+path)
        libraries.append(dict(path=path,sha256=entry['expected']))
    receipt_path=Path('/private/tmp/apex-v2-rereview-94d339a-ltp_k2hn/review-logs/test-reproduction-receipt.json');receipt=load(receipt_path)
    for name,h in receipt['file_sha256'].items():check(sha(receipt_path.parent/name)==h,'prior independent reproduction log '+name)
    check(receipt['tests'][0]['passed']==250 and receipt['tests'][0]['exit_code']==0,'prior independent250 result retained')
    # Source-bound newer checks have a narrow producer manifest and an independently
    # established readiness receipt. A changed cache observer does not modify the
    # moving function or old resource/supervisor assertions.
    manifests={}
    for name,revision in [('final_focused_manifest.json','45dbee00193436cbe048500494e79970b26fbfd5'),('construction_manifest.json','45dbee00193436cbe048500494e79970b26fbfd5'),('observer_correction_manifest.json','1bf5e1aa797ddc172fba506b833cdeef611ae51a')]:
        m=load(DOC/name);immutable=pinned(revision,m['source_sha256'])
        snapshot_differences=[path for path,h in m['source_sha256'].items() if immutable[path]!=h]
        if name=='final_focused_manifest.json':
            # This was explicitly recorded before later construction assertions
            # were appended. Preserve its precommit identity, not an invented
            # equality to the later containing commit's entire test module.
            check(snapshot_differences==['tests/unit/test_physics_v2_gamma2.py'],'known precommit test-snapshot difference')
        else:check(not snapshot_differences,'prior exact manifest '+name)
        changed=[path for path,h in m['source_sha256'].items() if sha(ROOT/path)!=h]
        manifests[name]=dict(revision=revision,manifest_sha256=sha(DOC/name),precommit_snapshot_differences_from_containing_revision=snapshot_differences,changed_members_since_check=changed)
    check('30 passed' in (DOC/'final_focused.log').read_text() and '11 passed' in (DOC/'observer_correction_checks.log').read_text(),'retained affected30/successor11 successful logs')
    recovered=ROOT/'results/physics_refinement_v2/final_review_20261206/preparation/recovered_30_snapshot_gamma2_tests.py'
    prefix=recovered.read_bytes();full=git('show','45dbee00193436cbe048500494e79970b26fbfd5:tests/unit/test_physics_v2_gamma2.py')
    check(len(prefix)==4199 and full.startswith(prefix) and digest(prefix)=='661c838c54612aef086750905b001d2773a6378a776fbd9c8b0e4bb5ea0657a9','recover exact precommit30 test prefix from immutable45d')
    now={node.name:ast.dump(node,include_attributes=False) for node in ast.parse((ROOT/'tests/unit/test_physics_v2_gamma2.py').read_text()).body if isinstance(node,(ast.FunctionDef,ast.ClassDef))}
    prefix_definitions=[node for node in ast.parse(prefix).body if isinstance(node,(ast.FunctionDef,ast.ClassDef))]
    check(all(now.get(node.name)==ast.dump(node,include_attributes=False) for node in prefix_definitions),'all recovered30 gamma2 test/assertion/helper definitions unchanged in current source')
    return dict(independent_reproduction_receipt_sha256=sha(receipt_path),independent250_retained=True,
                blanket250_reuse_claim=False,groups=groups,native_libraries=libraries,
                source_bound_newer_manifests=manifests,recovered_30_test_prefix=dict(bytes=4199,sha256=digest(prefix),immutable45d_prefix=True,current_definitions_unchanged=True),
                applicability='Unchanged mathematics/reference and scheduler groups are reusable; changed transitive orchestration groups require callable/source applicability or newer focused evidence at formal Verification. All selected numerical histories were independently reaudited here.',
                formal_check_execution_by_this_reviewer=False)


def main():
    identity,plan,record=identities();length,manifest,ref=reference();analysis=load(DOC/'analysis.json')
    cases={c:case(c,plan,length,manifest,ref,analysis['cases'][c]) for c in ['P1','P2','P3']}
    cache=cache_audit();reused=prior_checks()
    aggregate=sum(p.stat().st_size for p in (ROOT/'results/physics_refinement_v2').rglob('*') if p.is_file())
    check(aggregate<2**30,'current complete aggregate below approved1GiB')
    for c in ['P1','P2','P3']:check((RAW/c/'execution.jsonl').stat().st_size<=512*2**20,'journal512MiB '+c)
    comparison={}
    for a,b in [('P1','P2'),('P2','P3')]:
        x,y=cases[a],cases[b]
        comparison[a+'_'+b]=dict(lateral_rms=(y['tracking_rms'][0]/x['tracking_rms'][0]-1),prediction_rms=(y['prediction']['rms_by_channel']['e_y']/x['prediction']['rms_by_channel']['e_y']-1),preparations=(y['preparations']/x['preparations']-1),total_iterations=(y['solver']['total_iterations']/x['solver']['total_iterations']-1))
    result=dict(classification='INDEPENDENT_ENGINEERING_REVIEW_OFFLINE_RETAINED_DATA_ONLY',reviewer='/root/final_v2_engineering_review',recorded_at_utc=datetime.now(timezone.utc).isoformat(),reviewed_delivery=DELIVERY,reviewed_scientific_source=SOURCE,original_delivery=ORIGINAL,identity=identity,cases=cases,CACHE=cache,comparisons=comparison,reused_checks=reused,aggregate_task_results_bytes=aggregate,aggregate_ceiling_bytes=2**30,checks_passed=CHECKS,standard_library_only=True,no_scientific_execution=True,no_formal_verification=True,disposition='PASS')
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(disposition='PASS',checks=CHECKS,aggregate_bytes=aggregate,cases={k:dict(preparations=v['preparations'],prediction=v['prediction']['eligible'],tracking=v['tracking_rms']) for k,v in cases.items()})))


if __name__=='__main__':
    try:main()
    except Exception:
        (OUT/'audit_development_failure.json').write_text(json.dumps(dict(classification='OFFLINE_AUDIT_DEVELOPMENT_FAILURE_NOT_SCIENTIFIC_EXECUTION',checks=CHECKS,traceback=traceback.format_exc()),indent=2)+'\n')
        raise
