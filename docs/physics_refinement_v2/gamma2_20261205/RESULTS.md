# Representative racing results and formulation closure proposal

**WORK_COMPLETE_PENDING_REVIEW.** P1/P2/P3 each completed the prescribed two laps
once and passed all scientific, completion and evidence gates. P4 is
**NOT_RUN_INFEASIBLE**: the single unchanged offline cache attempt failed at an
inadmissible trial; no enriched gamma-2 reference or adoption conclusion exists.
No case was retried, and no conservative experiment was repeated.

Recommend the corrected V2 force rotation, reduced Pacejka/circle law and single
SID-ready parameter registry. Prefer **10 Hz / geometric for this gamma-2 reference**.
Retain **5 Hz / exact enriched cache for the separately validated conservative
reference**. Gamma-2 5 Hz is a feasible lower-preparation alternative with observed
quality loss; the intended universal 5 Hz preference is not supported by these data.
This is a scoped scientific proposal, without operational default change or freeze.

## Exact execution and independent gates

- Frozen historical V1: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
- Independent conservative PASS: exact `c19d98c01c90ee5b16cc8e41d2c82b4addd56001`,
  [report](conservative_independent/REVIEW.md); no rerun.
- Gamma-2 source-readiness PASS: exact `1bf5e1aa797ddc172fba506b833cdeef611ae51a`,
  [report](readiness_independent/REVIEW.md). The initial 45dbee cache-observer
  finding and its correction remain retained; 11 affected checks passed.
- Single CACHE executable: `5736dfc605b32c6e628b337b9fbca2186fa31776`.
  [Actual-cache PASS](motion_independent/REVIEW.md) accepts the retained failed
  optional prerequisite, preserving original exit 2 and barring P4.
- All three moving cases: **`2d8697ed5ccb0decc8ec02979328808ae48e1c74`**.
  Activation changed only evidence/authorization metadata. All 467 reviewed
  execution source/configuration/test hashes remain unchanged.
- Branch: `codex/physics-refinement-v2`; containing delivery adds retained-data
  assessment and documentation, not another scientific execution.

Primary's [assignment](PRIMARY_AUTHORIZATION.txt), [resource amendment](RESOURCE_APPROVAL.txt)
and [predeclared execution contract](EXECUTION_CONTRACT.md) remain the authority.
The original Planning package is `configs/planning/task007b/gamma_2p000`; all five
constituents are bound. Advisory warnings for lateral reserve, steering/rate and
acceleration/braking remain. Planning was not regenerated or slowed.

Common state in `[vx,vy,r,e_psi,s_abs,e_y]` SI order:
`[5.26953050918,0,1.1130095439223733,-0.09678921322589984,0,-0.0815680079953]`;
common preceding command `[0,0]`. Identity
`dc47ced1cb8e6b01537b893877c33f89170317dc325b59f654420591a0160659`.
Fresh workers reset all controller/tracker/warm-start/buffer/estimator/packet state.
Gated startup includes the original synthetic preposition convention; this is not
physical rolling-start qualification. These are new zero-origin reconstructions,
not exact reproduction of historical s=1 runs.

P1 retains V1 vehicle/tire equations with the separately identified reviewed
admission/type/injection wrappers. P2/P3 retain authoritative V2 equations.
N8, dt0.1 s, RK4x4, costs, solver/tolerances, terminal penalty, nonlinear A delay
predictor, 100 Hz TVLQR, reserves/authority and input/domain limits are unchanged.
P1/P2 share 10 Hz nominal release opportunities and per-release 35/55/45/25 ms
availability; P3 uses 5 Hz with the same pattern. All use imposed 5 ms tracker
latency and an 80 s physical ceiling. Physical motion is not paused for solving.

## Whole confirmed run and individual laps

Primary populations include startup and the complete confirmed two-lap run;
individual laps clip the same quadrature at reconciled crossings. The small
final native step needed to confirm crossing is retained in whole-run statistics.
No favorable lap or alternate sample population replaces the declared primary.

| Case | Lap 1 s | Lap 2 s | ey RMS m | heading RMS rad | vx RMS m/s | selected prediction RMS m | mean iterations | preparations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 | 31.136211 | 31.147852 | 0.02931346 | 0.07076262 | 0.34698734 | 0.02181178 | 12.231140 | 623 |
| P2 | 31.172119 | 31.192479 | 0.02106862 | 0.06528352 | 0.35109676 | 0.01800993 | 12.083333 | 624 |
| P3 | 31.164701 | 31.215590 | 0.02529220 | 0.07254740 | 0.35963518 | 0.02448871 | 12.129338 | 317 |

