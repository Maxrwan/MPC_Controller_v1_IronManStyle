# Targeted independent Engineering Review handoff

**WORK_COMPLETE_PENDING_REVIEW.** Review the containing corrective delivery commit
(exact SHA/URL in delivery), against reviewed
`d0bfe9b60ca687ca62db72639204b9eda5040821`. This WORK producer does not count its own
checks as independent review or scientific acceptance. Case execution is still
unconditionally disabled; no local plan/checkbox/test result opens it.

Read [resolution and evidence](WORK.md), [validation/source identities](validation_record.json),
[execution protocol](../corrective/EXECUTION_PROTOCOL.md) and the prepared JSON plan.
Inspect actual immutable sources and retained failed test logs, not only this report.

## Targeted questions

1. Inspect `completion.py` and worker use: physical origin, all physical timestamp/
   progress brackets, confirmed endpoint, original lap-time reconciliation and
   case-specific terminal reason. Confirm one lap versus six-second windows and
   future two-crossing contract. Review D5 before/after amplitudes, matching actual
   state and post-disturbance coverage. Empty/missing/partial evidence cannot pass.
2. Inspect opt-in `strict_model_handoffs`, direct/waiting/fixed/startup paths and
   retained rejected candidate/diagnostics/active authority. Prove no later
   advancement/application after model-invalid stop. Distinguish timing/reserve/
   continuity rejections and preserve operational defaults, physical bounds and
   original scheduling order. Packet sampling failure evidence must also survive.
3. Inspect per-attempt planner diagnostics, original solve status/statistics and
   original-output observer before packet/gain work. Confirm a failed preparation
   remains unsuccessful, original solve success remains visible, and a previous
   attempt's diagnostics cannot leak into prediction failure.
4. Inspect `evidence.py`, `ScientificPlanner`, runner delta checkpoints and supervisor.
   Check startup rejection, runtime failure, gain interruption, timeout/forced kill,
   torn final records, last confirmed persisted physical timestamp and pending work.
   Reconcile full returned state/control/packet/event records and endpoint. Review
   source/case binding, output/wall budgets and separate instrumentation cost.
   Do not reinterpret unavailable in-flight data as saved observations.
5. Inspect exact `reference_final` file/payload/archive identities and real source/
   parameter cache binding. Missing/stale/changed/contradictory selections reject
   before motion. Test extraction is a copy of retained bytes, not regeneration.
6. Inspect Task007C reuse and accepted/gated startup filtering. Original nominal
   fourth-step identity/timestamps, six-channel individual errors, eligible and
   excluded targets and per-lap spatial coverage remain visible. No terminal-node
   truth substitution or extrapolation. Review zero/missing denominator and
   coverage-inconclusive policy; retain the 10%/10% thresholds.
7. Verify all 13 science bindings, admission.py, MPCController and old evidence
   archive/fixture identities remain unchanged. No physics/controller redesign,
   new campaign, GUI deployment, external integration or optimization occurred.

## Reproduce only focused correctness checks

Use a fresh isolated checkout, the existing numerical environment and no competing
measurement guard/workload. The exact selection is in the archived `test_selection.txt`:

```sh
VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=.:scripts:src .venv/bin/python -c \
'from threading_study.config import configure_accelerate; configure_accelerate(1); import sys,pytest; raise SystemExit(pytest.main(sys.argv[1:]))' \
-q tests/unit/test_physics_v2_completion.py tests/unit/test_physics_v2_failure_evidence.py \
 tests/unit/test_physics_v2_preparation.py tests/unit/test_optimizer_admission.py \
 tests/unit/test_mpc.py tests/unit/test_nlp_snapshot.py tests/unit/test_trajectory_tracker.py \
 tests/unit/test_async_chronology.py tests/unit/test_latency.py tests/unit/test_committed_prefix.py \
 tests/unit/test_committed_prefix_runtime.py tests/unit/test_fixed_handoff_contract.py \
 tests/unit/test_fixed_handoff_scheduler.py tests/unit/test_diagnostic_timing.py \
 tests/unit/test_prediction_diagnostics.py tests/unit/test_task007c_physics.py

VECLIB_MAXIMUM_THREADS=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false PYTHONPATH=. \
 tools/apex_workbench/.venv/bin/python -m unittest discover \
 -s tools/apex_workbench/tests -p test_physics_v2_panel.py
```

The new cache test reads the exact member from the preserved archive into a fresh
temporary path; it does not depend on ignored numerical results being present.
Timeout tests launch only a stdlib journal-writing/sleeping child, never a racing
worker or optimization. Existing static correctness calls remain unit tests.
Do not run `worker case`, reference preprocessing or any numerical racing case.

Return PASS or concrete blocking corrections on the exact candidate, separating
limitations from blockers. Stop after Engineering Review. Even PASS is not numerical
execution authorization or formal Verification; Primary owns the next bounded gate.
