# Proposed bounded A1 numerical comparison

**PROPOSED_NOT_AUTHORIZED.** Primary must approve the pinned A1 revision, six cases,
durations, resources and criteria below before genuine dispatch. This document
does not reopen Physics V2 acceptance or enable its consumed execution gates.
[execution_proposal.json](execution_proposal.json) holds the same fixed values.
No CACHE/P4, reference regeneration, measured-latency/hardware trial, gamma-2 5 Hz
expansion, new predictor or frequency policy belongs to this proposal.

## Cases, matching and logical timing

| Order | Case | Predictor | Reference and rate | Physical completion / ceiling | Worker wall ceiling |
|---|---|---|---|---|---|
| 1 | CE5-A | Original A | Exact accepted conservative enriched, 5 Hz | Two seam crossings /150 s |900 s|
| 2 | CE5-B | Nominal sample | Identical CE5 reference/rate | Same |900 s|
| 3 | CE5-C | Error-corrected sample | Identical CE5 reference/rate | Same |900 s|
| 4 | G2G10-A | Original A | Accepted gamma_2p000 geometric, 10 Hz | Two seam crossings /80 s |600 s|
| 5 | G2G10-B | Nominal sample | Identical G2G10 reference/rate | Same |600 s|
| 6 | G2G10-C | Error-corrected sample | Identical G2G10 reference/rate | Same |600 s|

Use fresh full controller/tracker/buffer/warm-start/estimator/plant state per case.
Initialize at the already validated geometric Planning state at s_abs=0, including
for the enriched comparison; exact six-state arrays and preceding zero command
are in the JSON. Each point shares its own initial condition across A/B/C; different
points do not purport to be the same physical demand. The two-crossing design
separates startup and subsequent lap without adding trial repetitions.

Preserve accepted V2 NumPy plant/CasADi prediction, registry, N=8, dt=0.1 s,
RK4 substeps=4, costs, warm start, IPOPT, optimizer admission, TVLQR at100 Hz,
actuator limits and nominal plant integration/event partition. No perturbation,
stiffness mismatch or different reference is introduced. Extract only the exact
retained conservative cache member; reject missing/changed cache, never regenerate.
Bind five gamma-2 Planning constituents, speed polynomial and advisory semantics.

CE5 uses its validated injected60 ms planner and zero tracker delay. G2G10 uses
the validated recurring35/55/45/25 ms per-release pattern and5 ms tracker delay.
These are logical delays, independent of measured host predictor/solver duration.
All candidates at a point use the same timing sequence, indexed by released plan,
with RollingDelay(initial=.017 s, window=10, maximum=.30 s). No method sees its
actual future computation duration; the target is release+current causal estimate.
Keep variable-availability scheduling, committed_prefix_prediction=False, active
packet authority, reserve/continuity checks, urgent/busy handling and skipped fixed
ticks. Do not introduce fixed handoffs or pause physics during logical solving.
Urgent releases and the subsequent endogenous trajectories may differ by method;
report them as outcomes, not identical realized histories. Faster host computation
does not alter availability, plant motion or nominal planner opportunities.

## Complete populations and scoring

Retain every attempted preparation, optimizer output, failure and partial raw
execution; preserve original and admitted decisions separately. Record untrimmed
packets and original nominal timestamps, accepted/rejected/pending status, state
history, requested/pending/applied input events and phases, release snapshots,
actual tracker.previous, predicted previous input and all timing stages. Persist
early optimizer output before gain/packet work and retain the last durable boundary
on termination. Do not repair missing observations or overwrite a failed case.

For state/input accuracy, make one offline A/B/C pass over **every** captured
recurring release from all completed cases (no optimizer/plant propagation).
This provides paired forecasts on identical release-known contexts, retaining each
source case as a separate stratum. No favorable subset or intersection replaces
the native populations. Every A replay must exactly reproduce its recorded A
forecast when A was active, including preceding input; otherwise stop to reconcile.
Record all three results/failures even when one candidate fails. Startup plan0 has
no recurring handoff forecast and is explicitly excluded from that population.
Report initial and subsequent lap, first/later release, nominal/interior targets,
delay and track-sector strata, including all unfavorable and failed forecasts.