| Case / lap | ey RMS m | heading RMS rad | vx RMS m/s | fourth-step ey RMS m | eligible targets | mean iterations |
|---|---:|---:|---:|---:|---:|---:|
| P1 / 1 | 0.02111284 | 0.06399800 | 0.34429827 | 0.01735566 | 307 | 12.163462 |
| P1 / 2 | 0.03567459 | 0.07693190 | 0.34964623 | 0.02544586 | 312 | 12.299035 |
| P2 / 1 | 0.02192340 | 0.06534800 | 0.34911486 | 0.01814904 | 308 | 12.115385 |
| P2 / 2 | 0.02017839 | 0.06521863 | 0.35306243 | 0.01787153 | 312 | 12.051282 |
| P3 / 1 | 0.02208690 | 0.06785604 | 0.35405881 | 0.01933423 | 155 | 12.114650 |
| P3 / 2 | 0.02813182 | 0.07694375 | 0.36507412 | 0.02860983 | 160 | 12.143750 |

P1 versus P2: whole-run lateral RMS improves **28.1265%**, prediction RMS
**17.4303%**, heading RMS **7.7429%**, and mean iterations **1.2084%**. Speed RMS
worsens **1.1843%**; the second lap is 0.044627 s slower (about 0.1433%).
This is not uniform improvement: first-lap lateral/prediction errors are slightly
worse in V2, while the subsequent technical-section transient is much smaller.
The respective synthetic plants differ. These results support the complete V2
controller/model configuration; they do not measure empirical tire-model accuracy
against a common physical vehicle.

P2 versus P3: 5 Hz reduces preparation count **49.1987%** and total optimizer
iterations **49.0053%**, but worsens whole-run lateral RMS **20.0468%**, prediction
RMS **35.9734%**, heading RMS **11.1267%**, speed RMS **2.4319%**, and mean iterations
**0.3807%**. Second-lap lateral/prediction errors worsen about 39.4%/60.1%.
Both cases pass the predeclared hard gates. No retrospective frequency cutoff is
invented: the 10%/10% rule belongs to reference adoption, not frequency selection.
The transparent tradeoff favors 10 Hz for the representative geometric reference.
P2/P3 are distinct release-frequency operating points, not identical timing histories.

## Prediction definition, coverage and censoring

Use the established Task007C accepted-packet method: actual lateral position minus
original nominal node 4, at original nominal origin +0.4 s. Actual acceptance time
never replaces the origin; nodes are not renumbered. Startup packet is included
consistently. Truth interpolation never extends beyond the last recorded state.
This is realized closed-loop prediction, including later replanning and tracking,
not pure open-loop model accuracy.

| Case | accepted packets | eligible fourth steps | excluded | last recorded truth s | actual target progress range m |
|---|---:|---:|---:|---:|---|
| P1 | 623 | 619 | 4 | 62.280000 | 2.094242–309.298559 |
| P2 | 624 | 620 | 4 | 62.360000 | 2.094611–309.412381 |
| P3 | 317 | 315 | 2 | 62.380000 | 2.091578–308.861784 |

Every exclusion is an accepted tail packet with a target after recorded termination;
there are no selectively removed interior targets. Exact plan IDs, target times and
reasons appear in [analysis.json](analysis.json). There are 1,554 eligible targets /
9,324 individual state-channel errors, retained in the original case summaries in
the complete archive. All eight equal spatial bins are populated on both laps.
P1/P2 have near-matched native coverage (619/620 targets); P3 has the deliberately
lower native frequency (315), not a resampled identical packet population.

| Case / lap | eligible counts in spatial bins 1–8 |
|---|---|
| P1 / 1 | 31, 51, 34, 36, 34, 46, 38, 37 |
| P1 / 2 | 35, 51, 35, 36, 33, 46, 39, 37 |
| P2 / 1 | 31, 51, 34, 36, 34, 46, 39, 37 |
| P2 / 2 | 35, 51, 34, 36, 34, 46, 39, 37 |
| P3 / 1 | 15, 26, 17, 18, 17, 24, 19, 19 |
| P3 / 2 | 18, 26, 17, 18, 17, 26, 20, 18 |

All six prediction RMS channels, in canonical order:

| Case | vx m/s | vy m/s | r rad/s | e_psi rad | s_abs m | e_y m |
|---|---:|---:|---:|---:|---:|---:|
| P1 | 0.04652609 | 0.04284598 | 0.25038814 | 0.03330582 | 0.00852090 | 0.02181178 |
| P2 | 0.04424565 | 0.03592400 | 0.20910610 | 0.02511645 | 0.00805124 | 0.01800993 |
| P3 | 0.03694284 | 0.04563636 | 0.30062947 | 0.03615526 | 0.00800791 | 0.02448871 |

