# Representative gamma-2: exact prepared execution and assessment contract

Status: PREPARED_PENDING_INDEPENDENT_READINESS. Numerical entry remains closed.
Primary accepted conservative results at report-review level and authorized this
minimum program conditionally. The fresh [conservative independent PASS](conservative_independent/REVIEW.md)
confirms exact c19d98c01c90ee5b16cc8e41d2c82b4addd56001 and its retained evidence;
no conservative experiment was repeated. [Primary authority](PRIMARY_AUTHORIZATION.txt)
and [aggregate-only resource amendment](RESOURCE_APPROVAL.txt) are immutable inputs.

## Matrix, shared conditions and source identities

| ID | Model / tracking reference | Planner | Required coverage |
|---|---|---:|---|
| P1 | Legacy Performance Synthetic V1 / geometric | 10 Hz | 2 complete crossings from 0 |
| P2 | Physics V2 / same geometric | 10 Hz | Same |
| P3 | Physics V2 / same geometric | 5 Hz | Same |
| P4 | Physics V2 / separately admitted enriched gamma-2 cache | 5 Hz | Same, conditional |

Use exactly `configs/planning/task007b/gamma_2p000`: original manifest, reference
CSV, serialized speed polynomial, track source and validation hashes from the
frozen Performance Synthetic V1 manifest. Retain all advisory feasibility warnings.
No alternative package, path or body-speed profile generation is allowed.

The common Planning-derived geometric physical state is
`[5.26953050918,0,1.1130095439223733,-0.09678921322589984,0,-0.0815680079953]`
in canonical `[vx,vy,r,e_psi,s_abs,e_y]` SI order. Previous command is `[0,0]`.
Common identity: `dc47ced1cb8e6b01537b893877c33f89170317dc325b59f654420591a0160659`.
[Derivation](initial_state_derivation.json) sampled only the bound Planning source,
without optimization, preprocessing or propagation. An initial preflight-blocked
attempt is retained and did no numerical initialization. P4 must not initialize
from its own dynamic nominal reference. All actual worker starts assert the common
state and preceding command before motion.

Fresh processes reconstruct controller, tracker, warm start, buffer, estimator and
packet state independently. Startup is the existing gated synthetic preposition
before modeled motion, not a hardware rolling-start qualification. These are **new
controlled reconstructions** from s_abs=0, not exact historical s=1 reproductions.

P1 uses the immutable historical manifest's original vehicle values and legacy
tanh/proportional-force mathematics. P2/P3/P4 use the authoritative V2 SID-ready
parameter registry; all mechanical values match P1. Historical vehicle name/rate
metadata are preserved: P1's vehicle-rate field remains unknown, while all cases
use the same explicit 1 rad/s MPC/Tracker actuator policy. This is not a second
editable SID interface. [Compatibility diff](V1_COMPATIBILITY_DIFF.patch) identifies
only already reviewed type/injection/admission wrappers relative to frozen 48adbdf;
no historical release is edited. Six legacy tire/load/Frenet/cost/LQR sources are
byte-identical to frozen 48adbdf; the plant/prediction equations differ only by the
explicit legacy type guard. All17 protected V2 members remain unchanged.

Both versions use the same reviewed optimizer-output admission: raw feasibility,
only exact first-progress restoration, independent full NLP re-evaluation and
strict downstream state/physical domains. N8, dt=0.1 s, four NMPC RK4 substeps,
weights/scales, IPOPT/warm starts, terminal formulation, 100 Hz TVLQR and maximum 5 ms
NumPy plant steps remain unchanged. V1 configuration is compared exactly to the
frozen manifest; V2's configuration must match except its explicit tire/model law.
The existing terminal speed schedule still clamps at 3 m/s; no new terminal theory
or stability claim is introduced for higher speeds.

## Timing and scientific gates declared before numerical dispatch

