# PHYSICS-REFINEMENT-V2 WORK handoff

Current status is in [corrective WORK](corrective/WORK.md): the admission correction
is implemented with focused regression evidence; independent review and explicit
replacement authorization remain pending. The report below is the preserved
initial88ddfe3 WORK delivery, not a claim that a replacement lap has run.

**WORK_COMPLETE_PENDING_REVIEW — candidate adoption blocked by the retained
full-lap validity stop.** This is a reviewable mathematical/implementation
candidate with bounded evidence, not a completed acceptance campaign or accepted
scientific freeze. Do not launch a replacement full-lap attempt, promote a
release, or start either computational follow-on track from this status.

Branch `codex/physics-refinement-v2`, parent SIM-READY-V1
`840df0c0d31173791c7f22ded70e2763ef8dcf34`, verified descendant of frozen
`48adbdf64d492592d15e23c917aca71fa58aa8a5`. GitHub remote is
`Maxrwan/MPC_Controller_v1_IronManStyle`. The containing delivery SHA is supplied
in the final handoff; source hashes in retained records bind precommit tests/runs.
Existing frozen branches, Workbench worktrees/configurations, Pi vendor/results,
Simulation originals and V1 exports are preserved. The preexisting `exports/`
tree appears untracked after switching from the Pi branch and is deliberately
excluded from staging.

## Deliverable disposition

| Requested deliverable | Actual disposition |
|---|---|
| Correct planar equations | Implemented and mechanically tested; complete rotation including front longitudinal-force contribution to lateral/yaw balances |
| Selected nonlinear tire | Reduced MF/circle hybrid implemented; C=1.3 explicitly synthetic, C1/1.3/1.6 force sensitivity retained; tanh/Fiala/linear alternatives compared, no measured fit claimed |
| NumPy and CasADi | Separate V2 transcriptions, derivative/RK4/AD checks pass; strict legacy/V2 admission prevents accidental nominal mixing |
| Experimental Workbench | Isolated V2 composition/worker, raw event/packet/state/control records, wheel/body force telemetry and report plots implemented. Existing GUI branch not migrated; precise preset/observer integration is in INTEGRATION.md |
| Offline reference | Quasi-steady enrichment, body/course/sideslip semantics, periodic interpolation, exact source/model/parameter cache identity and residual diagnostics implemented/tested. Short window passes; adoption withheld because matched full-lap comparison is blocked |
| Terminal formulation | Retain existing schedule with explicit limitations and theory audit. No extra constraint, new Riccati schedule or stability claim |
| SID-ready configuration | Versioned SI/provenance/range registry with independently configurable axle shape/stiffness; unknown physical coefficients remain unknown |
| Mathematical reference | FORMULATION.md consolidates equations, units, foundations, alternatives, assumptions, computation, domain, evidence and limits |
| Historical evidence | EVIDENCE_INDEX.md plus byte/revision-bound historical_sources.json, including unsuccessful and censored studies and actual submitted Pi timing |
| Focused validation/comparisons | Mathematical/implementation prerequisites, force-law/rotation ablations, DOP853 fidelity, offline defects and bounded latency windows retained. One failed full-lap startup retained; no completed lap comparison |
| Deferred modeling | DEFERRED_MODELS.md gives basis/limits/required measurements and resolution points |
| External Simulation | Pinned Gym source inspected and hashes match supplied November21 observations; exact model/input/actuator differences and minimum changes/tests specified. No live engine or external repository modified |
| Freeze proposal | Mathematical candidate offered for review only; freeze/adoption blocked pending startup-boundary disposition, remaining experiments and independent Verification |

## Mathematical selection and bounded evidence

The external `a_cmd=body tire force/m=dvx/dt-r*vy` contract is preserved exactly.
Allocation is explicitly defined for normal-load-proportional **net body x**;
wheel Fx differs after steering rotation. The selected hybrid admits an analytic
positive-capacity closure, avoiding a new online root solve. Quasi-static transfer
uses the actual body inertial ax, so no additional implicit load equation remains.

