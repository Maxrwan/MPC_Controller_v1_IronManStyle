"""Independent standard-library-only audit of retained observations; no scientific execution."""

import ast
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tarfile

ROOT = Path('/private/tmp/apex-v2-final-contract-20261204')
OUT = Path(__file__).parent
REV = 'a21a32541b6cbbe3be6e3cfc4fcac486755b568a'
INITIAL = 'd1bbb262f37fdc64c396e474807a6da4e04220e1'
EXECUTABLE = '223c32efc81289791639df33e0c5caf3c4a7aa29'
FAILED = '74623201a56aa3292f88c371996ff7221ff8c20b'
BASELINE = '94d339ab277e32355bb88546f683a64813c71f6a'
FOLDER = 'results/physics_refinement_v2/authorized_20261204_94d339a/G5'
ASSESSMENT = 'docs/physics_refinement_v2/recovery_20261205/G5_RECOVERED_ASSESSMENT.json'
NAMES = ['vx', 'vy', 'r', 'e_psi', 's_abs', 'e_y']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(rev, path):
    return subprocess.check_output(['git', 'show', rev + ':' + path], cwd=ROOT)


def file_sha(path):
    return sha((ROOT / path).read_bytes())


def read(path):
    return json.loads((ROOT / path).read_text())


assessment = json.loads(blob(REV, ASSESSMENT))
assert file_sha(ASSESSMENT) == sha(blob(REV, ASSESSMENT))
assert blob(INITIAL, ASSESSMENT) == blob(REV, ASSESSMENT)
assert (ROOT / 'results/physics_refinement_v2/recovery_20261205_G5/assessment.json').read_bytes() == blob(REV, ASSESSMENT)
raw = read(FOLDER + '/raw.json')
prior = read(str(Path(FOLDER).parent / 'offline_analysis/G5_offline_assessment.json'))
provenance = read(FOLDER + '/provenance.json')
record_path = 'docs/physics_refinement_v2/execution_20261204/validation_record.json'
assert blob(FAILED, record_path) == blob(REV, record_path)
record = read(record_path)
assert record['executable_revision'] == EXECUTABLE

source_checks = []
for path, expected in provenance['source_sha256'].items():
    observed = sha(blob(EXECUTABLE, path))
    assert observed == expected, path
    source_checks.append(dict(path=path, sha256=observed))
archive = record['evidence_archive']
assert file_sha(archive['path']) == archive['sha256']
members = []
with tarfile.open(ROOT / archive['path']) as bundle:
    for member in archive['members']:
        observed = file_sha(member['path'])
        assert observed == member['sha256'], member['path']
        compressed_member = bundle.extractfile(member['path'])
        assert compressed_member is not None
        archived_sha = sha(compressed_member.read())
        assert archived_sha == observed, member['path']
        members.append(dict(path=member['path'], sha256=observed, archived_sha256=archived_sha))
for path, expected in assessment['original_files_sha256'].items():
    assert file_sha(path) == expected, path
assert file_sha(FOLDER + '/raw.json') == assessment['original_raw_sha256'] == prior['raw_sha256']
supervisor_path = str(Path(FOLDER).with_name('G5.supervisor.json'))
supervisor = read(supervisor_path)
assert supervisor['returncode'] == 1 and supervisor['reason'] == 'worker_exit'
assert read(FOLDER + '/failure.json')['error'] == 'assignment destination is read-only'
assert not (ROOT / FOLDER / 'summary.json').exists()
assert not (ROOT / FOLDER / 'completed.json').exists()

preserved = read('docs/physics_refinement_v2/recovery_20261205/preservation.json')
for entry in preserved['protected_unchanged'] + preserved['archives_unchanged']:
    path, expected = entry['path'], entry['sha256']
    assert file_sha(path) == expected == sha(blob(BASELINE, path)) == sha(blob(REV, path)), path
assert not subprocess.check_output(['git', 'diff', '--name-only', FAILED, REV, '--', 'src', 'configs', 'uv.lock', 'pyproject.toml'], cwd=ROOT).strip()
old_helper = blob(FAILED, 'scripts/task007c_resume/physics.py')
new_helper = blob(REV, 'scripts/task007c_resume/physics.py')
assert old_helper.replace(b'actual = states[list(STATE_NAMES)].to_numpy()', b'actual = states[list(STATE_NAMES)].to_numpy(copy=True)') == new_helper
assert sha(new_helper) == assessment['corrected_helper_sha256']

# Reconstruct every persisted checkpoint and its late preparation-completion update.
saved, completions, last, count = {}, {}, None, 0
with (ROOT / FOLDER / 'execution.jsonl').open('rb') as stream:
    for line in stream:
        assert line.endswith(b'\n')
        event = json.loads(line)
        assert event['sequence'] == count
        count += 1
        if event['kind'] == 'checkpoint':
            last = event['payload']
            for name, rows in last['records'].items():
                saved.setdefault(name, []).extend(rows)
        elif event['kind'] == 'preparation_completion':
            completions[event['payload']['plan_id']] = event['payload']
