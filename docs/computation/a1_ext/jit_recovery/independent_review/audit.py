"""Independent stdlib audit of immutable retained JIT observations; no numerical imports."""
import pathlib,json,hashlib,time,subprocess,struct,math,statistics,collections,importlib.metadata,platform,re
T=time.perf_counter();R=pathlib.Path.cwd();D=R/'docs/computation/a1_ext';O=R/'results/computational_a1_jit';V=D/'jit_recovery/independent_review';read=lambda p:json.loads(p.read_text());git=lambda *a:subprocess.check_output(['git',*a],text=True).strip()
out={'schema':'apex.a1-jit.independent-stdlib-audit/1','reviewed_revision':git('rev-parse','HEAD'),'failures':[],'counts':collections.Counter(),'max_discrepancy':collections.defaultdict(float),'sources':{},'pairs':[]}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def ok(v,k):
 out['counts'][k]+=1
 if not v:out['failures'].append(k)
def near(x,y,k):
 out['max_discrepancy'][k]=max(out['max_discrepancy'][k],abs(x-y));ok(abs(x-y)<=1e-11*max(1,abs(x),abs(y)),k)
def flat(v):
 if isinstance(v,list):return [x for row in v for x in flat(row)]
 return [float(v['nonfinite']) if isinstance(v,dict) and 'nonfinite' in v else float(v)]