The original protocol/thresholds were written before experiments in
VALIDATION_PROTOCOL.md; the common-initial-state clarification is explicitly
labeled post-stop and no resumed matched case was run. The
separated rotation-only comparison uses the old tanh law with an offline inverse;
the candidate tire comparison uses the same state/command. Force slices retain
linear, Fiala pure, legacy tanh and C1/1.3/1.6 candidate curves. No unsupported
tire option is added to production. Steady-turn checks cover vx1/2/4/6m/s and
both signs of curvature. New physical parameters were not invented as measurements.

Thirty-two fixed-seed prediction-fidelity cases (vx1.1..5.5m/s, both force/steering
signs) preserve the original0.1s/four-substep RK4. Against tight DOP853,
maximum scaled error0.00254916 and RMS0.000861488 pass the inherited0.02/0.005
criteria. Equivalent-geometry NumPy/CasADi transition discrepancy is at most
8.88e-16 SI/channel. This does not cover every low-speed/domain corner.

Quasi-steady preprocessing of the unchanged conservative synthetic Grand Prix
line/body-speed reduces normalized full-channel defect RMS0.309029→0.0446856
(ratio0.144600,85.54% reduction). Pure geometric lateral derivative RMS0.659937m/s²
becomes0.0392560m/s²; longitudinal RMS0.358890→0.0286083m/s². Yaw acceleration
RMS remains about0.46549rad/s² and heading-rate defect grows to0.0308883rad/s.
The enriched reference is therefore **not exactly dynamically consistent**;
transition reconstruction remains a possible later correction if needed.
Dense nominal max tire utilization0.185830 and steering rate0.579067rad/s pass
its predeclared mathematical/feasibility gate. This justifies testing the simplest
method; it does not establish an advantage in sustained closed-loop racing.

Zero,60ms injected and measured complete-latency2s geometric windows passed with
no solver failure, fallback, tracker miss or force-domain violation. A separate
250ms injection at5Hz recorded4 skipped planner releases while100Hz tracking
continued; minimum observed reserve0.172s. Host timing is descriptive and actual
observed process thread counts were1; the empty threadpoolctl listing on this
Accelerate stack is not the evidence for SINGLE. Native API set/get, process
observations and CPU/wall records supply the witness. No Pi rate qualification.
The post-exit audit matches every completed preparation timestamp and200
application timestamps per short case using retained states, with no new physics
or forecasts. Measured5Hz max application staleness1.715ms corresponds to4.885mm
progress; the10Hz window includes7.490ms/22.347mm. Delayed preparation intervals
retain intervening physical states. See validation_record.json for all observations,
case summaries, timings and final raw hashes. environment_post_run.json records
Python/native/library identities after exit; no environment changes were made
during this assignment.

A separately named2s enriched window passes after its mathematical cache gate.
It is a smoke of the enriched pipeline, **not** a substitute for the failed lap
comparison. No percentage tracking/solver benefit is claimed from startup windows.
The10Hz measured2s case completed20 solves without planner/tracker misses,
with full preparation p9555.31ms and minimum reserve0.658438s. It is likewise
not a replacement lap or sustainable-rate qualification. The enriched window's
lateral RMS0.8980mm is worse than the geometric zero-delay0.7156mm, while speed
RMS improves0.06224→0.006057m/s. The initial dynamic states also come from each
provider's own nominal reference; these are **not** common-state quality trials.
Retain the unfavorable lateral result. Any resumed matched-lap comparison must
predeclare one common physical initial state and include seam/startup coverage.

## Retained full-lap stop — no retry

Case `lap_geometric_5hz` requested a90s budget/one full crossing from s_abs=0.
Its startup optimizer returned `Solve_Succeeded`,18 iterations, primal residual
1.44419e-11 and max slack9.09091e-11m. Its first optimized progress node was
**-5.447932501988259e-55m**. The controller's feasibility tolerances admit this
roundoff-sized bound violation, but `state_vector` strictly requires s_abs>=0;
`TrajectoryTracker.command` rejects the sampled nominal state before the first
physical control/state record. The scheduler reports
`model_or_control_validity_failure`, `s_abs must be nonnegative`, end_time=0.
There is one successful startup solve and packet, **zero physical coverage**.
This is an optimizer-output/admission inconsistency at the zero-progress
boundary, not evidence that a physical lap failed or that tire physics is wrong.

