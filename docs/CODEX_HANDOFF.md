# Levine variable velocity reference

**VERIFIED_AWAITING_ACCEPTANCE** for offline reference and SDK compatibility.
The [reference SDK ZIP](../exports/levine_velocity_profile/APEX_Levine_Variable_Velocity_Reference.zip)
has SHA-256 `ad11ff691ae7ce56a66a9a00bb32f73f03dcaa9bd214611776b6a0ff5b133ae2`.
It preserves the effective footprint-restored Levine geometry and packages a
1.0355–6.0000 m/s speed reference with a 19.752 s nominal lap. The frozen
controller, prediction graph and bounds, and original SDK archive are
preserved. The SDK reference now supplies a variable speed and the frozen
preview derives its corresponding yaw rate. The native force target stays zero.

[Installation and rollback](../scripts/levine_velocity_profile/README.md)
use side-by-side SDK directories. The [engineering validation](../scripts/levine_velocity_profile/VALIDATION.md)
records the local no-slip CG steering limitation and the assumptions behind
the point-mass and SDK steering checks. Reproduce the ZIP with
`uv run python -m scripts.levine_velocity_profile.build /path/to/simulation-checkout /path/to/output.zip`
from Control. The Simulation checkout must contain commit
`a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14`. This build is developer tooling.
The Simulation team installs the supplied ZIP directly.

Engineering Review compared both archives and verified every preserved
geometry field, protected file, and runtime setting. Focused Verification
covered the exact extracted loader and native preview, periodic lookup,
manifest and CSV tamper rejection, coordinator patch applicability, a
byte-identical local rebuild, and rollback to the original 1 m/s loader.
The installer and optimizer-free SDK verification passed on Darwin ARM64
and in a Linux x86-64 container. All 24 focused tests passed, including
reproduction of the Task 007A fixture. No controller, Gym or hardware trial ran.

---

# Levine RK4×8 exploratory SDK delivery

**VERIFIED_AWAITING_ACCEPTANCE for synthetic integration.** The exact packaged
Levine exploratory SDK completed five simulated seconds on its first
authorized attempt. All 34 solves passed original admission. There were 32
exact activations and 471 native receipts. The run used 65.956 s all-in.
Projected accuracy and sensitivity warnings were retained. The independent
plant emitted no numerical warnings. Formal numerical qualification,
Gym/ROS, commanding Localization, obstacle avoidance and physical operation
remain open. The [delivery report](m1_simulation_sdk/LEVINE_EXPLORATORY_RESULT.md)
links the exact tested package, replacement instructions and retained evidence.

---

# Levine RK4×8 SDK compatibility result

**WORK_COMPLETE_PENDING_REVIEW for candidate and retained evidence. Gate A
failed.** The sole remaining five-second attempt contained at 1.051 s when
Plan 7's first out-of-neighborhood stage fell to 0.648252 m/s. All seven
optimizations converged under the original 100-iteration cap, and six plans
activated at exact stitches with 87 native receipts. Outer wall 15.944756 s.
Independent Engineering Review and exact optimizer-free readback passed.
[Candidate, guard and evidence](m1_simulation_sdk/LEVINE_RK8_RESULT.md).
No retry or corrected distribution. Original archive and frozen M1 are intact.

---

# M1 Simulation SDK Plan 5 diagnosis

**WORK_COMPLETE_PENDING_REVIEW.** [Plan 5 report and evidence](m1_simulation_sdk/PLAN5_DIAGNOSIS.md).
The SDK trace identifies the iteration-cap failure and timing. It lacks the exact
nominal anchor, predecessor seed and raw solver residuals. Coupled derivatives
show material 25 ms prediction amplification. The identical-input Plan 5 proxy
converged at 88 iterations with RK4×4 and 20 with RK4×8. The same coarse model
also exhausted the cap from a feasible cold precursor proxy. Three isolated NLP
workers used 5.607961 s aggregate wall. No closed loop or runtime changes.
Primary review is required for a distinct Levine RK4×8 compatibility candidate.
Keep RK4×4 primary and withhold the remaining closed-loop smoke.

---

# M1 Simulation SDK packaged · Levine Gate A blocked

**WORK_COMPLETE_PENDING_REVIEW for software delivery. Numerical acceptance
blocked.** [SDK verification and raw evidence](m1_simulation_sdk/VERIFICATION.md).
The separately identified Levine composition uses the authorized Gym vehicle and
the original Control wheel with 386 constraint rows, frozen warm starts, timing
and authority. Archive installation passed on native Darwin ARM64 and emulated
Linux AMD64. Focused tests and independent source/archive/event review passed.

The one authorized bounded execution attempted 1.000 s and contained at 0.753 s.
Plan 5 returned `Maximum_Iterations_Exceeded` with the original cap. Four exact
stitches and 57 genuine synthetic receipts reconcile. The second run remains
unused. No target Gym/ROS, commanded Localization or obstacle qualification.
Review the experimental archive and retained failure before any numerical work.

---

# M1 Simulation SDK source intake

**WORK_COMPLETE_PENDING_REVIEW.** [Source comparison, compatibility matrix and bounded
API proposal](m1_simulation_sdk/SOURCE_INTAKE.md). Simulation a888fb5 and Planning 4fc96a6
were inspected read-only. All 109 bundle hashes match. A valid Plan 14 committed with
a stitch 8.714290 ms after Plan 13's Integration source authority expired, with
641.714290 ms of nominal horizon left. A deadline argument under the recorded policy
would reject earlier. The frozen wheel's composition and observation identity are
asset-pinned, so Levine integration stops at the Primary decision for an additive
initialization-only binding. Local preview and obstacle authority remain later gates.
Zero numerical expenditure. No SDK archive or new controller release at this gate.

---

# M1 synthetic freeze · apex-control-m1-v1.0.1

[Authoritative release, installation, traces and limitations](m1_consolidation/recovery/README.md).
Source 40b54a438924457983d51fac1cb8b493097a7a78 aligns the first stitch with
predicted native motion. Independent review and focused Verification passed.
Installed nominal lap 31.271040 s, peak activation lateral error 0.055063 m.
Worker total 96.812562 s including the preserved failure below. The original
Pi payload is separately provisioned and native admission remains pending.
No physical, real-time or robustness qualification. Stop at the synthetic freeze.

# M1 finalization attempt

**M1_FINALIZATION_BLOCKED_SYNTHETIC_ACCEPTANCE.** The standalone candidate
from `bde2369bcb0a663eaa3a0d296c5ebecbe4706425` passed clean install and
package checks. All 14 current M1 Control regressions and Ruff passed.
Independent Engineering Review confirmed the completed package checks and
the failed nominal acceptance. Read-only Verification reconciled the raw
journal, preserved worker prefix and identities, validated all 467 frozen
bindings, and confirmed both original protected tags.

The sole installed-controller attempt stopped at 4.390 s and 22.190162 m
after plan 29 exceeded the 0.15 m lateral activation limit with 0.198539 m.
The worker consumed 18.392767 of 300 s. All earlier activations passed.
No replacement, scientific modification, automatic compilation, new target
campaign, or M1 tag. The verified Pi receipt identifies the payload, which
is unavailable locally. Its retrieval and actual consolidated native
admission remain separate.

[Candidate package, outcome and reproduction scope](m1_consolidation/release/RESULT.md)
· [Installation and read-only Pi payload retrieval](m1_consolidation/release/INSTALL.md).
Stop at the failed acceptance gate. M1 remains unfrozen.

# M1-C2 consolidated controller

**VERIFIED_AWAITING_ACCEPTANCE** for implementation and software scope.
Independent Engineering Review passed on
`2a5251e6853130a14f94dc237849423852752277`, with 14 focused tests, Ruff and
frozen identity checks. Focused Verification on that exact clean WORK commit
passed **69 tests** across M1 Control, optimizer admission, trajectory tracker,
Preview stress/recovery and time-aware increments. Its M1 tests cover retained
startup and recurring request/bound/packet/gain correspondence, raw and restored
admission, asynchronous wakeup, chronology and lease handling, lightweight
eligibility, exact-native transport and disabled SIRL. Retained output supplies
the test backend in the historical parity check. It invokes no optimizer solve.

Ruff and Git whitespace checks passed. All 467 frozen SHA-256 bindings, four
G2G10 assets, both annotated tag objects, shared launch profile digest and 21
byte-identical optional SIRL modules matched. The optional lifecycle source
adds disabled initialization, checkpoint gating and exact nominal return.
The Verification delivery changes this handoff only.

See the [implementation map](m1_consolidation/IMPLEMENTATION.md) for the
public entry points, source correspondence, runtime protections, and C3 plan.
The exact Pi payload and actual ROS/Embedded qualification remain for later
integration. No controller campaign, native build, target dispatch, learning
activation, tuning or M1 freeze occurred. Stop for Primary implementation
acceptance before packaging.

# M1-C1 final controller specification

Primary selects ASAP Preview for scoped synthetic Milestone 1 consolidation and
accepts the CR-NIQ evidence with its original CONSEQUENTIAL_ROBUSTNESS_DEFICIT
disposition. [Authoritative decision and documents](m1_consolidation/README.md).
The Pi return separately demonstrates a measured-delay synthetic lap and an idle
recorded-state replay with missed tracker/application timing. A-JIT had no
supported calibration crossing in the characterized range. See the decision
for the retained adverse comparisons, source/archive bindings and applicability.

Work is documentation and read-only reconciliation at the exact CR-NIQ base.
M1-C2 implementation is gated on Primary specification acceptance. No numerical
trial, controller execution, compilation, hardware dispatch or frozen source change
was performed. The approved Workbench break follows the final M1 freeze.

Independent Engineering Review passed on the five specification files and the
DECISIONS entry, after checking equations, source applicability, configured values,
chronology, authority and port boundaries. The reviewed Git blob IDs in
BLUEPRINT, CONTROLLER, INTERFACES, README, REGISTER and DECISIONS order are
`4ccf727940b6f2515774c667c40935f71f0f3f8f`,
`b52491cbea399bdd806c752cf53aeb1cee7453d2`,
`b9ed060222728f429bc4188e9bfadbd123ffa9cb`,
`55dcf42e4376a6e797a666368ef54b694e60f201`,
`e9f50718bc24d411f613bd143e6ba40537c50c60` and
`b5e62aad316e228e7fa8c2ab4437b0baa9ab9d0b`.

**VERIFIED_AWAITING_ACCEPTANCE** for M1-C1 documentary scope. Focused
Verification resolved all pinned objects, checked 55 specification links,
verified all 467 frozen bindings, four G2G10 assets and both annotated tags,
and checked the outer hashes and 222 CR-NIQ and 96 Pi indexed archive members.
Staged scope and Git whitespace were checked separately. The verification
covered documentary correspondence and preservation, with no numerical reruns.

# CR-NIQ comparative qualification

**VERIFIED_AWAITING_ACCEPTANCE** on ecde84cfaa763648e308ebe429c236396e75c0b8.
Independent Engineering Review passed after correcting retained summary readback.
**CONSEQUENTIAL_ROBUSTNESS_DEFICIT**. Keep A-JIT primary pending Pi evidence.
[Report and figures](computation/cr_niq/REPORT.md) · [Verification, costs and archive](computation/cr_niq/EVIDENCE.md).
Eight matched pairs, 13 new workers, 362.296 of 600 worker seconds. Nominal
targets met. Recovery, clearance and local lateral tracking exceeded prospective
allowances. No hard stop, tuning, compilation, Pi dispatch or adoption.
Stop for Primary acceptance.

# ASAP Preview stress qualification

**VERIFIED_AWAITING_ACCEPTANCE** at `3f66278`. Primary accepted the preceding
tracking recovery. Irregular and early screens passed. The late case correctly
terminated with .667 s authority. Recommend comparative characterization alongside
primary A-JIT pending review. No target work. [Theory and evidence](computation/architecture_closure/preview_stress/REPORT.md)
Cumulative worker use is 2517.924219 s including both instrumentation partials.

# ASAP committed steering preview

**VERIFIED_AWAITING_ACCEPTANCE** for the experimental candidate at
`9e51ad7b333b5ac53795ff4451288aaabb4567e1`. Independent Engineering Review passed.
Four screens failed the yaw-rate gate. Preview passed its screen and both laps,
with a 31.084 s nominal lap and .800 s recovery. The existing Mac A-JIT artifact
was reused. All 72 focused checks passed. Cumulative worker usage is 2405.702313 s.
Recommend characterization alongside primary A-JIT after Primary review.
No target work or adoption. [Evidence and timing limits](computation/architecture_closure/tracking_recovery/REPORT.md)

# ASAP-S negative evidence verified

**VERIFIED_AWAITING_ACCEPTANCE** at `e1bcd1287b64c14086e648881674abab5bc76a6d`.
Independent review passed and the readback reproduced all three scientific
stops from archived journals. [Verification](computation/architecture_closure/asap_s/VERIFICATION.md)

# ASAP-S steering-aware asynchronous MPC

**WORK_COMPLETE_PENDING_REVIEW.** Both steering-aware variants reached the
same 4.575 s corner-exit stitch and failed the existing yaw-rate handoff gate
at +1.489 rad/s for S1 and +1.428 rad/s for S2. The matched control stopped
earlier on heading. The variants reduced the early steering gap but still
exhibited the rate-limited yaw reversal. No lap or disturbance was dispatched.
Keep A-JIT as primary and exclude ASAP-S from the next Pi campaign.

All 95 optimizer requests used the same sealed A-JIT artifact on Darwin ARM64
with 386 constraints and numerical steering bound changes. The source gate
checked all 467 frozen bindings. The 69 focused WORK checks passed on
`1f64a414ca91ebd1d6fe9168b52cd480d60930f8`. The 85.884 s worker charge includes
two pre-solve loader stops. Independent Engineering Review and subsequent
formal Verification are pending. [Report](computation/architecture_closure/asap_s/REPORT.md)
· [Evidence](computation/architecture_closure/asap_s/EVIDENCE.json)

# Comparative Pi qualification package

**VERIFIED_AWAITING_ACCEPTANCE.** Assignment 2 delivers a checksummed offline
Pi 5 package for both locally eligible architectures. A clean extraction passed
599 checksums, 467 scientific bindings, and 13 focused optimizer-free tests.
The temporary-only campaign is pinned to
`7a42a93b77c607cc3c2d0c38bfd6c677e313d3d8`. Primary's execution grant and
verified current departmental workload signatures are pending.

[Report](computation/architecture_closure/prepi_assignment2/REPORT.md) ·
[Final plan](computation/architecture_closure/prepi_assignment2/TARGET_PLAN.json) ·
[Authorization request](computation/architecture_closure/prepi_assignment2/AUTHORIZATION_REQUEST.json)

# Final pre-Pi technical preparation

**VERIFIED_AWAITING_ACCEPTANCE.** One monitored strict O1 reserve build,
two fresh-process native parity checks, and one equivalent synthetic
disturbance case passed. The native reserve lap finished in 31.091 s
and entered the qualifying recovery dwell 1.205 s after injection.
Both architectures are locally eligible for the prepared target comparison.
Assignment 2 requires Primary acceptance, the final distribution and exact
target authorization. Present evidence covers the MacBook and simulation.

Scientific executable `0aba1d637484ab7c46f4316aa05a513bec7c35d2`.
Reviewed comparative runner `afff001ec8f935ba7e54589165dde70ea63f4480`.
[Report](computation/architecture_closure/prepi_assignment1/REPORT.md) ·
[Retained evidence](computation/architecture_closure/prepi_assignment1/EVIDENCE.json) ·
[Target readiness](computation/architecture_closure/prepi_assignment1/TARGET_READINESS.md)

