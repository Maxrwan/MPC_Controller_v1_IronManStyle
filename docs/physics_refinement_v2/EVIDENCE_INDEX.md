# Unified APEX scientific evidence index

Purpose: thesis-ready navigation and balanced design provenance, **not** a claim
that historical tests verify V2. Unless explicitly marked V2, entries use legacy
unrotated/tanh physics. Numerical results are reported under their original
conditions; failed and censored cases remain with their studies. No historical
campaign is rerun to populate this index.

Latest Primary acceptance and scoped freeze (2026-12-07):
[authoritative separate acceptance record](acceptance_20261207/primary_acceptance.json),
[scope and release identity](acceptance_20261207/README.md).
Scientific source remains exactly2d8697e; reviewed6014c1b and verified3ded3ee records
remain immutable. Conservative enriched5Hz and representative geometric gamma-2 10Hz
are accepted within their validated synthetic scopes; gamma-2 geometric5Hz remains
a feasible alternative. P4 remains blocked/adoption inconclusive. No physics rerun,
automatic selection, operational-default change or integration merge is implied.
Isolated A1 implementation/non-driving checks and protocol preparation are separately
authorized, while a new genuine closed-loop campaign still requires Primary approval.

Previous final Engineering Review and scoped formal Verification (2026-12-06):
[independent PASS](final_review_20261206/continued_independent/REVIEW.md),
[formal Verification PASS](verification_20261206/REPORT.md),
[per-check reuse](verification_20261206/APPLICABILITY.md),
[exact verified source/configurations](verification_20261206/RELEASE_IDENTITY.json),
[final evidence manifest](verification_20261206/EVIDENCE_MANIFEST.json).
Reviewed documentation6014c1b preserves scientific source2d8697e and all467 bound
files. ER-01 now correctly reports six urgent releases, two immediate/four deferred.
All histories and six original archives remain preserved. No numerical experiment
or pytest check was repeated; individually applicable prior checks and independently
rebuilt populations were reused. Scope remains conservative enriched5Hz and gamma-2
geometric10Hz, with geometric5Hz retained as a feasible tradeoff. P4 remains blocked.
Status **VERIFIED_AWAITING_ACCEPTANCE**; no acceptance, freeze, promotion or A1.

Previously completed representative validation and closure proposal (2026-12-05):
[results and limitations](gamma2_20261205/RESULTS.md),
[conservative evidence PASS](gamma2_20261205/conservative_independent/REVIEW.md),
[source readiness PASS](gamma2_20261205/readiness_independent/REVIEW.md),
[actual-cache disposition PASS](gamma2_20261205/motion_independent/REVIEW.md),
[complete identities/inventory](gamma2_20261205/validation_record.json),
[exact proposed source/configuration](gamma2_20261205/FREEZE_PROPOSAL.json).
P1/P2/P3 ran once at 2d8697e and passed two laps each. Gamma-2 cache generation
failed at an inadmissible trial; P4 remains NOT_RUN_INFEASIBLE with explicit
censoring and no retry. Prefer V2 10Hz geometric for gamma-2: 5Hz halves preparation
work but worsens lateral/prediction RMS20.0468%/35.9734%. Preserve conservative
5Hz enriched selection only within its independently confirmed scope. No universal
5Hz, empirical tire-accuracy, hardware, Pi/WCET, scientific-freeze or A1 claim.
Status WORK_COMPLETE_PENDING_REVIEW; formal Verification is separately proposed.

Previously completed V2 conservative delivery (2026-12-05):
[export recovery and completed conservative program](recovery_20261205/RESULTS.md),
[independent G5 recovery PASS](recovery_20261205/independent/REVIEW.md),
[complete remaining evidence](recovery_20261205/continuation_evidence.tar.gz),
[exact identities](recovery_20261205/validation_record.json).
G5 was independently accepted offline, preserving its original failed export / exit 1;
it was never rerun. E5/G10/D5/M5 each ran once and passed approved coverage/scientific/
evidence gates. Conservative enriched-reference adoption criteria pass: 62.2248%
lateral and 14.3774% prediction RMS improvements, 1.5483% iteration degradation.
Modest geometric 5/10 Hz differences, bounded diagnostic residuals, unfavorable
channels, timing overruns and all censored targets remain reported. Recommend
separate bounded gamma2 P1/P2/P3, conditional P4 with its own feasibility; none ran.
Status: WORK_COMPLETE_PENDING_REVIEW, without scientific freeze or deployment.