def wire(w):
 b=bytes.fromhex(w['float64_le_hex']);x=list(struct.unpack('<'+'d'*(len(b)//8),b));y=flat(w['values']);ok(len(x)==math.prod(w['shape'])==len(y),'wire_shape');ok(all(struct.pack('<d',a)==struct.pack('<d',b) for a,b in zip(x,y)),'wire_bits');return x
def md(a,b):return max([abs(x-y) for x,y in zip(flat(a),flat(b))],default=0)
seal=read(D/'source_manifest.json');sets={'EXT':seal['files'],'science':read(R/'docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json')['execution_source_sha256'],'A1':read(R/'docs/computation/a1/campaign_20261208/readiness/receipt.json')['execution_source_sha256'],'Pi_unchanged':{p:h for p,h in read(R/'docs/computation/a1_pi/source_manifest.json')['files'].items() if p!='experiments/a1_pi/benchmark.py'}}
for name,files in sets.items():
 bad=[p for p,h in files.items() if sha(R/p)!=h];out['sources'][name]={'count':len(files),'mismatches':bad};ok(not bad,'source_'+name)
manifest=read(D/'pi_manifest.json');out['source_manifest_sha256']=sha(D/'source_manifest.json');out['pi_manifest_sha256']=sha(D/'pi_manifest.json');ok(manifest['source_manifest_sha256']==out['source_manifest_sha256'],'pi_source_seal')
for p in (D/'jit_recovery').glob('pi_authorization*.json'):ok(read(p)['manifest_sha256']==out['pi_manifest_sha256'],'template_manifest')
sup={name:read(O/(name+'.supervisor.json')) for name in ['O2','readback','software']};test=read(O/'software/invocation.json');ok(test['source']['manifest_sha256']==out['source_manifest_sha256'] and test['source']['revision']=='3539ff1936f229b01ebb45712c99d72ddb8b122e','test_source');ok('43 passed in ' in (O/'software.worker.log').read_text() and 'observed_threads=1' in (O/'software.worker.log').read_text() and sup['software']['returncode']==0,'43_tests');ok(not git('diff','--name-only','3539ff1','HEAD','--',*seal['files']),'tested_source_unchanged')
lock=dict(re.findall(r'^([\w-]+)==([^\s]+)',(R/'docs/computation/a1_pi/requirements.lock').read_text(),re.M));ok(platform.python_version()=='3.12.14' and all(importlib.metadata.version(k)==v for k,v in lock.items()),'versions')
for rev,name in [('1408012b68420a728685ef4cee4dacc070bc664b','O2'),('07feff7989da5149edc94b5b3745fd152537fab4','readback')]:
 blob=subprocess.check_output(['git','show',rev+':docs/computation/a1_ext/source_manifest.json']);r=read(O/name/'result.json');ok(hashlib.sha256(blob).hexdigest()==r['source']['manifest_sha256'] and rev==r['source']['revision'],'historical_seal_'+name)
out['accepted_science_evidence_diff']=git('diff','--name-only','b83f07f','HEAD','--','src','scripts','configs','experiments/a1','experiments/a1_pi','docs/computation/a1_pi/fixtures','docs/computation/a1_ext/evidence').splitlines();ok(not out['accepted_science_evidence_diff'],'science_and_prior_evidence_preserved')
orig=read(O/'O2/result.json');rb=read(O/'readback/result.json');rows=read(O/'O2/complete_samples.json');by={(r['snapshot'],r['variant'],r['repetition']):r for r in rows};ok(len(rows)==len(by)==36 and all(r['success'] for r in rows),'36_prepares');ok(orig['outcome']=='sampling' and orig['optimizer_calls']==0 and sup['O2']['returncode']==1 and "KeyError: 'plan_id'" in (O/'O2.worker.log').read_text(),'original_postprocess_failure_preserved');ok(rb['compilation_invocations']==rb['optimizer_invocations']==0 and sup['readback']['returncode']==0,'readback_no_compile_or_solve');ok(not (O/'O1').exists(),'no_O1')
receipts=orig['compiled_setup']['jit']['receipts'];ok({r['phase'] for r in receipts}=={'compile','link'} and all(r['returncode']==0 and r['reason']=='returned' for r in receipts),'build_pass');near(sum(r['wall_s'] for r in receipts),orig['compiled_setup']['jit']['compiler_and_linker_s'],'build_sum');ok(sum(r['wall_s'] for r in receipts)<300,'build_within_watchdog');link=next(r for r in receipts if r['phase']=='link');library=O/'O2/jit_G2G10'/pathlib.Path(link['command'][link['command'].index('-o')+1]).name;csource=O/'O2/jit_G2G10'/next(x for r in receipts for x in r['command'] if x.endswith('.c'));ok(sha(library)==rb['library_sha256'] and sha(csource)==rb['generated_source_sha256'],'exact_library_source');out['library_sha256']=sha(library);out['generated_source_sha256']=sha(csource)
maps={};attempts=0
for folder in sorted((O/'O2').glob('G2G10_*-C*')):
 kinds=collections.defaultdict(dict)
 with (folder/'execution.jsonl').open() as f:
  for i,line in enumerate(f):
   r=json.loads(line);ok(line.endswith('\n') and r['sequence']==i,'journal_sequence');p=r['payload'];k=r['kind']
   if k in ['original_backend','optimizer_output','preparation_cost','complete_invocation']:
    pid=p['cost']['plan_id'] if k=='preparation_cost' else p.get('plan_id',p.get('repetition'));ok(pid not in kinds[k],'unique_record');kinds[k][pid]=p
 ok(all(len(kinds[k])==6 for k in ['original_backend','optimizer_output','preparation_cost','complete_invocation']),'six_records_each_kind');variant='C-JIT' if folder.name.endswith('-C-JIT') else 'C';name=folder.name.removesuffix('-'+variant)
 for i,backend in kinds['original_backend'].items():
  b=backend['record'];ans={k:wire(w) for k,w in b['answer'].items()};req={k:wire(w) for k,w in b['request'].items()};adm=kinds['optimizer_output'][i];cost=kinds['preparation_cost'][i]['cost'];e=cost['event'];u=wire(adm['admitted_decision']);x=ans['x'];g=ans['g'];attempts+=1
  ok(len(x)==len(u)==88 and len(g)==386 and all(map(math.isfinite,x+g)),'finite_full_arrays');ok([j for j,(a,b) in enumerate(zip(x,u)) if struct.pack('<d',a)!=struct.pack('<d',b)] in [[],[4]],'only_initial_progress_restoration');ok(u[4]==req['p'][4] and req['p'][:6]==e['predicted_state'],'initial_identity');a=e['optimizer_output_admission'];ok(a['accepted'] and a['raw_feasibility']['passed'] and a['restored_feasibility']['passed'] and a['downstream_domain_passed'],'admission');ok(a['original_float64_le_hex']==b['answer']['x']['float64_le_hex'],'original_bits')
  gv=max([0.]+[max(lo-v,v-hi,0.) for lo,v,hi in zip(req['lbg'],g,req['ubg'])]);bv=max([0.]+[max(lo-v,v-hi,0.) for lo,v,hi in zip(req['lbx'],x,req['ubx'])]);ok(gv<=1e-6 and bv<=1e-8 and max(map(abs,g[:6]))<=1e-6 and e['max_slack']<=1e-6,'original_bounds_slack')
  for clock in ['wall','cpu']:near(cost['solution_ready_controller'][clock+'_s']+cost['evidence_only'][clock+'_s'],cost['instrumented_ready'][clock+'_s'],'joint_cost')
  row=by[name,variant,i];ok(row['cost']==cost and row==kinds['complete_invocation'][i],'journal_top_level_identity');ok(row['backend_calls_after']==row['backend_calls_before']+1,'actual_backend_count')
 maps[name,variant]=kinds
ok(attempts==36,'all36_raw_answers')
for pair in rb['parity']['pairs']:
 name,i=pair['snapshot'],pair['repetition'];a,b=[maps[name,v] for v in ['C','C-JIT']];ba,bb=[m['original_backend'][i]['record'] for m in [a,b]];ca,cb=[m['preparation_cost'][i]['candidate'] for m in [a,b]];ea,eb=[m['preparation_cost'][i]['cost']['event'] for m in [a,b]];ok(ba['request'].keys()==bb['request'].keys() and all(w['shape']==bb['request'][k]['shape'] and w['float64_le_hex']==bb['request'][k]['float64_le_hex'] for k,w in ba['request'].items()),'identical_paired_request')
 for key,value in [('objective_abs',abs(ea['objective']-eb['objective'])),('states_max_abs',md(ca['states'],cb['states'])),('inputs_max_abs',md(ca['controls'],cb['controls'])),('gains_max_abs',md(ca['gains'],cb['gains']))]:near(value,pair[key],'pair_'+key)
 ok(pair['passed'] and all(pair['checks'].values()),'pair_pass');ok(set(pair['oracles'])=={'nlp_f','nlp_g','nlp_grad_f','nlp_jac_g','nlp_hess_l'} and all(v['passed'] and all(math.isfinite(n) for n in v['max_abs']) for v in pair['oracles'].values()),'five_oracles_recorded');out['pairs'].append({k:pair[k] for k in ['snapshot','repetition','objective_abs','states_max_abs','inputs_max_abs','gains_max_abs']})
ok(len(out['pairs'])==18 and rb['parity']['passed'],'all18_pairs')
for label,summaries in rb['parity']['recurring'].items():
 name,variant=label.split('/');rs=[r for r in rows if r['snapshot']==name and r['variant']==variant and r['partition']=='same_retained_warm_seed']
 for metric,s in summaries.items():
  vals=[r['cost']['solver_invocation']['wall_s'] if metric=='solver' else r['complete_latency_s'] for r in rs];ok(len(vals)==s['n'],'recurring_count');near(statistics.mean(vals),s['mean_s'],'recurring_mean');near(statistics.median(vals),s['median_s'],'recurring_median');near(max(vals),s['max_s'],'recurring_max')
ok(collections.Counter(r['partition'] for r in rows)=={'first_invocation':2,'same_retained_warm_seed':34},'real_first_call_partition')
for name,s in sup.items():ok(s['reason']=='worker_exit' and s['wall_s']<s['wall_limit_s'] and s['minimum_observed_free_disk_bytes']>=2**30,'resource_'+name)
out['resource']={'workers':{n:{k:s[k] for k in ['reason','returncode','wall_s','wall_limit_s','minimum_observed_free_disk_bytes']} for n,s in sup.items()},'compiler_receipts':receipts,'all_output_bytes':sum(p.stat().st_size for p in O.rglob('*') if p.is_file())};out['evidence_hashes']={str(p.relative_to(R)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.rglob('*') if p.is_file()};out['audit_attempt01']={'reason':'Audit assumed numeric JSON bounds; legitimate nonfinite bound sentinels caused struct.error','exit_code':1,'tool_process_wall_s':0.175529375,'disposition':'Audit parser corrected; no source/evidence change'};out['body_elapsed_s']=time.perf_counter()-T;out['disposition']='PASS' if not out['failures'] else 'CHANGES_REQUIRED';write_start=time.perf_counter();(V/'audit.json').write_text(json.dumps(out,indent=2)+'\n');export=time.perf_counter()-write_start;print(json.dumps({k:v for k,v in out.items() if k not in ['evidence_hashes','pairs','resource']},indent=2));print(json.dumps({'export_wall_s':export,'successful_audit_body_plus_export_s':out['body_elapsed_s']+export,'failed_plus_successful_audit_s':.175529375+out['body_elapsed_s']+export,'audit_bytes':(V/'audit.json').stat().st_size}))
