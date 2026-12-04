# Remaining V2 numerical execution — prepared, not authorized

**NOT_RUN_NOT_PASS.** Final execution-contract correction is WORK_COMPLETE_PENDING_REVIEW
against reviewed d0bfe9b60ca687ca62db72639204b9eda5040821; see
[resolution and evidence](../final_contract/WORK.md). The corrective source needs independent Engineering Review
and explicit Primary authorization of replacement execution on the exact reviewed
revision. `worker case` and direct `racing` entry are disabled before numerical
bootstrap/output creation in this corrective revision. The GUI has no run handler.
No local checkbox, plan edit, old review receipt or test pass grants execution.
The supervisor also rejects case entry before output, guard or child creation.
Future execution must specify the prepared case ID explicitly; contradictory CLI
overrides are rejected. The future gamma-2 proposal remains non-executable.

The original [validation protocol](../VALIDATION_PROTOCOL.md) remains the source
of acceptance thresholds. The versioned
[prepared cases](../../../configs/physics_refinement_v2/corrective_execution_plan.json)
fill scheduling details before any replacement run; they do not alter criteria.
Original failed and unfavorable records stay preserved. Use new directories and
explicitly link the consumed old attempt, never replace/relabel it.

## Prerequisites for a later execution authorization

- Independent review of the exact corrective source, admission tests and preserved
  evidence; resolve any requested changes before authorization.
- Source/configuration/native environment bindings and SINGLE behavior, available
  resources and absent competing measurement guards. Fresh serialized workers,
  no concurrent test/render/benchmark; >=1 GiB free. Wall <=600 s per lap case,
  <=180 s per bounded window; aggregate output <=512 MiB, as previously declared.
- Validate the existing enriched-cache binding and its mathematical/feasibility
  diagnostics before motion. Regenerate only if relevant inputs changed and the
  separately authorized execution scope covers that preprocessing. Do not lower
  Planning speeds or move its path. No reference solve at standstill.
- Preserve N=8, dt=0.1 s, H=0.8 s, RK4 with four substeps, 5 ms independent
  plant steps, IPOPT/options, weights, nonlinear Architecture A prediction,
  100 Hz TVLQR, longitudinal P and
  packet/application authority. External 50 Hz feedback/application is a separate
  integration obligation, not qualified by internal AsyncRunner cases.

## Common physical initialization and cases

All five cases share the exact Planning-derived geometric state at **s_abs=0 m**,
independent of which tracking-reference provider is selected. The state/units,
previous command [0,0] and source/configuration hashes are serialized and bound by
one `common_initial.id`. `common_initial_state` reproduces it from the unchanged
Planning source and rejects a mismatch. It must never initialize E5 from its own
nonzero-sideslip nominal state. The launch location is not shifted to avoid the
retained failure. Startup preparation is gated before modeled motion, with the
existing synthetic preposition convention and separately reported prelaunch cost.
This is not a physically qualified rolling-start procedure.

| ID | Controlled comparison | Release | Coverage / treatment |
|---|---|---:|---|
| G5 | Revised physics, geometric reference |5 Hz| One full lap from 0; 90 s physical ceiling |
| E5 | Same revised physics/controller, enriched reference |5 Hz| Same initial state, one full lap/90 s ceiling |
| G10 | Same revised physics and geometric reference |10 Hz| Same initial state, one full lap/90 s ceiling |
| D5 | Geometric-reference bounded disturbance |5 Hz|6 s, +0.04 m e_y/-0.02 rad heading at 1 s |
| M5 | Controlled plant/prediction mismatch |5 Hz|6 s, plant Cf×1.1/Cr×0.9; prediction unchanged |

The 6 s diagnostic durations are fixed here before execution; no new recovery-time
pass threshold is introduced. D5/M5 compare against the matching G5 prefix;
report incomplete recovery as censored, never zero recovery time. These are
conservative synthetic checks, not near-limit racing evidence.

For G5/E5/G10 use the retained full-lap attempt's controlled 60 ms preparation
availability and zero imposed tracker latency. D5/M5 use the same settings.
The plant continues moving during each imposed delay. Actual full preparation,
tracker/application work, CPU/wall/RSS and native-thread observations are retained
descriptively, including tails and pending-at-end work. Imposed 60 ms availability
is not a claim the worker or Pi completed in 60 ms. Existing zero/measured/injected
short-window evidence remains historical; these are not fresh measured-latency
laps and cannot qualify sustainable 5 Hz. If review requires an additional measured
case, define it separately before execution rather than replacing a bad run.

Proceed G5→E5→G10→D5→M5 only while applicable scientific gates pass. Unanticipated
solver/model failure, invalid/exhausted packet, fallback, negative center clearance,
slack >1e-5 m or utilization >1+1e-9 stops the affected branch with data retained.
No retuning, altered integration, threshold relaxation or retry for favorable
results. Record planner, tracker and actuator misses separately; an observed
wall-time miss is descriptive, not an exact CI timing assertion.

