"""Independent stdlib-only retained-data audit. No controller or numerical imports."""
import json, pathlib, time, math, struct, csv, bisect, collections, hashlib, tarfile, subprocess, importlib.metadata, platform
T=time.perf_counter(); R=pathlib.Path.cwd(); D=R/'docs/computation/a1/campaign_20261208'; O=R/'results/computational_a1/numerical_20261208'; V=D/'independent_review'
NAMES=('vx','vy','r','e_psi','s_abs','e_y'); CHANNELS=(*NAMES,'delta','a_cmd')
read=lambda p:json.loads(p.read_text())
a={'mismatches':[], 'comparisons':collections.Counter(), 'maximum_absolute_discrepancy':collections.defaultdict(float), 'cases':{},'check_applicability':{}}
def check(ok,label,detail=None):
 a['comparisons'][label]+=1
 if not ok and len(a['mismatches'])<100:a['mismatches'].append({'check':label,'detail':detail})
def near(x,y,label,tol=1e-11):
 if x is None or y is None:check(x==y,label,[x,y]);return
 d=abs(x-y);a['maximum_absolute_discrepancy'][label]=max(a['maximum_absolute_discrepancy'][label],d)
 check(d<=tol*max(1,abs(x),abs(y)),label,[x,y])
def wrap(x):return (x+math.pi)%(2*math.pi)-math.pi
def wire(w):
 b=bytes.fromhex(w['float64_le_hex']);v=list(struct.unpack('<'+'d'*(len(b)//8),b));
 def flat(x):return sum((flat(y) if isinstance(y,list) else [y] for y in x),[])
 check(len(v)==math.prod(w['shape']),'wire_shape')
 for x,y in zip(v,flat(w['values'])):
  check((isinstance(y,(int,float)) and struct.pack('<d',x)==struct.pack('<d',y)) or (not math.isfinite(x) and isinstance(y,dict)),'wire_bits_values')
 return v
def dist(v):
 v=sorted(v)
 if not v:return dict(count=0,mean=None,median=None,p05=None,p95=None,max=None)
 def q(f):
  z=(len(v)-1)*f;i=int(z);return v[i]+(v[min(i+1,len(v)-1)]-v[i])*(z-i)
 return dict(count=len(v),mean=sum(v)/len(v),median=q(.5),p05=q(.05) if len(v)>=20 else None,p95=q(.95) if len(v)>=20 else None,max=v[-1])
def cmpdist(v,r,label):
 d=dist(v)
 for k,x in d.items():near(x,r[k],label+'.'+k)
 return d
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def interp(times,x,t):
 j=bisect.bisect_left(times,t)
 if j<len(times) and times[j]==t:return list(x[j]),0.0
 i=j-1;w=(t-times[i])/(times[j]-times[i]);return [u+(v-u)*w for u,v in zip(x[i],x[j])],times[j]-times[i]
report=read(D/'results/analysis.json'); proposal=read(R/'docs/computation/a1/execution_proposal.json');names=[r['id'] for r in proposal['cases']]
with (O/'analysis/paired.jsonl').open() as f:pairs=[json.loads(s) for s in f]
check(len(pairs)==9249==report['paired_forecasts'],'paired_total')
offset=0;all_preps=0;all_contexts=0;source_pairs={};case_hashes={}
for name in names:
 t0=time.perf_counter(); raw=read(O/name/'raw.json');summary=read(O/name/'summary.json');cr=report['cases'][name]; point=proposal['points'][name.rsplit('-',1)[0]]
 length=read(R/('configs/planning/synthetic_grand_prix_v1/planning_manifest.json' if name.startswith('CE5') else 'configs/planning/task007b/gamma_2p000/planning_manifest.json'))['closed_track_length_m']
 records=[]
 with (O/name/'execution.jsonl').open('rb') as f:
  for i,line in enumerate(f):
   check(line.endswith(b'\n'),'complete_journal_lines');r=json.loads(line);check(r['sequence']==i,'journal_sequence');records.append(r)
 kinds=collections.Counter(r['kind'] for r in records);bykind=collections.defaultdict(list)
 for r in records:bykind[r['kind']].append(r['payload'])
 saved=collections.defaultdict(list); completions={r['plan_id']:r for r in bykind['preparation_completion']}
 for cp in bykind['checkpoint']:
  for k,rows in cp['records'].items():saved[k].extend(rows)
 saved['plans']=[completions.get(p['plan_id'],p) for p in saved['plans']]
 for k,v in saved.items():check(v==raw[k],'journal_raw_collection',name+':'+k)
 last=bykind['checkpoint'][-1];check(last['physical_time']==raw['terminal_state']['time'] and last['physical_state']==raw['terminal_state']['state'],'durable_terminal')
 check(bykind['worker_exit'][-1]['reconciled'],'durable_worker_exit')
 preps=bykind['a1_preparation'];contexts=bykind['release_context'];prepmap={r['plan_id']:r for r in preps};all_preps+=len(preps);all_contexts+=len(contexts)
 check(len(preps)==len(raw['plans'])==kinds['backend_output']==kinds['optimizer_output']==kinds['preparation_started'],'attempt_population',name)
 check(len(contexts)==len(preps)-1==len(raw['releases']),'recurring_population',name)
 check(raw['initial_state']==point['initial']['state'],'initial_identity',name)
 ident=bykind['identity'][0];check(ident['point']==point,'point_identity');check(ident['case']==next(c for c in proposal['cases'] if c['id']==name),'case_identity')
 provenance=bykind['runtime_provenance'][0]
 check(provenance['observed_threads']==1 and provenance['native']['blas_threading_mode']==1,'runtime_single')
 for mod,m in provenance['imported_repository_modules'].items():check(sha(pathlib.Path(m['path']))==m['sha256'] and pathlib.Path(m['path']).is_relative_to(R),'runtime_import_identity',mod)
 for p in preps:
  check(p['observed_threads']==1,'prepare_single')
  c=p['cost'];check(all(math.isfinite(x) and x>=0 for k,x in c.items() if isinstance(x,(int,float))),'nonnegative_cost')
  for clk in ['wall','cpu']:
   near(c['predictor_'+clk+'_s'],c['capture'][clk+'_s']+c['forecast'][clk+'_s'],'predictor_accounting')
   near(c['complete_'+clk+'_s'],c['raw_instrumented_'+clk+'_s']-c['evidence_'+clk+'_s'],'complete_accounting')
  event=p['event'];check(event['solver_attempted'] and event['optimizer_stage_success'] and event['max_slack']<=point['scientific_slack_m'],'optimizer_and_slack')
 for c in contexts:
  p=prepmap[c['context']['plan_id']]
  for clk in ['wall','cpu']:near(p['cost']['capture'][clk+'_s'],c['first_capture'][clk+'_s']+c['second_capture'][clk+'_s'],'both_capture_layers')
  x=c['context'];check(x['prefix']['release_time']<x['prefix']['release_time']+x['estimated_delay'],'causal_positive_target')
  check(x['packet']['plan_id']<x['plan_id'] and x['packet']['actual_completion_time']<=x['prefix']['release_time']+1e-10,'active_packet_known')
  check(x['state']==prepmap[x['plan_id']]['event']['source_state'],'release_source_state')
  check(x['estimated_delay']==prepmap[x['plan_id']]['event']['estimated_delay'],'release_delay_identity')
 for i,p in enumerate(raw['plans'][1:]):
  near(p['physical_delay'],point['delay_s'][i%len(point['delay_s'])],'logical_delay')
  near(p['completion_time'],p['release_time']+p['physical_delay'],'logical_completion')
  check(p['prediction_mode']=='legacy' and p['prediction_architecture']=='A','legacy_mode')
 for ctrl in raw['controls']:near(ctrl['physical_latency'],point['tracker_delay_s'],'logical_tracker_delay')
 bounds={k:wire(v) for k,v in ident['nlp_bounds'].items()};backend={r['plan_id']:r for r in bykind['backend_output']};restored=0;maxg=0.0;maxb=0.0
 for adm in bykind['optimizer_output']:
  b=backend[adm['plan_id']];check(b['answer'] is not None and b.get('error') is None,'backend_return')
  original={k:wire(v) for k,v in b['answer'].items()};request={k:wire(v) for k,v in b['request'].items()};x=original['x'];g=original['g'];u=wire(adm['admitted_decision']);packed=adm['admitted_states_controls_slacks'];uv=[wire(p) for p in packed]
  check(len(x)==88 and len(g)==386 and all(map(math.isfinite,x+g)),'optimizer_shapes_finite')
  changed=[i for i,(q,z) in enumerate(zip(x,u)) if struct.pack('<d',q)!=struct.pack('<d',z)];check(changed in ([],[4]),'admitted_only_initial_progress',changed);restored+=bool(changed)
  check(u[4]==request['p'][4],'restoration_exact_initial')
  # Wire matrices use C-order, while NLP packing is column-major by state/input/slack node.
  flatten=[]
  for v,w in zip(uv,packed):
   rows,cols=w['shape'];flatten.extend(v[r*cols+c] for c in range(cols) for r in range(rows))
  check(flatten==u,'admitted_components_pack')
  rec=adm['diagnostics']['optimizer_output_admission'];check(rec['original_float64_le_hex']==b['answer']['x']['float64_le_hex'],'original_bits_identity')
  check(rec['accepted'] and rec['downstream_domain_passed'] and rec['raw_feasibility']['passed'] and rec['restored_feasibility']['passed'],'full_admission_gates')
  gv=max([0.]+[max(lo-v,v-hi,0) for lo,v,hi in zip(bounds['lbg'],g,bounds['ubg'])]);bv=max([0.]+[max(lo-v,v-hi,0) for lo,v,hi in zip(bounds['lbx'],x,bounds['ubx'])]);maxg=max(maxg,gv);maxb=max(maxb,bv)
  check(gv<=1e-6 and bv<=1e-8 and max(map(abs,g[:6]))<=1e-6,'raw_feasibility_bounds')
  near(gv,rec['raw_feasibility']['constraint_violation'],'raw_vs_reevaluated_constraints',1e-9)
  near(bv,rec['raw_feasibility']['variable_violation'],'raw_variable_violation')
  check(rec['restored_feasibility']['initial_progress_equality_violation']==0,'restored_equality_zero')
  check(u[:6]==prepmap[adm['plan_id']]['event']['predicted_state'],'NLP_initial_predictor_identity')
 times=[r['time'] for r in raw['states']];xs=[[r[k] for k in NAMES] for r in raw['states']]
 for i in range(1,len(xs)):xs[i][3]=xs[i-1][3]+wrap(xs[i][3]-xs[i-1][3])
 check(all(0<b-a<=.005+1e-10 for a,b in zip(times,times[1:])),'truth_monotonic_5ms')
 check(raw['end_time']-times[-1]<=.005+1e-10,'terminal_truth_gap')
 check(all(not r['boundary_violation'] and max(r['front_utilization'],r['rear_utilization'])<=1+1e-9 and .5<=r['vx']<=6 for r in raw['states']),'recorded_physical_bounds')
 rows=pairs[offset:offset+3*len(contexts)];offset+=len(rows);source_pairs[name]=rows
 for i,c in enumerate(contexts):
  context=c['context'];prefix=context['prefix'];target=prefix['release_time']+context['estimated_delay'];chunk=rows[3*i:3*i+3]
  check([r['method'] for r in chunk]==list('ABC'[i%3:]+'ABC'[:i%3]),'paired_rotation')
  for r in chunk:
   check(r['plan_id']==context['plan_id'] and r['release_time']==prefix['release_time'] and r['target']==target,'paired_context_identity')
   check(r['forecast_success'],'paired_forecast_success',name)
   eligible=times[0]<=target<=times[-1];check(r['eligible']==eligible,'paired_coverage_truth')
   if eligible:
    truth,bracket=interp(times,xs,target);near(bracket,r['bracket_s'],'paired_bracket');check(bracket<=.005+1e-10,'paired_5ms')
    u=list(prefix['applied_control'])
    for q in raw['controls']:
     app=q['application_time'];sample=q['time']
     if app<prefix['release_time']-1e-10 or app>target+1e-10:continue
     pending=prefix['pending_control'] is not None and sample<=prefix['release_time']+1e-10 and abs(app-prefix['pending_application_time'])<=1e-10 and [q['requested_delta'],q['requested_a_cmd']]==prefix['pending_control']
     if sample<target-1e-10 or pending:u=[q['delta'],q['a_cmd']]
    contaminated=any(h['accepted'] and prefix['release_time']<h['time']<target-1e-10 for h in raw['handoffs']);check(contaminated==r['contaminated'],'paired_contamination')
    for j,k in enumerate(NAMES):
     near(truth[j],r['actual_state'][j],'paired_actual_state');near(wrap(r['forecast_state'][j]-truth[j]) if j==3 else r['forecast_state'][j]-truth[j],r[k],'paired_state_residual')
    for j,k in enumerate(['delta','a_cmd']):near(u[j],r['actual_input'][j],'paired_actual_input');near(r['forecast_input'][j]-u[j],r[k],'paired_input_residual')
   if r['method']==name[-1]:
    e=prepmap[r['plan_id']]['event'];check(r['forecast_state']==e['predicted_state'] and r['forecast_input']==e['predicted_previous_control'],'native_paired_exact_'+r['method'])
   if name.endswith('-A') and r['method']=='A':check(r['A_exact_identity'] is True,'A_exact_identity_flag')
 for method in 'ABC':
  group=[r for r in rows if r['method']==method];s=report['paired_summaries'][name][method];eligible=[r for r in group if r['eligible'] and r['forecast_success']]
  check(len(group)==s['count'] and len(eligible)==s['eligible_count'],'paired_summary_counts')
  near(len(eligible)/len(group),s['eligible_fraction'],'paired_summary_fraction')
  for k in CHANNELS:near(math.sqrt(sum(r[k]**2 for r in eligible)/len(eligible)),s['errors'][k],'paired_RMS_'+k)
  for clk in ['wall','cpu']:cmpdist([r[clk+'_s'] for r in group],s[clk],'paired_'+clk)
 # Reconstruct accepted original node4 and every available original node directly from raw packets.
 statuses={h['plan_id']:('accepted' if h['accepted'] else 'rejected') for h in raw['handoffs']};statuses[0]='accepted' if raw['startup_packet_accepted'] else 'pending'
 fourth=[];expected_ex=[];future={};accepted={}
 for p in raw['packets']:
  pid=p['plan_id'];stamp=p['timestamps'];status=statuses.get(pid,'pending');reason=None
  if status!='accepted':reason=status+'_packet'
  elif stamp[4]>times[-1]:reason='post_termination_or_unrecorded_target'
  if reason:expected_ex.append({'plan_id':pid,'packet_status':status,'reason':reason,'target_time':stamp[4]})
  if status=='accepted':accepted[pid]=p
  for j,(tm,pred) in enumerate(zip(stamp,p['states'])):
   if not times[0]<=tm<=times[-1]:continue
   truth,_=interp(times,xs,tm);err=[wrap(v-q) if k==3 else v-q for k,(v,q) in enumerate(zip(truth,pred))]
   future[pid,j]=(tm,err,status)
   if j==4 and reason is None:fourth.append({'plan_id':pid,'time':tm,'actual_s_abs':truth[4],**dict(zip(NAMES,err))})
 pred=cr['prediction'];check(expected_ex==pred['excluded_predictions'],'original_node4_censoring');check(len(fourth)==pred['eligible_fourth_step_count'] and len(accepted)==pred['accepted_packet_count'],'original_node4_population')
 check(any(r['plan_id']==0 for r in fourth),'startup_node4_included');bins=[0]*8
 for r in fourth:bins[min(7,int((r['actual_s_abs']%length)/length*8))]+=1
 check(bins==pred['coverage']['eligible_counts_by_bin'],'original_node4_bins')
 for k in NAMES:near(math.sqrt(sum(r[k]**2 for r in fourth)/len(fourth)),pred['rms_by_channel'][k],'original_node4_RMS_'+k)
 for suffix,accepted_only in [('original_future_errors.csv',True),('all_prepared_future_errors.csv',False)]:
  with (O/'analysis'/f'{name}_{suffix}').open() as f:csvrows=list(csv.DictReader(f))
  expected={key:v for key,v in future.items() if not accepted_only or v[2]=='accepted'}
  check(len(csvrows)==len(expected),'all_original_nodes_population')
  for row in csvrows:
   v=expected[int(row['plan_id']),int(row['step'])];near(float(row['time']),v[0],'original_node_timestamp')
   for k,e in zip(NAMES,v[1]):near(float(row[k]),e,'all_original_node_error')
 # Independently aggregate native clocks, iterations, weighted tracking (retained reference errors), events and physical algebra.
 with (O/'analysis'/f'{name}_derived_physical.csv').open() as f:physical=list(csv.DictReader(f))
 check(len(physical)==len(raw['states']),'physical_population');nphys=0;maxbalance=0.;minload=math.inf;minden=math.inf
 for q,state in zip(physical,raw['states']):
  qn={k:float(v) for k,v in q.items() if k!='sector'};near(qn['time'],state['time'],'physical_timestamp');near(qn['s_abs'],state['s_abs'],'physical_progress')
  near(qn['front_combined_utilization'],state['front_utilization'],'physical_raw_utilization');near(qn['rear_combined_utilization'],state['rear_utilization'],'physical_raw_utilization')
  near(qn['front_body_x'],qn['fx_front']*math.cos(qn['delta'])-qn['fyf']*math.sin(qn['delta']),'physical_front_rotation')
  near(qn['front_body_y'],qn['fx_front']*math.sin(qn['delta'])+qn['fyf']*math.cos(qn['delta']),'physical_front_rotation')
  near(qn['fx_total'],2*state['a_cmd'],'physical_Fx_over_m');near(qn['fzf']+qn['fzr'],19.62,'physical_load_conservation')
  check(qn['fzf']>1e-6 and qn['fzr']>1e-6 and qn['frenet_denominator']>.01,'physical_domain')
  minload=min(minload,qn['fzf'],qn['fzr']);minden=min(minden,qn['frenet_denominator']);maxbalance=max(maxbalance,abs(qn['longitudinal_balance_residual']));nphys+=1
 near(minload,cr['physical']['minimum_axle_load_N'],'physical_min_load');near(minden,cr['physical']['minimum_frenet_denominator'],'physical_min_frenet');near(maxbalance,cr['physical']['max_abs_longitudinal_balance_residual_N'],'physical_balance')
 for window,w in cr['windows'].items():
  lo,hi=w['time_range'];selected=preps if window=='whole' else [p for p in preps if lo<=p['release_time']<hi]
  for clk in ['wall','cpu']:cmpdist([p['cost']['complete_'+clk+'_s'] for p in selected],w['complete'][clk],'native_complete_'+clk)
  cmpdist([p['event']['original_solver_statistics']['iterations'] for p in selected],w['iterations'],'iterations')
  total=0.;ss=[0.,0.,0.]
  for q in physical:
   t=float(q['time']);weight=max(0.,min(t+float(q['dt']),hi)-max(t,lo));total+=weight
   for j,k in enumerate(['ey','heading','vx']):ss[j]+=weight*float(q['tracking_'+k])**2
  for j,v in enumerate(ss):near(math.sqrt(v/total),w['tracking'][j],'weighted_tracking')
  errs=[r for r in fourth if lo<=r['time']<hi]
  for k in NAMES:near(math.sqrt(sum(r[k]**2 for r in errs)/len(errs)) if errs else None,w['prediction_rms'][k],'window_node4_RMS')
  for k,rawk in [('misses','misses'),('codriver_misses','codriver_misses'),('fallbacks','fallbacks')]:check(w[k]==sum(lo<=r['time']<hi for r in raw[rawk]),'event_counts_'+k)
  check(w['rejections']==sum(not r['accepted'] and lo<=r['time']<hi for r in raw['handoffs']),'event_rejections')
  urg=[r for r in raw['releases'] if r['urgent'] and lo<=r['time']<hi];check(w['urgent']==len(urg),'event_urgent')
  check(w['busy']==sum(r.get('kind')=='urgent_replan' and r.get('busy',False) and lo<=r['time']<hi for r in raw['triggers']),'event_busy')
 for i,c in enumerate(raw['controls']):
  check(abs(c['delta'])<=.4+1e-12 and -3<=c['a_cmd']<=2,'physical_actuator_bounds')
  if i:check(abs(c['delta']-raw['controls'][i-1]['delta'])<=c['application_time']-raw['controls'][i-1]['application_time']+1e-10,'physical_steering_rate')
 # Confirm two independently reconciled seam crossings from retained states plus the separately recorded terminal endpoint.
 progress=[r['s_abs'] for r in raw['states']]+[raw['terminal_state']['state'][4]];ctimes=times+[raw['terminal_state']['time']];cross=[]
 for multiple in (1,2):
  j=bisect.bisect_left(progress,multiple*length)
  if 0<j<len(progress):cross.append(ctimes[j-1]+(ctimes[j]-ctimes[j-1])*(multiple*length-progress[j-1])/(progress[j]-progress[j-1]))
 check(len(cross)==len(summary['completion']['reconciled_crossing_times_s']),'crossing_count')
 for x,y in zip(cross,summary['completion']['reconciled_crossing_times_s']):near(x,y,'crossing_time')
 sup=read(O/f'{name}.supervisor.json');preflight=read(O/f'{name}.preflight.json');claim=read(O/f'{name}.claim.json')
 check(sup['reason']=='worker_exit' and sup['returncode']==(2 if name=='G2G10-B' else 0) and sup['wall_s']<point['wall_ceiling_s'],'bounded_worker_exit')
 check(sup['minimum_observed_free_disk_bytes']>=2**30 and preflight['free_bytes']>=8*2**30 and not preflight['competing_processes'],'disk_process_gates')
 check(claim['case']==name and claim['executable_revision']=='8c293fc793a0c215f41a8b8147a8fa22a2bf9d24','one_shot_claim')
 archive=D/'results'/f'{name}_evidence.tar.gz'
 with tarfile.open(archive) as tf:
  for m in tf.getmembers():
   if not m.isfile():continue
   h=hashlib.sha256();f=tf.extractfile(m)
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   check(h.hexdigest()==sha(O/m.name),'archive_raw_identity',m.name)
 case_hashes[name]={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in (O/name).iterdir() if p.is_file()}
 a['cases'][name]={'attempts':len(preps),'recurring_contexts':len(contexts),'journal_records':len(records),'last_confirmed_time_s':last['physical_time'],'max_raw_constraint_violation':maxg,'max_raw_variable_violation':maxb,'restored_decisions':restored,'eligible_node4':len(fourth),'accepted_packets':len(accepted),'exclusions':collections.Counter(r['reason'] for r in expected_ex),'bins':bins,'paired_count':len(rows),'paired_eligible':sum(r['eligible'] for r in rows),'end_time':raw['end_time'],'crossings':cross,'failed_handoffs':[h for h in raw['handoffs'] if not h['accepted']],'native_wall_mean_s':cr['windows']['whole']['complete']['wall']['mean'],'selected_prediction_rms_m':pred['selected_prediction_rms_m'],'elapsed_s':time.perf_counter()-t0}
 del records,bykind,raw,physical
check(offset==len(pairs) and all_preps==3089 and all_contexts==3083,'complete_populations')
a['evidence_hashes']=case_hashes
# Test evidence reuse applies by contents, actual imports, environment and unchanged assertions.
for f in ['checks_correction/04_result.json','checks_residual/result.json']:
 r=read(D/f);changes=[p for p,h in r['source_sha256'].items() if sha(R/p)!=h];env=r['actual_environment'];im=[n for n,m in env['imported_repository_modules'].items() if sha(pathlib.Path(m['path']))!=m['sha256']]
 a['check_applicability'][f]={'selection':r['selection'],'exit_code':r['exit_code'],'source_mismatches':changes,'actual_import_mismatches':im,'environment_versions_match':all(importlib.metadata.version(p)==v for p,v in env['versions'].items()),'python_match':platform.python_version()==r['python'],'native_single':env['native']['blas_threading_mode']==1 and env['observed_threads']==1}
# Re-evaluate every numeric prospective criterion independently from its recorded operands.
for point,methods in report['decisions'].items():
 for method,decision in methods.items():
  for key,v in decision['criteria'].items():
   if 'baseline' not in v or 'candidate' not in v:continue
   x,y=v['baseline'],v['candidate']
   if any(z is None or not isinstance(z,(int,float)) or not math.isfinite(z) or z<0 for z in (x,y)):status='INCONCLUSIVE'
   elif key.endswith(('min_clearance','min_reserve')):status='PASS' if x>0 and y>0 and y>=.9*x else 'FAIL'
   elif key.endswith(('urgent','busy','rejections','codriver_misses','fallbacks')):status='PASS' if y<=x else 'FAIL'
   else:
    improvement=.25 if '.paired.' in key and key.endswith(('_mean')) else .05 if '.complete_' in key and key.endswith('_mean') else 0
    degradation=0 if improvement else .1
    status='PASS' if (y==0 and improvement==0 if x==0 else y<=(1-improvement+degradation)*x) else 'FAIL'
   check(status==v['status'],'prospective_criterion_operands',point+method+':'+key)
  a.setdefault('dispositions',{})[point+'-'+method]={'disposition':decision['disposition'],'criterion_counts':collections.Counter(v['status'] for v in decision['criteria'].values())}
a['total_preparations']=all_preps;a['total_contexts']=all_contexts;a['total_forecasts']=len(pairs)
a['elapsed_s']=time.perf_counter()-T
(V/'audit_data.json').write_text(json.dumps(a,indent=2)+'\n')
print(json.dumps({k:v for k,v in a.items() if k not in ['evidence_hashes','comparisons','maximum_absolute_discrepancy']},indent=2))
print('comparisons',sum(a['comparisons'].values()),'maximum discrepancy',max(a['maximum_absolute_discrepancy'].values()))