- Physical ceiling 80 s; require both full crossings and individually report startup
  lap 1 and subsequent lap 2. Missing crossing, incomplete chronology or record gaps
  are censored/nonpassing. Existing completion interpolation tolerance 1e-8 s applies.
- Preserve finite per-release 35/55/45/25 ms availability history (8001 entries) and
  imposed 5 ms tracker latency. Startup consumes no trace entry. No cycling/extrapolation
  after exhaustion. Actual computation is recorded independently. Estimator and
  legacy nonlinear predictor policy remain unchanged; committed-prefix mode stays off.
  P1/P2 match the nominal 10 Hz grid, per-launch availability pattern and the original
  urgent policy. Endogenous urgent releases may differ with the model's closed-loop
  response; report them rather than forcing identical trajectories/release histories.
- Retain existing packet reserve, continuity and authority rules. A scientific
  observer syncs a rejected handoff before stopping; operational recovery rules are
  unchanged. Strict model-invalid handoffs stop before further application/motion.
- Reject genuine optimizer/preparation/model failure, unexpected fallback, any
  handoff rejection, physical boundary violation, utilization>1+1e-9, slack>1e-6 m,
  nonpositive reserve or chronology/authority failure. No repair/retuning/retry.
- Keep observed process threads exactly SINGLE as the historical profile requires;
  record native API readback and threadpool inventory. Do not infer continuous
  active backend count from an environment variable or empty inventory.
- Preserve historical release-context forecast-consistency check. Capture detached
  active packet plus the **actual tracker.previous at release** before prepare.
  Replay the existing A predictor with those same release-known inputs; require
  exact reproduction. This is diagnostic reconstruction, not a new predictor or
  pending-prefix model. It avoids substituting applied-command state for the actual
  tracker state when a 5 ms request is pending. All captured data are retained/fsynced.

These gates carry the applicable Performance V1 criteria from
`task007dvis.analysis.gates` / `task007d.metrics.stop_reasons`: solver/preparation,
1e-6 m slack, containment, chronology/authority, reserve, A-forecast consistency,
coverage and observed SINGLE. The new zero-origin reconstruction uses the stricter
reviewed completion evaluator and explicit rejected-handoff stop. No new numerical
tracking, lap-time, sideslip or frequency acceptance cutoff is invented. Tracking,
lap performance, effort, yaw/steering and sector degradation are assessed transparently
against those fixed physical/feasibility gates rather than a retrospective score.

## Offline reference prerequisite and conditional P4

After independent readiness of this source, run **one** gamma-2 CACHE attempt in a
fresh bounded worker. Call the unchanged existing V2 `preprocess` method, with its
original grid, root solver, bounds/tolerances, continuation guesses and defect scales.
The wrapper records each attempted root location/solver result and observes the
unchanged internal enriched/geometric dense diagnostic iterators without changing
their inputs/returns, scalar order or numerical values. It distinguishes generation,
internal enriched/geometric defects, post-return feasibility and seam consistency.
Each phase retains started/completed coverage; generation also retains admissible
roots. Failures are persisted immediately. Dense progress checkpoints every 32
locations bound unconfirmed progress after abrupt termination; no unconfirmed point
is credited as completed. No speed/path/tire tuning or second generation attempt is
authorized.

Require >=30% normalized full-channel defect reduction, physical feasibility,
steering rate<=1 rad/s and periodic value/derivative seam consistency. The existing
periodic-spline correctness tolerance 1e-12 is retained for seam comparisons. A zero
geometric defect denominator cannot provide a qualifying improvement. Record full
channel defects and every detected physical/rate violation on the existing dense
node/midpoint diagnostic grid. If the unchanged generator fails fast, report all
encountered infeasible locations with exact error/constraint evidence and explicitly
censor unattempted locations; do not invent a complete failure map or rerun a modified
generator. P4 remains NOT_RUN_INFEASIBLE or NOT_RUN_PREREQUISITE_INCONCLUSIVE.