# Continuous ASAP-R time-aware steering research

**VERIFIED_AWAITING_ACCEPTANCE.** The time-aware variant passed its eight-second
screen and completed one nominal lap in 31.090 s with 205 accepted recurring
activations. Timing varied causally and no logical handoff was rejected.
Rate saturation persisted near the prior failure sites and measured symbolic
preparation exceeded its synthetic lead for some releases. The result remains
local research. A-JIT and its separate Pi qualification retain their prior path.

Executable `0aba1d637484ab7c46f4316aa05a513bec7c35d2`.
[Report and verification](computation/architecture_closure/asap_followup/steering_time/REPORT.md) ·
[Prospective timing](computation/architecture_closure/asap_followup/steering_time/METHOD.md)

# Bounded ASAP root-cause follow-up

**VERIFIED_AWAITING_ACCEPTANCE.** Retained physics and actuator traces explain
the original ASAP-JIT failure as a steering-rate-limited yaw response. No
corrective change was justified. The unchanged symbolic ASAP-R formulation
passed its two optimizer checks and reached the original failure region, then
rejected a handoff at 25.090 m with +1.078 rad/s yaw error. No full lap,
disturbance run or native build qualified for dispatch.

Follow-up executable `732c6c2a5a01251c1725e0924d1cffaa5e840b6c`.
The accepted A-JIT Pi executable `7c46ecf4715eaeb6f2306b6c913a005ede699e1a`
keeps its separate authorization/readiness path. See the
[report](computation/architecture_closure/asap_followup/REPORT.md) and
[Verification](computation/architecture_closure/asap_followup/VERIFICATION.md).

# Computational architecture closure recovery

**VERIFIED_AWAITING_ACCEPTANCE** within the authorized local scope. A-JIT
completed nominal and disturbed laps and is the only eligible candidate for the
prepared Raspberry Pi qualification. ASAP-JIT stopped on the unchanged yaw-rate
handoff limit. ASAP-R-JIT remains unavailable after its authorized 870 s
compiler watchdog. The two unrestricted cases reused the accepted shared
persistent artifact, and all 467 frozen scientific bindings passed.

Local racing revision `3679d48c5d72b699e9182c62cd8a960ea74adf15`.
Target package executable `7c46ecf4715eaeb6f2306b6c913a005ede699e1a`.
The reviewed delivery retains all attempted outcomes. Primary acceptance and
separate target grants are the next gates.
[Results](computation/architecture_closure/REPORT.md) ·
[Verification](computation/architecture_closure/VERIFICATION.md) ·
[Pi runbook](computation/architecture_closure/PI_RUNBOOK.md) ·
[Consolidation dependencies](computation/architecture_closure/CONSOLIDATION.md)

# Computational architecture closure prerequisite

**BLOCKED_STOP_FOR_PRIMARY.** The shared unrestricted IPOPT artifact loaded
without a compiler in two fresh local processes and passed retained oracle,
admission and gain checks. The ASAP-R build consumed its one-use attempt
and stopped during compilation at the 300 s worker ceiling. No closed-loop
or target qualification ran. See [the review and retained records](computation/architecture_closure/REVIEW.md) for the exact disposition.

# A1-CT sustained racing and control-theory validation

**VERIFIED_AWAITING_ACCEPTANCE.** [Report](computation/a1_ct/REPORT.md) and
[Verification](computation/a1_ct/VERIFICATION.md) bind all ten original attempts.
Six nominal cases completed. C and C-JIT stopped at 10 Hz on the unchanged
predicted-slack gate. At 5 Hz, their matched trajectories agreed but missed the
adoption screening criteria against A. In the matched A/C-JIT 5 Hz disturbance,
A recovered within the prescribed window and C-JIT did not. The local results,
full archive and previous negative evidence remain available for Primary's
architecture and operating-frequency decision after the separate Pi study.

# A1-JIT — VERIFIED_AWAITING_ACCEPTANCE

Primary accepted A1-EXT at `b83f07f39387411b75041cf2af41d5a78b1750f0` and
authorized the final JIT recovery. One O2 compilation succeeded. Local parity
passed on all 18 pairs from three retained G2G10 contexts. The original
postprocessing failure is retained alongside the readback of the same 36
preparations. The optional Pi stage has its own native build authorization and
reuses one compiled backend for timing after the accepted A/B/C run.

Independent review and focused Verification passed at candidate
`0de41d9d043db8428cb222f4d948afd14483f1e1`. All 467 scientific bindings match.
Stop for Primary acceptance and separate target authorization.
[Recovery report](computation/a1_ext/jit_recovery/REPORT.md) ·
[Verification record](computation/a1_ext/jit_recovery/verification_record.json) ·
[Pi handoff](computation/a1_ext/jit_recovery/PI_EXECUTION.md)

---

# A1-EXT — historical Verification delivery

Independent Engineering Review and scoped Verification passed for the original
A1-EXT results and the corrected A/B/C Pi benchmark. The reviewed candidate is
`83e7c0ce86877416d39e862fe196c07353451f8c`. The retained 40-pass source seal,
all 467 scientific bindings, the original 12-segment archive and the final
benchmark evidence were checked. C-JIT remains deferred after the bounded
compiler timeout before any solve. The selected benchmark is A/B/C.

The [Verification report](computation/a1_ext/final_readiness/verification/REPORT.md)
binds the independent dispositions, retained evidence and final Pi instructions.
Stop for Primary acceptance and separate target authorization. The Pi benchmark
has not been executed and no configuration is adopted.

---

# A1-EXT — original WORK delivery

Primary accepted A1-Pi implementation 5211673 and Verification ddba668 within the
experimental scope. Bounded A1-EXT WORK is complete: one shared E/F/G soft
continuity objective on C, the recorder exception correction, 54 focused passes
and 22 affected recovery passes (34 unchanged passes reused). All twelve matched
short cases completed: 84 admitted solves and 60 accepted recurring handoffs.
No continuity setting met the prospective 20% benefit threshold; retain A/B/C
in the consolidated Pi manifest, with no heldout or retuning.

Numerical source 6250098 remains immutable. The retained-analysis timeout is
preserved; source e26dbc3 loads the same reference once, recovers analysis without
reruns and tightens the future Pi mode gate. All 467 science and 8 A1 bindings,
operational defaults and historical evidence are unchanged; only the authorized
recorder delta changes the historical 29-file Pi set. See the
[report](computation/a1_ext/REPORT.md),
[review handoff](computation/a1_ext/REVIEW_HANDOFF.md),
[source/evidence receipt](computation/a1_ext/work_record.json) and
[Pi instructions](computation/a1_ext/PI_EXECUTION.md).

Stop for independent Engineering Review. Formal Verification, Pi execution,
adoption, duplicate D, full ASAP-MPC and physical operation remain unperformed.

The sections below preserve historical dispositions as issued.

---

# A1-Pi — VERIFIED_AWAITING_ACCEPTANCE

Independent Engineering Review PASS and focused formal Verification cover exact
candidate `5211673cf2d1533bcef0c6ff1f3d56e7b14e2ea3`; retained smoke source is
`d5b0992597ce6b1444c7b86c298270a89119c1fd`. See the
[Verification report](computation/a1_pi/verification/REPORT.md),
[independent review](computation/a1_pi/engineering_review/REVIEW.md) and
[bound record](computation/a1_pi/verification/verification_record.json).
All 467 scientific,29 Pi source/fixture and8 original A1 bindings remain unchanged.
The independent current30 optimizer-free passes and4 applicable retained chronology
cases were reused; no successful smoke, solver, plant or Pi campaign was rerun.

One nonblocking recorder limitation remains: raised backend RuntimeError paths
omit the serialized request, while preserving elapsed/error. Returned smoke answers
are unaffected; the report specifies the minimal future correction without source
changes here. The raw supervisor fields and actual nested smoke disposition are
explicitly reconciled. Original failures and packet-to-suffix mappings remain.

[ASAP-MPC assessment](computation/a1_pi/asap_assessment/ASSESSMENT.md): previous
nominal-only Candidate B already supplies D's future nominal initial state for the
same intended target. Reuse its implementation/results; input, target timing,
merge and release semantics differ from the full paper scheme. Current Pi B is
previous error-corrected C. No D or A1-EXT work was implemented.

Stop for Primary acceptance. No Pi run, broader comparison, regularization,
operational adoption or new source change is authorized by this disposition.

---

# A1-Pi — WORK_COMPLETE_PENDING_REVIEW

Primary authorizes Pi benchmark preparation, an isolated prediction-free handoff
and focused checks on the existing A1 branch. A uses the production predictor;
B explicitly selects previous experimental C with its outstanding adoption
failures; new C uses current solve-start state and a progress-aligned suffix.
The [A1-Pi guide](computation/a1_pi/README.md) documents exact semantics, setup,
retained fixtures and limits. The broader nine-segment comparison remains
disabled pending Primary acceptance. No Pi experiment, production adoption,
scientific source change or previous-campaign repeat is authorized/performed here.

Focused initial62 checks passed; new/affected7 and final preparation3 rechecks,
startup-directory and solve-driver checks passed with overlapping selections.
Host launcher readiness passed without solver calls. The actual single 0.65 s C
smoke passed at `d5b0992597ce6b1444c7b86c298270a89119c1fd`: two accepted handoffs,
about60 ms clipped each, about740 ms retained; no rejection/fallback/deadline miss.
The failed pre-execution directory setup, test-fixture failure and partial report
remain preserved. No scientific outcome was retried. All 467 bindings and previous
A1 evidence remain unchanged. See [review handoff](computation/a1_pi/REVIEW_HANDOFF.md),
[WORK record](computation/a1_pi/WORK_RECORD.json) and [evidence](computation/a1_pi/evidence/manifest.json).
Stop for Primary Engineering Review; this new A1-Pi delivery is not yet independently
reviewed or formally verified. Actual Pi timing, broad comparison and adoption remain deferred.

---

# A1 — VERIFIED_AWAITING_ACCEPTANCE

Independent Engineering Review PASS binds result revision
`04c8fb60ea94af939bf98391f3099854a3f512b5`; focused formal Verification is complete.
Exact executed code is `8c293fc793a0c215f41a8b8147a8fa22a2bf9d24`, dispatch
metadata `7736b79888aa28f05ad3461b31a9f252829280bb`. See the
[Verification report](computation/a1/campaign_20261208/verification/REPORT.md),
[record](computation/a1/campaign_20261208/verification/verification_record.json)
and [independent review](computation/a1/campaign_20261208/independent_review/REVIEW.md).

Six cases ran once: five completed two crossings; G2G10-B stopped at 4.555 s when
heading continuity error -0.2007293781 rad exceeded 0.20 rad. One paired pass
produced 9249 forecasts. All original/admitted optimizer outputs and partial/failure
evidence remain. Neither B nor C qualifies under the complete prospective policy.
The [producer report](computation/a1/campaign_20261208/results/REPORT.md) and
[original manifest](computation/a1/campaign_20261208/results/manifest.json) retain
their original stage labels and are superseded by this Verification disposition.

All 467 accepted scientific bindings, original af86589 protocol/candidates,
Physics V2 acceptance, historical V1 and independent SIM_READY_V2 work remain
unchanged. Applicable scoped software checks and the independent full data audit
were reused; no case, forecast or pytest run was repeated. Charged shared
analysis/export 673.210/1200 s, total 1717.718/5700 s; conservative output upper
2,609,049,054/3,221,225,472 bytes includes all shared historical Git objects.
No unresolved blocker, operational/default or hardware action. Stop for Primary
acceptance; no predictor adoption, promotion, merge or further experiment.

---

# A1 independent readiness PASS — bounded campaign authorized

Fresh-context independent PASS binds exact executable
8c293fc793a0c215f41a8b8147a8fa22a2bf9d24, all8 campaign source hashes and exact
environment versions. All 467 accepted scientific bindings and original af86589
candidates/protocol/proposal remain unchanged. Original stopped findings and
all focused checks are preserved. See [readiness review](computation/a1/campaign_20261208/readiness/REVIEW.md).
Primary conditional execution authorization is now usable, subject to fresh
preflight/guards. Six fixed one-shot cases, complete evidence review and focused
formal Verification remain. No production predictor adoption is authorized.

---

# A1 readiness correction — targeted re-review pending

Initial independent readiness found seven blockers at0d922b6; all original findings
are preserved. Bounded corrections address raw/admitted evidence, positive/hard
gates, complete/partial populations, costs, shared budgets, actual provenance and
point-specific continuation. Original af86589 protocol/candidates and all467
scientific bindings remain unchanged. No genuine numerical case has run.
See [corrections](computation/a1/campaign_20261208/CORRECTIONS.md) and retained
focused source/environment checks. Numerical gate remains closed pending PASS.

---

# A1 campaign implementation — independent readiness pending

Primary authorizes the fixed six-case campaign conditionally on fresh-context
readiness PASS. New isolated dispatcher, instrumentation and analysis preserve
all467 V2 scientific bindings and the original af86589 candidates/protocol.
49 focused non-driving checks passed. No genuine A1 dispatch yet.
See [readiness handoff](computation/a1/campaign_20261208/REVIEW_HANDOFF.md).
Numerical outputs, decisions, independent evidence review and focused formal
Verification remain to be performed under the bounded authorization.

---

# Computational A1 — A1_WORK_READY_FOR_NUMERICAL_AUTHORIZATION

Isolated `codex/lightweight-handoff-prediction` inherits the accepted V2 executable
`2d8697ed5ccb0decc8ec02979328808ae48e1c74` through separate acceptance checkpoint
`b8d3324fd0135022ab5cc4ea2ad8aba5432061b0` and annotated `physics-refinement-v2`
tag. No accepted scientific source/configuration/test binding changed (467/467).
No SIM_READY_V2/Gym merge or operational default change occurred.

[A1 WORK handoff](computation/a1/README.md) describes unchanged nonlinear A,
V2-compatible nominal B and six-error corrected C, separate causal preceding-input
preview, immutable release snapshots and explicit experimental injection only.
Focused non-driving checks:30 passed; Ruff/format, source/evidence preservation
and documentation checks are recorded in [validation](computation/a1/validation.json).
One sandbox-blocked preflight and its successful fresh replacement are retained;
no genuine A1 numerical trial, solver benchmark or physical experiment ran.

[Proposed six-case protocol](computation/a1/PROTOCOL.md): A/B/C at conservative
exact enriched5Hz and gamma-2 geometric10Hz; two crossings,150/80 s physical ceilings;
900/600 s per-case wall,3 GiB output cap,8 GiB dispatch reservation. These are
proposals, not inherited resource authorization. Adoption criteria, zero/missing
rules, complete populations, original fourth-step prediction RMS and stops are
predeclared. Execution remains closed until Primary approves the pinned revision,
cases, durations, resources and criteria. No production choice is made. Stop here.

---

# PHYSICS-REFINEMENT-V2 — Primary accepted scoped synthetic baseline

Primary accepts verified scientific source **2d8697ed5ccb0decc8ec02979328808ae48e1c74**,
reviewed6014c1b and verified3ded3ee. The separate
[acceptance/freeze record](physics_refinement_v2/acceptance_20261207/README.md)
binds the exact source, registry, selected operating points and complete evidence.
The annotated physics-refinement-v2 acceptance tag leaves performance-synthetic-v1
and48adbdf immutable. All 467 bound scientific files and runtime defaults are unchanged.

