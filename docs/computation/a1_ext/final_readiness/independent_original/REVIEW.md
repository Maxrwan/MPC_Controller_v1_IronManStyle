# Independent review of original A1-EXT — PASS

Exact candidate: `ffe3174e2e1f9c663c116d78b44ab7876b0d630d`.
Scientific execution: `625009831a9abd1f4dbfdc19507eda7ee4802070`.
Final implementation: `e26dbc3cc000d7047be27134b70d1dae78684e70`.

**PASS. No consequential blocker was found for the original bounded A1-EXT
implementation, retained screening evidence and negative selection.** The
reviewer did not implement A1-EXT. All candidate reads used immutable Git blobs;
concurrent launcher/JIT changes are outside this disposition. No source edits,
tests, optimizer calls, forecasts, plant propagation, numerical segment reruns,
Pi actions, commits or pushes were performed by this review.

## Objective and admission

`continuity.py::ContinuityProblem` changes only objective and parameters. Its
decisions, constraints, bounds, model, transition, configuration and original
tracking/increment costs delegate to the accepted base problem. Both disabled
coefficients return the identical C problem. State normalization follows the
accepted cost scales, giving `[4,4,1,200,0,200]`; inputs use `[25,1]`. Heading
differences are wrapped. Absolute progress has zero penalty. E/F/G are the
prospectively fixed (.1,0)/(0,.1)/(.1,.1) settings.

Old targets are sampled causally from the active release-known packet on the
original new-plan time grid. The triangular state kernel and exact stage-average
input kernel are localized around the existing causal delay estimate. Startup
and uncovered old samples have zero weights; there is no new state prediction,
nominal reset, hard old-prefix constraint or command blending. Independent scalar
arithmetic reconciled every recorded E/F/G target, extra parameter and penalty
component against original optimizer/admitted values. Actual progress clipping
retains its distinct timewarp relative to anticipated handoff.

The unchanged admission implementation calls the augmented evaluator with the
full parameter vector, so both raw/restored feasibility include the new soft
objective and original constraints. All 84 backend requests/answers retain their
float64 bitstreams. Raw constraint/variable violations were independently
reconstructed from original backend values and recorded bounds. Every admitted
decision differs from the original only at permitted first-state progress index
4, which equals the measured initial progress. All raw/restored feasibility and
downstream-domain acceptance records remain present. No restoration rescues an
infeasible raw output.

## Authority, chronology and handoffs

`pipeline.py::Pipeline` uses the existing prediction-free planner for C/E/F/G,
and production A / error-corrected previous-A1-C for A/B. All solve-start source
states match native physical observations; all C/E/F/G preceding inputs match
the release-known actually applied input, including pending tracker chronology.
Each segment uses the same six-channel initial state across all six variants,
fresh startup and zero preceding input. It is a matched new segment, not a
continuation of the old fixture's applied history.

The prior accepted plan remains active while physics advances during every
imposed solve delay. The existing full gain builder, pending eligibility proxy,
progress clipping, six-channel continuity checks, model/domain checks, reserve,
actuator limits, rejection and fallback stops retain authority. The review
reconstructed all 60 handoffs using original-packet-to-active-suffix mappings,
including fractional nodes and state/input/gain timing. Every native recorded
codriver reference/input row samples its corresponding reconstructed active plan.
The normalized state/input jumps and nominal/state-reference/gain decomposition
reconcile. Desired jumps and actual first new-plan applied jumps remain distinct.

## Timing and recorder

The joint required solution-ready clock includes actual preparation, optimizer,
admission and full gain construction, with B's two required capture spans added
and measured evidence-only conversion/journaling excluded. Independent arithmetic
reconciled every joint/instrumented/evidence clock identity. C/E/F/G have zero
forward-predictor cost, with current-state copy and continuity binding retained
as separate costs. Actual later clipping is separate; nested component spans
are not summed into a latency trace.

The sole changed accepted Pi source is the authorized `BackendClock` recorder
delta. It stops both invocation clocks before serialization on return or raise,
captures the exception-path request and rethrows the same exception. A secondary
serialization failure cannot replace the original exception. The recorded
adapter/event solve duration still includes wrapper work; the exclusive backend
field is the solver invocation measure. This resolves the predecessor's narrow
request-capture limitation without rewriting historical evidence.

## Retained evidence and selection

The archive's 147 files match every declared hash and byte count. Journals,
checkpoints, raw histories, original backend/admission records, complete
diagnostics, preflight/native records, resource exits, final pending packets and
all failed/partial evidence remain bound. Every case reconciles its full raw
history and ends at the prescribed 0.65 s with five accepted recurring handoffs.
The 12 cases contain 84 genuine optimizer attempts and 60 recurring handoffs.
No rejection, fallback, planner/codriver miss, boundary violation or utilization
breach is hidden. Pending final packets are not treated as observed handoffs.

Independent pooling reproduced all state/input benefit fractions and every
prospective nondegradation comparison. No E/F/G variant reaches the 20% pooled
state- or input-jump benefit threshold. F's input improvement is about 2.0757%.
Thus no heldout predicate was met, weights were not changed, and the A/B/C-only
Pi manifest follows the prospective rule. Missing/nonfinite and zero-baseline
behavior is explicit in the unchanged three-valued criterion; there is no floor
or favorable subset.

All 467 scientific bindings, eight original A1 bindings and the 28 unchanged
members of the historical 29-file Pi seal match the immutable candidate. The
authorized recorder file is separately sealed in the 17-file EXT manifest.
Actual numerical-worker import hashes match execution revision 6250098. The
final source differs only in retained-analysis reference reuse and future target
mode gating plus their two tests; mathematical pipeline and execution source
are unchanged.

The retained 54-pass selection is bound to the exact 6250098 seal. The final
22-pass affected selection is bound to e26dbc3; 34 unchanged Pi cases were
explicitly deselected/reused. Old test bodies, full Pi test bytes and all final
test bytes have immutable content applicability. No test was rerun for review.
The initial four development failures and the 44.0155 s retained-analysis timeout
are preserved. Recovery only shares one unchanged reference across populations;
it did not rerun a numerical segment. The inventory probe's archive-root-prefix
KeyError and its resolution are separately preserved in
`audit_inventory_attempt01.json`; no source/evidence correction was needed.

## Limits and stopping status

This is a narrow local negative result for one weak localized setting, not a
rejection of all continuity penalties or the published ASAP-MPC method. All
cases use deterministic development-machine delays; no Pi computational winner,
WCET, broad robustness, operational adoption or physical safety follows.

Full symbolic dynamics/domain feasibility and periodic reference interpolation
were not numerically re-evaluated by this review. Their exact unchanged source,
retained feasibility/domain records and sealed tests were audited. Tracking RMS
was independently pooled from all source-bound recorded tracking-error rows;
raw handoff/input/admission/timing/selection arithmetic was reconstructed directly.

The original prepared Pi modes require exact future source/manifest/mode/resource
authorization. They were not executed. Complete traces are joint context-bound
compute-only observations when run, not online racing distributions; a future
replay still needs an explicit context/partition policy. Later launcher/JIT work
requires its own review and is not covered by this PASS.

Receipt and scripts record actual audit wall time, bytes and inherited ledger
binding. All reviewer processes exited. Stop at this independent original-candidate
disposition; Primary acceptance remains external.