saved['plans'] = [completions.get(row['plan_id'], row) for row in saved['plans']]
assert all(rows == raw[name] for name, rows in saved.items())
assert last['physical_time'] == raw['terminal_state']['time'] == raw['end_time']
assert last['physical_state'] == raw['terminal_state']['state']
assert {k: len(v) for k, v in saved.items()} == assessment['reconciliation']['counts']

# Scalar interpolation of existing observations, preserving the original fourth node.
rows, packets = raw['states'], raw['packets']
times = [row['time'] for row in rows]
assert all(a < b for a, b in zip(times, times[1:]))
assert max(b-a for a,b in zip(times,times[1:])) <= .005 + 1e-8
assert all(math.isfinite(row[k]) for row in rows for k in NAMES)
assert max(abs(b['e_psi']-a['e_psi']) for a,b in zip(rows,rows[1:])) < math.pi


def interpolate(t, name):
    i = bisect.bisect_right(times, t) - 1
    if i == len(rows)-1 or times[i] == t:
        return rows[i][name]
    slope = (rows[i+1][name] - rows[i][name]) / (times[i+1]-times[i])
    return slope * (t-times[i]) + rows[i][name]


def wrap(angle):
    value = (angle + math.pi) % (2*math.pi) - math.pi
    return math.pi if value == -math.pi else value


statuses = {h['plan_id']: h['accepted'] for h in raw['handoffs']}
assert raw['startup_packet_accepted'] is True
statuses[0] = True
eligible, excluded = [], []
for packet in packets:
    stamp = packet['timestamps']
    assert len(stamp) > 4
    assert abs(stamp[0]-packet['intended_handoff_time']) <= 1e-9
    assert abs(stamp[4]-stamp[0]-.4) <= 1e-9
    if not statuses.get(packet['plan_id']) or not times[0] <= stamp[4] <= times[-1]:
        excluded.append(packet['plan_id'])
        continue
    error = {name: interpolate(stamp[4], name)-packet['states'][4][j] for j,name in enumerate(NAMES)}
    error['e_psi'] = wrap(error['e_psi'])
    eligible.append(dict(plan_id=packet['plan_id'], time=stamp[4], step=4, nominal_origin_time=stamp[0], actual_s_abs=interpolate(stamp[4], 's_abs'), **error))
recovered_rows = {r['plan_id']: r for r in assessment['prediction']['individual_six_channel_errors']}
with (ROOT / Path(FOLDER).parent / 'offline_analysis/accepted_original_fourth_step_errors.csv').open() as stream:
    previous_rows = {int(r['plan_id']):r for r in csv.DictReader(stream)}
differences, previous_differences = [], []
assert len(eligible) == len(recovered_rows) == len(previous_rows) == 295
for row in eligible:
    new, old = recovered_rows[row['plan_id']], previous_rows[row['plan_id']]
    assert row['time'] == new['time'] == float(old['time'])
    assert new['step'] == 4 and new['nominal_origin_time'] == row['nominal_origin_time']
    for name in NAMES:
        differences.append(abs(row[name]-new[name]))
        previous_differences.append(abs(new[name]-float(old[name])))
assert len(differences) == 1770 and max(differences) < 1e-12
assert max(previous_differences) == assessment['max_comparison_difference'] == 0
assert excluded == [r['plan_id'] for r in assessment['prediction']['excluded_predictions']]
track_length = read('configs/planning/synthetic_grand_prix_v1/planning_manifest.json')['closed_track_length_m']
bins = [0]*8
for row in eligible:
    bins[min(7,int((row['actual_s_abs']%track_length)/track_length*8))] += 1
assert bins == assessment['prediction']['coverage']['eligible_counts_by_bin']
assert all(bins)
assert sum(statuses.get(p['plan_id']) is True for p in packets) == assessment['prediction']['accepted_packet_count'] == 297
for name in NAMES:
    rms = math.sqrt(sum(r[name]**2 for r in eligible)/len(eligible))
    assert abs(rms-assessment['prediction']['rms_by_channel'][name]) < 1e-12

trace = [(r['time'],r['s_abs']) for r in rows] + [(raw['end_time'],raw['terminal_state']['state'][4])]
crossings = [t0+(t1-t0)*(track_length-s0)/(s1-s0) for (t0,s0),(t1,s1) in zip(trace,trace[1:]) if s0 < track_length <= s1]
assert crossings == raw['lap_times'] == assessment['completion']['reconciled_crossing_times_s'] == [59.43552728324454]
assert raw['initial_state'] == read('configs/physics_refinement_v2/corrective_execution_plan.json')['common_initial']['state']
assert raw['stop_reason'] == 'target_laps' and raw['failure'] is None
assert not raw['fallbacks'] and not any(h.get('rejection_kind') == 'model_invalid' for h in raw['handoffs'])
assert all(p['success'] for p in raw['plans'])
journal = read(FOLDER + '/preparation_journal.json')
assert all(p['optimizer_output_admission']['accepted'] and p['max_slack'] <= 1e-5 and all(p['optimizer_output_admission'][k]['passed'] for k in ['raw_feasibility','restored_feasibility']) for p in journal)
iterations = [p['original_solver_statistics']['iterations'] for p in journal if p['optimizer_stage_success']]
assert sum(iterations)/len(iterations) == assessment['iterations_mean'] == prior['solver']['iterations_mean']
with (ROOT / Path(FOLDER).parent / 'offline_analysis/tracking_errors.csv').open() as stream:
    tracking = list(csv.DictReader(stream))