Conservative exact enriched5Hz and representative geometric gamma-2 10Hz remain
selected; gamma-2 geometric5Hz remains a feasible alternative with quality loss.
P4 remains blocked/not run and adoption inconclusive. No CACHE/P4 or physics rerun.
No physical SID, real-time/Pi, swept-body, stability or deployment qualification.

Primary now authorizes isolated A1 implementation, applicable non-driving checks and
a bounded comparison proposal, stopping at A1_WORK_READY_FOR_NUMERICAL_AUTHORIZATION.
No new genuine closed-loop campaign, production predictor selection, operational
default change or SIM_READY_V2/Gym merge is authorized. A1 will bind this acceptance
without changing the accepted scientific implementation.

---

# Historical Verification handoff — VERIFIED_AWAITING_ACCEPTANCE

Complete independent Engineering Review PASS covers corrected delivery
`6014c1b147c2b318fa23445df9d9bb49be8d775f`. Separately authorized scoped formal
Verification PASS covers exact scientific source
**`2d8697ed5ccb0decc8ec02979328808ae48e1c74`** and all467 bound source/config/test
members. No scientific source changed; no new numerical experiment or pytest run.
Historical source48adbdf, failed G5/export recovery, failed CACHE/P4 prerequisite,
ER-01 and all complete raw archives remain preserved.

[Independent review](physics_refinement_v2/final_review_20261206/continued_independent/REVIEW.md),
[formal Verification and applicability](physics_refinement_v2/verification_20261206/REPORT.md),
[exact source/configuration](physics_refinement_v2/verification_20261206/RELEASE_IDENTITY.json),
[final evidence manifest](physics_refinement_v2/verification_20261206/EVIDENCE_MANIFEST.json).
Retain conservative exact enriched5Hz and representative geometric gamma-2 10Hz;
gamma-2 geometric5Hz remains a feasible lower-compute alternative with quality loss.
P3 correctly has six urgent releases: two immediate and four deferred. P4 remains
blocked/not run and adoption inconclusive. No adaptive selection or operational
default change is introduced.

The proposed exact scientific base for later A1 is2d8697ed5ccb0decc8ec02979328808ae48e1c74,
with these bound operating points and Verification evidence, after Primary acceptance
and separate A1 authorization. No freeze, promotion, historical-release merge or A1
implementation occurred. No physical SID, Pi/WCET, full-domain robustness, swept-body
safety, recursive feasibility/stability or external/hardware integration claim.
Stop at **VERIFIED_AWAITING_ACCEPTANCE** for Primary's final acceptance decision.

---

# Historical correction — ER-01 corrected; final review continuing

Primary accepted ER-01 and authorized immediate narrative correction and continued
independent review. P3 has **six urgent releases: two immediate and four deferred**
after busy triggers. RESULTS, FORMULATION and the producer handoff narrative below
now agree with the retained raw records and analysis.json. Original reviewed
delivery48897b2, stopped-review delivery6982633 and the independent finding remain
preserved. No scientific source, raw history, analysis or numerical evidence changed.

The remaining independent Engineering Review resumes against the exact correction
commit. Minor reporting discrepancies may be corrected and independently reconciled
within this assignment; consequential science/implementation/provenance/evidence
blockers still stop progress. Formal Verification remains gated on a complete
independent review PASS, then proceeds under existing conditional authorization.
No numerical experiment, freeze, promotion or A1 implementation is authorized.

---

# Historical stopped final review — CHANGES_REQUIRED at6982633

Fresh-context independent review of delivery48897b200e7218253b6cdd30527b9bcc4751844b
and scientific source2d8697ed5ccb0decc8ec02979328808ae48e1c74 stopped at ER-01.
The P3 narrative understates urgent releases: **six actual releases**, comprising
**two immediate and four deferred** after busy triggers; original raw data and
analysis.json retain six correctly. The count is misstated in original RESULTS:203,
FORMULATION:41 and this handoff at line15 of the reviewed48897b2 revision.

[Independent finding and exact identities](physics_refinement_v2/final_review_20261206/README.md).
Minimum correction is consistent narrative reporting, preserving all source,
metrics, raw histories and exits. No numerical rerun or generator redesign is needed.
The remainder of independent review is explicitly incomplete; 467 identity checks
and P3 reconciliation do not constitute full review PASS. Primary requires stopping
on a genuine blocker. Formal Verification therefore **did not start** and its
conditional gate remains closed. No freeze, promotion, A1 or deployment occurred.
Stop at **CHANGES_REQUIRED**. Candidate source/scientific reports remain unchanged;
this delivery retains the independent review and updates handoff status only.

---

Historical producer handoff below retains the earlier work history with ER-01's
release-count narrative corrected. Original bytes remain pinned at48897b2.

# PHYSICS-REFINEMENT-V2 — representative validation and closure proposal

**WORK_COMPLETE_PENDING_REVIEW.** Fresh independent conservative PASS covers exact
c19d98c; no conservative rerun. Gamma-2 source readiness independently passed
1bf5e1a after the retained initial cache-observer finding was corrected. One CACHE
attempt at5736dfc stopped at an inadmissible acceleration trial near s0.599858m;
original exit2 and censored locations remain. Independent actual-cache PASS
accepted that optional failure and gated the original P1/P2/P3 sequence; P4 remains
NOT_RUN_INFEASIBLE with no retry or substituted reference.

P1/P2/P3 ran once each at **2d8697ed5ccb0decc8ec02979328808ae48e1c74** and passed
two laps, all scientific gates, reconciliation and original worker exit0. Recommend
the corrected V2 formulation; prefer gamma-2 geometric10Hz for quality, retaining
the exact conservative enriched5Hz scope. Gamma-2 5Hz passes hard gates and halves
preparations, but worsens lateral/prediction RMS20.0468%/35.9734%, with six urgent
releases (two immediate, four deferred) and one skipped planner opportunity.
No universal5Hz selection is forced.

[Results/evidence](physics_refinement_v2/gamma2_20261205/RESULTS.md),
[exact proposed source/configuration](physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json),
[remaining formal Verification](physics_refinement_v2/gamma2_20261205/VERIFICATION_PLAN.md).
The approved resource-only ceiling1GiB retained all evidence; journal512MiB, free
floor1GiB and wall limits remain. All 467 execution source bindings,17 protected
members, six legacy anchors and three historical archives are unchanged.
No operational default change, formal Verification, scientific freeze, A1, tuning,
hardware or GUI/external deployment is authorized or performed. Stop for review.

---

# Historical preparation — representative racing readiness

Primary authorizes conditional gamma-2 P1/P2/P3 and P4 after independent conservative
confirmation and targeted readiness. Fresh conservative PASS confirms exact c19d98c,
all five cases and the reported adoption/coverage calculations, with original G5
failure and prior limitations preserved. No conservative experiment was repeated.

[Gamma-2 prepared contract and evidence](physics_refinement_v2/gamma2_20261205/WORK.md).
Primary separately approved aggregate output ceiling 1 GiB for this assignment only;
journal cap512 MiB, free floor1 GiB and wall limits remain. The common Planning-derived
s_abs=0 state, exact Performance V1 source, SID V2 parameters, old admission wrapper,
timing/quality/completion and whole-run plus individual-lap metrics are bound.
Focused checks pass, including optimizer-free actual construction of P1/P2/P3.
The initial readiness candidate 45dbee had an independently reproduced cache evidence
blocker; its finding is retained. A targeted phase/location and true coverage observer
corrects it without changing numerical methods; all 11 affected checks pass. The
successor remains pending independent readiness PASS.
Independent readiness PASS on 1bf5e1aa797ddc172fba506b833cdeef611ae51a now
permitted the single CACHE attempt. It stopped at s0.599858m on an inadmissible
acceleration trial; original exit2 and censoring remain. Independent actual-cache
PASS on 5736dfc permits original sequential P1/P2/P3; P4 is NOT_RUN_INFEASIBLE.
No moving case has begun. The consumed failed cache will not be retried. No math, solver, predictor, horizon,
controller tuning, hardware or deployment change is authorized.

---

# PHYSICS-REFINEMENT-V2 — recovered and completed conservative program

**WORK_COMPLETE_PENDING_REVIEW.** Minimal correction independently accepted at
`a21a32541b6cbbe3be6e3cfc4fcac486755b568a`; E5/G10/D5/M5 executed once each at
`35437a4203d73251535816253bbb42fb04e8c75c`. All case-specific scientific/evidence
gates passed. G5 was not rerun: its recovered assessment has independent PASS,
while original executable 223c32e / worker exit 1/export failure remain preserved.

Recommend the exact enriched cache for the validated conservative scope:
lateral tracking RMS improves 62.2248%, selected original fourth-step prediction
RMS improves 14.3774%, iterations worsen 1.5483% (within 10%). Complete native lap
coverage is comparable; no favorable subset. G10 gives modest 2.8735%/5.0289%
tracking/prediction improvement over geometric G5 with nearly twice the preparations.
D5/M5 complete 6 s; bounded disturbance decays and continuous mismatch stays feasible.
No new settling-time criterion or zero-recovery claim was invented.

[Complete results and limits](physics_refinement_v2/recovery_20261205/RESULTS.md),
[independent recovery PASS](physics_refinement_v2/recovery_20261205/independent/REVIEW.md),
[new complete evidence](physics_refinement_v2/recovery_20261205/continuation_evidence.tar.gz),
[source/member identities](physics_refinement_v2/recovery_20261205/validation_record.json).
All original failed/historical evidence is preserved; procedural test overlap and
host computation overruns are explicit. No physical-model/solver/predictor/default
change, reference regeneration, G5 retry, hardware or GUI deployment occurred.

Recommend separate bounded P1/P2/P3 gamma2 authorization; conditional P4 now qualifies
for consideration but requires its own gamma2 offline feasibility. None executed.
Stop for Engineering Review/Primary acceptance; no scientific freeze, full formal
Verification or Computational Track A1 is granted by this WORK delivery.

---

# PHYSICS-REFINEMENT-V2 — independently accepted recovery, continuation activation record

Fresh independent PASS accepts exact correction
`a21a32541b6cbbe3be6e3cfc4fcac486755b568a` and the offline G5 assessment.
Original G5 worker exit 1 and full failed evidence remain preserved; G5 cannot rerun.
Only the exact recovered G5 predecessor is excepted. Other failed workers still block.

[Recovery, independent audit and activation](physics_refinement_v2/recovery_20261205/WORK.md).
Remaining E5→G10→D5→M5 identities are fresh, bound to 475 source/authority members,
the original cache and scientific contract. Six affected tests passed after current
live workload clearance. No remaining case has run at this activation commit.
Next: bounded serial cases with mandatory preflight, then scientific reporting and
WORK_COMPLETE_PENDING_REVIEW. No G5 retry, gamma-2, solver/physics change or Track A1.

---

# PHYSICS-REFINEMENT-V2 — offline export recovery (initial targeted review record)

Primary authorizes the owned-array export correction, offline G5 recovery, mandatory
preflight correction and conditional E5/G10/D5/M5 continuation after fresh independent
PASS. G5 must never be rerun. All recovered G5 prerequisites pass and its 1,770
fourth-step errors exactly reproduce the earlier audit. Original worker exit 1 and
all failed evidence remain unchanged. 49 focused correctness tests passed.

[Targeted recovery WORK and evidence](physics_refinement_v2/recovery_20261205/WORK.md).
The proposed narrow recovered-G5 gate is inactive pending independent review and
binding amendment. The corrected live preflight currently blocks on another task's
active SIRL guard. A 9.42 s correctness-test overlap with that guard is documented;
no numerical case or timing qualification resulted. Do not dispatch while active.
No mathematical/configuration/threshold change, G5 retry or gamma-2 is authorized.

---

# PHYSICS-REFINEMENT-V2 — bounded numerical execution delivery

**WORK_COMPLETE_PENDING_REVIEW.** Reviewed candidate
`94d339ab277e32355bb88546f683a64813c71f6a`; activation-only executable
`223c32efc81289791639df33e0c5caf3c4a7aa29`, branch `codex/physics-refinement-v2`.
Only G5 ran, once. It completed one physical lap in 59.43552728324454 s, then
failed exporting prediction errors because the historical helper wrote into a
read-only pandas array. Overall G5 is FAIL_EXPORT. E5/G10/D5/M5 are CENSORED_NOT_RUN;
the original predecessor gate remains closed. No retry or production fix was made.

Complete raw/optimizer/packet/checkpoint/telemetry evidence and the traceback are
retained. An offline owned-copy adapter recovered all requested G5 metrics using
the unchanged historical prediction helper: 297 accepted packets, 295 eligible
fourth-step targets, all six channels and all exclusions. Independent scalar
interpolation and full journal/raw reconciliation passed. No original pass receipt
was created. All 466 authorization bindings, 17 protected members and three old
archives are unchanged; the final delivery adds documentation/evidence only.

Reference adoption and 5/10 Hz comparison are inconclusive; retain geometric.
Disturbance/mismatch remain untested; gamma-2 is not ready. Host timing includes
64 preparations over imposed 60 ms and one tracker computation over 10 ms,
distinct from zero recorded imposed-schedule misses. Native process-thread samples
were unavailable after export failure. An extra broad guard scan's orchestration
error and subsequent inactive-fixture audit are explicitly retained.

[Results, limitations and review disposition](physics_refinement_v2/execution_20261204/RESULTS.md),
[complete evidence archive](physics_refinement_v2/execution_20261204/numerical_evidence.tar.gz),
[identities and member hashes](physics_refinement_v2/execution_20261204/validation_record.json).
Stop for Engineering Review and Primary decision on the bounded export correction
and remaining cases. No scientific freeze, gamma-2 run, Track A1, hardware or GUI
deployment is authorized. Main SIRL checkout and unrelated exports were not edited.

---

# PHYSICS-REFINEMENT-V2 — authorized conservative execution (activation record)

Primary accepted the fresh-context independent PASS on
`94d339ab277e32355bb88546f683a64813c71f6a` and authorized only G5→E5→G10→D5→M5.
Status: AUTHORIZED_PENDING_SEQUENTIAL_EXECUTION. The containing activation-only
revision is pinned in execution provenance before the first case. Scientific source,
acceptance checks, approved configuration and thresholds remain unchanged.

[Activation and retained authority](physics_refinement_v2/execution_20261204/ACTIVATION.md)
binds exact source/cache/review, fresh single-use output identities, predecessor
success, monitored output root, bounded supervisor and resource limits. Gate/AST
checks pass and six focused preparation tests pass. No case has run at this commit.
The existing full independent test evidence remains applicable to unchanged code.

Next: execute the authorized conservative sequence, retain any stop without retry,
report adoption/frequency/robustness and gamma-2 readiness, then stop at
WORK_COMPLETE_PENDING_REVIEW. No gamma-2 execution, optimization or deployment is
included. Main SIRL checkout and preexisting exports are not changed by this work.

---

# PHYSICS-REFINEMENT-V2 — final execution-contract corrective WORK

**WORK_COMPLETE_PENDING_REVIEW.** Based on independently reviewed
`d0bfe9b60ca687ca62db72639204b9eda5040821`, branch `codex/physics-refinement-v2`.
The containing delivery commit is the new exact candidate; final delivery supplies
SHA/URL. Main SIRL checkout and preexisting exports were preserved using an isolated
checkout of the requested branch.

Resolved case-specific completion, opt-in V2 model-invalid handoff termination,
early optimizer diagnostics and durable partial execution evidence, plus explicit
identity-bound selection of retained `reference_final`. Primary's original fourth-
step accepted-packet prediction RMS, startup/coverage/six-channel reporting and
zero/unavailable denominator policy are operationalized with unchanged thresholds.
Physics, controller mathematics and accepted admission restoration remain unchanged.

