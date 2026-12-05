# Conservative V2 numerical execution — stopped with evidence retained

**WORK_COMPLETE_PENDING_REVIEW.** Reporting date: 2026-12-05 (Africa/Cairo).
Campaign identity retains the authorization date `20261204`.
Only G5 was dispatched, once. Its physical component completed a full lap; the
worker then failed during prediction export. The program is incomplete. No retry,
reference regeneration, changed launch point or successor case was performed.

## Disposition and exact source

| Case | Overall disposition | Actual physical coverage | Reason |
|---|---|---|---|
| G5 | **FAIL — export** | 1 lap, crossing at 59.43552728324454 s; confirmed end 59.44 s | Worker exit 1 after runner returned; no original summary/completed receipt |
| E5 | **CENSORED — not run** | No observations | G5 predecessor failed |
| G10 | **CENSORED — not run** | No observations | G5 predecessor failed |
| D5 | **CENSORED — not run** | No observations | G5 predecessor failed |
| M5 | **CENSORED — not run** | No observations | G5 predecessor failed |

Reviewed candidate: `94d339ab277e32355bb88546f683a64813c71f6a`.
Actual activation-only executable: `223c32efc81289791639df33e0c5caf3c4a7aa29`,
branch `codex/physics-refinement-v2`. The final delivery adds reporting/evidence only.
[Activation](ACTIVATION.md), [Primary authorization](PRIMARY_AUTHORIZATION.txt),
[independent PASS](INDEPENDENT_REVIEW.md), [machine identities](validation_record.json)
and [complete retained bundle](numerical_evidence.tar.gz) bind this result.

The activation changes only `require_case_execution` and its existing entry-call
context. Science and acceptance AST checks passed. After execution, all 466 bound
files, 461 executable code/config/test/project members, 17 specifically protected
members and three previous archives were checked unchanged. The 457 non-activation
reviewed code/config/test members match the reviewed candidate. No controller,
physical law, predictor, optimizer admission, solver option or threshold changed.
Six focused preparation tests passed before motion; independently audited 250-test
and one-AppTest results were reused for unchanged implementation. Those software
checks did not expose the actual pandas-3 export failure.

## Retained failure and coverage

The immutable traceback is in `G5.worker.log`: `worker.racing` called
`metrics.prediction_report`, then unchanged
`scripts/task007c_resume/physics.py::prediction_errors`, which attempted
`actual[:, 3] = np.unwrap(actual[:, 3])`. pandas 3.0.6 returned a read-only NumPy
view for this homogeneous floating-point state table. The worker raised
`ValueError: assignment destination is read-only` after saving raw history,
reconciled checkpoints and V2 physical telemetry. Its supervisor reported exit 1,
`scientific_pass=false`; no timeout or forced kill occurred.

No production correction was made. A minimal future correction would request an
owned local array before heading unwrapping and cover this actual float-table
path. It needs a separately reviewed decision about repairing exports and handling
the still-gated cases. This report does not manufacture original G5 pass receipts
or authorize any rerun. The completed raw lap should remain reusable evidence.

`raw.json` SHA-256:
`268f3fa9c3d6738fd802bf584a9578edecdb79a968a20db6f976c04149d96fc8`.
There are 11,888 physical state rows, 5,944 applied controls, 298 preparations and
298 original packets. Eleven persisted history collections and terminal physical
state reconcile exactly. All 1,729 JSONL records are complete; final sequence is
1728, final checkpoint 1726 at 59.44 s. Offline scalar interpolation independently
checked all 1,770 reported fourth-step channel errors; largest difference from
the historical helper was 1.39e-17. See `retained_data_audit.json` in the bundle.

Track length is 154.76345492731022 m, terminal progress 154.7747671930805 m.
Physical completion satisfies the frozen case-specific completion evaluator and
the observed checks evaluated offline pass. **This is not an overall case PASS.**
Prediction truth uses only original rows from 0 through 59.435 s. The separately
recorded endpoint at 59.44 s proves completion and is not inserted into prediction
truth. The prescribed tracking quadrature extends the final recorded sample to
confirmed end time; its window includes the ordinary 4.47 ms seam overshoot.

All cases were bound to the common initial identity
`3a893fdbf30683de58b24285f65cda22cd49c813acdd73a049e646ba89843adf`:
`[2.63476525459, 0, 0.5565047719611866, -0.09678921322589984, 0, -0.0815680079953]`
in `[vx, vy, r, e_psi, s_abs, e_y]` SI order, with previous command `[0,0]`.
G5 used this state exactly at s_abs=0. Startup synthetic preposition was
`[0.06966980514290783 rad, 0.000711386319957047 m/s²]` before modeled motion;
it is not a physically qualified rolling start.