Earlier stopped V2 numerical delivery (2026-12-05):
[bounded conservative execution results](execution_20261204/RESULTS.md),
[complete retained evidence](execution_20261204/numerical_evidence.tar.gz),
[exact identities](execution_20261204/validation_record.json).
G5 completed a physical lap but failed during prediction export; its overall
disposition is FAIL_EXPORT. E5/G10/D5/M5 were not run and remain censored. Available
G5 metrics were assessed offline without altering production source or fabricating
pass receipts. Adoption/frequency comparisons are inconclusive, robustness is
untested, gamma-2 is not ready. Status: WORK_COMPLETE_PENDING_REVIEW. Earlier
execution-disabled statements below describe the respective historical deliveries.

## Source and applicability rules

Frozen science: `48adbdf64d492592d15e23c917aca71fa58aa8a5`. V2 branch parent:
`840df0c0d31173791c7f22ded70e2763ef8dcf34` (SIM-READY-V1, includes W1/Control
packaging). Study records below carry their own producer/revision/source hashes;
the index's `historical_sources.json` binds the exact inspected report bytes and
last report commits. A last documentation commit is not necessarily the original
experiment executable: consult the linked raw manifest for that identity.

Applicability after physics change:

- Geometry, units, state order, solver abstraction and execution/authority design
  remain relevant structural evidence. Their affected candidate paths still need
  focused regression and independent review.
- Tire feasibility, prediction accuracy, tracking, recovery, lap quality and
  optimization effort must be re-established with V2. No legacy numerical pass
  is inherited as a V2 behavioral pass.
- Historical host/Pi timing is descriptive evidence for what was executed there;
  it is not a V2 timing result, WCET bound or 5Hz qualification.
- Prototype design selection is not independent verification or scientific
  acceptance. Negative results stay visible even when a later gate passed.

## Model, numerics and baseline control

| Topic and retained source | Conditions, alternatives and quantitative evidence | Original disposition / V2 relevance |
|---|---|---|
| [Dynamic bicycle](../DYNAMIC_BICYCLE_SPEC.md), [linear tires](../LINEAR_TIRE_SPEC.md), [vehicle specification](../VEHICLE_MODEL_SPEC.md) | Independent vy/r states, axle aggregate stiffness, a_cmd=Fx/m, quasi-static loads. Legacy deliberately omitted front force rotation; linear law is unsaturated and mu diagnostic only | Foundational conventions retained; force/body balance and tire law replaced explicitly for V2 |
| [Combined-grip specification](../GRIP_LIMITED_TIRE_SPEC.md), [Task006.1 handoff](../TASK006_1_HANDOFF.md) | Tanh lateral envelope and wheel-frame normal-load-proportional longitudinal split; hard |Fx|<(mu Fz) domain, independent NumPy/CasADi checks | Engineering envelope, never a measured Pacejka/Fiala model. Historical configuration remains reproducible; V2 changes law/allocation, so no physics validation carries over |
| [LQR baseline](../LQR_BASELINE_SPEC.md) | Separate linear design and nonlinear plant; perfect state,100Hz controller/200Hz plant;1/2/3m/s scheduled DARE, CG geometry | Supports simple feedback architecture within its old domain. Does not establish V2 fallback or physical safety |
| [NMPC specification](../NMPC_BASELINE_SPEC.md), [formulation](../MPC_FORMULATION.md) | Symbolic model distinct from NumPy plant; stage-domain guards, speed/input/rate/corridor constraints, independent feasibility audit | Numerical/architectural separation retained; new domain and all revised force calculations require fresh checks |
| [Parameter study](../NMPC_PARAMETER_STUDY.md), [all tables](../NMPC_PARAMETER_STUDY_RESULTS.md), `results/mpc_parameter_study/` | Screening N8/10/12/15/20/25 at20Hz,1s/short horizons and integration resolution. N8 zero-latency lateral RMS0.00402081m, solve p950.0375035s vs N20 RMS0.00611666m/p950.144987s. RK4 one/two substeps rejected (scaled errors0.628879/0.0655278); three substeps at0.05s passed0.00682931;10Hz three-substep cases were rejected and four-substep anchor retained | Supports retaining numerical fidelity and treating timing/quality together; V2 DOP853 check replaces, rather than assumes, applicability |

