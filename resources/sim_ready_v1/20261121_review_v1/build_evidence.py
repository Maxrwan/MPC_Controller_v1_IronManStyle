"""Documentation-only evidence assembly. No project imports or runtime activation."""
import hashlib
import json
import re
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]

def read(p):return json.loads((ROOT/p).read_text())
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def write(name,data):
    p=OUT/name
    if p.exists():raise SystemExit('Refuse overwrite: '+str(p))
    p.write_text(json.dumps(data,indent=2)+'\n')

observed=json.loads((OUT/'current_environment_observations.json').read_text())
hist_env=read('runs/mpc_docker_sidecar/output/validation-v2/environment.json')
w1_env=read('runs/mpc_phase7b2/sidecar_environment.json')
lock=(ROOT/'docker/mpc/requirements-linux-arm64.lock').read_text()
pins=re.findall(r'^([A-Za-z0-9_.-]+)==([^\s\\]+)',lock,re.M)
facts=[]
for o in observed['stopped_file_observations']:
    if o.get('distribution'):
        facts.append({'name':o['distribution'],'version':o['version'],'status':'VERIFIED','basis':'current stopped-container installed METADATA; not numerical import test','container_path':o['path'],'metadata_sha256':o['sha256']})
facts += [dict(name='CPython',version='3.12.16',status='VERIFIED',basis='current /usr/local/include/python3.12/patchlevel.h + matching previous executable probe; binary not executed now'),
          dict(name='IPOPT',version='3.14.19',status='VERIFIED',basis='current CasADi bundled include/coin-or/IpoptConfig.h; loaded plugin/binary version is unverified in this handoff')]
inventory=dict(schema='apex.simulation-control.dependency-inventory/1',date='2026-11-21',timezone='Africa/Cairo',
 status='VERIFIED',status_scope='static metadata and source/lock records verified only; target admission BLOCKED',
 current_observation_file='current_environment_observations.json',current_daemon=observed['daemon_metadata'],
 containers=observed['containers'],current_selected_package_observations=facts,
 locked_mpc_packages=[{'name':n,'version':v,'status':'VERIFIED','basis':'current lock declaration; not claim of fresh installed-package inventory'} for n,v in pins],
 build_time_freeze=next(o['freeze_entries'] for o in observed['stopped_file_observations'] if o['path']=='/opt/apex/pip-freeze.txt'),
 build_time_freeze_status='VERIFIED file read now; contents record build-time installation, not live runtime measurement',
 historical_runtime={'status':'VERIFIED','basis':'previous saved results, not rerun','environment_source':'runs/mpc_docker_sidecar/output/validation-v2/environment.json',
   'environment_sha256':sha('runs/mpc_docker_sidecar/output/validation-v2/environment.json'),'python':hist_env['python'],
   'blas_pools':hist_env['threadpools'],'process_thread_count':hist_env['actual_process_threads'],
   'ipopt_plugin_available':hist_env['ipopt_plugin_available'],
   'phase7a_source':'runs/mpc_docker_sidecar/output/phase7a/accepted-v1/integration/summary.json'},
 humble_environment={'status':'VERIFIED','scope':'recipe/dependency records and image architecture; no current Humble interpreter/package execution',
   'ros':'Humble','python_declared':'3.10','python_previously_observed':'3.10.12','numpy_recorded_apt':'1:1.21.5-1ubuntu22.04.1','scipy_recorded_apt':'1.8.0-1exp2ubuntu1',
   'gym_declared':'0.19.0','pyglet_declared':'1.4.11','engine_revision':'4fdb9c7e6fb7c701290f4dc18377d07c1681724f','source':'docker/humble/dependencies.lock'},
 unverified=['Current executable version/import/native plugin loading is not re-executed','Current active BLAS/native solver backend/thread counts; no live process exists','Full installed RECORD/native-file admission and current exhaustive distribution inventory','Current guest clock-domain equality of future source/receiver processes','Fresh Linux/Levine W1 software admission and experiment permission'],
 w1_admission={'status':'BLOCKED','original_target':'Darwin / Python 3.12.14 / supported Accelerate SINGLE; source/ancestry/RECORD/native admission',
   'target_proposed':'Linux ARM64 / Python 3.12.16 / OpenBLAS','historical_metadata_source':'runs/mpc_phase7b2/sidecar_environment.json',
   'pip_previously_observed':w1_env['versions'].get('pip'),'ruff_previously_observed':w1_env['versions'].get('ruff'),
   'issues':['Existing target rejected by original platform/version admission','Historical ruff absent; pip25.0.1 lacks upstream lock entry; full current presence not rescanned','Original consumed W1 G0/G1/smoke allowances remain closed'],
   'approval_received':False},
 simulation_will_provide=['This source-bound inventory and existing locks/wheel manifest','Stopped image identities and resource/mount/network metadata','Later separately authorized fresh-process probes and original evidence with no W1 retry'],
 control_must_decide=['New strict target/source/dependency policy including pip/ruff','Native BLAS/IPOPT/linear-solver admission and per-worker proof','Separate software qualification and later numerical allowance'],
 eventually_required_tests=['Owner-approved stdlib metadata/RECORD/source-hash admission negatives','Fresh process native-library/thread proof after explicit permission','New bounded target portability cases; never consumed W1 launchers'],
 sources=['docker/mpc/Dockerfile','docker/mpc/compose.yaml','docker/mpc/requirements-linux-arm64.lock','docker/mpc/wheel_sources.json','docker/humble/compose.yaml','docker/humble/Dockerfile','docker/humble/dependencies.lock','external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/profile.py'])