## Available tracking and prediction observations

| Tracking channel | Prescribed time-weighted RMS | Maximum absolute recorded error |
|---|---:|---:|
| Lateral | 0.00780354 m | 0.04879986 m |
| Heading | 0.01708985 rad | 0.08794321 rad |
| Longitudinal speed | 0.08090401 m/s | 0.38058455 m/s |

![Retained one-lap tracking errors](figures/tracking_errors.png)

The scalar prediction metric is actual lateral position minus the **original
nominal node 4**, at original nominal origin +0.4 s. The unchanged Task007C helper
was used offline with a DataFrame adapter that returns a writable local copy.
The input values, original timestamps, interpolation, heading wrapping, startup
policy and filtering are unchanged. The failed original export remains retained.
The exact executed analysis source and its formatted reproduction are bound;
a later clarification changes only an unavailable-thread metadata label.

There are **297 accepted packets**, including gated startup 0 and 296 handoffs;
**295 eligible fourth-step predictions**. Accepted plans 295 and 296 target
59.46 and 59.66 s, beyond the recorded truth, so they are censored. Plan 297 was
prepared but pending at termination; its 59.86 s target is excluded. No rejected
handoff packet exists. No extrapolation or acceptance-time substitution is used.

Eligible actual target progress spans 1.04495697–154.32199344 m. Eight equal spatial
bins contain `[32,49,33,34,33,44,35,35]` samples; every sector is represented. This
is one complete conservative lap, not evidence of comparable E5 coverage. The
bundle retains every individual six-channel error in
`offline_analysis/accepted_original_fourth_step_errors.csv`, companion all-horizon
rows, exact packet origins/nodes and every exclusion reason.

| Original fourth-step error channel | RMS | Units |
|---|---:|---|
| vx | 0.01144101 | m/s |
| vy | 0.00477685 | m/s |
| r | 0.05567767 | rad/s |
| e_psi | 0.00588532 | rad |
| s_abs | 0.00194652 | m |
| e_y — selected scalar | **0.00186809** | m |

![All six retained prediction error channels](figures/prediction_errors.png)

Transient yaw-error peaks reach approximately +0.4944 and -0.2831 rad/s; they are
retained, not filtered out. This is realized closed-loop error, including later
replanning/tracking corrections, not pure open-loop model accuracy.

## Optimizer, constraints, physical consistency and commands

All 298 preparations report `Solve_Succeeded`; mean iterations 8.34899329,
median 8, p95 12, range 7–18. This population includes startup and the successful
optimizer work for pending plan 297. Maximum reported primal infeasibility is
8.46739295e-8, maximum slack 9.09175811e-11 m. All 298 optimizer admissions accept.
Exactly one progress restoration occurred, at startup: original solver progress
`-5.447932501988259e-55 m` became exact measured/known initial progress 0. Original
numeric decisions and raw/restored full feasibility diagnostics remain in the
preparation/journal evidence. Maximum raw and restored constraint violation is
8.46739295e-8. No measured state or downstream physical domain was softened.

Minimum recorded center clearance is 0.32754089 m; speed spans
1.03068095–2.99970979 m/s. Maximum front/rear combined utilization is
0.35912439/0.28932746; minimum front/rear axle normal load is
9.64923473/9.52252123 N. Maximum absolute net longitudinal force-balance residual
is 4.44e-16 N; body-ax minus command is 2.22e-16 m/s² and lateral body force/acceleration
balance residual is 5.55e-17 m/s². Maximum absolute sideslip is 0.13920049 rad.
These are synthetic-model sample checks; center clearance is not swept-body safety.
The low utilization does not establish near-limit racing behavior.

Applied steering spans -0.36531189 to +0.29337102 rad (RMS 0.07029140 rad).
Applied a_cmd spans -1.07804539 to +0.60286977 m/s² (RMS 0.26588928 m/s²).
Maximum observed finite-difference steering rate is 1.0000000000000004 rad/s,
representing floating-point rounding at the unchanged 1 rad/s bound.

No planner miss, codriver miss, fallback, model-invalid handoff stop or handoff
rejection was recorded. Minimum active trajectory reserve is 0.545 s. Startup
plus 296 accepted handoffs supplied authority; the last prepared packet remained
pending. No actuator command was pending at termination. Existing packet authority
and default operational recovery policy are unchanged.