250 affected focused tests passed; one headless GUI test passed. Two earlier new
fixture-only interpolation assertion failures are preserved. No replacement case,
reference regeneration, gamma2 campaign, GUI server/deployment, Simulation/Pi change
or computational optimization ran. Worker/direct/supervisor case gates stay closed.
Broad formal Verification and scientific acceptance remain deferred.

[Resolution table and WORK](physics_refinement_v2/final_contract/WORK.md),
[validation and preservation identities](physics_refinement_v2/final_contract/validation_record.json),
[targeted independent review handoff](physics_refinement_v2/final_contract/REVIEW_HANDOFF.md),
[updated execution contract](physics_refinement_v2/corrective/EXECUTION_PROTOCOL.md).
Next: separate targeted independent Engineering Review, then explicit Primary
numerical authorization if approved. This delivery authorizes no subsequent work.

---

# PHYSICS-REFINEMENT-V2 — bounded corrective WORK

**WORK_COMPLETE_PENDING_REVIEW.** Primary accepts 88ddfe3's mathematical direction
for continued development, not scientific freeze. Branch `codex/physics-refinement-v2`,
reviewed base `88ddfe3483fdc5c8a5096c4c1f666f687ac318cc`. The containing delivery
commit is the exact corrective candidate; final handoff supplies its SHA/URL.
Precommit source/test/configuration hashes and logs are retained.

Implemented a narrow optimizer-output contract: raw decision passes the original
NLP/bounds tolerances first; only first progress is copied from exact known NLP
x0; full original NLP/bounds/initial equality are evaluated again; canonical,
packet and physical domains remain strict. Original numeric output is owned and
preserved in diagnostics. Measured state, launch at 0, canonical state validation,
solver/options/tolerances, force/tire equations and controller mathematics are
unchanged. The retained failure is covered through packet/gains/tracker and one
5 ms NumPy regression step with an injected solver, not a replacement case.

Focused correctness: 203 passed/1 upstream warning; 4 overlapping gate tests after
blocking direct entry; 1 headless GUI test selects all five cases with execution
disabled and all numerical APEX imports forbidden. Initial test-fixture failure
is preserved and explained. No replacement lap, disturbance/mismatch window,
gamma2 case or reference regeneration ran. Broad formal Verification remains deferred.

Prepared G5/E5/G10/D5/M5 use one exact Planning-derived physical state at s_abs=0.
The original adoption/stop thresholds remain; prediction-RMS scalar definition
is an explicit pre-execution review item. The remaining protocol proposes the
minimum later gamma2 Performance Synthetic V1/V2 comparison without authorizing it.

Additive GUI: `Launch_APEX_Physics_V2.command`, execution-disabled experimental
preset on 127.0.0.1:8505; no server launched. Bound main-GUI hook patch passes
`git apply --check` and is not applied to the other worktree. Historical V1 presets,
old failed/unfavorable evidence and external Simulation/Pi packages are preserved.

[Corrective WORK](physics_refinement_v2/corrective/WORK.md),
[admission contract](physics_refinement_v2/corrective/ADMISSION_CONTRACT.md),
[remaining protocol](physics_refinement_v2/corrective/EXECUTION_PROTOCOL.md),
[independent review handoff](physics_refinement_v2/corrective/REVIEW_HANDOFF.md),
[validation/source hashes](physics_refinement_v2/corrective/validation_record.json).
Next: separate independent Engineering Review of exact corrective source, then
explicit Primary replacement-execution authorization. No accepted release or
computational Track A/B work is started by this delivery.

---

# PHYSICS-REFINEMENT-V2 — mathematical candidate and bounded WORK evidence

**WORK_COMPLETE_PENDING_REVIEW. Candidate adoption/freeze blocked by retained
full-lap startup validity stop.** Branch `codex/physics-refinement-v2`, based on
SIM-READY-V1 `840df0c0d31173791c7f22ded70e2763ef8dcf34`, descendant of frozen
science `48adbdf64d492592d15e23c917aca71fa58aa8a5`. Containing delivery SHA/URL
are supplied in the final GitHub handoff; precommit source/test/run hashes are
retained. Existing releases, GUI worktrees, exports and Simulation originals
are preserved; unrelated preexisting `exports/` is not staged.

Implemented independent NumPy/CasADi full front-force rotation and reduced
MF/circle hybrid with exact external a_cmd semantics through analytic body-x
allocation. Added strict V2/legacy admission, explicit NMPC model injection,
consistent delay/TVLQR composition, SID/provenance registry and optional offline
quasi-steady reference/cache. N8,dt0.1s,RK4x4,IPOPT/options/weights,100Hz TVLQR,
packet authority and external50Hz contract remain as specified.5Hz is experimental.

Focused mechanics/implementation checks pass (187-test selection plus95
admission/reference/preview checks; overlapping selections). Bounded zero,
60ms injected and measured windows pass;250ms case preserves4 skipped planner
releases with no tracker miss/fallback. Reference nominal defect RMS improves
85.54%, but yaw transitions remain approximate; an enriched2s window passes.
No completed-lap improvement, physical accuracy, stability or real-time claim.

Full-lap startup returned one successful solve with progress-5.4479325e-55m at
s=0; strict state validation rejected it before any physical coverage. Failed
raw packet/events/log are retained, no clamp/launch shift/retry. Matched laps
and dependent recovery/mismatch checks are NOT_RUN_NOT_PASS pending the reviewed
numerical-bound/admission correction and separately authorized continuation.

[WORK/disposition](physics_refinement_v2/WORK.md),
[authoritative formulation](physics_refinement_v2/FORMULATION.md),
[historical index](physics_refinement_v2/EVIDENCE_INDEX.md),
[modeling register](physics_refinement_v2/DEFERRED_MODELS.md),
[Simulation/pipeline handoff](physics_refinement_v2/INTEGRATION.md),
[results/hashes](physics_refinement_v2/validation_record.json) and
[delivery checks](physics_refinement_v2/delivery_checks.json).
Raw evidence: `results/physics_refinement_v2/`; retained archive accompanies docs.
Broad regression/exact-revision formal Verification, GUI preset migration, new
SIM admission/export and Pi packaging are deferred explicitly. Review the
mathematics/allocation and startup issue before advancing; no computational
follow-on track or accepted scientific freeze is authorized by this delivery.

---

# SIM-READY-V1 — final standalone Control handoff

**SIM_READY_V1_CONTROL_HANDOFF_COMPLETE**

**LOCAL_LEVINE_NUMERICAL_SMOKE_PASS**

Exact reviewed implementation `b66788b08f75b4fd959d5d1b3c9cfb88944b550d`, branch
`codex/sim-ready-v1`. The containing delivery changes documentation/evidence only. Original
scientific source48adbdf, W1 implementation and accepted Control core4fe3a45 remain unchanged.
Previous review/verification records and supplied resource bytes are preserved.

Independent Engineering Review PASS before execution; fresh focused Verification112 passed,
0failed/skipped;26-file lint/format PASS. The actual exported package passed source/runtime,
native, original N8 composition and fake-endpoint checks through its own Docker wrapper.
Pinned Linux ARM64 imagec0bc422a682f/Python3.12.14 is reused, not rebuilt or redistributed.

The distinct new offline case ran once and passed:20 genuine `Solve_Succeeded` preparations,
19 recurring accepted handoffs,200 TVLQR decisions,100 genuine physics steps/400 original5ms
substeps and101 actual modeled application reports including gated startup preposition.
No misses, rejection, inhibition or fallback. Maximum lateral reference error4.908e-5m;
minimum clipped corridor center clearance0.283183m; maximum soft-corridor slack9.092e-11m.
One observed native thread; peak sampled RSS169,582,592bytes; worker CPU6.507s; container
launch-through-cleanup9.153s;2,754,086bytes retained. End reasonAUTHORIZED_2S_END, independent
NumPy owner confirmed no more steps. No real-time, physical safety or external compatibility claim.

Post-exit audit and separate independent read-only reconciliation passed source/claim/review/
package identities, all raw hashes, chronology, actual applied history, native observations,
resource caps and cleanup. The new ledger`results/sim_ready_v1/closure_offline_2s/` is
CONSUMED_NO_RETRY. Historical W1 and the unused external moving allowance remain unchanged.

Deliverable guide: [SIM_READY_V1_CONTROL_HANDOFF](sim_ready/FINAL_HANDOFF.md).
[Closure report](sim_ready/CLOSURE_VERIFICATION.md), [machine record](sim_ready/closure_status.json)
and [hash-indexed evidence](sim_ready/closure_evidence.tar.gz) accompany the pushed source.
The final release receipt supplies exact delivery/archive/manifest identities and artifact paths.
Simulation owns its adapter/scheduler, engine conversion, actual external application reporting,
frame/CG alignment, external demonstration and termination. Planning/Safety retain R1–R3 and
external moving-start/driving approval. Those external tasks do not block this standalone closure.

---

Historical closure WORK and previous deliveries follow.

# SIM-READY-V1 — final Control closure WORK

**WORK_COMPLETE_PENDING_REVIEW.** This assignment adds final source-bundle packaging,
the pinned-image deployment wrapper and one source/review/package-gated offline numerical
case. Existing reviewed controller/W1/scientific code and previous evidence are unchanged.
The user explicitly approved the independent NumPy plant start and initial held pair for
this new offline case; it is separate from the unused external moving-smoke allowance.

Focused software checks:112 passed with optimizer construction denied. Full focused checks and
independent Engineering Review precede packaged Verification and the sole genuine attempt.
No genuine optimization has started. The fixed new-case ledger will be
`results/sim_ready_v1/closure_offline_2s/`, consumed/no-retry once dispatched. Resources remain
180s wall,120s worker CPU,1GiB memory,128MiB output. No ROS/Gym or external actuator is used.

Deployment guide: [final Control handoff](sim_ready/FINAL_HANDOFF.md). New worker uses original
N8/TVLQR and separate NumPy plant with5ms substeps, genuine20ms observations, held intermediate
10ms calls and20ms application reports. Original100ms release/availability and packet rules
remain. External Simulation/Planning/Safety tasks do not block standalone packaging.

Review correction before any numerical launch: exclude the still-open supervisor stdout from
the worker's own inventory, then independently reconcile required data, source/claim bindings,
all finalized file hashes, genuine preparation/application/plant chronology and resources after
exit. The fixed case also samples actual worker CPU/RSS/thread counts while running, checks
CasADi's private OpenBLAS getter and retains a final whole-ledger index. Normal launcher behavior
is unchanged unless its explicit observation hook is supplied for this offline case.
Final budget disposition includes evidence hashing/index writes; late or oversized finalization
persists FAIL and refreshes the final-result digest without circular self-hashing. Controlled
clock and final-index-size negatives cover this gate before the sole numerical dispatch.

---

# SIM-READY-V1 — isolated Control implementation

**SIM_READY_V1_CONTROL_MODULE_DELIVERED.** Branch `codex/sim-ready-v1`, based on W1 formal
Verification delivery `19073ddb318d136f88b0fe45ca122da48fa0e535`; exact reviewed W1
candidate `90e20cb`, executable producer `e577f2c`, frozen science `48adbdf`.
All original W1/scientific files and supplied originals are preserved. Additive portable
facade, explicit held-feedback Session, release/availability boundary, exact native-pair
application reports, pinned Levine provider, bounded Linux admission/cleanup and fake-endpoint
example are implemented. No ROS/Gym scheduler, model/parameter/equation/solver-option change.

Exact implementation `4fe3a45e1138f4a5b5a0a26186f9e33e82a4bf04`: independent Engineering
Review PASS; fresh focused Verification94 passed/0 failed/skipped; lint/format17 files PASS.
Review corrected gain-coverage and original gated-preposition gaps. Authentic prelaunch reports,
urgent demand exposure, held-feedback identity, deferred authority and application history pass.
Host-verified hash-anchored export supports the Git-free image. Source/native admission and
the complete fake endpoint passed on Linux ARM64 CPython3.12.14:6197 installed RECORD member
hashes,77 loaded native files, IPOPT/MUMPS loading, two observed OpenBLAS pools at1thread and
one actual OS thread before/after interface checks. A separate CasADi-private OpenBLAS getter
probe also reported1thread. Native probe performed zero optimizations and zero plant steps.

The explicit3.12.14 target uses `apex-pi-compute:v0` (`c0bc422a682f…`), distinct from the
absent supplied MPC sidecar (`a43d0d9209fa…`). Separate3.12.16 policy remains; its wrong-target
rejection passed on this3.12.14 image. Darwin admission is unchanged. Kernel memory/PID and
CPU/output/wall limits plus worker cleanup passed. No real-time/binary-equivalence claim.

Conditional2s Levine moving smoke NOT RUN: Planning/Safety clearance R1–R3 disposition,
bounded moving-start approval and authentic initial actual input are absent. Historical W1
claims remain consumed and unchanged. External Simulation adapter, model/CG alignment,
engine conversion and step-owner termination remain separate joint integration work.
See [module and integration guide](sim_ready/README.md), [Verification record](sim_ready/verification.json)
and [independent review](sim_ready/ENGINEERING_REVIEW.md). Raw hash-bound evidence remains in
`results/sim_ready_v1/verification_4fe3a45/`; a hash-bound compressed copy is included in
`docs/sim_ready/verification_evidence.tar.gz` for the pushed review delivery.
The containing delivery changes only documentation/evidence; delivery SHA/URL follows commit/push.

---

# PRE-INT-W1 — formal Verification delivery

**CONTROL_PREINTEGRATION_VERIFIED_PENDING_PRIMARY_ACCEPTANCE — PASS.**
Independently verified candidate `90e20cbe7abeed3d08c8f55d26886dd28ae75b19`, executable producer
`e577f2c00bde2092f6bd1bd403b72aa9ca10713a`. No findings or implementation changes.
Fresh focused software: 130 passed, 1 deliberately deselected; separate state/config/geometry
regression: 31 passed; static lint/format 16 paths PASS. Frozen/configuration/runtime identities,
retained genuine results and original failed-G0/claim preservation passed independent audit.
All 1040 retained W1 files remain unchanged. No G0/G1/smoke repeat, genuine solver/controller run,
new numerical allowance, campaign, install, tuning, hardware benchmark, merge or integration.

Legacy recorded applications do not prove independent endpoint enforcement. Host realtime,
onboard/WCET, physical Safety and durable off-host recovery remain unqualified. Primary acceptance
is pending. See [formal report](pre_sid/preintegration/WORK.md) and
[machine record](pre_sid/preintegration/evidence.json). Exact documentation-only Verification
delivery SHA/remote URL accompanies the final handoff. Stop at the status above.

---

Historical WORK handoffs follow; their stage/status statements apply to those earlier deliveries.

# PRE-INT-W1 corrective delivery

**WORK_COMPLETE_PENDING_REVIEW — implementation milestone candidate MET.**
Corrected producer `e577f2c00bde2092f6bd1bd403b72aa9ca10713a` received independent corrective
Engineering Review PASS before the conditional numerical grant was activated. Exact evidence
delivery SHA/URL follows normal commit/push; its changes are documentation/evidence only.

Replacement G0(.24 s), G1(.24 s) and one measured smoke(2.0 s) all passed scientific and
finalization gates, once each. Smoke: 19 recurring preparations, 200 controls, 19 accepted handoffs,
no busy/fallback/invalidity. Native preparation p95 69.73 ms; native tracker p95 .0453 ms;
runner control p95 3.60 ms. Full runner wall 5.29 s for 2.0 simulated seconds; no end-to-end
real-time/embedded claim. Corrective software invocations26/84/27/88 passes are separate.

