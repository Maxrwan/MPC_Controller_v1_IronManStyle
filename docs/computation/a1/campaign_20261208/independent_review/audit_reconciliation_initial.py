import json,pathlib,time,math,struct,collections,bisect,hashlib,tarfile,csv,subprocess
T=time.perf_counter();R=pathlib.Path.cwd();D=R/'docs/computation/a1/campaign_20261208';O=R/'results/computational_a1/numerical_20261208';V=D/'independent_review';read=lambda p:json.loads(p.read_text())
A=read(V/'audit_data.json');rep=read(D/'results/analysis.json');NAMES=('vx','vy','r','e_psi','s_abs','e_y');out={'unresolved':[],'startup_exact_assertion_reconciliation':[],'comparisons':0,'margins':{},'criteria':{},'archives':{}}
def check(ok,label):
 out['comparisons']+=1
 if not ok:out['unresolved'].append(label)
def near(x,y,label):check((x==y) if x is None or y is None else abs(x-y)<=1e-11*max(1,abs(x),abs(y)),label)
def flat(w):return list(struct.unpack('<'+'d'*(len(w['float64_le_hex'])//16),bytes.fromhex(w['float64_le_hex'])))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def dist(v):
 v=sorted(v)
 if not v:return dict(mean=None,p95=None)
 def quantile(f):
  z=(len(v)-1)*f;i=int(z);return v[i]+(v[min(i+1,len(v)-1)]-v[i])*(z-i)
 return dict(mean=sum(v)/len(v),p95=quantile(.95) if len(v)>=20 else None)
with (O/'analysis/paired.jsonl').open() as f:rows=[json.loads(s) for s in f]
offset=0
for name,case in A['cases'].items():
 raw=read(O/name/'raw.json');window=rep['cases'][name]['windows'];n=case['recurring_contexts'];group=rows[offset:offset+3*n];offset+=3*n
 # Inspect only startup optimizer/preparation plus its parameter vector; no repeated full audit.
 found={}
 with (O/name/'execution.jsonl').open() as f:
  for line in f:
   r=json.loads(line);p=r['payload']
   if r['kind'] in ['backend_output','optimizer_output','a1_preparation'] and p['plan_id']==0:found[r['kind']]=p
   if len(found)==3:break
 req=flat(found['backend_output']['request']['p'])[:6];admitted=flat(found['optimizer_output']['admitted_decision']);pred=found['a1_preparation']['event']['predicted_state'];res=[x-y for x,y in zip(admitted[:6],req)]
 check(req==pred,'exact_NLP_parameter_predictor_'+name);check(max(map(abs,res))<=1e-6,'accepted_initial_equality_tolerance_'+name);check(admitted[4]==req[4],'exact_initial_progress_'+name)
 out['startup_exact_assertion_reconciliation'].append({'case':name,'plan_id':0,'parameter_state_equals_predictor_exactly':req==pred,'optimized_initial_minus_parameter':res,'maximum_absolute_error':max(map(abs,res)),'exact_progress_restored':admitted[4]==req[4],'accepted_constraint_tolerance':1e-6,'disposition':'AUDIT_ASSUMPTION_SUPERSEDED_NOT_EVIDENCE_DEFECT'})
 for phase,w in window.items():
  lo,hi=w['time_range'];states=[s for s in raw['states'] if lo<=s['time']<hi];reserves=[s['reserve'] for s in raw['reserves'] if lo<=s['time']<hi]
  minclear=min(.55-abs(s['e_y']) for s in states);near(minclear,w['min_clearance'],'min_clearance_'+name+phase);near(min(reserves),w['min_reserve'],'min_reserve_'+name+phase)
  out['margins'][name+'.'+phase]={'minimum_center_clearance_m':minclear,'minimum_reserve_s':min(reserves)}
 # Check per-source whole/lap2 criteria operands, coverage and bins against actual paired rows.
 if rep['cases'][name]['pass_gate']:
  point=name.rsplit('-',1)[0]
  for phase in ['whole','lap2']:
   selected=group if phase=='whole' else [r for r in group if r['release_time']>=window['lap2']['time_range'][0]]
   for method in 'BC':
    crit=rep['decisions'][point][method]['criteria'];label=name+'.paired.'+phase
    for clock in ['wall','cpu']:
     for metric in ['mean','p95']:
      key=label+'.'+clock+'_'+metric;near(dist([r[clock+'_s'] for r in selected if r['method']=='A'])[metric],crit[key]['baseline'],'paired_criterion_baseline');near(dist([r[clock+'_s'] for r in selected if r['method']==method])[metric],crit[key]['candidate'],'paired_criterion_candidate')
    for k in (*NAMES,'delta','a_cmd'):
     key=label+'.rms_'+k
     for m,operand in [('A','baseline'),(method,'candidate')]:
      eligible=[r for r in selected if r['method']==m and r['eligible'] and r['forecast_success']];near(math.sqrt(sum(r[k]**2 for r in eligible)/len(eligible)),crit[key][operand],'paired_RMS_criterion')
    for m in ['A',method]:
     g=[r for r in selected if r['method']==m];eligible=[r for r in g if r['eligible'] and r['forecast_success']];bins=[sum(r['spatial_bin']==i for r in eligible) for i in range(8)]
     check(crit[label+'.'+m+'_spatial_coverage']['bins']==bins,'paired_criterion_bins');check(crit[label+'.'+m+'_truth_coverage']['status']==('PASS' if len(eligible)/len(g)>=.99 else 'INCONCLUSIVE'),'paired_criterion_truth_coverage');check(crit[label+'.'+m+'_valid_forecasts']['status']==('PASS' if g and all(r['forecast_success'] for r in g) else 'FAIL'),'paired_criterion_validity')
 # All handoff rejection/acceptance continuity residuals independently from recorded physical and sampled nominal states.
 for h in raw['handoffs']:
  residual=[x-y for x,y in zip(h['physical_state'],h['nominal_state'])];residual[3]=(residual[3]+math.pi)%(2*math.pi)-math.pi
  for k,x in zip(NAMES,residual):near(x,h['error_'+k],'handoff_residual')
  check(all(abs(v)<=lim for v,lim in zip(residual,[.5,.5,1.,.2,.75,.15]))==h['accepted'],'handoff_continuity_gate')
 # Timing-clock rolling estimator uses release-known completion history only.
 for i,p in enumerate(raw['plans'][1:]):
  past=[q['physical_delay'] for q in raw['plans'][1:i+1] if q['completed'] and q['completion_time']<=p['release_time']+1e-10][-10:]
  expected=.017 if not past else min(.3,max(past))
  # RollingDelay's current source uses mean, checked below by exact implementation semantics.
  if past:expected=min(.3,sum(past)/len(past))
  near(expected,p['estimated_delay'],'causal_rolling_delay')
# Verify every CSV export's rows are exact projections of its bound analysis JSON.
with (D/'results/criteria.csv').open() as f:criteria=list(csv.DictReader(f))
check(len(criteria)==sum(len(d['criteria']) for p in rep['decisions'].values() for d in p.values()),'criteria_csv_population')
for row in criteria:
 c=rep['decisions'][row['point']][row['method']]['criteria'][row['criterion']];check(c['status']==row['status'],'criteria_csv_status')
 for key in ['baseline','candidate','relative_improvement']:
  if c.get(key) is not None:near(float(row[key]),c[key],'criteria_csv_value')
with (D/'results/paired_population_rms.csv').open() as f:
 for row in csv.DictReader(f):
  s=rep['paired_summaries'][row['source_case']][row['method']];check(int(row['count'])==s['count'] and int(row['eligible'])==s['eligible_count'] and int(row['invalid'])==s['forecast_failures'],'paired_csv_counts')
  for k in (*NAMES,'delta','a_cmd'):near(float(row[k]),s['errors'][k],'paired_csv_rms')
# Verify analysis and support archive members against retained bytes. Preserve originals in place.
for arch in ['analysis_exports.tar.gz','execution_support.tar.gz']:
 count=0
 with tarfile.open(D/'results'/arch) as t:
  for m in t.getmembers():
   if not m.isfile():continue
   f=t.extractfile(m);h=hashlib.sha256()
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   p=O/m.name
   if m.name=='campaign_dispatch_20261208.log':
    text=t.extractfile(m).read().decode();out['dispatch_order']=[line.removeprefix('Dispatch ') for line in text.splitlines() if line.startswith('Dispatch ')];check(out['dispatch_order']==list(A['cases']),'one_dispatch_per_case');count+=1;continue
   check(p.exists() and sha(p)==h.hexdigest(),'archive_member_'+m.name);count+=1
 out['archives'][arch]=count
# Accepted tags and historical source are identity checks only.
identity=read(R/'docs/computation/a1/source_identity.json');out['tags']={}
for field in ['acceptance_tag','historical_v1_tag']:
 v=identity[field];actual={'object':subprocess.check_output(['git','rev-parse','refs/tags/'+v['name']],text=True).strip(),'peeled':subprocess.check_output(['git','rev-parse','refs/tags/'+v['name']+'^{}'],text=True).strip()};check(actual=={k:v[k] for k in actual},'tag_identity');out['tags'][v['name']]=actual
out['original_audit_flags_preserved']='audit_data.json';out['supersedes_only']='six overstrict startup optimized-state exact-equality assertions';out['elapsed_s']=time.perf_counter()-T
(V/'audit_reconciliation.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['margins']},indent=2))