## Unchanged enrichment-adoption criteria

Before racing: >=30% reduction in normalized full-channel dynamics-defect RMS,
physical feasibility, steering rate <=1 rad/s and periodic value/derivative seams.
Use the existing scales [1,1,5,1,1,1] in their established SI channel order.
For adoption: >=10% improvement in at least one of lap lateral RMS, prediction RMS
or solver iteration mean, with no >10% degradation in either other metric.
Retain all failures, censored targets and unfavorable channels; no combined score.
If the criteria fail, retain the simpler geometric reference and report the
negative result. The earlier nominal-start 2 s smokes are not an adoption comparison.

Primary has selected **Task007C accepted-packet original fourth-step e_y RMS**
in metres. Use `scripts/task007c_resume/physics.py::prediction_errors` with its
acceptance filtering methodology; do not invoke legacy `export`'s old-physics
telemetry construction for V2. The new offline adapter preserves all six errors.

- Original nominal node 4 is at original `timestamps[0] + 0.4 s`, irrespective of
  actual acceptance. Never renumber trimmed nodes or replace the nominal origin.
  Use retained original packets, not `buffer.active` after trimming.
- Include gated accepted startup plan 0 consistently. A rejected startup is not
  gated acceptance. Rejected and pending packets stay in companion evidence.
- Truth is historical interpolation of actual recorded state rows, with unwrapped
  heading and wrapped heading error. Do not extrapolate or insert the confirmed
  terminal endpoint into prediction truth; it is used only for completion audit.
- Report accepted packet and eligible original fourth-step counts, every excluded
  target/reason, all individual six-channel errors and their RMS, original times,
  observed progress range and eight equal spatial-bin counts per lap. These bins
  describe coverage; they do not create a new racing experiment or change quality
  thresholds. Missing bins, incomplete comparable laps, lost node identity or
  materially different coverage make adoption inconclusive. Never select a
  favorable matched subset. Other material distribution differences must be
  reported explicitly; comparability is not automatically inferred from bin counts.
- For positive baseline B and candidate C, improvement is `(B-C)/B`; test the
  unchanged 10% boundaries directly as C<=0.9B and C<=1.1B. B=C=0 is no change,
  not a qualifying improvement. B=0,C>0 fails degradation. No epsilon denominator.
  Any unavailable/nonfinite metric or inadequate comparable coverage makes the
  adoption decision inconclusive; do not drop a metric.
- Solver-iteration mean uses available successful optimizer-stage records,
  including startup and work pending at termination, with those populations
  identified. Missing counts remain unavailable, not zero. Preparation failure
  and optimizer-stage success are distinct.

This is realized closed-loop prediction error including subsequent replanning
and feedback, not pure open-loop model accuracy. The offline comparator defaults
to inconclusive until comparable coverage is explicitly established. A metric
pass alone never overrides physical/scientific stop gates.

## Reviewed completion, handoff and evidence corrections

`completion.py` requires actual case-specific coverage, with physical timestamps
and progress bracketing every reported seam crossing. G5/E5/G10 require one
completed full lap from the exact shared zero-progress state and `target_laps`
termination. D5/M5 require a complete six-second window and `duration` termination;
the V2 window runner does not stop at a seam. D5 additionally requires the recorded
1 s perturbation's exact specified increments, before/after state, matching
physical row and five seconds of post-disturbance observation. The future P
proposal requires two completed crossings, never one. Serialization/interpolation
reconciliation allows 1e-8 s; this is not a wall-time performance assertion.
Missing endpoints, empty/zero-duration histories, physical-record gaps exceeding
the original 5 ms step, inconsistent laps or ceilings without required coverage
are retained censored/nonpassing. Unavailable tracking/iteration observations
are null and cannot supply a scientific pass. Prediction/adoption may separately
remain inconclusive even when a case completes scientifically.

The V2 runner opts into strict model-invalid handoff stops. Direct, waiting, fixed
and startup paths preserve the rejected original candidate and rejection reason,
physical/nominal states, command, timestamp and active authority where available.
It terminates before subsequent application or motion. Ordinary timing/reserve/
continuity rejections retain their distinct existing recovery semantics. Default
operational/historical runner policy is unchanged; no physical or authority bound
is weakened. Packet-sampling failures also retain rejection evidence and stop.

Optimizer-stage diagnostics are copied and fsynced before packet construction or
gain preparation. A later failure retains original status/statistics/admission,
sets preparation success false and records a separate failure. Each attempt
starts with local diagnostics. The V2 preparation journal records started and
completed/failed attempts even if startup never returns from the runner.