## Imposed timing, measured computation and evidence cost

All motion used **controlled 60 ms preparation availability**, zero imposed tracker
latency, 5 Hz releases, 100 Hz TVLQR and 5 ms plant steps. Physics advanced during
modeled preparation delay. These are not measured-availability laps. Host wall
observations include instrumentation and are descriptive; they do not qualify
sustainable 5 Hz, Raspberry Pi timing, WCET or external 50 Hz integration.

The 298 preparation and 5,944 tracker samples give the following measured host
observations. Nested stage timers overlap and must not be added as disjoint costs.

| Recorded stage | Mean (ms) | p95 (ms) | Maximum (ms) |
|---|---:|---:|---:|
| Preview geometry | 6.991 | 9.917 | 28.798 |
| Reference sample generation | 0.299 | 0.336 | 0.863 |
| Complete preview | 7.307 | 10.229 | 29.341 |
| Warm-start preparation | 0.049 | 0.055 | 1.619 |
| Parameter update | 0.023 | 0.028 | 0.046 |
| Solver adapter | 27.703 | 37.635 | 116.759 |
| Solver only | 27.550 | 37.472 | 116.592 |
| Controller postprocessing | 4.131 | 4.429 | 7.570 |
| Controller compute | 39.241 | 51.663 | 150.328 |
| Delay prediction | 10.041 | 14.077 | 25.294 |
| Trajectory gains | 6.640 | 7.025 | 8.620 |
| Identified preparation evidence writes | 1.003 | 1.211 | 10.815 |
| Full recorded preparation | 57.265 | 71.928 | 168.226 |
| Preparation CPU | 56.043 | 71.121 | 89.917 |
| Preparation minus identified append cost | 56.262 | 70.922 | 167.307 |
| Tracker interpolation | 0.021 | 0.032 | 0.130 |
| Tracker feedback | 0.021 | 0.029 | 0.145 |
| Tracker command validation | 1.561 | 2.218 | 11.032 |
| Tracker kernel | 0.042 | 0.062 | 0.255 |
| Tracker CPU | 1.603 | 2.254 | 4.430 |
| Full tracker request | 1.608 | 2.257 | 11.159 |

Startup preparation cost 104.423 ms before modeled motion. Across all preparations,
64 exceeded imposed 60 ms, two exceeded 100 ms, and none exceeded 200 ms. One
tracker request exceeded its computational 10 ms threshold (11.159 ms maximum).
This computational overrun is distinct from the zero recorded imposed-timing
codriver misses; it is not concealed by the latter count. The imposed schedule
does not convert these observations into real-time qualification.

Identified journal append/serialization/fsync wall cost is 1.176780 s. Per-attempt
identified evidence writes total approximately 0.298818 s and are included in the
full recorded preparation cost. Subtracting that component does not remove all
instrumentation: initial preparation-start writes, physical checkpoint work,
object copying and final atomic-file costs have other boundaries. The bundle
retains complete timing records; unmeasured overhead is not set to zero.

Supervisor wall time was 151.137770 s; caught worker failure reported 150.589881 s
wall, 149.440902 s CPU and 254,820,352 bytes peak RSS. No resource ceiling was hit.
Original limits remain 600 s per lap / 180 s per window, aggregate 512 MiB and
at least 1 GiB free disk. Worker provenance records Accelerate SINGLE mode readback
(mode 1, successful API set), environment and package versions. Exact active native
thread count was not available from that API. Process-thread samples existed only
in memory and were lost before the final summary; no observed count is invented.

The supervisor conservatively labels unreported in-flight observations unavailable
because its generic journal inspector lacks normal-return knowledge. The worker's
earlier durable status explicitly records runner return and full raw/checkpoint
reconciliation. Both original records are retained. Physical completeness is
established by audited data, not by discarding the conservative supervisor flag.

An extra preflight scan across all worktrees mistakenly treated historical W1
JSON fixture markers as live locks; its failed assertion did not prevent G5
launch because the orchestration failed to check that command's return code.
This procedural error is retained in `G5.dispatch.json` (assembled after start),
not rewritten as an earlier intent record. The later audit found 66 `active:false`
fixture markers and only the authorized G5 supervisor/worker running. Original
own-task/main guard and process checks had passed. No marker was removed and no
competing numerical workload was found. This limitation further precludes strong
timing claims; the live case was not restarted. See the activation guard audit.

