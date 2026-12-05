"""Offline independent Engineering Review identity and blocking-history audit.

Standard library only. Reads retained data; does not solve, propagate, preprocess,
execute tests, mutate tracked files, or perform formal Verification.
"""

import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/private/tmp/apex-v2-final-contract-20261204')
OUT = ROOT / 'results/physics_refinement_v2/final_review_20261206/independent'
DOC = ROOT / 'docs/physics_refinement_v2/gamma2_20261205'
RAW = ROOT / 'results/physics_refinement_v2/gamma2_20261205'
DELIVERY = '48897b200e7218253b6cdd30527b9bcc4751844b'
SOURCE = '2d8697ed5ccb0decc8ec02979328808ae48e1c74'
BASELINE = '48adbdf64d492592d15e23c917aca71fa58aa8a5'


def read(path):
    return json.loads(path.read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    assert git('rev-parse', 'HEAD').decode().strip() == DELIVERY
    assert git('branch', '--show-current').decode().strip() == 'codex/physics-refinement-v2'
    assert git('remote', 'get-url', 'origin').decode().strip() == 'https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git'
    for revision in (DELIVERY, SOURCE, BASELINE):
        assert git('cat-file', '-t', revision).decode().strip() == 'commit'
    subprocess.run(['git', 'merge-base', '--is-ancestor', SOURCE, DELIVERY], cwd=ROOT, check=True)
    bindings = read(DOC / 'FREEZE_PROPOSAL.json')['execution_source_sha256']
    assert len(bindings) == 467
    # Read actual immutable Git blobs, not only manifest claims.
    for revision in (SOURCE, DELIVERY):
        process = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        for path, expected in bindings.items():
            process.stdin.write((revision + ':' + path + '\n').encode())
            process.stdin.flush()
            header = process.stdout.readline().split()
            assert len(header) == 3 and header[1] == b'blob', (revision, path, header)
            data = process.stdout.read(int(header[2]))
            assert process.stdout.read(1) == b'\n'
            assert sha(data) == expected, (revision, path)
            assert sha((ROOT / path).read_bytes()) == expected, path
        process.stdin.close()
        assert process.wait() == 0
    for action in ('P1', 'P2', 'P3'):
        assert read(RAW / action / 'provenance.json')['source_sha256'] == bindings
    raw = read(RAW / 'P3/raw.json')
    journal = read(RAW / 'P3/preparation_journal.json')
    urgent = [row for row in raw['releases'] if row['urgent']]
    triggers = [row for row in raw['triggers'] if row['kind'] == 'urgent_replan']
    urgent_plans = [row for row in journal if row.get('urgent') and not row['startup']]
    assert len(urgent) == len(urgent_plans) == 6
    assert len(triggers) == 6 and sum(row['busy'] for row in triggers) == 4
    assert [row['plan_id'] for row in urgent] == [row['plan_id'] for row in urgent_plans]
    assert len(raw['releases']) == 316
    assert raw['misses'] == [{'time': 54.0, 'reason': 'planner_busy'}]
    pairs = []
    for trigger, release in zip(triggers, urgent):
        assert release['time'] >= trigger['time']
        if not trigger['busy']:
            assert release['time'] == trigger['time']
        pairs.append(dict(trigger=trigger, release=release,
                          deferred_s=release['time'] - trigger['time']))
    # Reconcile every persisted P3 raw-history array from complete checkpoint deltas.
    saved, completions, kinds = {}, {}, Counter()
    sequence, last_checkpoint, exit_records = 0, None, []
    for line in (RAW / 'P3/execution.jsonl').open('rb'):
        assert line.endswith(b'\n')
        record = json.loads(line)
        assert record['sequence'] == sequence
        sequence += 1
        kind, payload = record['kind'], record['payload']
        kinds[kind] += 1
        if kind == 'checkpoint':
            last_checkpoint = payload
            for name, rows in payload['records'].items():
                saved.setdefault(name, []).extend(rows)
        elif kind == 'preparation_completion':
            completions[payload['plan_id']] = payload
        elif kind == 'worker_exit':
            exit_records.append(payload)
    saved['plans'] = [completions.get(row['plan_id'], row) for row in saved['plans']]
    assert all(rows == raw[name] for name, rows in saved.items())
    assert last_checkpoint['physical_time'] == raw['terminal_state']['time']
    assert last_checkpoint['physical_state'] == raw['terminal_state']['state']
    assert any(row.get('reconciled') for row in exit_records)
    analysis = read(DOC / 'analysis.json')
    # Producer analysis is checked only after independent raw/journal reconstruction.
    assert analysis['cases']['P3']['releases']['actual_urgent_count'] == 6
    assert 'two urgent releases, six urgent' in (DOC / 'RESULTS.md').read_text()
    evidence = {}
    for p in [DOC / 'RESULTS.md', DOC / 'analysis.json', DOC / 'FREEZE_PROPOSAL.json',
              DOC / 'VERIFICATION_PLAN.md', DOC / 'validation_record.json',
              ROOT / 'docs/physics_refinement_v2/FORMULATION.md', ROOT / 'docs/CODEX_HANDOFF.md',
              ROOT / 'src/apex/simulation/asynchronous.py', RAW / 'P3/raw.json',
              RAW / 'P3/preparation_journal.json', RAW / 'P3/execution.jsonl']:
        evidence[str(p.relative_to(ROOT))] = dict(bytes=p.stat().st_size,
                                                 sha256=sha(p.read_bytes()))
    result = dict(
        classification='INDEPENDENT_ENGINEERING_REVIEW_OFFLINE_ONLY',
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),
        reviewed_delivery=DELIVERY, reviewed_scientific_source=SOURCE,
        frozen_historical_baseline=BASELINE,
        source_bindings_verified_at_both_git_objects_and_current_files=467,
        moving_provenance_bindings_match=True,
        p3_recurring_releases=len(raw['releases']),
        p3_urgent_releases=len(urgent), p3_urgent_triggers=len(triggers),
        p3_busy_triggers=sum(row['busy'] for row in triggers),
        p3_immediate_urgent_releases=sum(not row['busy'] for row in triggers),
        trigger_release_pairs=pairs, p3_skipped_opportunities=raw['misses'],
        p3_complete_journal_records=sequence, p3_journal_record_kinds=dict(kinds),
        p3_all_raw_arrays_reconcile={name: len(rows) for name, rows in saved.items()},
        verified_evidence_sha256=evidence,
        blocker='RESULTS.md:203 reports two urgent releases; retained P3 history proves six (two immediate, four deferred).',
        disposition='CHANGES_REQUIRED', formal_verification_performed=False,
        mathematical_or_scientific_execution_performed=False,
        remaining_review='Stopped at genuine blocker per Primary instruction; full metric/archive/domain/preservation/resource assessment remains pending, with no PASS claimed.',
    )
    (OUT / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['disposition', 'source_bindings_verified_at_both_git_objects_and_current_files', 'p3_urgent_releases', 'p3_busy_triggers', 'p3_complete_journal_records']}))


if __name__ == '__main__':
    main()