Before **any moving case**, the independent reviewer inspects the actual CACHE outcome
and binds its assessment/hash in a motion-readiness receipt. A passed P4 cache also
requires its exact file/payload/model/vehicle/tire/Planning identities and original
successful preprocessing exit. An optional failed/censored prerequisite may be
independently dispositioned without blocking P1/P2/P3; it never authorizes P4.
A failed moving predecessor always blocks its successor. No failed moving exit is
accepted by the optional-cache rule.

## Predeclared comparisons and coverage

Primary adoption population is the **whole confirmed two-lap run**, including gated
startup and available successful optimizer work pending at termination, matching
historical inclusion. Report lap 1 and lap 2 separately; never select a favorable lap
to replace the primary population. Full-run tracking retains the established
left-held quadrature through confirmed end (including ordinary <=5 ms seam overshoot).
Individual lap windows clip that same quadrature at reconciled seam times, retaining
the preceding sample's actual interval rather than discarding a crossing fragment.

Prediction always uses accepted original nominal node 4 at nominal origin+0.4 s,
with original timestamps and no trimming renumber/acceptance-origin substitution.
No terminal endpoint insertion or truth extrapolation. Retain all six individual
errors, exclusions/reasons, counts and per-lap/eight-sector-bin coverage. Per-lap
prediction diagnostics assign by target physical time; original origins remain
available, including cross-seam origins. Report unavailable targets as censored.

P1/P2 hold reference/rate/availability fixed; their respective synthetic plants
are different, so this is a complete configuration comparison, not tire-model
accuracy on a common measured vehicle. P2/P3 compare frequency operating points,
not identical release histories. P3/P4 apply unchanged >=10% improvement in lateral
tracking RMS, original fourth-step e_y RMS or iteration mean and <=10% degradation
in the other metrics. For positive B compare C<=0.9B / C<=1.1B directly; B=C=0 is no
qualifying improvement, B=0,C>0 fails degradation. Nonfinite/unavailable metrics or
inadequate comparable full-lap coverage make adoption inconclusive. No epsilon,
matched favorable subset or combined score. Report all native populations.

Selected body-heading references differ for enrichment; report both selected-target
and common geometric heading errors and do not call them identical-target gains.
Velocity remains body-vx. Report sectors from the unchanged Planning manifest,
including hairpin, sweeper and transitions; no post-hoc sector resampling is used
for adoption. No gamma-2 result inherits conservative diagnostic robustness.

## Resource, authority and stopping identities

Aggregate task-results ceiling 1 GiB is the explicit resource-only amendment; the
individual journal remains 512 MiB and free-disk floor 1 GiB. Cache wall<=180 s, moving
case wall<=600 s. A 5 GiB free-space reservation before dispatch covers remaining raw,
temporary atomic files, final archive and Git packaging plus the floor; current disk
has substantially more. Parent monitor records free-disk samples and stops below
floor, as well as observing aggregate output while the child runs and at exit.
Original outputs are retained. No deletions, archive-only substitution or result-root
evasion. Use mandatory cross-worktree/process preflight before every worker.

Entry is closed until exact conservative/readiness PASS receipts and source/authority
hashes are bound. Motion additionally requires the cache-outcome review. Only fixed
CACHE/P1/P2/P3/P4 identities exist, in approved order, with fresh single-use paths.
A consumed identity cannot be retried. Historical conservative gates remain consumed.
No Primary round trip is needed after these conditional PASS gates.

A true moving scientific failure stops the affected branch and preserves earlier
successes. A pure export failure prefers separately reviewed offline recovery, never
physical repetition. Final delivery is WORK_COMPLETE_PENDING_REVIEW; freeze remains
proposed, with minimal formal Verification obligations and exact source identities.
No A1, controller tuning, model/generator redesign, solver replacement, hardware,
external Simulation or GUI deployment is permitted.