## Comparisons, adoption and next scientific disposition

| Metric | G5, retained offline observation | E5 | G10 |
|---|---:|---|---|
| Full completed laps | 1 | Not run | Not run |
| Lateral tracking RMS (m) | 0.00780354 | Unavailable | Unavailable |
| Selected prediction RMS (m) | 0.00186809 | Unavailable | Unavailable |
| Mean optimizer iterations | 8.34899329 | Unavailable | Unavailable |
| Comparable coverage established | No matched case | No | No |

**Reference enrichment: INCONCLUSIVE; retain the geometric reference.** E5 was not
executed, so no improvement/degradation percentage or adoption pass can be claimed.
The exact admitted `reference_final` was preserved, not regenerated: file SHA-256
`c069ccf05e2c54a1f5b428f1430653d573ae4b8b7c7ea084776fa9051706fff8`,
payload SHA-256 `062591e3daca43ee9a1aba39bb8359f9d6b7914a5323102cb37c7b6c45421d5f`.
Prior cache mathematical diagnostics remain historical prerequisites, not E5 data.

The unchanged rule requires >=10% improvement in at least one of the three metrics
and no >10% degradation in either other metric, plus scientific validity and
adequate comparable coverage. For positive B, boundaries remain C<=0.9B and
C<=1.1B; B=C=0 is no qualifying improvement, while B=0,C>0 fails degradation.
Unavailable/nonfinite values or inadequate coverage make the decision inconclusive.
No epsilon denominator, subset selection or retrospective threshold adjustment is
used. All available samples and unfavorable channels remain reported.

**5 versus 10 Hz: INCONCLUSIVE.** G10 was not run. Imposed G5 timing and descriptive
host costs cannot substitute for that controlled comparison.

**Robustness: NOT TESTED.** D5 and M5 were not run. There is no observed disturbance
recovery or stiffness-mismatch response and recovery time is unavailable, never 0.
Their baseline matching windows could be drawn from G5 only after a separately
authorized successor run; no diagnostic outcome is inferred now.

**Gamma-2 readiness: NOT READY.** The conservative program remains incomplete.
Retain the previously proposed minimum matrix: P1 legacy V1/10 Hz, P2 revised
V2/10 Hz, P3 revised V2/5 Hz, and conditional P4 V2/enriched/5 Hz only if enrichment
is scientifically adopted. No matrix expansion is justified by this export defect.
No gamma-2 case was executed. Resolve the bounded export/evidence-delivery problem
and obtain Primary's decision on remaining execution before advancing.

No scientific freeze, formal Verification, physical validation, hardware experiment,
GUI deployment, Computational Track A1 or solver investigation is granted or begun.
The main SIRL checkout and its unrelated exports were not edited by this work.

## Evidence access and reproduction

The bundle contains a byte-identical admitted-cache copy, the complete fresh
campaign, original failure/traceback,
raw/state/control/packet/optimizer records, durable JSONL, V2 telemetry, timing,
original/final manifest, dispatch/stop records, offline assessment/CSV/figures,
read-only audit sources/logs and activation/preflight evidence. Original historical
archives remain separate and unchanged. [Validation record](validation_record.json)
binds every member by SHA-256 and binds the archive itself without a circular
self-hash. Final delivery commit identifies documentation; the numerical executable
remains 223c32e.

Inspect the archive first and extract only into a **fresh scratch checkout** of
this delivery. Members retain their `results/physics_refinement_v2/` paths. Do not
extract over a previously consumed output identity. For an offline reproduction,
keep the archived `offline_analysis` directory intact and create a separate scratch
copy of the extracted campaign with that derived directory omitted. Run
`PYTHONPATH=scripts:src VECLIB_MAXIMUM_THREADS=1 <same Python environment>
docs/physics_refinement_v2/execution_20261204/analyze_retained_g5.py` there.
It performs no solve, simulation or case dispatch and refuses an existing derived
output directory. The frozen `worker.load` only reads the bound configuration and
Planning geometry/reference. The original numerical entry command is retained in
the manifest/supervisor records for provenance, not an invitation to rerun it.

The read-only audit initially had two reporting-script issues (an authorization-key
lookup and a nullable chronology/timing field); their diagnostic records are
preserved. Neither involved optimizer execution or changed the original case.
The final audit passed. Formatting and thread-label clarification of the analysis
script were checked against the exact executed AST after ignoring only imports
and those two metadata keywords. All numerical expressions and observations match.
