# Final synthetic verification matrix

Future execution requires an exact reviewed integrated revision, selected candidate and
provenance for the native artifact, shared profile, numerical environment, independent plant and
departmental wrapper exports. Before architecture selection, Primary may authorize the
candidate-level timing exposures described in the [Pi procedure](PI_RESULTS.md). Reuse them at
final verification only if changed port dependencies and clocks do not invalidate the scenario.
The tests below are proposed and unexecuted.

## Reuse and entry gates

Reuse matched source and dependencies from the [V2 formal record](../physics_refinement_v2/verification_20261206/REPORT.md),
[closure runs](../computation/architecture_closure/REPORT.md),
[native reserve parity and disturbance](../computation/architecture_closure/prepi_assignment1/REPORT.md)
and the [148 standstill/transport tests](../standstill_launch/VERIFICATION.md).
Historical failed prefixes, scalar launch, exact-native Simulation smoke and target replay each
retain their own coverage. Do targeted software checks only for changed seams and assertions
whose transitive dependencies changed. Use finite/strict domain checks, raw/restored optimizer
parity, immutable references with learning disabled, strict authority intervals and lease correlation,
and one authoritative applied-input history. Prove from events that physical time continues and
deadlines skip during work. Freeze zero-delay boundary checks, deterministic injected timing and
a separate measurement mode or target-derived delay trace as the repository requires. Keep
10 ms tracker time separate from planner slots, measured host compute and physical time.

## Minimal new evidence

| Case and purpose | Setup and prospective acceptance |
| --- | --- |
| **1. Nominal racing and live renewal** | One gamma-2 lap with the authorized operating reference and original candidate scientific gates. Drive the selected coordinator through the integrated exact-native application/transport path under the approved causal timing schedule, including the prior failure sectors at approximately 23.10 m and 25.09 m. Require a complete lap with no unexpected Backup/fallback, domain or lease failure. Enforce strict center corridor, canonical progress, admitted optimizer/gains, predicted slack ≤1 µm where the closure profile applies, physical tire utilization ≤1 plus the existing numerical allowance, and the candidate nominal bounds at the prescribed samples. On required activations apply the original 50 ms candidate reserve and continuity vector `[0.5,0.5,1.0,0.20,0.75,0.15]` in canonical SI, and no expiry in healthy operation. For A-JIT report periodic and urgent occurrences including occupied fixed slots without treating every planner skip as a tracker miss. For ASAP-R-JIT require causal completion-triggered releases, exact left-limit provenance and no late publication. Predeclare a source-matched quality envelope for Planning/tracking RMS, peaks, lap time, renewal/availability and tracker/application deadlines using the same populations as retained runs. |
| **2. Disturbance recovery under the same timing** | One paired lap with the existing off-tracker-tick +0.025 m Frenet offset near 23.118 m, the same setup and original eligibility window. Compare to case 1 at equal progress. Require recovery into ±0.010 m lateral and ±0.020 rad heading bands for ≥0.30 s in the first 2 s, with continued domain, authority, grip and application checks. Record peak excess yaw, lateral acceleration, steering saturation/clamps and time to dwell. A historical matched pair replaces this run only if the new applied closed-loop behavior and causal timing are covered. |
| **3. Failed preparation, expiry, Backup and nominal re-entry** | One short in-motion closed-loop script, with a valid Backup gap and healthy authentic observations. Include a recoverable preparation failure and one deliberately late completion while the old packet remains valid, then block timely renewal until nominal expires. Verify the original lease survives only its original interval and revoked or expired candidates cannot apply. A late A-JIT result may be trimmed only where still admissible; a late ASAP-R-JIT result cannot commit. Verify incumbent inhibition at lost authority, Backup selection only with valid paired evidence and a matching preceding native latch. Restore preparations and require the existing clean dwell, health and steering checks before nominal selection, with no duplicate/expired or old-generation application. After re-entry, trigger SAFE_STOP and verify solver-independent selection and braking while in the V2 domain. Follow to rest using the reviewed low-speed fixture if case 3 claims a full stop. Case 4 covers the full stop once. Cover unavailable Backup, stale/missing latch, kill priority, cancellation, watchdog and displaced applications by deterministic event/transport cases where coupled motion adds no evidence. |
| **4. Coupled standstill launch and low-speed stop** | One short run through the exact Supervisor/Backup and actuator fixtures from verified standstill with clear gap and modest nonzero initial alignment deviation (proposed `e_y=+0.05 m, e_psi=+0.08 rad` on a pinned suitable segment, both inside the existing start gates). Requires a separately reviewed independent low-speed lateral/longitudinal plant, actuator, estimator and sensor fixture with justified yaw and lateral motion, from zero and through overlap with V2's 0.5 m/s domain. Keep V2 unmodified; use a continuous state and documented overlap/handoff if using separate simulated regimes. Confirm both original speed observations, readiness and dwell take effect before nominal authority, by the 4 s and 2.5 m grant limits, and keep alignment within the 0.20 m/0.30 rad gates during launch. Proposed quality screen is smaller absolute initial-offset norm at takeoff to nominal and continued in-domain tracking to a clean post-transition dwell. Use `sqrt((e_y/0.20 m)²+(e_psi/0.30 rad)²)` at equal defined events for this screen. Follow an intentional stop to measured standstill with independent expiry and no reverse or stale replay. Check negative grant cases in the retained/focused event fixtures. No extrapolation of V2 below its domain, optimizer feedback substitution, teleporting to 0.5 m/s or scalar-only plant is sufficient. If the low-speed plant or safety/acceptance envelope is unavailable, report the coupled row blocked. |

