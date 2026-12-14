# SIRL-W2-B1 — acceleration backend and integration readiness

**WORK_COMPLETE_PENDING_REVIEW.** Implementation and focused software testing only.
New controller trials: **0**; numerical allocation spent: **0**. Acceleration-learning efficacy
remains untested. Branch `codex/sirl-w1`; reviewed B0 base
`dd803b3390913de335aa2aad5216f668b097b348`. The containing delivery commit identifies the final
implementation; [results_summary.json](results_summary.json) binds its tested Python contents
by SHA256. Delivery SHA/URL is supplied after push without a circular metadata commit.

## Completed backend

New isolated [acceleration package](../../experiments/sirl/acceleration/) implements
`a_ref(s) = a_base(s) + Phi_a(s) @ w_a`, with net body-longitudinal force/mass semantics.
Acceleration-only composition preserves the selected nominal Planning velocity contour.
The existing squared-speed QP supplies a disposable, zero-start shadow braking proposal;
its temporary coefficients never update learned velocity weights. Existing lateral/velocity
mathematics and frozen scientific sources are unchanged.

Reviewed research defaults are gain 0.25, regularization 0.01, upstream shift 1 m,
0.10 m/s² increment, 0.25 m/s² accumulated correction, spatial derivative bounds
0.10 s⁻² and 0.20 m⁻¹s⁻², periodic cubic basis spacing about 0.5 m and evaluation spacing
0.1 m. No tuning campaign occurred. Nonpositive increments, reconstructed continuous
Bernstein bounds, nominal force-reference bounds and smooth pre-experiment backtracking
are enforced. Failed preparation/admission retains the previous reference; no eligible
speed-excess/error/utilization signal produces a no-op.

Validated complete-lap observations retain provenance and comparability checks. The core
uses numerical arrays/polynomials and an injectable QP solve; it does not import a controller,
plant, predictor, integration scheme or runtime frequency. Physical utilization estimation
is absent. Synthetic utilization remains an explicitly identified observation source.

Legacy, V2 geometric and V2 enriched providers expose an admitted advisory view. Original V2
binding/hash/mathematical admission runs before overlay and again before controller composition.
The original factory receives the parent first; only its reference handle is then replaced.
The parent cache is unchanged and requires no acceleration-only regeneration. The overlay
has its own identity/admission and **no inherited physical-consistency certificate**.
Zero weights return the exact selected nominal object. The shadow QP is explicitly a geometric
planning proxy; enriched body progress is used for seed conversion, without a V2 force certificate.

## Integration entry points

| Entry point | Host responsibility / behavior |
|---|---|
| `adapters.NominalProvider(parent, kind, force_bounds, controller_revision, ...)` | Supply actual admitted parent, explicit bounds and configuration; V2 enriched also needs original V2 module/parameters/tire. |
| `adapters.compose_with_reference(factory, provider, commanded, basis)` | Invoke unchanged controller composition and attach only a separately admitted advisory view. |
| `integration.ReferenceComposer(...)` | Supply existing admitted lateral/velocity exporters and nominal-provider factory; acceleration is composed last. |
| `channels.AccelerationChannel(provider, basis, capability)` | Bridge validated observations to the reviewed shadow proposal and acceleration fit. |
| `session.LearningSession(...)` | Separate channel weights/units; enable, freeze, reset, rollback, prepare/evaluate, checkpoint, references, observations/masks, contributions, correction fields and history. |
| `runner.run(executor, grant, A, B, prepare_candidate, basis, ...)` | Deferred real-controller execution port, requiring subsequent integrated review and allocation. |

`prepare_update` returns a candidate reference, weights, mask, metrics and update identity without
retaining it. `evaluate_update` requires explicit reproducible scientific evidence with matching
controller/reference identities and independent gates. Opposite-sign diagnostics cannot be retained.
Basis changes require explicit zero reset; checkpoint reconstruction rejects changed bases,
controllers or reference identities. Changing nominal geometry/velocity with accumulated
acceleration weights requires an acceleration reset. No silent coefficient transfer is provided.

To integrate: (1) supply the subsequently reviewed consolidated-controller revision and original
reference factory; (2) wire existing admitted reference exporters and validated recording adapter;
(3) register the three channel preparers and connect the lifecycle APIs; (4) run focused compatibility
checks on that revision, then obtain a separately reviewed numerical allocation/protocol decision.
The host factory and authoritative executor are genuine remaining ports; no consolidated source
has been selected or merged, and no Workbench producer/GUI has been changed.

## Focused software evidence

Frozen legacy source: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
V2 compatibility source: `2d8697ed5ccb0decc8ec02979328808ae48e1c74`.
Fresh isolated helpers export/verify exact sources, set and observe native SINGLE, and deny
NMPC solving, plant stepping, asynchronous trials and V2 cache regeneration.

| Retained run | Result | Scope |
|---|---|---|
| Final legacy, attempt 6 | 21 passed, 1 V2-only skipped; 19.03 s | Four new math/reference/session/runner files. |
| Final V2, attempt 7 | 4 passed; 31.28 s | Actual retained enriched cache, frozen preview/cost, original composition path with constructor spies. |
| Applicable earlier run, attempt 4 | 53 passed, 1 skipped; 44.49 s | New tests plus unchanged lateral math, velocity math and signal regressions. Counts overlap. |

Commands use `.venv/bin/python -B -m experiments.sirl.acceleration.software --pin legacy`
with the four explicit `test_acceleration_*.py` paths for attempt 6, and `--pin v2` for attempt 7.
Attempt 4 uses the legacy helper's default selection. Final source maps agree; old regressions
and their bound dependencies/environment remain unchanged. Ruff check/format and whitespace
checks pass. [Archive metadata](evidence.json) links selections, logs, source maps,
failed attempts and preservation checks. One stale V2 test call omitted the required basis;
it was corrected without weakening admission. Export setup failures are retained separately.
Workflow fixtures are fabricated protocol receipts, not scientific observations. These checks
do not establish consolidated-controller execution, learned response, physical feasibility or
real-time qualification. Broad regression and independent Verification remain deferred.

## Prepared numerical progression and preserved resources

Default dispatch is denied. The future runner requires a newly reviewed integrated source,
fresh allocation and real authoritative executor; the historical legacy/V2 compatibility pins
are rejected as execution grants. A/B must share original target and non-acceleration contours.
Prepared stages are A integrated baseline, B nominal feedforward without learning, repeated
corrective/opposite signed full-lap probes, and C conservative acceleration retention with the
original velocity profile unchanged. Probe coverage includes actual upstream support, preview,
seam and downstream response. Opposite probes remain diagnostic. Corrective full pairs are
prospectively reused as C, giving **10 attempts** for the complete path (two health, eight full).
No-op, unfavorable/unresolved response, repeatability, health, admission or resource failure stops
progression. Real throughput must establish the wall allocation; old baselines are not equivalent
evidence for a changed controller. No rescue tuning or retry is introduced.

W1 remains **1,807.435470 s / 13 attempts**. W2 remains **1,123.260858 s / 6 attempts**;
its **2,476.739142 s / 8 attempts** remain unspent. The prepared complete path needs more than
those eight attempts, so any later allocation must be explicitly reviewed. All ledger bytes,
historical reports/archives and 138 indexed W2-A evidence files are unchanged. Frozen controller,
physics, safety, ROS, simulation integration, optimization and current Workbench sources are
untouched. Workbench integration, controller experiments, independent Verification and physical
deployment remain deferred; this delivery stops for Engineering Review.