write('SIM_DEPENDENCY_INVENTORY.json',inventory)

paths=set(inventory['sources'])
paths.update(['docs/'+p for p in ['MPC_DOCKER_SIDECAR_SETUP.md','MPC_PHASE4_SOLVER_AND_TRUTH_REPORT.md','MPC_PHASE5_TRUTH_PUBLICATION_REPORT.md','MPC_PHASE6_STATE_HANDOFF_REPORT.md','MPC_PHASE7A_SHADOW_RUNNER_REPORT.md','MPC_PHASE7B_CONTROL_RECONCILIATION.md','MPC_PHASE7B2_W1_SOURCE_INTEGRATION_PLAN.md','MPC_PHASE7B3_TIMING_AND_INTERFACE_REPORT.md','MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md','PATH_PLANNING_PHASE1_VALIDATION.md','PATH_PLANNING_PHASE2_ADAPTER_REPORT.md','SIMULATOR_TIMING_RESOLUTION.md']])
paths.update(['docs/mpc_phase5/STEP_TRUTH_V2_CONTRACT.md','docs/mpc_phase6/STATE_HANDOFF_V1_CONTRACT.md','docs/path_planning_phase1/validation.json','docs/path_planning_phase2/audit.json','docs/path_planning_phase2/clearance_regions.csv','docs/path_planning_phase2/clearance_regions.png','runs/mpc_phase7b2/sidecar_environment.json','runs/mpc_phase7b2/static_audit.json','runs/mpc_docker_sidecar/output/validation-v2/environment.json','runs/mpc_docker_sidecar/output/validation-v2/tests.xml','runs/mpc_docker_sidecar/output/phase7a/accepted-v1/integration/summary.json','runs/mpc_docker_sidecar/installed_geometry_check/comparison.json','runs/mpc_phase7b3/accepted-v1/summary.json','runs/mpc_phase7b3/accepted-v1/tests.json','runs/mpc_phase7b4/decision_register.json','runs/path_planning_phase2/mpc_tests.xml','runs/path_planning_phase2/humble_tests.xml','runs/path_planning_phase2/installed_geometry_oracle.json','external/path_planning/t5_reference/loader.py','external/mpc_source/src/apex/state.py','external/mpc_source/src/apex/control/trajectory/tracker.py','apex_ws/src/f1tenth_gym_ros/launch/humble_simulator.launch.py','apex_ws/src/f1tenth_gym_ros/config/sim.yaml','apex_ws/src/f1tenth_gym_ros/package.xml','apex_ws/src/apex_sim_integration/config/integration.yaml','apex_ws/src/pure_pursuit_ground_truth/config/pure_pursuit.yaml','docker/mpc_phase6/compose.override.yaml'])
for folder in ['references/levine','runs/path_planning_phase2/installed_export','runs/mpc_phase5/engine_sources','apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros','apex_ws/src/grad_perception/apex_track/apex_track','apex_ws/src/grad_perception/apex_track/tracks/levine','tools/mpc_handoff','tools/mpc_contract','tools/planning_adapter','apex_ws/src/f1tenth_gym_ros/maps']:
    for p in (ROOT/folder).iterdir():
        if p.is_file() and not p.is_symlink() and p.name!='.DS_Store':paths.add(p.relative_to(ROOT).as_posix())
