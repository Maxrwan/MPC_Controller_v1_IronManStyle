# Narrow follow-up to e7e0df0 readiness

No genuine dispatch. The independent [e7e0df0 finding](readiness/review_e7e0df0.md)
left only residual R2/R5. All original reviews/receipts remain preserved.

- R5: `supervision.py` derives the frozen bounded supervisor without editing it.
  It watches each worker's durable export boundary and the **remaining shared**
  allowance during execution, reserving cleanup time. Shared export expiry kills
  and reaps the worker, preserves outputs and halts remaining dispatch. Small
  durable status replaces full unbudgeted parent journal parsing; bounded analysis
  later reconstructs retained partials. Parent rechecks remaining pool before every
  new worker, with cleanup headroom, and analysis requires its full disk reservation.
  A stdlib-only child regression exercises the prospective export watchdog.
- R2: explicit exhaustion, fallback, rejected handoff and known domain/scientific
  stops are hard strategy failures, including source paths with failure=None.
  Duration/resource censoring stays inconclusive. A focused classification
  regression distinguishes these conditions. No criterion or physical equation
  changes. Whole-worker evidence wall/CPU clocks are also forwarded to reports.

[Affected checks](checks_residual/pytest.log): **33 passed**, fresh SINGLE and
source/environment provenance in [manifest](checks_residual/result.json).
Selection is the campaign test file plus the original-A exact identity node.
The 60-pass preceding source-bound checks remain inherited where unchanged;
the reviewer independently reconciled them at e7e0df0. No genuine optimizer,
plant evolution, reference regeneration or campaign was used in these checks.

The new supervisor is in campaign.SOURCES (now8 files). Targeted PASS must bind
the containing follow-up revision, current binding SHA, all8 source hashes and
the unchanged environment versions. Execution remains closed until independent
PASS. Original af86589 candidates/protocol/proposal and all467 V2 bindings remain
unchanged. The previous numerical campaign identity remains unconsumed.