P3/P4 adoption is **INCONCLUSIVE_PREREQUISITE_UNAVAILABLE**. No P4 packet, lap,
metric or favorable coverage subset exists. The original >=10% improvement in one
of lateral RMS/prediction RMS/mean iterations, <=10% degradation in both others,
startup, zero-denominator and missing-metric policies remain unchanged. The
conservative G5/E5 adoption remains separately supported by its independent PASS.
No changed enriched heading target is used as an identical-target heading comparison.

## Physical domain, commands and optimizer admission

All cases had zero boundary violations, fallback, rejected handoffs, solver failures
or physical codriver misses. The independent NumPy plant and CasADi prediction stayed
separate. Actual command extrema and rate are below; startup preposition is reported
separately in analysis, not counted as a physically qualified initial actuator ramp.

| Case | front / rear peak utilization | peak beta rad | peak yaw rad/s | min clearance m | delta min / max rad | a min / max m/s² | max moving steering rate rad/s |
|---|---|---:|---:|---:|---|---|---:|
| P1 | 0.882787 / 0.885583 | 0.147278 | 3.291791 | 0.328818 | -0.386535 / 0.345969 | -2.200775 / 2.000000 | 1.000000000000 |
| P2 | 0.845481 / 0.869826 | 0.134725 | 3.279670 | 0.328344 | -0.367667 / 0.299412 | -2.218068 / 1.536336 | 1.000000000000 |
| P3 | 0.896671 / 0.888214 | 0.182363 | 3.324270 | 0.323968 | -0.372619 / 0.332590 | -2.235657 / 2.000000 | 1.000000000000 |

Maximum observed combined utilization is 0.896671; no claim beyond that demand is
supported. Positive axle loads and Frenet denominator stayed within the unchanged
model domains (all extrema and force-balance bookkeeping residuals are in analysis).
Residuals validate each implemented law's bookkeeping, not common physical truth.
Steering total variation is 18.1490 /16.6064 /19.0885 rad for P1/P2/P3: P3's
lower planning frequency did not reduce steering activity. P3's beta reaches
0.182363 rad, compared with P2's 0.134725 rad.

| Case | optimizer successes | mean / p95 / max iterations | max NLP residual | max slack m | initial-progress restorations |
|---|---:|---|---:|---:|---:|
| P1 | 623 | 12.231140 / 17 / 21 | 9.582e-08 | 9.092e-11 | 1 |
| P2 | 624 | 12.083333 / 17 / 21 | 9.906e-08 | 9.092e-11 | 1 |
| P3 | 317 | 12.129338 / 17 / 21 | 6.603e-08 | 9.092e-11 | 1 |

Every original output passed raw full-NLP feasibility before admission; restored
full-NLP and downstream physical checks all passed. Original float64 decisions,
solver statistics and feasibility reports are retained before packet construction.
Each case restored only the startup initial-progress coordinate (roundoff near
negative 1e-56) under the reviewed mechanism. No state, equation, physical domain or
solver tolerance was weakened. Scientific slack <=1e-6 m is satisfied by ~9.1e-11 m.
These successful outputs do not replace the focused invalid-output rejection tests.

## Named sectors and transitions

The original Planning sector boundaries are used. These are native left-held time
weights with bounded spatial endpoints, not selected peaks or a new pass threshold.
Full startup/subsequent sector tracking, utilization, beta and yaw/steering observations
are retained in analysis. Subsequent-lap lateral RMS:

| Sector | P1 m | P2 m | P3 m |
|---|---:|---:|---:|
| long_straight | 0.008924 | 0.009168 | 0.009358 |
| hairpin | 0.050798 | 0.051837 | 0.050155 |
| acceleration_zone | 0.017585 | 0.017297 | 0.019706 |
| medium_corner | 0.013489 | 0.013893 | 0.014906 |
| fast_sweeper | 0.009809 | 0.010242 | 0.012426 |
| direction_change | 0.018364 | 0.018732 | 0.018310 |
| second_straight | 0.008616 | 0.008932 | 0.009807 |
| technical_section | 0.069993 | 0.019774 | 0.048122 |
| return_complex | 0.016523 | 0.016487 | 0.017756 |

P2 substantially reduces P1's subsequent technical-section transient (69.993 mm to
19.774 mm), while its hairpin RMS is slightly worse. P3's technical RMS rises to
48.122 mm and fast-sweeper RMS also rises; direction-change RMS slightly improves.
No aggregate result is presented as uniform sector improvement.

P1/P2 had 622/623 recurring releases, no urgent triggers and no skipped planner
opportunities. P3 had 316 recurring releases: six urgent releases (two immediate
and four deferred after busy triggers), six urgent triggers (four while busy),
and one skipped fixed opportunity at t54.0 s during
an imposed-availability preparation. This is retained, not a tracker miss or a
failed case. The original urgent policy and packet authority were not altered.
Minimum trajectory reserves were 0.667 /0.667 /0.567 s. Nominal packet jumps and
actual rate-limited command histories remain separate and fully retained.