## NMPC design choices, terminal penalty and solvers

| Topic | Successful, unsuccessful and alternative evidence | Decision and limits |
|---|---|---|
| Horizon/discretization, [resumed C1-C4 review](../TASK007C_RESUMED_RESULTS.md), [physics audit](../TASK007C_PHYSICS_REVIEW.md), `results/task007c_resume/` |155 formulation configurations/160 async cases. Gamma2 N4/N6/N8: accepted step4 ey RMS about0.0245-0.0265/0.02316-0.02318/0.01744-0.01999m. N6 measured4/5 completions with one trajectory-exhaustion failure; N8 5/5, rolling time30.932-30.963s. N4 heading-TV12.135-19.107rad vs N8 8.179-8.417rad. N6 gamma2.2 is a distinct upper-stress case | N8's smoother/accurate synthetic behavior supports preserving N8/H0.8s, not shortening it for compute. Revalidate revised model; full-lap failure/censoring not discarded |
| Objective weights, [Task006.2](../NMPC_PARAMETER_STUDY.md), Stage E tables | Lateral multiplier2 reduced RMS3.066→2.770mm but worsened speed0.01932→0.02575m/s. Speed multiplier2 improved speed0.01302m/s with lateral3.090mm. Combined lateral2/speed2:2.787mm/0.01737m/s. R half:3.004mm/0.01674m/s | Retain lateral2, other multipliers1 for this assignment; no claim of global optimality or V2 retuning |
| Terminal scale, same study Stage F | Scales0/.5/1/2 yielded lateral22.84/4.120/2.770/2.888mm. Removing terminal penalty passed broad nominal envelope but degraded short-horizon lateral quality without meaningful compute benefit | Keep scale1 as heuristic; no invariant set/equality, no nonlinear/asynchronous stability guarantee. These are old-physics comparisons, not proof V2 terminal schedule is best |
| Solver/Hessian choices, Stage G | Max40, tolerance1e-6/1e-8 retained feasibility. p9514.70/13.15/13.14ms vs13.16ms baseline. Warm flag13.01ms is within variability. Limited-memory Hessian39.20ms p95/~20.8 iterations vs exact/~9 | Exact Hessian/options and warm start retained; no FATROP/acados/native optimization authorized here |
| Candidate confirmations, same study | C exact-Hessian measured oval two laps: lateral4.147mm,p9515.85ms,zero misses; A limited-memory6.878mm,p9548.80ms,1.23% misses. N20 reference failed at2s with70.73% misses.25/45/60ms injections completed with4.797/6.914/9.174mm lateral RMS; one wall-time solve261ms persisted under fixed injected delay | Preserve distinction between imposed physical latency and descriptive host duration; don't rank a nanometer-scale screening tie over compute evidence |
| Native threading, [study](../NMPC_MULTITHREADING_STUDY.md), [results](../NMPC_MULTITHREADING_RESULTS.md), `results/mpc_threading_study/` | Fresh-process backend/native-control and observed CPU/thread audit; environment variables alone insufficient. Current Mac recommendation SINGLE | Retain SINGLE and serialized measurements; no speedup claim from this assignment |

## Asynchronous control, references, recovery and prediction