Handoff state residual is **forecast minus actual state at the intended target**,
with wrapped heading; it is distinct from continuity at actual acceptance. Use
recorded state interpolation only (unwrap heading before interpolation; wrap the
error). Label interpolated versus exact native samples and bracket sizes. Require
brackets <=5 ms plus the existing1e-10 s event tolerance. Do not insert new physical
events, change integration partition, reconstruct new dynamics or extrapolate.
Use recorded application events for input truth, processing already-committed
applications due by target, before handoff/new feedback at that timestamp; an
unknown phase is unavailable, not inferred from nominal controls. Forecast-input
errors are separate steering[rad]/a_cmd[m/s²] channels and state errors all six SI
channels. Report actual target/readiness/acceptance offsets separately. Intervening
packet acceptance, fallback or perturbation before target is retained as a
contaminated continuation, with a separate realized score when truth is available;
do not pretend it is a pinned-packet continuation. The primary realized handoff
population includes these finite covered targets; the uncontaminated pinned-packet
subset is secondary. The99% requirement below concerns truth coverage, not removal
of legitimate intervening replanning outcomes.

Original future trajectory errors use
`scripts/task007c_resume/physics.py::prediction_errors` and its export acceptance
filter. Include gated accepted startup plan0. Selected scalar is accepted **original
node4 e_y RMS**, actual-minus-original-nominal at original origin+0.4 s, in metres.
Never use acceptance as origin, renumber trimmed nodes, extrapolate post-termination
truth or add a terminal sample solely to rescue coverage. Report all six channels
at every available original node, accepted packet count, eligible node4 count,
excluded/censored counts/reasons and eight equal progress-bin counts per lap.
This is realized closed-loop prediction with replanning/tracking, not pure
open-loop model accuracy. All-prepared/failed/pending populations remain visible.

Report whole-run and each complete lap: ey/heading/vx tracking relative to the
unchanged selected reference (wrapped heading), active-packet tracking separately,
lap times, solver iteration mean/distribution and quality/admission, complete
preparation and predictor wall/CPU distributions, acceptance, min/p05 reserve,
continuity residuals, urgent immediate/deferred releases, busy triggers, skipped
planner opportunities and tracker/actuator deadline misses separately. Also retain
center clearances, all force/input/rate bounds, stage/node slack, speed/Frenet/load
domain, tire utilization and sector coverage. No swept-body safety claim.

## Cost accounting and proposed adoption rule

Measure controller computation separately from evidence serialization/copying,
analysis and imposed logical delay. Include ALL information capture required by
the adapter (including initial PredictionRelease.capture), binding, private copies,
validation, preceding-input preview and forecast in predictor cost. Complete
preparation spans that capture through forecast, preview, NLP, admission and gains.
The accepted planner's internal timer alone omits pre-call capture; add it explicitly.
Report raw instrumented total, evidence wall/CPU and controller-only total; unknown
overhead is not silently subtracted. Cold model/engine setup is separate. Persist
failure timing from the adapter because the original planner prediction_time can
remain zero when prediction raises. No extra warm-up laps or numerical retries.

Use native in-loop complete preparation costs. Use the single complete paired
offline pass for predictor cost/accuracy, rotating A/B/C order by release index,
without per-context cached results. No repeated microbenchmark is proposed. Report
mean/median/p95/max wall/CPU, count, cold setup and observed SINGLE/thread/backend
state. Paired replay is descriptive on this host, not WCET/device qualification.

A lightweight candidate is eligible for a later **scoped recommendation** only
if it meets every condition at BOTH points, on whole-run and subsequent full-lap
native results, and on every source-case paired replay stratum:

1. All hard gates pass; no invalid/missing forecast or additional rejection,
   fallback, exhaustion, tracker/actuator miss, urgent release or busy trigger
   relative to A. Both crossings finish inside the physical ceiling.
2. Paired predictor mean wall AND CPU improve by at least25% versus A. Native
   complete preparation mean wall AND CPU improve by at least5%; p95 of both
   predictor and complete preparation may degrade by no more than10%.
3. No greater than10% degradation in ANY of the six handoff RMS channels, either
   preceding-input RMS channel, ey/heading/vx tracking RMS, selected original-node4
   lateral prediction RMS or mean solver iterations. Min center clearance and
   min reserve must retain at least90% of A's positive margins AND pass their
   unchanged absolute gates. Report other original-node errors without hiding
   regressions. These strict initial margins are engineering decision proposals,
   not measured physical equivalence allowances or a stability theorem.