The two P1 gates and P2 timing classification are resolved, including autonomously corrected
review001 defects. Original failed G0/consumed claim/dirty-source history and435 historical
entries remain unchanged. Frozen scientific source `48adbdf64d492592d15e23c917aca71fa58aa8a5`,
approved plan,294 scientific bindings and five Planning hashes are preserved. All conditional
allowances are consumed; no retry, formal Verification, external integration or physical Safety
qualification was initiated. See [WORK](pre_sid/preintegration/WORK.md),
[local API](pre_sid/preintegration/LOCAL_INTERFACE.md), [evidence](pre_sid/preintegration/evidence.json).

---

Historical earlier W1 handoff follows; its budget/unrun statements describe that earlier result.

# PRE-INT-W1 — local nominal-control WORK

**WORK_COMPLETE_PENDING_REVIEW. Milestone candidate NOT MET.**
Frozen science `48adbdf64d492592d15e23c917aca71fa58aa8a5`; approved plan
`63d56fc366de7464e1c71a4f831c87ec03d31a2f`; failed executable producer
`bec56302891c2a136126c8be486c4f166b402d27`. The containing delivery is the corrected
candidate, software checked but not genuinely revalidated. Exact delivery SHA/URL follow push.

G0's sole genuine worker failed at 0.1 s at the native release-observer tracker type check:
one startup preparation, 20 segments and 11 nominal proposals retained. Claim consumed;
G1 and measured smoke NOT RUN. Feasibility INSUFFICIENT_EVIDENCE; no physical Safety claim.
Typed adapter and lifecycle/supervision corrections have focused software evidence, not a
replacement genuine run. Final targeted invocations: 41 passed and 11 passed, separately;
earlier broad 175-pass selection and all failures remain retained. Complete regression deferred.

All original E4 scientific files and approved planning bytes are preserved; only the exact
21-path allowlist changed. No research merge, dependency installation, formal Verification,
external integration, SID or Efficiency progression. Review the [WORK report](pre_sid/preintegration/WORK.md),
[local API](pre_sid/preintegration/LOCAL_INTERFACE.md) and [machine evidence](pre_sid/preintegration/evidence.json).
A new explicit numerical budget is required after Primary review; preserve the consumed claim.

---

# Current handoff — Task007E-4 Primary acceptance record

**WORK_COMPLETE_PENDING_REVIEW — documentation/status delivery.** Primary APEX already accepted
**APEX Performance Synthetic v1**, Architecture A, on **2026-10-17**, under **Recommendation B**.
This delivery records the granted bounded synthetic acceptance; it does not reconsider it.

[Acceptance overlay](task007e/e4/primary_acceptance.json), schema `apex-primary-acceptance/1.0.0`,
is authoritative for the subsequent decision. Exact verified revision
`e603672b209985f11ed26b6f44d3949ffd5675c5`; E3 delivery/start
`ecbbc5cdb6d182557dfdd0bca7caa215cc1355c9`. Original manifest SHA256 remains
`5299adca29d5c5bd383252cd2c299a392dd6872dc6bb72d1a4dd7ecfb8dd1ebf`.
Its historical frozen/pending flags remain untouched. No controller, configuration, dependency,
fixture, test, runtime-loading, production-default or Git-tag change.

**Checks:** JSON/schema, immutable Git/reference/hash identity, inherited 750-pass E3 suite
identity, preservation, links, changed-file scope and whitespace. No numerical-suite repeat,
simulation, measurement or exporter repair. [Validation](task007e/e4/validation.json).
**Limits retained:** no guaranteed availability/recovery or reserve rescue; fallback [1,3] m/s
and center corridor with incomplete application-time/domain-transition coverage; no standstill
braking, independent watchdog or continuous swept-body safety. Synthetic parameters, incomplete
measured C70 package, no unseen-track or embedded certification. Durable raw-archive retention
and versioned pre-hardware gates remain obligations.

[Report](TASK007E4_PERFORMANCE_ACCEPTANCE.md); ADR-164 records acceptance, roadmap marks
Efficiency specification next only with separate authorization, shared Safety pending, and
Workbench/VIS-2 deferred. C70 remains experimental, not a Performance replacement. Full immutable
provenance references are in the overlay; delivery SHA/verified URL follow commit/push.
Stop after E4 for Engineering Review. No subsequent implementation or experiment authorized.

---

# Current handoff — Task007E-3 formal synthetic Performance verification

**VERIFIED_AWAITING_ACCEPTANCE. Recommendation B:** recommend freeze with documented
nonblocking synthetic limitations. Primary acceptance/freeze remains pending and was not executed.
Exact reviewed/tested revision `e603672b209985f11ed26b6f44d3949ffd5675c5`;
this containing delivery is verification documentation only. Scientific worker remains `8dbd1c5`,
with frozen executable ancestor `c699057` and later offline VIS report `d55f203`.

**Fresh checks:** one full suite, **750 passed / 0 failed/error/skipped**, 633.76 s;
716 unit + 31 integration + 3 regression. SINGLE initialized before imports; sampled process
thread counts [1]. Existing E2 validator passed: 294 source hashes, 31 references, ten rejection
checks, plus independent source/configuration review. Ruff lint/format passed. All proposal flags
and manifest SHA256 remain unchanged; formal verification is recorded separately.

**Evidence:** three valid long packages, two recovered parity packages and four contract fixtures
revalidated; 90 long-run, 54 parity and seven original failed-parity files content-hash checked.
All 85 run/lap/sector metrics and eight common-window rows reproduced exactly; eight figures
preserved. No new scientific run, replay or measurement. Full logs are local under
`results/task007e/e3/formal_e603672/`, hashes in the committed verification record.

**C70:** retained 485 releases / 455 accepts / 30 misses, eight terminal; packet 477 expires
48.670 s at vx=5.960492971 m/s, zero reserve, invalid fallback. Export subsequently failed;
final package/summary and some runtime observations remain absent. Nonblocking for bounded A,
but complete VIS package acceptance remains blocked. No exporter repair or invented telemetry.

**Limits:** no guaranteed trajectory availability/recovery, incomplete asynchronous delayed
fallback coverage, no continuous swept-body safety, standstill braking or hardware watchdog.
Independent historical IPOPT/linear-solver build identity remains unavailable. Architecture A's
observed laps do not prove fallback recovery or hard-real-time capability. No new correctness
blocker demonstrated. Historical failures and evidence are preserved.

[Report](TASK007E3_PERFORMANCE_VERIFICATION.md), [verification](task007e/e3/verification.json),
[recommendation](task007e/e3/freeze_recommendation.json),
[limitations and hardware gates](task007e/e3/remaining_limitations.json).
Delivery SHA/verified GitHub URL supplied after commit/push; no self-embedded commit hash.
**Next:** Engineering handoff to Primary APEX for explicit acceptance decision. No profile freeze,
production change, exporter repair, Efficiency, Workbench or next task authorized. Stop after E3.

---

# Current handoff — Task007E-2 proposed synthetic Performance manifest

**WORK_COMPLETE_PENDING_REVIEW.**
**PROPOSED SYNTHETIC APEX PERFORMANCE PROFILE — AWAITING PRIMARY ACCEPTANCE.**
Preparation base `835eefb0aafe2f982a0ba05847d4e731079ff52d`; scientific worker
`8dbd1c5fbc09781411fc762e04f9c2c5cf2d99ae`, executable ancestor `c699057`, remain
separate from this delivery. No new controller/model run, solver call or numerical constructor.

[Manifest](../configs/performance/apex_performance_synthetic_v1.json), schema
`apex-performance-profile/1.0.0`, binds Architecture A, original predictor/variable handoff,
N8/dt0.1/four substeps, exact Q/R/W/scales, terminal schedule, primal warm start, IPOPT options,
TVLQR, limits, vehicle/Planning/dependency hashes and E-1 fallback restrictions. It is inert;
no runtime loader/default or profile freeze. VIS delay pattern, 5 ms codriver delay and two-crossing
80 s protocol are evaluation conditions, not promoted defaults.

**Evidence:** controlled A full lap 31.171900 s; measured A1 31.317756 s, no observed fallback.
C70 controlled 31.172038 s; measured censored at 48.670 s, 30 misses/eight terminal, no full lap,
incomplete export preserved. Two remaining measured cases remain unexecuted.
**Checks:** static source/recorded-configuration equality, 294 scientific source hashes,
31 artifact references, schema/status/type checks and ten negative manifest/evidence checks;
Ruff and scoped documentation/preservation checks. Zero pytest/simulation executions.
Prior CX/VIS checks are inherited with applicability limits, not newly executed or summed.
**Limits:** no availability/recovery/deadline/swept-body/hardware guarantee. Fallback [1,3] and
center corridor admission is sampled, not a continuously invariant safety domain. Separate
IPOPT/linear-solver build identity was not recorded; locked CasADi and explicit options are bound.
Vehicle footprint/identification remain unavailable. Versioned hardware gates are future work.

[Report](TASK007E2_PERFORMANCE_MANIFEST.md), [validation](task007e/e2/manifest_validation.json),
[evidence](task007e/e2/evidence_links.json). Delivery SHA/verified URL follow commit and push.
Recommend Engineering Review for authorization of E-3 exact-revision formal checks and limitation
acceptance. No E-3 execution, Performance freeze, Efficiency or new racing work authorized here.
ADR-163 unchanged. Stop for review.

---

# Current handoff — Task007E-1 shared fallback/availability audit

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW`; source/evidence audit only, starting
`529459090021d06a869378e72e4abec6e7f00d3d`. No new tests, model/controller execution,
simulation, replay, source/default/fixture change or exporter repair.
**Finding:** async fallback admission and each idle fallback computation require vx in [1,3] m/s
and center inside the local corridor. Default baseline targets centerline/2 m/s with scheduled
linear LQR and PI. Independent command/model/RK4 checks add physical validity guards.
The admission rectangle is not a nonlinear recovery or continuous-invariance guarantee.
**Availability:** warning/critical reserve labels are diagnostic; no reserve-triggered rescue.
A can exhaust after delay/failure/rejection/busy episodes, although retained VIS A runs completed
without fallback. Prior 2 m/s straight-fixture exhaustion test is not a racing A failure.
Pending old commands retain provenance; no separate application-time baseline eligibility gate.
Plant checks precede subsequent motion, but no continuous corridor or safe-stop guarantee exists.
**C70 reconciliation:** 485 releases, 455 accepted, 30 misses; eight terminal misses exhaust
packet 477 at 48.670 s, reserve zero, vx=5.960492971 m/s. Invalid admission breaks before baseline
invocation; no baseline-mode state/control or post-stop motion recorded. Packet 485 completion
remains censored. Later NumPy-bool export failure is separate, preserved and unrepaired.
**Coverage:** 284 selected historical cases in 13 modules are a subset of CX's 709 prior passes,
not new executions. Exact source/test/dependency/fixture applicability checked; four retained
VIS traces reconciled. Delayed async fallback transitions, full nonlinear recovery and hardware
safety remain unverified. No new demonstrated invalid-model propagation or packet-authority
defect established; no proof of all-fault correctness is claimed.
**Delivery:** [audit](TASK007E1_FALLBACK_DOMAIN_AUDIT.md),
[domain register](task007e/e1/fallback_domain_register.json),
[safeguards/verification](task007e/e1/safeguard_verification_matrix.json), this prepend only.
Exact delivery SHA and verified GitHub URL follow commit/push. ADR-163 remains unchanged.
**Recommendation:** Engineering Review may authorize E-2 exact synthetic A manifest preparation
with explicit availability/fallback/safety limitations. No E-2/E-3 work or freeze occurred.
Formal verification, Primary acceptance, hardware safeguards, Efficiency and Workbench remain
separate gates. Stop here.

---

# Current handoff — Task007E-0 VIS-1 closure audit

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW`. Primary-directed campaign closure preserves
the VIS-1L scientific stop; no formal acceptance or Performance freeze. Architecture A remains
the intended synthetic Performance configuration; C70 remains experimental for future Efficiency.
**Audited revision:** `d55f203aac1a04be598ebce4c38be51a4883e0ba`. Scientific workers used
`8dbd1c5fbc09781411fc762e04f9c2c5cf2d99ae`, executable-identical to `c699057`; later offline
report tools belong to d55f203. E0 changes documentation/audit records only.
**Case accounting:** controlled A/C70 and measured A1 complete one lap each
(31.171900/31.172038/31.317756 s); measured C70 is censored at 48.670 s with no complete lap.
C70/2 and A2 remain unexecuted. Controlled lap difference is below crossing-bracket resolution.
**C70:** 485 releases, 455 accepted, 30 misses; 22 recoveries and eight terminal misses.
Packet 477 expires at 48.670 s with zero native endpoint reserve; 478–484 are discarded late,
485 completion remains unobserved. Existing fallback domain excludes terminal vx=5.960493 m/s.
Prior prose used the 48.665 s speed as endpoint; the new report records this small timestamp
erratum without rewriting evidence. Underlying host cause remains undetermined.
**Separate defect:** nested NumPy bool in offline event export; raw/segments/contexts/analysis
preserved, package/summary incomplete, actual thread and exact forecast observations unavailable.
No repair or failed-package certification.
**Audit:** existing source/fixture hashes match; four trace/chronology/lap/count audits, three
complete long packages, two parity packages and four contract fixtures pass read-only checks.
90 long-run, 54 recovered parity, seven original failed-parity files and compact inventories
rehash correctly; seven existing numerical reproductions match. No new tests or simulations.
**Applicability:** CX 709 prior passes support unchanged components only; VIS 414 prerequisites
and VIS-1L 41 unique focused passes are inherited with overlap explicit. Formal VIS/current
acceptance regression, failed-export disposition and exact Performance-manifest checks remain.
**Delivery:** [closure](TASK007E0_VIS1_CLOSURE.md),
[evidence](task007e/e0/evidence_matrix.json),
[verification applicability](task007e/e0/verification_applicability.json), ADR-163 and this prepend.
Exact delivery SHA/URL follow successful commit/push; this is not a scientific-source revision.
**Next boundary:** Engineering Review, then only separately authorized E-1 fallback-domain
audit. No E-1/E-2/E-3 execution, exporter fix, further campaign, Efficiency, Workbench work or
Performance freeze. All historical reports/raw evidence remain preserved.

---

# Current handoff — Task007D-VIS / VIS-1L scientific stop