The raw packet, complete preparation event, failure record and log are retained.
No progress clamping, threshold relaxation, changed launch point, retuning or
replacement lap was performed. The protocol's model/control-validity stop blocks
that branch. Review must choose an explicit, tested contract for numerical
bound restoration versus strict rejection before a separately authorized repeat.
A potential correction must recheck the restored optimizer trajectory against
shooting/force/geometry/authority rules, not silently hide a violation.

Consequently the matched enriched lap, sustained10Hz comparison, and downstream
bounded disturbance/mismatch windows remain **NOT_RUN_NOT_PASS**. No enrichment
adoption claim, full-lap physical-feasibility conclusion, perturbation robustness
claim or complete freeze is possible. The independently completed short cases
are retained as their own evidence, never relabeled as laps.

## Tests and preservation

- `math-tests-01.log`:1 failed/79 passed; test harness used reserved CasADi name
  `jac`. Corrected the test name and kept the log. No physics equation changed
  to repair this test error.
- `math-tests-02.log`:80 passed,1 upstream CasADi/NumPy warning; new mechanics,
  legacy grip and NMPC checks. Finite differences remain inside command bounds.
- `reference-tests-01.log`:25 passed (reference plus original Planning tests).
- `reference-tests-02.log`:2 passed after stronger source/cache identity admission.
- `focused-final-01.log`:187 passed,1 upstream warning across V2 math/reference,
  legacy dynamics/grip/NMPC, tracker, latency and asynchronous chronology.
- `admission-final.log`:4 passed after transitive cache identity/guard admission.
- `admission-preview-final.log`:95 passed,1 upstream warning after preserving the
  literal historical preview arithmetic and adding its exact-arithmetic check.
- `friction-guard-final.log`:4 passed for mu0.4/1.0/1.4, independent axle shapes
  and conflicting measurement-guard ownership.
- Final scoped lint/format, link/source checks and selected remaining guard checks
  are recorded in validation_record.json / delivery_checks.json.

Counts overlap; they are separate commands, not summed into a fictitious total.
The complete tests/ integration/regression acceptance suite is intentionally
unexecuted at this WORK stage. Focused checks are not formal Verification.

Source evolution after early runs consists of explicit wrong-model rejection,
stronger cache/dependency binding, exact legacy preview arithmetic preservation
and worker tooling. Individual run source hashes identify the version actually
executed; early timing/behavior is not silently presented as testing the exact
final SHA. The delivery audit confirms that the latest10Hz short case snapshot
matches all104 final `src` files, and all regenerated reference caches contain
identical numerical grids/channels; their provenance/dependency binding differs. The two early reference caches and the expanded binding cache are
preserved; final cache regeneration uses the same numerical method. Only its
current identity-bound cache may be admitted by final code. Final Verification
must target the exact independently reviewed candidate and current configuration.

Raw evidence: `results/physics_refinement_v2/`, ignored and preserved. A bounded
retained evidence archive plus hashes/plots accompanies this work for review.
No adverse record is deleted. Current source/config/test hashes and artifact
inventory are recorded without circular self-hashing.

## Review decision and remaining obligations

Review the analytic allocation/combined-force assumption and configuration
contract; decide the zero-progress optimizer/admission correction and whether
the quasi-steady reference warrants the remaining matched experiments. Only then
review/authorize the corrected exact revision and remaining full-lap/recovery
program. Validate GUI preset integration, new SIM source admission/export,
external model/adapter and portable Pi packaging on their owning branches before
claiming them updated. Physical SID, live hardware/engine qualification,
full nonlinear/hybrid stability and real-time execution remain unresolved.
Do not start computational Track A or Track B before scientific acceptance.