for p in (ROOT/'runs/path_planning_phase2/installed_export').rglob('*'):
    if p.is_file() and not p.is_symlink():paths.add(p.relative_to(ROOT).as_posix())
w='external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/'
for f in ['src/apex/preintegration/'+n+'.py' for n in ['session','profile','records','validation','local']]+['docs/pre_sid/preintegration/'+n+'.md' for n in ['LOCAL_INTERFACE','WORK','PREINTEGRATION_PLAN']]:paths.add(w+f)
for f in ['out/run_perception_levine/t5/planning_reference.csv','out/run_perception_levine/t5/planning_reference_meta.json','out/run_perception_levine/t6/feasibility_report.json']:paths.add('external/path_planning/'+f)
artifacts=[]
for i,p in enumerate(sorted(paths),1):
    f=ROOT/p
    if not f.is_file() or f.is_symlink():raise SystemExit('Missing/linked evidence: '+p)
    artifacts.append(dict(id=f'E{i:03}',path=p,sha256=sha(p),bytes=f.stat().st_size,status='VERIFIED',scope='current file bytes; historical contents do not imply current runtime or approval'))
write('evidence_manifest.json',{'date':'2026-11-21','status':'VERIFIED','artifacts':artifacts})
lines=['# Evidence index', '', '**Status: VERIFIED — source/artifact identification and current byte hashes.** Historical test results remain historical; proposed contracts remain unapproved. Date:21 November2026, Africa/Cairo. No tests/numerical imports or runtime activation occurred.', '', '## Evidence layers and exact paths', '',
       '- Current metadata: [current_environment_observations.json](current_environment_observations.json), including selected installed METADATA/Python/IPOPT headers read from the stopped sidecar; [levine_static_observations.json](levine_static_observations.json) verifies installed Humble map/track and baked MPC export bytes without launching them.',
       '- Machine inventory: [SIM_DEPENDENCY_INVENTORY.json](SIM_DEPENDENCY_INVENTORY.json). Current installed metadata, build-time freeze/locks and historical loaded BLAS pools are separate fields.',
       '- Full artifact manifest: [evidence_manifest.json](evidence_manifest.json); table below gives the same complete paths/hashes. W1 WORK source is90e20cbe7abeed3d08c8f55d26886dd28ae75b19; executable producer ise577f2c00bde2092f6bd1bd403b72aa9ca10713a. No new upstream-tip or acceptance claim.',
       '- Preservation: [source_preservation_before.json](source_preservation_before.json) and [handoff_validation.json](handoff_validation.json). No production or historical artifact was changed. Final check rehashes the protected source/config/report set; it does not claim a second full bag audit.', '',
       '## What Simulation provides / what remains unverified', '', 'Simulation provides exact local paths and byte hashes, current stopped-container identity/static reads, and the existing test/clearance/clock evidence. This package deliberately references originals rather than creating a misleading new producer release. Loaded native backends/threads, live source clocks, complete W1 admission, physical CG/clearance/actuator mapping and termination enforcement remain unverified or blocked as the topic documents specify.', '',
       '## What Control must decide or supply', '', 'Confirm authoritative delivery/acceptance, approve the new Linux/Levine/source/runtime contract and provide separate software/numerical permissions. Supply missing raw review/gate evidence if needed; consumed W1 allowances do not reopen. Planning/Safety must disposition clearance. See [CONTROL_DECISIONS_REQUIRED.md](CONTROL_DECISIONS_REQUIRED.md).', '',
       '## Eventually required tests', '', 'First, approved documentation/identity/stdlib contract checks. After separate permission, native admission and bounded new numerical cases, then later live observation. This handoff ran only document/hash/static checks; it did not rerun historical tests.', '',
       '## Complete source/evidence ledger', '', '| ID | Exact project-relative source path | SHA-256 |', '|---|---|---|']
for a in artifacts:lines.append(f"| {a['id']} | [{a['path']}](../../../{a['path']}) | `{a['sha256']}` |")
(OUT/'EVIDENCE_INDEX.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'locked_packages':len(pins),'evidence_artifacts':len(artifacts)}))