**Stage/status:** **BLOCKED — partial WORK; Engineering Review required.** Four of six authorized
long runs executed in order; controlled A/C70 and measured A1 complete their pipelines and one
full lap each. Measured C70/1 stops at 48.670 s after eight consecutive missed handoffs exhaust
packet 477. Initial partial traversal only; no full-lap time. Remaining C70/2 and A2 NOT EXECUTED.
**Scientific source:** clean main `8dbd1c5fbc09781411fc762e04f9c2c5cf2d99ae`, executable-identical to
`c6990572045e61ee443dc715de9e8c44396e5b41`. All 294 prior source/test/dependency hashes preserved.
No existing runtime, export, research script, fixture, controller mathematics or default changed.
**Outcomes:** controlled full laps A 31.171900 s / C70 31.172038 s; measured A 31.317756 s.
C70 measured: 30/485 missed deadlines, 22 followed by observed recovery and eight unresolved
recoveries; 455 accepted. Packet 485 completion/discard remains unobserved at the physical stop.
Zero recorded boundary/solver/model/chronology failures, slack about 9.092e-11 m, but terminal
native reserve is zero. Last raw reserve event was 5 ms; these different endpoints are explicit.
**Export failure:** fallback-event nested NumPy boolean raises TypeError in CSV JSON-cell writing.
Raw/segments/485 release contexts/analysis preserved; summary and complete package missing.
Three valid apex-run packages, three observed thread lists [1], forecasts 622/622,620/620,620/620.
Failed worker's actual thread list, exact forecast count and wall/RSS summary remain unavailable.
No repair, replacement export or additional worker launched. Workbench ingestion still pending.
**Checks:** accepted 414 prerequisite cases reused with source/fixture/environment applicability;
30 fresh existing export tests plus 11 new offline-report tests pass. Initial new-test pandas
setup failure corrected, log retained; no assertion relaxation. Ruff passes three added files.
Seven numerical report outputs reproduce exactly; eight figures reviewed. Full suite deferred to VIS-4.
**Delivery:** new offline report/figures modules, focused tests, [results](TASK007D_VIS1L_RESULTS.md),
[reproduction](TASK007D_VIS1L_REPRODUCTION.md), [compact evidence](task007d/vis/vis1l/verification.json)
and this prepend. Raw evidence remains in `results/task007d/vis/vis1r_c699057/`.
Exact delivery SHA and verified GitHub URL follow commit/push; scientific and report revisions differ.
**Next review:** assess C70 reserve failure and separately authorize bounded exporter recovery if
appropriate. VIS-2 not ready; no automatic remaining runs, retuning, UI, B/C80, Efficiency,
production promotion or Performance freeze. Historical VIS-1/1R and Task007 evidence preserved.

---

# Current handoff — Task007D-VIS / VIS-1R prerequisite recovery

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW` — bounded recovery only. Exactly one fresh
2 s A recovery and one fresh 2 s C70 completed; no long run, VIS-2/3/4 or Efficiency work.
**Tested revision:** clean main `c6990572045e61ee443dc715de9e8c44396e5b41` for both workers.
No executable, test, fixture or core changes. Delivery adds this prepend, the
[recovery report](TASK007D_VIS1R_RECOVERY.md) and [compact evidence](task007d/vis/vis1r/verification.json);
its exact commit SHA/verified URL follow push.
**Prerequisites:** 30 fresh adapter/serialization tests pass (15.41 s); 384 unaffected earlier
cases reused after source/dependency/environment/fixture audit. All 13 VIS Python files pass
Ruff lint/format. Full regression remains deferred to separately authorized VIS-4.
**Complete workers:** A and C70 exit 0, each passes all 19 exact C3 comparison groups,
19/19 release forecasts to NMPC inputs and independent 19/19 saved-JSON forecast checks.
Actual observed process thread counts [1], Accelerate SINGLE configured. Raw, segments,
release contexts, summary, analysis and complete apex-run packages are present and validated.
Source unchanged during both workers; no scientific/chronology gate issue. Minimum center
clearance 0.437314 m both; minimum reserve A 0.667 s / C70 0.635 s; C70 imposed-history misses 0/19.
**Correction/preservation:** Original failed A attempt and all historical evidence remain intact.
Previous prose counted 20 comparison groups; retained/current JSON contain 19, all passing.
No physical outcome changed. An audit setup inventory oversight was resolved before launch;
no new scientific/test failure or runtime repair. Full hash and preservation records retained.
**Limitations:** No complete lap or new measured campaign; no performance superiority claim.
Host durations do not control this imposed-delay run. Native observations are bounded samples,
not embedded real-time certification. Workbench ingestion/final interface acceptance is pending.
**Next review:** Recommend resuming the previously specified six-run VIS-1 campaign after explicit
Engineering Review authorization under the unchanged protocol. This recovery does not launch it.
No automatic VIS-2/3/4, new track, UI, retuning, production promotion or Performance freeze.

---

# Current handoff — Task007D-VIS / VIS-1 WORK and Workbench addendum

**Stage/status:** **BLOCKED — partial WORK, Engineering Review required.** The requested
`WORK_COMPLETE_PENDING_REVIEW` exit is not achieved. No long run or new measured campaign began.
**Revision:** Base main `d55d7b299217d6b62efc90cb525c2493224a7cca`; run source and corrected
export delivery source are separately hashed in [evidence](task007d/vis/vis1/evidence/verification.json).
Exact delivery SHA/URL follow commit and push. Core, fixtures and historical research scripts are unchanged.
**Files:** New scripts/task007dvis/, strict launcher, test_vis_exports.py;
[results](TASK007D_VIS1_RESULTS.md), [reproduction](TASK007D_VIS1_REPRODUCTION.md),
[apex-run/0.1.0](APEX_RUN_INTERFACE_0_1_0.md), compact evidence/four packages, ADR-162 and this prepend.
**Tests:** 410 prerequisite passes before simulation; final affected adapter suite 30 passes
(414 distinct applicable cases including unchanged prerequisites), zero test failures/skips.
Scoped Ruff lint/format pass on 13 files. Full numerical regression remains deferred to VIS-4.
**Execution:** Initial pre-simulation comparison rejected JSON [] versus live (); corrected and
focused-tested without changing values. Sole physical parity_A run completed 2 s and matches all
20 retained C3 comparisons exactly, including states, controls, packets, NMPC inputs and RK4 segments.
It then failed exporting NumPy arrays in detached release contexts. Raw/segments and failure logs retained.
**Stop/missing evidence:** Writer corrected and tested, but no racing rerun. Release contexts,
observed native thread counts and worker timer/summary were not saved; do not invent them or claim a
complete worker pass. C70 parity and all six long runs are NOT EXECUTED. Launcher remains blocked.
Saved A trace has zero boundary/solver/chronology failures, minimum center clearance 0.437314 m,
slack 9.09e-11 m and reserve 0.667 s; no full lap or A/C70 performance conclusion.
**Addendum:** Four retained-evidence candidate packages pass adapter validation, including C70
miss/old authority, censored request tail and empty channels. Source identity/partial event ordering,
provenance, nulls, coverage and hashes are explicit. Workbench ingestion/final acceptance pending;
no UI or request observer. No paired figures generated without paired scientific evidence.
**Next review:** Review failed prerequisite/export correction and authorize its continuation if
appropriate; do not bypass source/predecessor gates or silently add a parity rerun. No VIS-2/3,
new track, B/C80, retuning, production promotion, Performance freeze or Efficiency work.

---

# Current handoff — Task007D-VIS / VIS-0

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW` — planning/documentation only. VIS-1–4 remain
unstarted; no controller, scheduler, predictor, fixture, test or UI implementation is authorized
by this delivery. A remains the reference/intended synthetic Performance direction; C70 is experimental.
**Revision:** Audited clean main `f072052cd4481df6d987deb6d8d721f1b1b99cb2`; underlying scientific
source `935e98b7af6c2fda8458551f1fbcbddb3bf8932d`. Exact delivery SHA/URL follow commit and push.
**Files:** [Protocol](TASK007D_VIS_PROTOCOL.md), [reuse audit](TASK007D_VIS_REUSE_AUDIT.md),
[Workbench schema proposal](TASK007D_VIS_WORKBENCH_CONTRACT_PROPOSAL.md) and this prepend only.
**Proposal:** Per authorized track, two 2 s parity runs plus six long runs: one controlled A/C70
pair and two fresh measured pairs with opposite orders; 5 ms imposed codriver throughout.
Two seam crossings obtain one complete lap after the initial rolling partial traversal; 80 s cap.
Controlled planner pattern 35/55/45/25 ms is inherited from C3, explicitly synthetic. Estimate
18–30 minutes of long runs and 1.5 GiB allocated disk per track; these are extrapolations.
**Reuse/gaps:** Runtime already supports A/C70 and laps. Need later research-only worker, lap-aware
gate/window/export adapters; current short gate accepts duration only, final crossing state may be
available only in recorded step brackets. Holdout needs fixture-specific GP anchor/path adaptation
and independent corridor/intersection checks. No core repair or new track was made.
**Checks:** Source/API/CLI/test paths, local Markdown links/structure, fixture/source hashes,
diff/changed-file scope and preservation audit. All 629 other baseline tracked files and all
11,362 prior raw-result size/mtime entries remain unchanged; old handoff retained verbatim below.
**Deferred:** All pytest/Ruff execution, simulations, measured runs, fixture generation, plots/video
and broad verification. Existing CX 709-pass verification is inherited, not a VIS test run.
**Open decisions:** Review matrix/resources and measurement policy, then authorize a bounded VIS-1
implementation. Workbench schema remains proposed: request-tail coverage and optional channels
need its separate review; no UI work or inter-chat messaging occurred. External five-document
package links are not established. Holdout generation/racing requires successful VIS-1 review and
separate VIS-2 authorization. No architecture promotion, Performance freeze or Efficiency work.

---

# Current handoff — Task007D-CX formal VERIFICATION

**Stage/status:** `VERIFIED_AWAITING_ACCEPTANCE` — Studies 1 and 2 only.
**Reviewed scientific revision:** `935e98b7af6c2fda8458551f1fbcbddb3bf8932d`, clean main at start.
This delivery changes verification documentation only; exact delivery SHA and verified GitHub URL
are supplied after push. The reviewed executable code, assertions, fixtures and scientific evidence
remain unchanged. See [formal report](TASK007D_CX_VERIFICATION.md) and
[manifest](task007d/cx/formal/verification.json).

**Tests:** Full suite once: **709 passed, 0 failed/errors/skipped, 597.59 s**; 31 integration,
3 regression and 675 unit cases. Includes **226 focused cases across 13 relevant modules**, all
13 CX tests. Ruff check/format pass on eight CX Python files. Full verbose log, all phase durations
and JUnit retained at results/task007d/cx/formal_935e98b/; compact per-test totals committed.
**Evidence:** Current-source retained C1 packet replay matches the reviewed reuse audit exactly.
All **51 rebuilt table files and ten figures are byte-identical**. Independent raw audit reproduces
all timing distributions/counts, 602 causal-match records, 13 misses/recoveries and retained
120.735/337.787 ms tails. No new measured experiment or scientific run was launched.
**Preservation:** All 627 reviewed tracked files unchanged through testing/audit; all 11,283 prior
raw size/mtime records preserved, with relevant raw SHA256 matches. Core/configuration/fixtures
also match pre-WORK revision 77ba86f. Historical handoff/evidence remain intact.
**Discrepancies:** Historical WORK metadata counted 14 focused files; its command lists 13.
A temporary audit reader assumed a fixed-only field existed in variable A; optional-schema reading
was corrected in a separate local reader. Original reader/error log preserved. Sandbox font-cache
warnings produced no figure difference. No reviewed test/scientific failure or code remediation.
**Files:** This handoff; TASK007D_CX_VERIFICATION.md; docs/task007d/cx/formal/verification.json
and test_durations.csv. No modifications to the reviewed results, scripts, tests or historical data.
**Conclusion/next decision:** WORK conclusions reproduce; no production winner or Performance
freeze is established. Primary APEX acceptance remains pending. Study 3, full-lap research,
Efficiency, B/lightweight reinvestigation and later phases remain unexecuted and unauthorized.
Stop after this documentation commit/push; no outstanding Studies 1–2 verification check remains.

---

