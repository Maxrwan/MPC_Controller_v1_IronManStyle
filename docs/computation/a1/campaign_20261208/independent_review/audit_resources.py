import pathlib,json,time,subprocess,hashlib
T=time.perf_counter();R=pathlib.Path.cwd();D=R/'docs/computation/a1/campaign_20261208';O=R/'results/computational_a1/numerical_20261208';V=D/'independent_review'
def size(p):return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
def read(p):return json.loads(p.read_text())
phases={p:read(V/p)['elapsed_s'] for p in ['audit_inventory.json','audit_data.json','audit_reconciliation_initial.json','audit_reconciliation.json']}
command=subprocess.run(['git','count-objects','-v'],capture_output=True,text=True,check=True)
git={k:int(v) for k,v in (line.split(': ') for line in command.stdout.splitlines())}
tmp={str(p):p.stat().st_size for p in pathlib.Path('/private/tmp').iterdir() if p.is_file() and 'a1' in p.name.lower()}
actual={'campaign_root_bytes':size(O),'versioned_campaign_bytes_including_review':size(D),'temporary_a1_named_files_bytes':sum(tmp.values()),'conservative_all_shared_git_object_storage_bytes':1024*(git['size']+git['size-pack']+git['size-garbage'])}
manifest=read(D/'results/manifest.json');phases['resource_audit']=time.perf_counter()-T
out={'phases_actual_elapsed_s':phases,'actual_data_audit_elapsed_s':sum(phases.values()),'closeout_export_allowance_s':1.0,'charged_review_audit_export_s':sum(phases.values())+1.,'previous_charged_s':manifest['analysis_export_charged_s_before_independent_review'],'shared_allocation_s':1200.,'aggregate_allocation_bytes':3*2**30,'components':actual,'temporary_files':tmp,'git_count_objects':git,'git_warning_preserved':command.stderr.strip(),'git_method':'Intentionally overcount all shared historical Git object storage, including unrelated work. No Git storage changed.','review_output_bytes_before_report_receipt':size(V),'final_report_receipt_byte_reserve':1024*1024,'formal_verification_admin_allowance_s':'Parent will add30s administrative inspection allowance plus its actual formal audit; excluded here to avoid double charge.'}
out['shared_charged_through_review_s']=out['previous_charged_s']+out['charged_review_audit_export_s'];out['conservative_aggregate_upper_bytes']=sum(actual.values())+out['final_report_receipt_byte_reserve'];out['within_limits']=out['shared_charged_through_review_s']<1200 and out['conservative_aggregate_upper_bytes']<3*2**30
(V/'audit_resources.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