For cases 3 and 4, record both sides of each transition, with proposal/selection/application times,
previous and new source, exact steering increments against elapsed latch time, and separate
longitudinal effort steps. Record physical-model yaw rate, body lateral acceleration
`vy_dot+r*vx`, heading and lateral-error envelopes, convergence dwell and grip with equal clock or
equal progress comparisons explicitly identified. Propose a 1 s post-re-entry observation in case 3
and a 1 s post-nominal observation in case 4. Before dispatch, use retained matched phase envelopes
and uncertainty of the chosen fixture to freeze numeric peak yaw/lateral acceleration, clearance,
standstill dwell, brake time and distance limits. The existing 1.0 rad/s handoff yaw-error gate tests
a reference mismatch, while the 1.0 rad/s steering limit tests rate. Track these independently of
actual yaw and lateral acceleration. Treat a passing rate bound with unacceptable coupled
response as a failed physical-model transition screen. Record measured simulated stop distance
through settled rest separately from grant travel. This is synthetic evidence only.

## Estimated allocation and stop rules

Budget proposal for one selected architecture on an already admitted native artifact,
single-threaded and serial. Cases 1 and 2 each reserve ≤40 s of simulated motion; case 3 ≤12 s and
case 4 ≤10 s. At 5 ms plant steps and 10 ms tracker opportunities, the aggregate is at most about
20,400 steps and 10,200 opportunities plus gated startup, conditional on the low-speed fixture
retaining this maximum step size. Use one attempt per qualified scenario. Reserve **up to 180 s
worker wall per long case and 90 s per short case**, including setup, archive/checks and cleanup,
for a planning total of **540 s**. Estimate ≤2 GiB sampled process-tree RSS per worker and ≤512 MiB
total retained output with ≥1 GiB free at start and during execution. These are provisional ceilings
for approval, informed by prior ~31 s simulated laps, roughly 50–115 ms local recurring
preparation measurements, and retained evidence sizes. They do not estimate target WCET or
allocate native compilation. Reestimate on the selected backend and logging schema before grant.
[Retained numerical and resource evidence](../computation/architecture_closure/prepi_assignment1/REPORT.md)

Stop the affected case on a violated hard gate, resource stop, lost chronology, unexpectedly
invalid plant domain, unexpected fallback, or missing scientific prerequisites. Retain prefix,
first failure, pending outcomes and resource/censoring status. No automatic retry. Primary and
Engineering Review approve exact timing exposures, limits for transition/stop quality and the
low-speed model before dispatch, and decide acceptance from the resulting evidence.
