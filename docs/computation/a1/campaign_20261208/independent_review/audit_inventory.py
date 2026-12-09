import json, pathlib, time, hashlib, subprocess, tarfile
T=time.perf_counter(); R=pathlib.Path.cwd(); D=R/'docs/computation/a1/campaign_20261208'; O=R/'results/computational_a1/numerical_20261208'; V=D/'independent_review'
def read(p): return json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def view(v):
 if isinstance(v,dict):return {k:(f'dict:{len(x)}' if isinstance(x,dict) else f'list:{len(x)}' if isinstance(x,list) else x) for k,x in v.items()}
 return str(type(v))
a={'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'checks':{}}
for f in ['checks/result.json','checks_correction/04_result.json','checks_residual/result.json','readiness/audit_8c293fc.json','results/manifest.json']:
 v=read(D/f);a['checks'][f]=view(v)
a['root']={f:view(read(O/f)) for f in ['identity.json','campaign_exit.json','progress.json']}
for name in ['CE5-A','G2G10-B']:
 raw=read(O/name/'raw.json');a[name]={'raw':view(raw),'state':raw['states'][0],'plan':raw['plans'][1],'packet':view(raw['packets'][0])}
 with (O/name/'execution.jsonl').open() as f:
  examples={}
  for line in f:
   r=json.loads(line)
   if r['kind'] not in examples:examples[r['kind']]=view(r['payload'])
 a[name]['journal_examples']=examples
report=read(D/'results/analysis.json');a['report']=view(report);a['case_report']=view(report['cases']['CE5-A'])
with (O/'analysis/paired.jsonl').open() as f:a['paired_row']=json.loads(next(f))
a['hash_audit']={}
for f,e in read(D/'binding.json')['approved_files'].items():a['hash_audit'][f]=sha(R/f)==e
receipt=read(D/'readiness/receipt_8c293fc.json')
for f,e in receipt['execution_source_sha256'].items():a['hash_audit'][f]=sha(R/f)==e
frozen=read(R/'docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json')['execution_source_sha256']
a['frozen_bindings']={'count':len(frozen),'mismatches':[f for f,e in frozen.items() if sha(R/f)!=e]}
manifest=read(D/'results/manifest.json');a['artifact_mismatches']=[]
for f,m in manifest['artifacts'].items():
 p=D/'results'/f
 if sha(p)!=m['sha256'] or p.stat().st_size!=m['bytes']:a['artifact_mismatches'].append(f)
a['archive_members']={}
for p in sorted((D/'results').glob('*.tar.gz')):
 with tarfile.open(p) as t:a['archive_members'][p.name]=[{'name':m.name,'size':m.size} for m in t.getmembers()]
a['elapsed_s']=time.perf_counter()-T
(V/'audit_inventory.json').write_text(json.dumps(a,indent=2)+'\n')
print(json.dumps({k:v for k,v in a.items() if k!='archive_members'},indent=2))
print('ARCHIVES',json.dumps({k:len(v) for k,v in a['archive_members'].items()}))