| Topic/source | Evidence including unfavorable observations | Applicability |
|---|---|---|
| [Async specification](../ASYNC_PLANNER_CODRIVER_SPEC.md), [results](../ASYNC_PLANNER_CODRIVER_RESULTS.md), `results/async_planner_codriver/` | Measured async RMSey0.0039m, no fallback;150ms injection retained uninterrupted tracking despite162 planner misses.250/450ms injections exhausted reserve and entered fallback. Synchronous100/150/250/450ms failed;60ms completed. Disturbance feedback RMS0.0072m vs playback0.0079m | Supports continued tracking during solving and distinct deadline counters, not immunity to arbitrarily long delay. V2 exercises0/60/measured/250ms anew |
| [TVLQR/local MPC study](../LINEAR_MPC_CODRIVER_STUDY.md), [tables](../LINEAR_MPC_CODRIVER_RESULTS.md) | TVLQR nominal active-packet ey RMS~0.0004m vs local MPC~0.0003m, but p95 tracker compute~1.2ms vs~3.1ms. TVLQR disturbance recovery0.4700s vs local MPC0.4627s. Replay local MPC has QP/deadline fallback events; TVLQR stress retained no global fallback | Retain100Hz TVLQR; reduced feedback is an engineering approximation, not stability proof. V2 Jacobians are regenerated from revised dynamics |
| [Planning interface](../TASK007A_RACING_REFERENCE_INTERFACE.md), [results](../TASK007A_RESULTS.md), `results/task007a/` | Conservative synthetic comparable-lap racing lateral RMS0.0063/0.0065m, heading0.0157/0.0158rad, speed0.1359/0.1360m/s. Hairpin lateral0.0181m vs long-straight0.0040m. Zero/injected supporting checks retained | Planning body-vx/course-tangent contract is explicit; original geometric pseudo-reference is not dynamically exact. V2 preserves path/speed and compares enrichment |
| [Progress/aggression](../TASK007B_RESULTS.md), `results/task007b/selection.json` | Gamma1 lambda2 improved comparable mean59.012767→58.798913s (0.362%). Gamma2 lambda0/1/2 mean31.495342/31.501700/31.581479s: no sustained benefit. Gamma2.5 lambda1 rejected oscillations; lambda2 rejected0.027471m slack/0.060095m clearance. Peak beta reached0.490rad in rejected screen | Progress remains disabled for V2. Do not cherry-pick fast startup or high-demand failures as acceptance. No adaptive switching |
| [Prediction/timing audit](../TASK007D_CURRENT_TIMING_AUDIT.md), [D5 forensics](../TASK007D_D5_CAUSAL_REVIEW.md), D3/D4 raw contexts | Architecture B R4 same-time clearance loss-0.129530m; nominal lateral difference-0.129652m, tracking contribution+0.000122m. Low-latency forecast regressions were small but nonzero; causal interpretation remains limited | Retain Architecture A nonlinear prediction, distinguish accuracy from downstream trajectory-quality sensitivity and actual accepted authority |
| [Lightweight prediction](../TASK007D_LIGHTWEIGHT_PREDICTION_STUDY.md), `docs/task007d/p/`, `results/task007d/p/` |190 immutable contexts,950 forecasts; A/P2 reproduced380/380 outputs exactly. P0/P1a/P1b saved median~2.8-3.1ms vs A and4.4-4.7ms vs P2, but lost state accuracy; no new plant simulation/solver run in that study | None selected for immediate closed-loop replacement. V2 keeps nonlinear delay compensation; no computational Track A work |
| [Fixed-handoff follow-up](../TASK007D_C_RESULTS.md), [CX results](../TASK007D_CX_RESULTS.md) | Baselines `c56e509...` and `77ba86f...`; audits distinguish original failures, changed authority policies, source-compatible reuse and later pending review | Historical workflow/policy evidence, not authorization to alter packet semantics. New V2 composition preserves existing authority |
| [SIM-READY handoff](../sim_ready/FINAL_HANDOFF.md), [closure](../sim_ready/CLOSURE_VERIFICATION.md) | Delivery840df0c; reviewed executableb66788b. One bounded Levine2s offline case:20 genuine solves,19 recurring accepted handoffs,200 tracker decisions,100 genuine20ms plant steps/400 original5ms substeps; no misses/rejection/fallback. Max lateral4.908e-5m,min clearance0.283183m,max slack9.092e-11m | Demonstrates packaged old-source interface/chronology under its gate. Does not verify V2 or external Gym physics. V1 export/claims unchanged |

## Raspberry Pi computational evidence

The later Pi records live on preserved branch `codex/pi-compute-load-test`, not
in SIM-READY ancestry. Inspect the exact
[Pi review at ae3444e](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/ae3444e/exports/pi_compute_benchmark_v0/reviews/pi5_20261128/PRIMARY_REVIEW.md)
and its input/identity manifests; package delivery
`2a6597410309a187ddbfd1ce393dcc09af71a7bb`, frozen science48adbdf.
The reviewed source record is preserved separately in this task's source index;
large vendor/run trees are not imported into this branch.