# Current handoff — Task007D-CX Studies 1–2

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW`. Studies 1–2 only; no Study 3, final
architecture selection, Performance freeze or Efficiency work.
**Revision:** Experimental core/base `77ba86f28e24d2780d01b5b0058e5405dde3d6ec` on main;
existing runtime/fixtures remain unchanged. Per-worker source/environment hashes and final WORK
hashes are in [provenance](task007d/cx/tables/provenance.json) and
[verification](task007d/cx/verification.json). Delivery SHA/verified GitHub URL follow commit/push.

**Files:** New scripts/task007dcx/, launcher and focused test; supplied specification preserved
as TASK007D_CX_SPEC.txt; [protocol](TASK007D_CX_CLOSURE.md),
[39-section results](TASK007D_CX_RESULTS.md), [reproduction](TASK007D_CX_REPRODUCTION.md),
compact tables/ten figures; this handoff, ADR-161 and roadmap. No controller/scheduler edits.
**Gates/tests:** 225 prerequisite focused passes before experiments; final 13 CX analysis cases
pass; Ruff check/format pass on eight new Python files. All 32 fresh runs pass scientific gates,
602/602 causal runtime A forecasts match NMPC inputs, observed process threads [1]. Complete
regression/acceptance intentionally deferred to formal VERIFICATION on the reviewed revision.
**Experiments:** Two fresh variable-A jitter histories; two retained C70 histories reused after
exact causal replay (85/87 source hashes match; accepted urgent-bookkeeping differences inactive).
Ten fresh 2 s gamma2 measured repetitions EACH A/C70/C80, sequential SINGLE; codriver delay
imposed 5 ms. All outliers retained. No rejected/censored handoff or physical/model/solver failure.
**Findings/failures:** Fixed C70 suppresses matched jitter to numerical scale. Actual fixed misses:
C70 10/189 (5.29%), C80 3/185 (1.62%); max preparation 120.735/337.787 ms. All 13 recover;
minimum recorded reserve 0.501/0.304 s versus A 0.655 s. Mean steering TV and all six tracking
RMS improve, but heading TV/peak worsen and C70 has a worse lateral outlier. Intermediate
portable test setup failed on a missing fixture diagnostic; original log retained, fixture
corrected, no runtime/scientific repair or experiment rerun.
**Artifacts:** docs/task007d/cx/ compact evidence; ignored raw/logs results/task007d/cx/.
Prior historical tracked evidence and raw files preserved; user spec renamed without byte changes.
**Next review:** Recommend D, INSUFFICIENT EVIDENCE — DO NOT FREEZE TIMING ARCHITECTURE.
Review C70 quality/response versus C80 miss reliability/tail cost; strict unique-winner Study 3
trigger is not decisively met. Decide formal verification and any separately authorized Study 3.
No automatic next work; A remains reference/default, C experimental, B unused.

---

# Current handoff — workflow efficiency update

**Stage/status:** `VERIFIED_AWAITING_ACCEPTANCE` — documentation-only single-stage delivery.
**Base revision:** `44e0471680bb22ea1ee790173d1f2481a905f386` on `main`.
The checked documentation diff belongs to the delivery commit; its exact SHA and verified GitHub
URL are reported after commit/push. No numerical implementation revision has changed.

**Files:** `AGENTS.md`, `README.md`, this handoff, [workflow guide](CODEX_VERIFICATION_WORKFLOW.md)
and [test guide](CODEX_TEST_GUIDE.md).
**Gates/checks passed:** Documentation consistency, 17 local links, 45 referenced test files and
example node, Markdown formatting, exact five-file scope and `git diff --check`. All 543 other
tracked files retain their SHA256; all 11,046 prior raw-evidence size/mtime records are unchanged.
Original scientific/Git instructions and the historical handoff are retained verbatim.
**Not executed:** pytest, Ruff (no Python changes), NMPC simulations or scientific experiments;
none is required for this documentation-only assignment. Prior Task007D-C numerical verification
remains historical evidence, not a new pass. See its [verification record](task007d/c/amended/verification.json).
**Experiments/failures:** No new experiments; no scientific finding or failed case altered.
**Artifacts:** The two guides above; local check log `/private/tmp/apex-workflow-doc-checks.log`.
**Next decision:** Engineering Orchestrator acceptance of the workflow policy. No subsequent
controller task, experiment or formal numerical verification is authorized by this delivery.

## Compact convention for future handoffs

Prepend one compact current entry; preserve previous entries as history. Use these fields and
link detailed reports instead of copying logs or full scientific conclusions:

| Field | Required content |
|---|---|
| Stage/status | WORK / ENGINEERING REVIEW / VERIFICATION; `WORK_COMPLETE_PENDING_REVIEW` or `VERIFIED_AWAITING_ACCEPTANCE` when applicable, with explicit scope. Report incomplete/blocked gates honestly. |
| Revision | Exact reviewed/tested Git SHA; for precommit WORK checks, base SHA and tested diff/source hashes. Supply delivery SHA, branch and verified commit URL in the final handoff after push. |
| Files | Authorized modified files and separately identified preexisting changes. |
| Scientific gates | Required gates passed, failed or pending; documentation-only scope when applicable. |
| Tests | Commands, counts and log links for executed checks; applicable inherited results with provenance; checks not executed and why. |
| Experiments | Completed, failed, censored or blocked runs and coverage; execution is not scientific acceptance. |
| Failures | Known failures, blockers and stop-gate dispositions; never omit unfavorable outcomes. |
| Artifacts | Compact report/evidence paths and retained raw/log locations. |
| Next review | The exact decision/instruction needed; no automatic next-stage or next-task authorization. |

See the [workflow guide](CODEX_VERIFICATION_WORKFLOW.md) for revision/reuse rules and
the [test guide](CODEX_TEST_GUIDE.md) for focused selections. Standing commit/push and all
scientific stop rules remain binding.

---

# Historical handoffs (retained verbatim)

# APEX handoff — Task007D-C amended fixed-handoff pilot complete; stop for review

Read TASK007D_C_FIXED_HANDOFF.md, the current 36-section TASK007D_C_RESULTS.md and
TASK007D_C_REPRODUCTION.md. Original blocked C0 findings remain verbatim beneath the amended
documents and below this handoff. Baseline main c56e5095105cd1c70649127e246c48ee70c26428.
Final delivery SHA/URL is in Git history and the final response; normal commit/push is authorized.

Primary-approved fixed-only urgent gating is implemented. An off-grid completion at .255 s
leaves urgent demand latched until .260, targeting .330 at +70 ms. Original 155 ms delay means
.330 MISS and .415 late discard, with no cancellation/overlap; startup exhaustion at .400 retains
baseline fallback. The separate 35 ms urgent solve is ready .295 and accepts .330. Latency is
95 ms planner-busy +5 ms grid wait +70 ms offset =170 ms trigger-to-accepted authority. Nominal
priority and repeated-demand coalescing are explicit. Every fixed release/acceptance is on the
global 10 ms grid. Previously pending old-packet commands retain their own application/authority.

`AsyncConfig.fixed_handoff_offset=None` preserves variable default A and old serialized packets.
Fixed mode requires A only, finite 10–100 ms grid-aligned offset, original 100 Hz TVLQR. It uses
unchanged A prediction with the prescribed offset and starts the nominal packet at that target.
Early completed commitments are retained individually until deadline, including overlap of ready
packets caused by urgent release; this does not permit overlapping solves. Late work stays busy,
misses permanently, then discards at completion. The rolling estimator still observes readiness.

C0 initially passed 92 focused tests before racing; expanded final focused set passes 140.
Full regression: **696 passed in 649.73 s (10 min 49.73 s)**. Ruff check/format passes (16 files). First full run's 2/695 failures exposed
legacy offline-reader compatibility with the optional metadata; minimal parser repair and explicit
old/new round-trip coverage resolve it. Initial failure log is retained. Legacy variable physical
fingerprints and all mathematical assertions remain unchanged.

Predeclared nine fresh sequential SINGLE two-second runs completed, all pilot gates clear.
Observed worker threads [1], CPU/wall 0.989–0.997. Every offline release forecast matches the
runtime NMPC state and preceding input exactly (171/171). No new measured repetition campaign.
Historical N8 ECDF n=1543: mean 55.950 ms, p95 = 68.836, max 184.045; exceedance at 50/60/70/80 ms
80.493/22.100/2.787/.324%. This is descriptive Mac evidence, not a real-time guarantee.

C1: 30 ms steady versus 23/47/61/39 ms jitter, all before 70 ms. Accepted times/IDs match, but
physical states do not match bitwise. Offline unchanged-plant replay proves the first .123 s
readiness splits the .120–.125 RK4 interval; first state difference .125, feedback .130,
forecast/packet2 .200. Max yaw-rate difference 6.93e-9 rad/s; common-grid differences remain.
C2: packet 4 missed .470, discarded .475, never used; old plan 3 continues until plan 5 .570.
Reserve min 0.605 s; lateral tracking RMS/steering TV worsen modestly, retained in the report.

C3 gamma 2.0/1.8: variable versus fixed 70/80 under identical 35/55/45/25 ms readiness and 5 ms driver.
All 76 fixed C3 commitments accepted; no unexpected misses, boundary/slack/model/solver/fallback
or chronology gate. All six tracking RMS values improve, but peak heading error worsens. At 70 ms,
steering TV falls 22.2%/6.36%; 80 ms increases gamma 1.8 steering TV 2.45%. Actual heading TV rises
for both offsets/demands. Minimum recorded clearance stays 0.437314 m at the common initial state;
no clearance improvement or swept-body guarantee. Minimum reserve variable/70/80 is 0.667/0.635/0.625 s.
Variable authority latency 35–55 ms versus 70/80 ms; TVLQR continues throughout waiting.
C3 changes forecast target AND scheduler, so scheduling alone cannot explain the differences.

Recommend 70 ms as leading bounded-test candidate with 80 ms reliability comparator, not a
production choice. Review completed-commitment storage and mixed outcomes, then separately
authorize bounded measured deadline feasibility / matched variable C1 jitter control if useful.
No larger campaign or B comparison is launched. A remains default; B experimental;
P0/P1a/P1b unselected; C opt-in research only. No controller freeze, identification, LMPC,
adaptive codriver, opponent or energy work began.

Nine reviewed scientific figures, per-state metrics, protocol, ECDF, cycle/segment CSV and
provenance: docs/task007d/c/amended/. Raw archives remain ignored in results/task007d/c/amended/.
All 10,928 prior result size/mtime records and all 76 prior Task007D raw SHA256 values are unchanged; 452 of 460 old tracked files remain byte-identical, with only the eight authorized existing source/document files changed.

**STOP AFTER TASK007D-C. Await Secondary APEX / Engineering Orchestrator review.**

---

# Historical original C0 handoff (retained verbatim)

# APEX handoff — Task007D-C BLOCKED at C0 urgent-grid contract; stop for review

Read TASK007D_C_FIXED_HANDOFF.md, the 36-section TASK007D_C_RESULTS.md and
TASK007D_C_REPRODUCTION.md. Started on clean main
3564bb394c7f49cf430d6f0f976bea153a5da822. No runtime source, predictor, packet schema,
controller mathematics or production defaults changed. Delivery SHA/URL is in Git history and
the final response under the standing commit-and-push workflow.

C0 reproduced an explicit assignment stop gate with the existing isolated StraightPlanner,
straight chart and real NumPy plant: plan 1 releases at 0.100 s, an urgent request latches at
0.160 s while busy, and completion at 0.255 s immediately launches urgent plan 2. Every eligible
10–100 ms grid-aligned offset retains the 5 ms phase error; +70 ms gives target 0.325 s.
Existing immediate urgent release, exact release-plus-offset takeover and global 10 ms alignment
cannot all hold. A late fixed deadline would not cancel the running solve, so discarding its
result at completion does not remove the urgent-release conflict.

No workaround was applied: no rounding, deferred/suppressed urgent work, cancellation or parallel
solve. C0 fixed-mode implementation/tests remain incomplete; ECDF selection, C1 jitter, C2 miss,
C3 racing comparisons and all nine figures are NOT EXECUTED. Full regression is deferred because
it includes NMPC/multilap integration and C0 must clear before those simulations. This is not a
negative finding about fixed scheduling's physical performance; no such comparison occurred.

Verification: 68 focused tests passed (4 new conflict tests plus 64 retained), including the
unchanged pre-D2 default-A fingerprints. Scoped Ruff lint/format passed. Compact C0 provenance,
all-offset grid arithmetic and preservation evidence are under docs/task007d/c/. Ignored raw
unit-fixture chronology is under results/task007d/c/c0_urgent_grid/. All 451 other preexisting
tracked files, all 10,926 prior result size/mtime records and all 74 D3/D4/D5/D-P raw hashes
remain unchanged. Existing negative outcomes and figures remain preserved.

Required Engineering Orchestrator decision: revise the off-grid urgent contract. One candidate
for explicit approval is fixed-mode-only queued urgent release on the next global driver tick,
with pending solve/busy rules preserved. This changes urgent latency by up to one tick and was
NOT selected or implemented. Alternatively revise the exact-offset or grid-alignment condition.
After that review, resume C0 before C1–C3; no deadline candidate is selected yet.

A remains default; B experimental; P0/P1a/P1b not selected. C is not implemented in this blocked
delivery. No System Identification, LMPC, adaptive codriver, opponent/energy work or final profile
freeze began. **STOP AT C0. Task007D-C remains BLOCKED. Await Engineering Orchestrator review.**

---

# APEX handoff — Task007D-P offline prediction study complete; stop for review

Read TASK007D_LIGHTWEIGHT_PREDICTION_STUDY.md and compact docs/task007d/p/ (three figures,
per-state/input tables, benchmarks and provenance). Started on clean main
b1ab2205b1de0ff7a425de7adf68f7a1a376fbc3. Delivery SHA/URL is in the final report and Git
history under the standing commit-and-push workflow. No production code or old study changed.

A/P0/P1a/P1b/P2 were evaluated on 190 retained release contexts: 152 D4 and 38 supplementary
D3 gamma2, keeping A/B-controlled histories separate. All 950 forecasts are comparable; zero
failures, target exclusions or predicted center-boundary crossings. A/P2 reproduce 380/380
retained state/control outputs exactly. There are 170 node targets and 20 interior targets
(the first two releases per history); truth remains 180 recorded events and 10 labeled RK4
reconstructions. No new physical simulation or solver run occurred.

P1b uses existing TVLQR RK4 Jacobians and stored four-state gains in [e_y,e_psi,vy,r] order,
with constant speed/progress errors. It is an ideal unsaturated error approximation, omitting
nominal-flow defect, known-input forcing and delay/cross-coupling; it is not a validated
six-state predictor. All lightweight methods include causal committed-input replay and feasible
ideal future feedback, but their state/input pair is not guaranteed jointly dynamics-consistent.

Five fresh sequential SINGLE predictor-only workers measured 960 warm calls per method.
Median wall ms: A 7.394, P0 4.319, P1a 4.303, P1b 4.607, P2 8.986. Complete costs include
preceding-input preview and domain checks. P1b also needs 10.838 ms cold Jacobian compilation;
context matrix evaluation remains in each warm call. Observed worker threads [1], batch
CPU/wall about 0.999. Historical total preparation is about 61–67 ms; the 2.8–4.7 ms savings
are modest, not a controlled measurement of total preparation improvement.

Lightweight accuracy is substantially worse. R4_A lateral RMS A/P0/P1a/P1b/P2 is
0.000245/0.009417/0.009621/0.007084/0.000129 m. P1b yaw RMS is 1.26042 rad/s, versus
0.125324 A and 0.086552 P2. P1a sometimes improves P0 but does not dominate; later releases
remain weak. Near R4_B's clearance excursion, P1a/P1b lateral errors reach centimetre scale.
D5's retained B minimum clearance 0.102185 m and 0.022185 m remaining synthetic margin are
unchanged. Offline prediction accuracy does not establish closed-loop safety.

Verification: 89 focused tests (27 new, 62 retained) passed; scoped Ruff lint/format passed.
Three PNGs regenerate identically within the same environment and were visually reviewed.
Numerical exports reproduce byte-for-byte. All 430 other preexisting tracked files are
unchanged, as are all 61 D3/D4 file hashes and 10,912 prior result size/mtime records. Only
ignored results/.DS_Store metadata changed during the task; it is neither evidence nor staged.
Raw D-P results stay ignored; compact review artifacts only are committed.

Recommendation: none of P0/P1a/P1b for immediate closed-loop testing or Architecture C
integration. P1a is the simplest candidate for a separately authorized offline consistency
investigation if desired; do not silently invent missing dynamics. Keep A default and B
experimental. **STOP AFTER D-P. Task007D remains incomplete. Await Engineering Orchestrator
review. No Architecture C, production integration or further campaign is authorized.**

---

# APEX handoff — Task007D-D5 offline forensics complete; stop for review

Read TASK007D_D5_CAUSAL_REVIEW.md and compact docs/task007d/d5/. D5 analyzes retained D4
records only: no new forecast, solver/plant execution, campaign or controller/runtime edit.
Started on clean main feb7c706f3f4b16d2a50240f151070b57e9cf50e. Delivery SHA/URL is in the
final report and Git history under the standing commit-and-push workflow.

R4 minima reproduce exactly: A 0.22866129128417373 m at 1.865 s, s=11.454454794338089 m;
B 0.10218470460178081 m at 1.890 s, s=11.537880251173657 m. Both are right-limited in the
synthetic long_straight, with constant 0.55 m half-widths. B leaves 0.022184704601780805 m
beyond the unchanged 0.08 m margin. At B's minimum time the gap is -0.129529941 m; nominal
position contributes -0.129652013 m, tracking difference +0.000122072 m. At matched progress
the gap remains approximately -0.127621029 m. Width/progress alone do not explain the loss.
Nominal starts inherit the diverging physical states: this algebra does not prove a unique
upstream cause or a newly unsafe packet. Plan 18 inherits an already large lateral gap.

First chain verified: identical release context at 0.100 s, differing predicted x0/previous
input and optimized packet 1, acceptance at 0.160 s, acceleration split at 0.175 s, state
split at 0.180 s. Steering stays identical until the packet-6 request at 0.700 s applies at
0.715 s; subsequent heading/lateral separation grows. Full NLP/warm-start/internal forecast
traces are unavailable, so causal attribution to a single release remains unresolved.

Low-latency release 2 dominates aggregate A squared errors. Later B heading/lateral RMS
worsens in R1/R2/R3 on both host histories. Worst added absolute errors across those histories:
0.00229321 rad/s yaw, 0.000140944 rad heading, 0.0000128980 m lateral. These are above roundoff
but small absolute errors; ratios alone do not justify predictor changes. Unknown future
latency cannot explain zero-latency R1; held-curvature approximation/error cancellation is
a hypothesis, not an established cause. The large R4 clearance loss is a separate risk.

Verification: 15 focused offline tests pass; scoped Ruff lint/format pass. Export is byte-
reproducible. All 1,400 driver references, 152 handoff residuals and 152 retained active
forecast inputs match exactly; no chronology issue. All 40 D4 files retain SHA-256, all
10,913 prior results retain size/mtime, all other 417 prior tracked files are unchanged.
No raw archives committed. Existing D4 scientific gates remain clear; synthetic recorded
clearance does not certify continuous-time body safety or physical vehicle validity.

Recommendation: retain A default and B experimental. A separately authorized bounded C
investigation is scientifically reasonable, including legacy A to isolate fixed-handoff
effects. Do not select B automatically. A common-release checkpoint with full optimizer and
tracker traces is the minimum next diagnostic for causal attribution; it was not executed.
**STOP AFTER D5. Task007D remains incomplete. Await Engineering Orchestrator review.**

---

# APEX handoff — Task007D-D4 complete; stop for review

D4 ran exactly eight sequential SINGLE synthetic N8/gamma2 pilots, two seconds each:
A/B at planner/codriver delays 35/0, 35/5, 60/5 and 60/15 ms. Reused D3 35/15 ms evidence
without rerunning it. Read TASK007D_AB_TIMING_SENSITIVITY.md and docs/task007d/d4/.
Only pilot CLI/worker delay plumbing and offline analysis/tests were extended; all src/
modules, controller mathematics, estimator, scheduler and production defaults are unchanged.

There are 152 new comparable release contexts: 38 pending due-now, 114 future-pending,
zero no-pending. All active shadow forecasts exactly reproduce runtime NMPC inputs;
no forecast failures or missing targets. Existing isolated no-pending tests still pass.
All six aggregate RMS errors improve in every regime and both host histories, including
when the first runtime release is excluded. Thus aggregate benefit is not restricted to
15 ms driver latency or skipped ticks. This does not establish per-release superiority.

Important adverse findings: low-latency heading/lateral errors worsen on most later releases;
release 2 dominates their aggregate A squared error. An explicitly post hoc releases 3–19
check reveals RMS deterioration in several low-latency channels. R4-B minimum center
clearance falls to 0.102185 m from A's 0.228661 m, leaving only 0.022185 m above the frozen
0.08 m tracking margin, despite improved tracking RMS. No gate triggered, but this material
clearance loss must not be hidden by the favorable prediction averages.

All runs have common recorded coverage 0–1.995 s, 19 accepted handoffs, zero rejected packets,
boundary observations, solver/model failures, exhaustion or fallback; slack <9.1e-11 m.
Planner misses are zero; driver busy ticks are 0 for 0/5 ms and 100 for 15 ms. Readiness/target
mismatch is 18 ms (35 ms planner) or 43 ms (60 ms planner) initially, then zero. Accepted
handoff continuity and aligned prediction errors remain separate. First state divergences
occur at 0.145/0.150/0.170/0.180 s for R1–R4, after accepted packet authority and application.

Verification: 133 focused tests passed in 7.94 s (17 new plus 116 retained), scoped Ruff checks
passed, and repeat export is byte-identical. Raw evidence (~10 MiB) stays ignored under
results/task007d/d4; compact per-state/phase/timestamp data and source hashes are committed.
D3 and all historical evidence remain preserved. Started on clean main
784e86ff0aceb5f779b475fdfb6cf7d0d94912ec; delivery SHA is in the final report/Git history.

Recommendation: keep B as a research candidate, not yet the selected Architecture C predictor.
Authorize a separate bounded causal audit of low-latency release 2/3 regressions and R4-B
clearance loss before any refinement or adoption. **STOP AFTER D4.** Task007D is incomplete;
no Architecture C, production-default change, full lap or measured campaign is authorized.

---

# APEX handoff — Task007D-D3 complete; stop for review

D3 adds opt-in detached release capture and offline same-target A/B scoring. Architecture A
remains the default. No predictor, controller, plant, event scheduling or packet-authority
policy changed. Read `TASK007D_AB_PILOT.md` and compact `docs/task007d/d3` evidence.

Four sequential SINGLE imposed-delay pilots (gamma 2.0 and 1.8, A/B, 2s each) passed the
scientific stop gate. Fixed planner 35 ms/driver 15 ms gives 19 comparable pending releases per
run (76 total); no forecast failures or excluded targets. Offline active forecasts exactly
match runtime NMPC inputs. B reduces all per-state RMS values on each separate host history,
including about 47% yaw rate and 69% heading/lateral-offset error. Worst vx error can increase;
this is short synthetic pending-heavy evidence, not a universal or physical-validation claim.

Common physical coverage is 0–1.995 s. Zero observed boundary crossings, solver/model failures,
handoff rejections or authority issues; max slack <9.1e-11 m, reserve >=0.67 s. Imposed driver
latency causes 100 busy ticks per run; planner busy misses are zero. First forecast difference
is at 0.1 s, handoff 0.135 s, applied acceleration split 0.155 s, first state split 0.16 s. Timing and
per-state handoff-continuity diagnostics are separate from aligned target prediction errors.
Each run has 18 recorded targets and one labelled RK4 reconstruction, with zero bracket closure.

Verification: 116 focused tests passed in 7.40 s; scoped Ruff check/format passed. Capture on/off
preserves exact physical/solver/event/RK4 channels; old default-A fingerprints remain valid.
An initial gamma 1.8 fixture-path failure occurred before simulation and is preserved separately
from the successful retry. Raw ~4.8MiB is retained under results/task007d/d3; only compact
review evidence is committed. No prior B/C/C-R evidence was modified.

D3 started from clean main b27c0465f3cb1a13ad20152c17bcfadb37c2a8c4. Delivery SHA/URL is in
the final report and Git history under the standing commit-and-push workflow.
Recommend review followed by a separately authorized short A/B timing/coverage matrix,
including no-pending cases. **STOP: Task007D is not complete. Do not start Architecture C,
full racing or measured repetitions without the next Engineering Orchestrator instruction.**

---

# APEX handoff — Task007D-D2 complete; stop for review

Updated 2026-10-09. D2 integrates the existing committed-prefix predictor into
`AsyncRunner`/`TrajectoryPlanner` behind `AsyncConfig.committed_prefix_prediction=False`.
Only a real boolean is accepted. Explicit True enables Architecture B with the same
estimated target and variable-availability handoff; Architecture A remains the default.
Normal/urgent releases capture applied input, last application and any pending request/time
after the current codriver tick/skip. New same-time zero-latency work stays pending.
Startup, event ordering, model/RK4, packet acceptance, fallback and NMPC remain unchanged.

Read `TASK007D_COMMITTED_PREFIX_CONTRACT.md` for the D2 interface, telemetry and verification.
The existing readiness-state mismatch is not an aligned handoff error. Incompatible B
planner signatures fail explicitly; legacy planners still work when B is disabled.

Verification: 101 focused tests passed in 4.51s (16 D2 plus all 85 D1/related tests).
Default/explicitly disabled A exactly match the pre-D2 physical/chronology/solver-input
fingerprints. B capture, pending/zero-latency/urgent order, causal inputs, repeatability,
startup and buffer-authority cases pass. Scoped Ruff check/format passed. No measured
campaign was active before testing; no laps, benchmark repetitions or old-result exports ran.

Standing GitHub workflow is now in AGENTS.md: commit and push authorized verified work,
preserving unrelated changes; report SHA/branch/URL only after successful push verification.
This supersedes older commit-permission notes below. D2 started on clean main at
`4a7026eac13e2a5d976a0dfb2a6756dfa5de6afb`; delivery commit identity is in the final D2 report
and Git history. No force push or history rewrite is authorized.

STOP for Engineering Orchestrator review. Task007D is not complete; Architecture C and major
timing experiments remain excluded. Recommend a separately bounded review/validation plan
for A/B before any fixed-handoff implementation. Prior handoffs are retained below.

---

# APEX handoff — Task007D-D1 complete; stop for review

Updated 2026-10-09. Only D1 is implemented and verified. Task007D is not complete.
`ActuationPredictor.predict` now accepts optional immutable `CommittedControlPrefix`
release-known actuator state. It replays the one already-pending application with the
existing elapsed-time steering clamp, skips busy forecast ticks, then resumes causal
ideal-timing TVLQR forecasting on the release-active packet. At the target, due committed
applications precede return; same-time new feedback follows handoff and is excluded.

Read `TASK007D_COMMITTED_PREFIX_CONTRACT.md` for fields, capture phase, endpoint semantics,
causal limits and proposed later integration. `TASK007D_CURRENT_TIMING_AUDIT.md` remains
the pre-D1 audit. No AsyncRunner/planner wiring, Architecture B/C activation, fixed handoff,
model, cost, horizon, solver, packet, buffer, default or prior-result change was made.

Verified: 85 focused tests passed (37 new committed-prefix cases plus existing tracker,
async chronology and diagnostic timing cases); scoped Ruff check/format passed. Exact
pre-D1 golden outputs pass; four short comparisons against unchanged AsyncRunner pass.
No active measured campaign was found before testing; no laps or benchmarks were run.
Preexisting work remains in this dirty tree. Do not commit unrelated changes.

Next: Engineering Orchestrator review, then a separately authorized D2 opt-in integration
capturing applied/pending command state at planner release. Do not implement it automatically.
The accepted review candidate remains N8/dt0.1s/lambda0/gamma2 with frozen weights and TVLQR;
production defaults remain unchanged. Earlier C1–C4 handoff is retained verbatim below.

---

# APEX handoff — Task007C C1–C4 ready for final review

Updated2026-10-08. Task007C C1–C4 is COMPLETE and stopped for user review. Scientific experiments, reports,
physical-chronology checks and the inventory are complete. No experiment worker or measured
campaign remains active. No further implementation is authorized before this review.

## Start here

- `TASK007C_RESUMED_RESULTS.md`: original48-section scientific report, four-axis comparison,
  recommendation and bounded provisional operating-point evidence.
- `TASK007C_ARTIFACT_INDEX.md`: verified absolute links to reports, dashboards, sector zooms,
  physics plots, measured distributions, failures and raw evidence.
- `TASK007C_RESUMED_REPRODUCTION.md`: exact executable commands and finite-history rules.
- `TASK007C_MEASURED_RESULTS.md`: every measured run, outcome, coverage and distribution.
- `TASK007C_SUSTAINED_CONFIRMATION.md`: exact N6/N8 parity and24 separately reported lap segments.

Current user brief: attachment `6fa32293-b32a-4ccb-9110-ac5a34e1787d/Pasted text.txt`.
Original detailed brief/48-section requirement: `f3aef931-588b-4af1-be06-3450fc5a54cf/Pasted text.txt`.
Original Task007C gate-stop reports are historical; Task007C-R passed, and C1–C4 have now run.
Do not restart the grids or reopen the old gate as if this work were still unexecuted.

## Recommendation for review, not a production change

Retain alpha_vy=alpha_r=1, lambda0, dt0.1s and frozen100Hz TVLQR. Extend horizon only.
N8/gamma2 is the stronger current end-to-end review candidate: five measured completions,
heading TV8.179–8.417rad, tracking ey RMS1.261–1.307mm, measured planner mean55.52–56.47ms,
p95 68.15–69.57ms, planner demand0.554–0.560core-s/s. Minimum measured reserve0.570s.
No observed boundary/solver/fallback failure in those five runs. Occasional deadline misses
and frequent smaller steering corrections remain; do not claim perfect smoothness or a
hard-real-time guarantee. The demonstrated gamma2 point is not a certified continuous envelope.
Adjacent controlled N8 gamma1.8/1.9 results support review; N8 gamma2.1/2.2 lacks measured evidence.

N6 is the smaller broadly promising mathematical extension, but one of five measured gamma2
runs exhausted its trajectory. Its five gamma2.2 completions cannot erase that failure.
Gamma2.2 N6 also worsens on the third smooth sustained lap. Keep it as upper stress evidence,
not the fastest automatic envelope selection. All production defaults remain unchanged.

## Completed evidence

- C1:16 baseline fixed/smooth cells at gamma1.5–2.2 plus6 informative lambda2 screens.
- C2:36 initial grid cells plus4 follow-ups. Half-vy and weakened yaw costs are not robust.
- C3:18 primary horizon cells plus gamma1.9 and gamma2.2 supplemental coverage.
- C4:30 static-weight cells; nonmonotonic, chronology-dependent effects; no justified gate.
- Gamma2 retained-history matrix:25 records, including the rejected half-vy and lambda4 cases.
- Gamma2.1 matrix:15 records; gamma2.2:7 records (N6 five histories, N4 fixed/smooth stress).
- Fresh measured:20 records, five per gamma2 N4/N6/N8 and gamma2.2 N6. N4/N8 gamma2 and N6
  gamma2.2 each complete5/5; N6 gamma2 completes4/5. No unfavorable run is discarded.
- Eight sustained cases all complete three crossings without boundary/solver/fallback/deadline
  failures. First crossing starts at s_abs=1m; only the next TWO are complete geometric laps.
- Exact fixed N6/N8 repeats pass across physical/NLP channels; candidate control offsets use6(N+1).
- Four0.8s zero/injected checks pass physical chronology. Injection150ms planner/25ms driver
  yields4 planner/53 driver misses each, moving physics and application staleness.
- Native backend audits observe max1 process thread, N6/N8 CPU/wall0.9970/0.9993.
- Internal physics and measured worst-case dashboards/phase portraits exported and inspected.
- 533 full regression tests passed before later diagnostics;13 ablation tests,27 DARE checks,
  three current physics/extraction tests and Ruff checks passed. Runtime mathematics unchanged
  since those checks. `regression.log`, `focused_tests.log`, `physics_tests.log` retain evidence.

The measured all-formulation common prefix is1–97.042m because N6 failed before technical
entry. Do not compare its shorter whole-record TV with completed rolling segments. Common
progress tables and whole-record failure counts are separate. No finite trace is extended.

## Retained failures and causal check

Five formulation boundary rejections remain: baseline2.2 fixed (44 samples), combined(.25,.25)
fixed (159), zero-yaw smooth (62), half-vy E (59), lambda4 F (100). The latter two have unsafe
nominals, material slack and local position error below0.010m; no solver/deadline failure.
All are hash-bound in `reviewed_failures.json`; do not measure the rejected alpha/lambda variants.

Measured N6 gamma2 repetition00 stops at18.756621s outside the baseline fallback domain.
Pending plan182 succeeds in13 iterations but uses593.021ms wall versus118.649ms CPU; its
availability18.793021s exceeds the old trajectory end. Physics advances3.1085m during the
observed pending interval.5 planner/6 driver misses, no boundary or solver failure.
The wall/CPU gap's OS cause is unresolved; never discard it as a presumed external outlier.

Replaying that exact recorded history reproduces N6's physical and NLP channels exactly.
Transferred N8 remains valid until driver trace exhaustion18.760s, with0.196621s reserve and
no fallback. It is censored before the replacement completes, not a completed recovery test.
`measured_n6_failure_replay_parity.json` and `trace_measured_n6_exhaustion.json` retain evidence.
No invented driver tail or new fixed-handoff architecture was introduced.

## Preservation and finalization

155 formulation records, baseline parity and four latency cases total160 raw cases. The final
auditor PASSED and verified current runtime against case hashes, configurations/fixtures/native mode,
original B/C/CR hashes (675/293/1907 files), and event-level held commands, nonoverlap,
timestamped references and rate constraints. `provenance.json` inventories results/source/docs.
The previous disk interruption affected derived exports; raw evidence was verified and exports
regenerated. No prior results were deleted. Last checked free space was about7GiB.

Only approved alpha weights and compatible terminal construction change runtime mathematics
relative to resumption. Earlier task changes were already present in this dirty checkout.
Do not revert preexisting changes or commit without a new request.

## Deferred work: stop here

Review the48-section report and the horizon-only recommendation before further implementation.
No adaptive codriver, LMPC, Planning redesign, online SI, energy or opponents are authorized.
After formulation review, compare current variable availability, committed-control-prefix MPC
and fixed future30/40/50ms handoffs on the10ms codriver grid; document-only so far.

AFTER ONLINE SI IS IMPLEMENTED AND ACCEPTED: update the workbench for identified parameters,
spatial maps, uncertainty, residuals, nominal/identified predictions, learned grip and lap
comparisons. Then study estimation cost/scheduling/rate, asynchronous model adoption delay,
HIL/bench execution where available, sensor/actuator latency, missed updates and uncertainty
response. This mandatory future checkpoint remains in `PROJECT_ROADMAP.md`; do not implement it now.