## Controller computation and evidence overhead

All durations below are descriptive host measurements. The imposed 35/55/45/25 ms
physical preparation availability and 5 ms tracker latency are independent of
measured compute. These experiments do not qualify Pi timing, WCET or realtime.
Startup is excluded from this recurring-computation table and retained separately.

| Case | solve mean / p95 ms | preparation excluding evidence mean / p95 ms | instrumented preparation max ms | evidence per preparation mean ms | recurring preparations |
|---|---|---|---:|---:|---:|
| P1 | 31.124 / 42.264 | 55.393 / 66.275 | 71.347 | 0.992 | 622 |
| P2 | 36.958 / 50.707 | 61.881 / 75.394 | 81.994 | 1.122 | 623 |
| P3 | 37.089 / 50.546 | 62.150 / 75.868 | 96.889 | 1.119 | 316 |

| Case | tracker total mean / p95 / max ms | descriptive tracker >10ms | physical tracker misses | worker wall / CPU s | all evidence writes s | release capture s |
|---|---|---:|---:|---|---:|---:|
| P1 | 1.600 / 2.258 / 20.025 | 2 | 0 | 184.099 / 183.010 | 2.205 | 0.427 |
| P2 | 1.588 / 2.271 / 6.811 | 0 | 0 | 187.506 / 186.399 | 2.312 | 0.428 |
| P3 | 1.594 / 2.273 / 20.267 | 1 | 0 | 163.787 / 163.006 | 1.351 | 0.219 |

The 20 ms tracker outliers in P1/P3 remain, despite zero imposed physical misses.
The write-time subtraction covers the recorded evidence timers; it is not a
paired instrumentation-free run or an exact partition of every observer overhead.
No recurring preparation exceeded its nominal 100/200 ms period on this host,
but the injected-availability mechanism does not turn that observation into a hard
deadline guarantee. Setup, propagation and post-run assessment contribute to worker
wall/CPU; those totals are not controller preparation. Prediction/gain/preview,
startup, CPU and write distributions are retained separately in analysis.

Every numerical dispatch used a successful fresh preflight, fresh SINGLE worker and
owned guard. Review processes had exited before dispatch; no correctness tests or
reporting workload overlapped a case. No retry, replay extension or changed matrix.
The approved limits stayed cache180 s/moving600 s, aggregate1 GiB, per-journal512 MiB
and free-disk floor1 GiB, with 5 GiB pre-dispatch reservation. All original exits,
preflights, disk samples/minima, peak RSS and complete raw evidence are retained.
Task results total **626,749,324 bytes**, below the approved 1 GiB ceiling.
The complete [archive](numerical_evidence.tar.gz) is **70,632,913 bytes**, contains
83 members /338,175,555 uncompressed bytes, and all member hashes match the original
files. SHA-256: `00a803d2ef3623b350b4a64e53a9338bb4c3610f80f67eb2b86fb1685d02704a`. Free disk after archive creation
was 10,631,634,944 bytes. The [validation record](validation_record.json) inventories
all exact member/source identities. Evidence monitoring is polled, not a continuous-byte/WCET guarantee.

## Selection, limits and remaining gate

Propose the exact source/configuration set in [FREEZE_PROPOSAL.json](FREEZE_PROPOSAL.json):
corrected force rotation and reduced Pacejka/circle, one SID-ready synthetic registry,
unchanged N8/RK4x4/terminal formulation/TVLQR and nonlinear A predictor. Use gamma-2
P2's 10 Hz geometric configuration for the representative operating point; use the
previously accepted exact conservative enriched cache at 5 Hz only in its validated
scope. P3 is retained as a feasible lower-compute tradeoff, not promoted as equivalent.
P4 remains blocked without altering its method or thresholds. No adaptive policy is
added. This recommendation does not change default operational recovery/authority.

There is one synthetic realization per configuration, not repeated-trial statistical
validation. No measured tire/vehicle accuracy, hardware safety, external Simulation
integration, near-friction-limit claim, robustness transfer to gamma-2 enrichment,
recursive feasibility or formal stability is established. Terminal scale1 remains
a historical useful penalty, not a certified terminal region. All physical parameter,
combined-slip, actuator, state-estimation and identification obligations remain in
[the modeling register](../DEFERRED_MODELS.md). No mathematical redesign follows
from the failed offline trial in this assignment.

Independent review of this new racing evidence and the scoped selection is next,
then the [minimal formal Verification plan](VERIFICATION_PLAN.md). Reuse unchanged,
applicable checks and valid numerical evidence; no automatic repeat is requested.
Stop here at WORK_COMPLETE_PENDING_REVIEW. Scientific freeze, A1, tuning, solver or
predictor optimization, hardware and deployment remain unauthorized.