4. Handoff scoring has >=99% eligible targets in each source stratum, with all
   remaining exclusions explained; no invalid forecast is counted as censoring.
   Full-lap spatial coverage has no missing bin. For original-node4 metrics,
   eligible/accepted fractions and normalized eight-bin distributions may differ
   from A by at most5 percentage points (maximum absolute bin difference).
   Report counts/fractions for all cases, not just matched eligible rows.

For any nonnegative error/cost denominator: A>0 uses the ordinary relative change;
A=0 and candidate=0 means no change and no improvement; A=0 with candidate>0 fails
nondegradation. No near-zero floor or absolute allowance is introduced after data.
A positive margin of zero/negative fails the hard gate. Missing/nonfinite metrics,
fewer than20 samples for a required p95, incomplete laps, insufficient/imbalanced
coverage or unresolved timing overhead make the recommendation **INCONCLUSIVE**,
never an implicit pass. A hard gate failure makes the candidate **REJECTED** for
that point even if its forecasts are fast. Both may be rejected; no automatic
selection is required. If both qualify, report both, with no production promotion.

The accepted Physics V2 enrichment adoption10% improvement in at least one of
tracking RMS/selected prediction RMS/mean iterations with <=10% deterioration in
the other two remains unchanged historical policy. A1 does not reselect references
or replace that policy with its separate, prospective compute/accuracy criteria.
Threshold changes require Primary approval BEFORE examining new outcome data.

## Resources, execution gate and stops

Proposal: fresh `results/computational_a1/numerical_<authorization-id>` root,
serial fresh SINGLE workers; max six cases, no automatic retry. Each case allows
at most2,000 preparation attempts; aggregate12,000. Offline paired replay allows
at most36,000 forecasts and1,200 s wall, no solves or driving. Total work ceiling
is5,700 s (4,500 s moving workers +1,200 s analysis/export), including bounded
cleanup. Stop export/analysis at its ceiling with partial evidence retained.

Propose **3 GiB aggregate new A1 output**,512 MiB per journal,1 GiB free-disk
floor maintained throughout, and8 GiB free reservation before dispatch. Caps
include partial logs, duplicates, temporary exports and final archive. Serialize
without dropping raw decisions or contexts. Estimate from retained E5:78.3 MB per
59.655 s; P2 from the retained gamma-2 case inventory. Scaling E5 to150 s and P2
to80 s, three each, then allowing100% overhead including archive/temporary files
gives the projection in the JSON (about2.005 GiB, below the3 GiB ceiling).
Do not inherit the old gamma-2-only1 GiB amendment. Fresh preflight must establish
space for the output cap plus a full archive/staging copy while retaining the
floor; a projection above the cap requires disposition before execution, not
silent evidence thinning. No size preflight is a storage reservation guarantee.

Check all worktree measurement guards, process inventory, native backend SINGLE
readback and workload exclusion before each worker/replay. Never overlap other
numerical/tests/rendering/measurement. Record source/dependency/reference hashes,
command, native readback, observed threads, CPU/wall, peak memory, disk samples,
exit and supervisor reason. Unknown/stale guards block; never remove another
assignment's guard. Execution authorization must name the reviewed A1 revision
and approve this proposal; `execution_authorized:false` remains in this delivery.

Immediate scientific stops: model-invalid predicted/actual handoff; genuinely
invalid optimizer output or failed independent full feasibility; any physical
domain/force/input/rate/utilization/boundary breach; scientific slack above1e-5 m
for CE5 or1e-6 m for G2G10; failed gain/packet preparation, rejection, fallback or
exhaustion. Preserve opt-in strict_model_handoffs and scientific wrappers, with
operational recovery defaults untouched. The unchanged underlying admission
tolerances are not replaced by these scientific slack gates. Stop the affected
case on scientific/resource/timeout/interruption failure, preserve partial evidence
and block its adoption. If A fails, do not dispatch B/C at that point. An isolated
B failure does not turn C into a retry; its separate case may proceed if provenance
and shared gates remain intact. A shared model/provenance/evidence-integrity issue
halts all remaining work for Primary. No retry or matrix extension is implied.

Success here would support a bounded software/scientific recommendation, subject
to review. It would not grant physical, real-time, stability, deployment or A1
production acceptance.
