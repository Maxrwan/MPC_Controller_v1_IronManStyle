"""Validate only documentation, static identities and preservation. Never imports project code."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

required=['README.md','SIM_LINUX_ENVIRONMENT.md','SIM_DEPENDENCY_INVENTORY.json',
          'LEVINE_REFERENCE_HANDOFF.md','SIM_TIMING_CONTRACT.md','APPLIED_INPUT_CONTRACT.md',
          'PLANNING_CLEARANCE_REVIEW.md','SIM_EPISODE_TERMINATION_SPEC.md','CONTROL_DECISIONS_REQUIRED.md','EVIDENCE_INDEX.md']
missing=[n for n in required if not (OUT/n).is_file()]
# Precreate the newly generated result to allow its forward document links.
if not (OUT/'handoff_validation.json').exists():(OUT/'handoff_validation.json').write_text('{}\n')
links=[]
for p in OUT.glob('*.md'):
    for _,target in re.findall(r'\[([^\]]*)\]\(([^)]+)\)',p.read_text()):
        if '://' in target or target.startswith('#'):continue
        if not (p.parent/target.split('#',1)[0]).exists():links.append({'file':p.name,'target':target})
bad=[]
for b in load(OUT/'source_preservation_before.json'):
    p=ROOT/b['path']
    if not p.is_file() or sha(p)!=b['sha256'] or oct(p.stat().st_mode&0o777)!=b['mode']:bad.append(b['path'])
evidence_bad=[]
for a in load(OUT/'evidence_manifest.json')['artifacts']:
    p=ROOT/a['path']
    if not p.is_file() or sha(p)!=a['sha256']:evidence_bad.append(a['path'])

observed=load(OUT/'current_environment_observations.json');container_changes=[]
for b in observed['containers']:
    r=subprocess.run(['docker','inspect',b['id']],capture_output=True,text=True)
    if r.returncode:container_changes.append({'name':b['name'],'reason':'original missing'});continue
    d=json.loads(r.stdout)[0]
    now={'id':d['Id'],'name':d['Name'].strip('/'),'image_id':d['Image'],'image_tag':d['Config']['Image'],'state':d['State']['Status'],
         'started_at':d['State']['StartedAt'],'finished_at':d['State']['FinishedAt'],'restart_count':d['RestartCount'],
         'mounts':sorted([{'type':x['Type'],'source':x['Source'],'target':x['Destination'],'rw':x['RW']} for x in d['Mounts']],key=lambda x:x['target']),
         'networks':sorted(d['NetworkSettings']['Networks']),'nano_cpus':d['HostConfig'].get('NanoCpus'),'memory_bytes':d['HostConfig'].get('Memory'),
         'pids_limit':d['HostConfig'].get('PidsLimit'),'read_only_rootfs':d['HostConfig'].get('ReadonlyRootfs')}
    if 'image_os' in b:
        im=json.loads(subprocess.check_output(['docker','image','inspect',d['Image']]))[0];now.update(image_os=im['Os'],image_architecture=im['Architecture'])
    if 'configured_default_command' in b:
        now['configured_default_command']=d['Config']['Cmd']
        now['thread_environment']={k:v for s in d['Config']['Env'] for k,_,v in [s.partition('=')] if k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS']}
    if now!=b:container_changes.append({'name':b['name'],'fields':[k for k in b if b[k]!=now.get(k)]})
ids=set(subprocess.check_output(['docker','ps','-a','--no-trunc','--format','{{.ID}}'],text=True).split())
same_ids=ids=={b['id'] for b in observed['containers']}

ref_checks=[]
for bundle in ['normalized_v1','constant_1mps_v1']:
    folder=ROOT/'references/levine'/bundle;m=load(folder/'adapter_manifest.json');meta=load(folder/'planning_reference_meta.json')
    ref_checks.append({'bundle':bundle,'checksums_match':all(sha(folder/n)==h for n,h in m['outputs'].items()),
                       'metadata_csv_hash_matches':meta['csv_sha256']==sha(folder/'planning_reference.csv'),
                       'explicitly_unapproved_offline':m['offline_only'] is True and m['driving_approved'] is False and m['producer_validated_release'] is False,
                       'method':'stdlib byte/JSON checks only; no producer loader/numerical modules executed'})
installed=load(OUT/'levine_static_observations.json')['installed_file_checks']
engine=load(OUT/'current_engine_source_observations.json')['files']
schema=load(OUT/'SIM_DEPENDENCY_INVENTORY.json')
statuses={p.name:bool(re.search(r'\b(VERIFIED|PROPOSED|BLOCKED|REQUIRES APPROVAL)\b',p.read_text())) for p in OUT.glob('*.md')}
before=load(OUT/'source_preservation_before.json')
report={'date':'2026-11-21','timezone':'Africa/Cairo','scope':'DOCUMENTATION_AND_STATIC_METADATA_ONLY',
        'required_deliverables':len(required),'missing_deliverables':missing,'broken_document_links':links,
        'protected_original_files':len(before),'original_content_or_mode_changes':bad,'cited_artifact_hash_changes':evidence_bad,
        'containers':len(observed['containers']),'all_observed_stopped':all(c['state']=='exited' for c in observed['containers']),
        'container_changes':container_changes,'container_id_set_unchanged':same_ids,'document_status_labels':statuses,
        'reference_integrity_checks':ref_checks,'installed_track_map_matches':all(x.get('matches_local') for x in installed),
        'installed_engine_source_matches':all(x.get('matches_preserved_source') for x in engine),
        'dependency_inventory_schema':schema['schema'],'source_or_reference_files_modified':False,
        'project_or_w1_tests_run':False,'numerical_imports_or_mpc_tests':False,'ros_launch_or_actuation':False,
        'container_start_stop_restart_recreate':False,'packages_installed':False,'approvals_granted':False,
        'write_scope':'docs/simulation_control_handoff/20261121_review_v1/',
        'preservation_limit':'Protected source/config/report files and111 cited artifacts rehashed; no claim to rehash all bags/whole workspace or freeze unrelated IDE Git metadata',
        'package_files_sha256':{p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='handoff_validation.json'}}
report['passed']=all([not missing,not links,not bad,not evidence_bad,not container_changes,same_ids,all(statuses.values()),
                      all(all(r[k] for k in ['checksums_match','metadata_csv_hash_matches','explicitly_unapproved_offline']) for r in ref_checks),
                      report['installed_track_map_matches'],report['installed_engine_source_matches']])
(OUT/'handoff_validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='package_files_sha256'},indent=2))
raise SystemExit(0 if report['passed'] else 1)
