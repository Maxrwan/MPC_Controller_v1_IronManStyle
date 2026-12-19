import assert from 'node:assert/strict';
import test from 'node:test';
import {m1Snapshot} from '../lap/ui_web/clock.mjs';

test('M1 journal order distinguishes commit, activation and application at the same time', () => {
  const packet = {id: 4, times: [1, 1.8]};
  const base = {time: 1, state: 0, application: -1, proposal: -1, active: null, queued: []};
  const data = {
    states: [{x: 5, y: 7, delta: 0}],
    packets: [packet],
    proposals: [{requested_delta: 0.01}],
    controls: [{delta: 0.01}],
    events: [
      {...base, kind: 'completion'},
      {...base, kind: 'commitment', queued: [4]},
      {...base, kind: 'activation', active: 4},
      {...base, kind: 'proposal', active: 4, proposal: 0},
      {...base, kind: 'application', active: 4, application: 0, proposal: 0},
    ],
  };
  assert.deepEqual(m1Snapshot(data, 1, 0).queued, []);
  assert.deepEqual(m1Snapshot(data, 1, 1).queued, [packet]);
  assert.equal(m1Snapshot(data, 1, 1).active, null);
  assert.equal(m1Snapshot(data, 1, 2).active, packet);
  assert.equal(m1Snapshot(data, 1, 3).applied, null);
  assert.equal(m1Snapshot(data, 1).applied.delta, 0.01);
});
