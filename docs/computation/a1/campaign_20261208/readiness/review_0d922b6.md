# Independent A1 campaign readiness review

Disposition: **CHANGES_REQUIRED**. Genuine dispatch remains closed.

Reviewed revision: `0d922b6cea1c3c0d7578f8baa2517bdbedadcd7c`, branch `codex/lightweight-handoff-prediction`.
Approved A1 delivery: `af86589dc9c4bc6f6d58e13de1db758a38dc4a87`.
Accepted scientific executable: `2d8697ed5ccb0decc8ec02979328808ae48e1c74`.
This reviewer did not implement the candidate. No solver, plant evolution, genuine runner, reference regeneration, campaign or benchmark was executed.

## Consequential readiness findings

### R1 — Preserve raw failed optimizer answers and admitted decisions

`IpoptSolver.solve` (`src/apex/optimization/solvers/ipopt.py:42–63`) discards the backend decision on failure before `TrajectoryPlanner`'s diagnostics-only observer is called. Thus `runtime.Planner`'s immediate `optimizer_output` journal does not retain unsuccessful raw x/g/f. Successful admission retains the original vector and feasibility reports, but a complete separate admitted state/control/slack vector is not persisted by this campaign. These are required by the approved complete-population protocol. Add campaign-local observation returning the original backend answer unchanged, and persist the controller's existing admitted solution before gains; separately account for evidence-only copying/serialization. Do not modify accepted scientific source or solve again.

### R2 — Apply and classify the exact hard gates

`metrics.case_summary:96–111` permits zero center clearance; only the later relative margin criterion notices it, although the protocol makes zero/negative positive margins a hard-gate failure. `analysis.compare:398–407` also folds invalid paired forecasts into a disposition claiming scientific validity. Make strict positive center clearance a hard gate and classify invalid forecasts as hard rejection, independently of relative-performance failures. `compare:315–316` conflates absent/not-run and scientific failure; retain distinct not-run, hard rejection, scientifically valid adoption failure and inconclusive outcomes, with reasons.

### R3 — Implement the approved paired coverage and reporting populations

`paired:45–128` records target kind and individual errors, but `summarize_pairs`/`compare` do not summarize first/later release, lap, delay, target kind, track sector, target/readiness/acceptance offsets or the uncontaminated secondary subset. No paired full-lap no-missing-spatial-bin criterion is enforced. Export these complete populations and apply the predeclared coverage criteria; do not add thresholds for diagnostic-only strata. Preserve every completed-source primary stratum. An incomplete failed-source population stays supplementary, consistent with candidate-specific continuation.

`analyze:420–424` skips cases without both returned raw and summary. Startup exceptions, killed/timed-out workers can still leave durable release contexts, failed timing and checkpoints. Include those retained partial populations with their exact last durable boundary and unavailable in-flight data; use explicitly derived checkpoint views rather than inventing completion or overwriting originals.

### R4 — Reconcile both capture layers and all required cost reports

The native first prefix/capture and second private capture are correctly charged. `analysis.paired:79` additionally charges `asdict(prototype.prefix)`, a replay-only metadata copy absent from runtime, inside the predictor timer. Prepare decode arguments before timing while retaining actual prefix construction and both captures inside. Native cold setup is journaled but not exported, paired model/engine cold setup is unreported, and native evidence/failed-attempt/stage cost summaries are missing from the comparative export. Export existing measured boundaries, successful and failed attempts, and distinct cold setup. Retain unknown bookkeeping in controller cost; do not estimate production savings from experimental A.

### R5 — Cover all analysis/export work with the resource limits

`runtime.execute:284–296` charges only `case_summary` to the shared 1,200 s pool. `run_recorded`'s raw serialization, reconciliation and evidence finishing, plus summary serialization, are export/analysis work but are not included. Charge all such work and deduct it from the shared allowance. `campaign:174,209` uses `max(1, remaining)`, allowing dispatch after the relevant pool is exhausted; stop closed instead. Preserve bounded cleanup within the authorized totals.

Inherited `threading_study.environment` directs Matplotlib/XDG caches outside `OUTPUT`, where new campaign bytes are not counted. Put campaign-created caches/temporary outputs inside the bounded output root, or explicitly account for them without deleting unrelated evidence. Preserve the six-case, no-retry, per-case/aggregate preparation and forecast caps, disk reservation/floor, journal cap and aggregate output cap.

### R6 — Bind actual imports and enforce observed native SINGLE