`execution.jsonl` is append-only, with fsynced identities, optimizer outputs,
preparation and handoff events. Physical state/control/event deltas checkpoint
approximately every 0.25 s of confirmed physical time (bounded by the next 5 ms
step), and at ordinary terminal returns. Records include pending work and active
authority. On normal/caught termination, `raw.json` and the final checkpoint are
reconciled, including terminal physical state and all persisted state/control/
packet/event records. `evidence_status.json` reports the durable boundary.

On interruption, partial data remain inspectable. The supervisor retains stdout,
exit reason, return code, wall observations and the last complete checkpoint; a
torn final line and in-flight observations are explicitly unavailable. It never
repairs missing data or grants scientific pass. Within the original 180/600 s
wall ceiling it reserves up to 1 s for terminate/kill/reap; no retry is performed.
The 512 MiB aggregate output budget is monitored while the child runs as well as
after exit. Append serialization/fsync cost is recorded separately; complete
preparation and worker wall cost still include instrumentation. Snapshot copying
and final atomic-file overhead are not claimed to be pure NMPC mathematics or
fully removed by the append-cost subtraction. Resource values unavailable after
a hard kill remain unavailable.

E5 selects only the identity-bound retained cache:
`results/physics_refinement_v2/reference_final/cache.json`, file SHA-256
`c069ccf05e2c54a1f5b428f1430653d573ae4b8b7c7ea084776fa9051706fff8`,
payload SHA-256 `062591e3daca43ee9a1aba39bb8359f9d6b7914a5323102cb37c7b6c45421d5f`.
It is preserved in the original archive at
`physics_refinement_v2/reference_final/cache.json`. A clean checkout may extract
that exact member into a fresh ignored results path before the separately
authorized run; no reference generation is needed. Missing, changed, stale,
incompatible or differently selected caches reject before motion. The old CLI
default is removed. Archive and member identities are versioned in the plan.

## Minimum subsequent representative gamma-2 comparison

This is a proposal for separate scientific validation, not implementation or
execution authorization. Conservative G5/E5/D5/M5 cannot establish this regime.
Use the exact gamma2 Planning package named by
[Performance Synthetic V1](../../../configs/performance/apex_performance_synthetic_v1.json):
`configs/planning/task007b/gamma_2p000`, including its serialized speed polynomial,
advisory warnings, file identities and unchanged line/body-speed semantics.
Do not silently substitute the resumed-study gamma2 package.

The smallest useful one-factor comparison is:

| Case | Science / reference | Rate | Comparison answered |
|---|---|---:|---|
| P1 | Frozen Performance Synthetic V1 mathematics/parameters, geometric reference |10 Hz| Reconstructed baseline under common new initialization |
| P2 | V2 mathematics, same parameters and geometric reference |10 Hz| Physics revision with rate/reference held fixed |
| P3 | V2 mathematics, same geometric reference |5 Hz| Release-frequency effect with physics/reference held fixed |

If E5 qualifies for adoption, one conditional P4 (V2/enriched/5 Hz) is required
before extending that adoption to gamma2. Its own offline feasibility must pass;
infeasibility is reported rather than hidden by changing Planning. P3/P4 then
isolate enrichment. Otherwise P4 is unnecessary.

For P1/P2/P3 and conditional P4, fix one common gamma2 Planning-derived physical
state at s_abs=0 and reset all controller/buffer/warm state. Use two seam crossings:
one full startup lap and one subsequent comparable full lap, with the existing 80 s
physical ceiling. This changes the historical profile's s=1 initialization and
must be labeled a **new controlled reconstruction**, not exact reproduction of
its old run. Apply the reviewed numerical admission wrapper consistently to both
science versions, labeling it separately from frozen V1 mathematics; never alter
the archived V1 release or claim its original executable was changed.

Use Performance V1's controlled per-release delay pattern 35/55/45/25 ms and 5 ms
imposed tracker latency, with original acceptance/reserve rules. The 10 Hz P1/P2
pair has matched release/availability conditions. P3's 5 Hz result is a separate
operating-point comparison, not the same time history. Preserve the profile's
**1e-6 m scientific slack gate** for this gamma2 baseline/candidate comparison;
this is an existing stricter profile gate, not a retrospective change to G1's
1e-5 m gate. Retain force/input bounds, physical validity, solver quality, reserve,
seam continuity, tracking, prediction, sector behavior (hairpin/sweeper/transitions),
lap times, perturbation coverage limits and complete preparation/tracker timing.
Historical s=1/measured records remain context, not matched new observations.

Three controlled cases (plus conditional P4) are not statistical robustness,
measured-latency/Pi qualification or physical validation. Any measured confirmation
needed for a freeze must be separately reviewed and predefined. Do not start
computational Tracks A/B or redesign the predictor/solver/horizon in this phase.