Submitted Pi5 Model B Rev1.1, Cortex-A76, one repetition of three2s synthetic
gamma2 windows, Python3.12.14/CasADi3.8.1/NumPy2.5.3/SciPy1.18.1, ondemand
1500-2400MHz limits (actual frequency not sampled), containerized Linux ARM64.
All23 recurring **full preparations** exceeded100ms: mean206.083ms,
p95245.297ms,max252.114ms. IPOPT alone mean72.007ms,p9590.303ms,max96.572ms.
35/57 nominal planner opportunities were skipped (61.4%); all three windows
completed without solver failure, tracker miss, fallback or rejected handoff.
Total validated tracker request mean2.713ms,p952.821ms,max3.075ms.
One self-check solve is excluded from those closed-loop populations.
This is submitted hardware-specific artifact evidence; this task did not access
the live board.10Hz full preparation was unmet.5Hz is **not** established by
these observations, since some old preparations already exceeded200ms; V2 adds
different model/preprocessing work. Thermal/WCET/physical deployment remain open.

## V2 evidence (fresh, unreviewed)

See [WORK.md](WORK.md) and `validation_record.json` for the reached protocol gates,
actual cases, negative results, tests and source bindings. Raw V2 data live only
under `results/physics_refinement_v2/`; compact retained evidence is bundled with
this delivery. The archived legacy studies above are design provenance;
only these newly executed records support candidate numerical conclusions.

## Corrective implementation evidence after 88ddfe3

Primary accepts the mathematical direction for continued synthetic development,
not scientific freeze. [Corrective WORK](corrective/WORK.md) and the
[admission contract](corrective/ADMISSION_CONTRACT.md) describe the narrow
initial-progress restoration with original raw-output preservation and a second
full NLP/bounds validation. The mathematical source/configuration members remain
byte-identical to 88ddfe3; see [corrective validation](corrective/validation_record.json).

Fresh focused checks: 203 passed (one upstream warning), plus 4 overlapping
execution-gate tests after direct-entry blocking. One headless GUI test covers
all five prepared cases with numerical APEX imports forbidden. The preserved
first test attempt had 17 passes/1 test-fixture failure, corrected without changing
mathematics or tolerances. The retained negative-progress packet is replayed with
explicit zero admissible slacks because original solver slacks were not saved;
new diagnostics preserve the full numeric solver output. This is a regression
fixture, not a replayed genuine optimization or replacement lap.

The corrected worker and additive GUI remain execution-disabled. No G5/E5/G10/D5/
M5 replacement case, new reference generation or gamma2 run was launched.
[Remaining protocol](corrective/EXECUTION_PROTOCOL.md) retains original thresholds,
uses one common physical initial state at 0 and identifies the minimum subsequent
Performance Synthetic V1/V2 gamma2 comparison. Conservative unit/window evidence
does not establish near-limit behavior, physical accuracy, Pi feasibility or
formal stability. Independent review and separately authorized execution remain.


## Final execution-contract correction after independent review

Primary accepted the CHANGES REQUIRED review of d0bfe9b and authorized bounded
corrective WORK only. [Resolution and evidence](final_contract/WORK.md) covers
case-specific physical completion, V2-only immediate model-invalid handoff stops,
early original-output retention, durable partial/timeout records and explicit
identity-bound retained reference_final selection. The reviewed admission and
13 scientific source/config bindings are unchanged. The Primary-selected original
accepted fourth-step lateral RMS and zero/missing denominator policy are explicit.

250 affected focused tests and one GUI AppTest passed. Earlier new injected-fixture
interpolation assertion failures are retained. The new archive also retains labeled
injected failure/timeout and short-unit reconciliation artifacts, not replacement
racing observations. Original archives and all 76 indexed raw artifacts remain
preserved. See [targeted review handoff](final_contract/REVIEW_HANDOFF.md) and
[identity record](final_contract/validation_record.json). No replacement case,
reference regeneration, gamma2 campaign or formal/scientific acceptance occurred;
case entry remains closed pending separate review and Primary authorization.
