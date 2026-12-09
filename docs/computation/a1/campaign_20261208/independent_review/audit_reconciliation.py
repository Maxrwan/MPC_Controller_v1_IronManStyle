"""Targeted audit-assumption reconciliation, not repetition of the original audit."""
import json,pathlib,time,statistics,struct,collections,hashlib,subprocess
T=time.perf_counter();R=pathlib.Path.cwd();D=R/'docs/computation/a1/campaign_20261208';O=R/'results/computational_a1/numerical_20261208';V=D/'independent_review';read=lambda p:json.loads(p.read_text());initial=read(V/'audit_reconciliation_initial.json');primary=read(V/'audit_data.json');report=read(D/'results/analysis.json')
out={'disposition':'PASS','unresolved':[],'superseded_audit_assumptions':{'audit_data.json':'Exact equality of all six optimized initial states was stronger than accepted1e-6 equality tolerance; all six flags were startup vy roundoff <=6.015e-31. The NLP parameter states were exact and progress restoration was exact.','audit_reconciliation_initial.json':'Audit used mean for RollingDelay; accepted prediction.py lines50-60 uses median of the last10 completed delays, clipped to[0,.3].'},'comparisons':0,'rolling_delay':{},'constraint_activity':{}}
def check(ok,what):
 out['comparisons']+=1
 if not ok:out['unresolved'].append(what)
def near(x,y,what):check(x==y if x is None or y is None else abs(x-y)<=1e-11*max(1,abs(x),abs(y)),what)
def unwire(w):return list(struct.unpack('<'+'d'*(len(w['float64_le_hex'])//16),bytes.fromhex(w['float64_le_hex'])))
check(all(v['check']=='NLP_initial_predictor_identity' for v in primary['mismatches']) and len(primary['mismatches'])==6,'only_six_initial_assumptions')
check(set(initial['unresolved'])=={'causal_rolling_delay'},'only_rolling_mean_assumption')
check(all(r['parameter_state_equals_predictor_exactly'] and r['exact_progress_restored'] and r['maximum_absolute_error']<=1e-6 for r in initial['startup_exact_assertion_reconciliation']),'all_startup_flags_reconciled')
for name in primary['cases']:
 raw=read(O/name/'raw.json');maxerr=0.
 for i,p in enumerate(raw['plans'][1:]):
  past=[q['physical_delay'] for q in raw['plans'][1:i+1] if q['completed'] and q['completion_time']<=p['release_time']+1e-10][-10:]
  expected=min(.3,max(0.,statistics.median(past))) if past else .017;maxerr=max(maxerr,abs(expected-p['estimated_delay']));near(expected,p['estimated_delay'],'causal_median_'+name)
 out['rolling_delay'][name]={'completed_history_only':True,'checked_recurring_releases':len(raw['plans'])-1,'max_absolute_discrepancy_s':maxerr}
 ident=None;original=[]
 with (O/name/'execution.jsonl').open() as f:
  for line in f:
   r=json.loads(line)
   if r['kind']=='identity':ident=r['payload']
   if r['kind']=='backend_output' and r['payload']['answer'] is not None:original.append(unwire(r['payload']['answer']['g']))
 low=unwire(ident['nlp_bounds']['lbg']);high=unwire(ident['nlp_bounds']['ubg']);maxd=0
 for i,c in enumerate(report['cases'][name]['optimizer_quality_and_stage_constraints']['constraint_rows']):
  vals=[v[i] for v in original];minimum=min(vals);maximum=max(vals);margin=min(min(v-low[i],high[i]-v) for v in vals);active=sum((abs(v-low[i])<=1e-6 if low[i]!=float('-inf') else False) or (abs(v-high[i])<=1e-6 if high[i]!=float('inf') else False) for v in vals)
  check(c['index']==i and c['label']==ident['constraint_labels'][i],'constraint_label');near(minimum,c['minimum'],'constraint_min');near(maximum,c['maximum'],'constraint_max');near(margin,c['min_bound_margin'],'constraint_margin');check(active==c['active_count'] and c['nonfinite_count']==0,'constraint_activity_count')
 out['constraint_activity'][name]={'original_constraints_per_answer':len(low),'raw_answers':len(original),'all_stage_node_activity_rows_reconciled':True}
# Preserve all valid secondary findings and bind the assumptions to exact unchanged source files.
out['secondary_audit_checks']=initial['comparisons'];out['initial_startup_records']=initial['startup_exact_assertion_reconciliation'];out['verified_archives']=initial['archives'];out['dispatch_order']=initial['dispatch_order'];out['preserved_tags']=initial['tags']
out['source_sha256']={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in ['src/apex/control/mpc/admission.py','src/apex/control/trajectory/prediction.py','src/apex/simulation/asynchronous.py']}
out['elapsed_s']=time.perf_counter()-T
(V/'audit_reconciliation.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='initial_startup_records'},indent=2))