assert len(tracking) == len(rows)
weights = [b-a for a,b in zip(times, times[1:]+[raw['end_time']])]
rms_tracking=[]
for name in ['lateral','heading','velocity']:
    assert all(float(t['time']) == r['time'] and float(t['s_abs']) == r['s_abs'] for t,r in zip(tracking,rows))
    rms_tracking.append(math.sqrt(sum(w*float(t[name])**2 for w,t in zip(weights,tracking))/sum(weights)))
assert max(abs(a-b) for a,b in zip(rms_tracking,assessment['rms_ey_epsi_vx'])) < 1e-12
assert assessment['rms_ey_epsi_vx'] == prior['tracking']['primary_time_weighted_rms_ey_epsi_vx']
telemetry = read(FOLDER + '/physics_telemetry.json')
assert len(telemetry) == len(rows) and all(t['time'] == r['time'] for t,r in zip(telemetry,rows))
max_util = max(max(t['front_combined_utilization'],t['rear_combined_utilization']) for t in telemetry)
assert max_util == assessment['rechecked_physical_maxima']['utilization'] < 1
track = read('configs/planning/synthetic_grand_prix_v1/track_source.json')
clearance = min(min(track['left_width_m']-r['e_y'], track['right_width_m']+r['e_y']) for r in rows)
assert clearance == assessment['min_center_clearance_m'] > 0
assert max(abs(t['longitudinal_balance_residual']) for t in telemetry) == assessment['rechecked_physical_maxima']['force_balance_N']
assert all(math.isfinite(t['frenet_denominator']) and t['frenet_denominator'] > 0 for t in telemetry)
assert all(t['fzf'] > 0 and t['fzr'] > 0 for t in telemetry)

authorization = read('configs/physics_refinement_v2/conservative_execution_authorization.json')
assert 'recovered_g5' not in authorization
unbound = [p for p,h in authorization['source_sha256'].items() if file_sha(p) != h]
assert 'scripts/task007c_resume/physics.py' in unbound
assert not any((ROOT / authorization['outputs'][k]).exists() for k in ['E5','G10','D5','M5'])

logs=[]
for name in ['focused.log','focused_final.log','recovery.log','recovery_attempt01.log','preflight_blocked.json']:
    p='docs/physics_refinement_v2/recovery_20261205/'+name
    retained='results/physics_refinement_v2/recovery_20261205_checks/'+name
    assert (ROOT/p).read_bytes() == blob(REV,p) == (ROOT/retained).read_bytes()
    logs.append(dict(path=p,sha256=file_sha(p),producer_record=True,reviewer_reexecuted=False))

result=dict(classification='INDEPENDENT_OFFLINE_SOURCE_JSON_HASH_AND_SCALAR_AUDIT',reviewed_revision=REV,initial_candidate=INITIAL,original_executable=EXECUTABLE,original_failed_report=FAILED,assessment_sha256=sha(blob(REV,ASSESSMENT)),original_raw_sha256=file_sha(FOLDER+'/raw.json'),original_supervisor_path=supervisor_path,original_supervisor_sha256=file_sha(supervisor_path),original_supervisor_returncode=supervisor['returncode'],source_identity_count=len(source_checks),source_identities=source_checks,original_archive_sha256=archive['sha256'],archive_members_verified=members,original_files_sha256=assessment['original_files_sha256'],protected_members_verified=len(preserved['protected_unchanged']),historical_archives_verified=len(preserved['archives_unchanged']),checkpoint_records=count,checkpoint_counts={k:len(v) for k,v in saved.items()},completion_crossings_s=crossings,individual_errors_verified=len(differences),max_independent_scalar_difference=max(differences),max_prior_csv_difference=max(previous_differences),eligible_prediction_count=len(eligible),accepted_packet_count=297,excluded_plan_ids=excluded,spatial_bins=bins,rms_tracking_from_prior_csv=rms_tracking,max_recorded_utilization=max_util,min_center_clearance_m=clearance,iterations_mean=assessment['iterations_mean'],mandatory_predecessor_exception_inactive=True,authorization_source_bindings_currently_mismatched=unbound,producer_logs_verified=logs,no_scientific_execution=True,no_optimizer_or_reference_preprocessing_or_propagation=True,limitation='Tracking CSV and physical diagnostics are reused archived observations/source-audited recovery outputs; no spline rebuilding, model evaluation, numerical campaign or timing claim was performed.')
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['source_identities','archive_members_verified','original_files_sha256','producer_logs_verified']},indent=2))