The dispatcher verifies on-disk source/proposal hashes; worker identity currently records only the Accelerate control readback, not actual repository module origins/dependency identities or the numerical library's linked backend. `runtime:179` records process thread counts without enforcing the approved SINGLE condition. Record and validate actual imported repository paths/hashes, dependency versions and active numerical backend before genuine driving; retain the one-thread observations and fail on shared runtime/provenance mismatch. The independent non-driving import audit found the current environment correct: all repository imports are from this worktree, NumPy BLAS/LAPACK is Accelerate, and one process thread was observed. This current audit does not substitute for dispatch-time provenance.

### R7 — Preserve point-specific scientific and timeout continuation

Startup `Planner.prepare` occurs outside `AsyncRunner`'s runtime exception handler. A scientific startup failure therefore exits nonzero unexpectedly through `run_recorded`; `campaign:194–195` halts the independent second operating point rather than applying the approved A-failure prerequisite only at the affected point. Classify and retain bounded startup scientific failures explicitly, including origin/failed attempt, while preserving shared integrity failures as shared halts. Candidate-specific timeout continuation must use durable partial evidence; do not turn continuation into a retry. An A failure blocks B/C at that point.

## Original planner injection, release chronology and predictor contracts

Source inspection confirms `AsyncRunner` applies due actuator work, completes prior preparation/handoffs, performs codriver processing, then captures the release context and invokes `prepare`. The original runner resets `tracker.previous` to the physically applied command at release; the adapter captures exactly that actual value. Logical readiness is obtained only after preparation from the release-indexed delay trace. RollingDelay's causal estimate and unchanged variable-availability scheduling remain separate from measured host computation.

A calls the original legacy `ActuationPredictor.predict` without a committed-prefix keyword and retains its arithmetic and preceding input. B/C use the accepted packet, all six state channels, wrapped heading and their separately defined constrained input previews. Known pending applications are processed before returning at target; new target-tick feedback is excluded. The declared complete-strategy interpretation is appropriate. No new scientific source, controller model, parameters, costs, admission tolerance, gain law or reference generation was introduced.

## Scientific source, reference and initial identities

All 467 current frozen bindings match. A `git diff` against the accepted executable reports no scientific changes under src/scripts/configs or dependency files; only the new A1 tests differ under the checked scientific paths. The approved protocol/proposal/predictor/acceptance/authorization hashes validate through `campaign.plan`. The current acceptance overlay explicitly names the accepted scientific executable. The runtime checks the retained conservative archive and selected member hashes, uses the unchanged cache binding validation, and compares exact initial arrays against the approved shared origin. Gamma-2 Planning constituents are covered by the unchanged accepted bindings. No reference was extracted, regenerated or driven during this review.

## Durable evidence and one-shot guards

The candidate uses the original early optimizer observer, fsynced structural journal, checkpoint reconciliation and bounded supervisor. Release and packet snapshots are owned copies; both capture aliases restore even on exception. Source/readiness hashes, the fresh output root, parent-owner guard, per-case claims and serial order are guarded. A scientific recurring failure returns a failed summary and allows unaffected authorized cases; unexpected runtime/resource/integrity exits halt. The omissions above must be corrected before this evidence path is execution-ready.

## Prospective metrics

The implementation uses the selected original accepted node4 lateral RMS, original timestamps, accepted startup inclusion, all six state errors, wrapped heading, recorded truth interpolation with <=5 ms brackets and no extrapolation. It preserves the exact 25%/5% mean improvements, 10% degradation limits, 90% positive-margin fraction, zero-denominator treatment and 20-sample p95 rule. Native whole/lap1/lap2 costs and selected tracking are present. In addition to R3/R4, the comparative export should expose the required p05 reserve, continuity residuals, solver quality/admission and stage/node slack/domain/input/rate/force-bound telemetry already available in retained events/decisions or algebraic diagnostics; raw retention alone does not satisfy the requested comparative report.

## Focused software evidence and independent checks

The retained log reports 49 passing non-driving tests. Every source/test/binding hash named in its manifest matches the reviewed candidate; the unchanged scientific dependency files and assertions were inspected. The fixtures prohibit solver, plant stepping, preprocessing and genuine runner execution. No pytest was repeated in this initial audit. Reuse is limited to inherited source-bound scoped software evidence: that historical result does not record exact installed dependency versions/import origins, so full environment provenance is not inferred from it.

`audit_provenance.json` records the fresh non-driving process preflight, exact Python path/version, installed numerical/test versions, actual repository import origins, NumPy backend, one process thread, all 467 current binding checks and all retained 49-test source hash comparisons. The first read-only process inventory attempt was denied by the sandbox before numerical imports; the authorized read-only retry passed. This was no scientific retry.

## Required disposition

Correct the bounded campaign implementation/reporting defects without changing the approved science, limits or prospective thresholds. Pin the correction and reconcile affected tests/dependencies, then obtain targeted independent re-review. There is no independent readiness PASS and no genuine dispatch authorization from this artifact.
