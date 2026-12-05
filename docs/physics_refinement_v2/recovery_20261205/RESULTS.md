# V2 export recovery and conservative numerical completion

**WORK_COMPLETE_PENDING_REVIEW.** The bounded program is complete: independently
accepted offline G5 recovery, followed once each by E5, G10, D5 and M5. All approved
case-specific scientific/evidence gates pass. G5 was never rerun. Its original
export failure, worker exit 1 and supervisor record remain unchanged.

Recommend the exact enriched reference for the validated conservative synthetic
scope: lateral tracking RMS improves **62.2248%**, selected prediction RMS improves
**14.3774%**, and mean solver iterations worsen **1.5483%**, within the unchanged
10% degradation limit. This is an adoption recommendation for review, not an
operational default change or scientific freeze.

## Exact delivery and independent review

- Original G5 executable: `223c32efc81289791639df33e0c5caf3c4a7aa29`.
- Original failed-export report: `74623201a56aa3292f88c371996ff7221ff8c20b`.
- Minimal export/preflight correction, independently reviewed successor:
  `a21a32541b6cbbe3be6e3cfc4fcac486755b568a`.
- Remaining-case executable / activation-only binding amendment:
  `35437a4203d73251535816253bbb42fb04e8c75c`.
- Branch: `codex/physics-refinement-v2`; final containing commit adds reporting
  and evidence only. [Identities and complete member inventory](validation_record.json).

The [Primary recovery authorization](PRIMARY_AUTHORIZATION.txt) conditionally
permits continuation after the [fresh-context independent PASS](independent/REVIEW.md)
and [receipt](independent/receipt.json). The reviewer did not implement the candidate.
The review independently verified 115 original source identities, 38 archived
members, 17 protected files, three old archives, 1,729 checkpoint records and all
1,770 recovered fourth-step errors. Exact-source tabular probing reproduced the
original read-only failure and passed the corrected input-preservation regression.
The recovered assessment SHA-256 is
`01aa1cb5542502d02413bcfd81f7152c268522301ad3784be9eaf4eda0ecd6d6`.

The sole metric-helper change is `.to_numpy(copy=True)` before local heading
unwrapping. Interpolation/wrapping, original origins, channel order, accepted
filtering, startup inclusion and fourth-step/censoring rules are unchanged.
The initial recovery candidate `d1bbb262f37fdc64c396e474807a6da4e04220e1` had a
review-detected unknown-process inventory gap. The successor fails closed on
missing/empty process names. All active/unknown/stale markers block; only explicit
`active:false` fixtures are ignored and retained. Mandatory preflight failure
raises before guard acquisition/dispatch. Its tests also prove a failed later
worker cannot inherit the specific G5 exception.

49 affected correctness tests passed initially. Their 9.42 s overlap with the
unrelated SIRL guard is retained as a procedural error and supplies no timing
claim. Continuation waited while the live campaign and its reporting process
finished. Six final affected tests passed in 0.03 s after a successful mandatory
live preflight, with command/source manifest recorded before launch. Independent
tabular and pinned preflight probes then passed. The earlier G5 preflight error
and first offline command's missing-environment failure are also retained.
No further numerical testing overlapped the conservative case workers.

Activation binds 475 code/test/configuration/authority members, the independent
receipts, recovered assessment and original G5 supervisor/log/dispatch hashes.
Only four necessary old source bindings changed; nine new members were added.
G5 remains consumed, with exact original raw SHA
`268f3fa9c3d6738fd802bf584a9578edecdb79a968a20db6f976c04149d96fc8`.
No failed exit is globally accepted. [Activation mapping](activation_diff.json)
and [read-only gate checks](activation_checks.log) preserve strict later predecessors.

## Case outcomes and actual coverage

| Case | Disposition | Required / actual physical coverage | Completed laps |
|---|---|---|---:|
| G5 | PASS recovered assessment; original export FAIL | full lap; crossing 59.435527283245 s, confirmed end 59.440000 s | 1 |
| E5 | PASS | full lap; crossing 59.652337994125 s, confirmed end 59.655000 s | 1 |
| G10 | PASS | full lap; crossing 59.463400461761 s, confirmed end 59.465000 s | 1 |
| D5 | PASS | 6 s window; end 5.99999999999989 s | 0 |
| M5 | PASS | 6 s window; end 5.99999999999989 s | 0 |

There are three actual complete laps in this evidence chain: retained G5 plus new
E5/G10. D5/M5 are complete six-second diagnostics, not laps. Each raw history and
terminal endpoint reconciles with its append-only checkpoints; no torn record or
physical-record loss is reported. E5/G10/D5/M5 original worker exits are 0 with
summary/completed/scientific PASS. Supervisor `scientific_pass=false` remains its
generic conservative field; it is not a replacement for the worker assessment.
All pending-at-end packets and tail predictions remain visible.

All cases use the exact common Planning-derived state at s_abs=0:
`[2.63476525459,0,0.5565047719611866,-0.09678921322589984,0,-0.0815680079953]`
in `[vx,vy,r,e_psi,s_abs,e_y]` SI order; initial previous command `[0,0]`.
Common identity:
`3a893fdbf30683de58b24285f65cda22cd49c813acdd73a049e646ba89843adf`.
Each fresh execution journal binds the approved case, common identity, provenance
and selected cache. Startup preposition and cost are separately retained; this is
not a physically qualified rolling-start procedure.

Original physical/prediction mathematics, horizon N=8/dt=0.1 s, RK4 four substeps,
5 ms plant stepping, IPOPT options, weights, nonlinear delay predictor, 100 Hz TVLQR,
packet authority and strict handoff/model stops are unchanged. Every case uses
controlled 60 ms preparation availability and zero imposed tracker latency while
physics advances. Actual computation is separately observed. M5 alone applies the
approved plant Cf×1.1/Cr×0.9 (49.5/40.5 N/rad); prediction retains 45/45 N/rad.

## Tracking, prediction and reference decision

Tracking RMS uses the established time-weighted quadrature against each selected
reference through confirmed end time. A normal final 5 ms integration interval
can cross the seam; its small overshoot remains included by the prescribed method.
Prediction truth uses only recorded state rows, without terminal endpoint insertion
or post-termination extrapolation. The scalar is accepted original node-4 e_y error
at original nominal origin +0.4 s, with gated startup included. It is realized
closed-loop prediction, including subsequent replans and feedback, not pure model
accuracy. All individual six-channel errors and exact nominal origins are retained.

| Case | Lateral RMS (m) | Heading RMS (rad) | vx RMS (m/s) | Selected prediction RMS (m) | Mean iterations |
|---|---:|---:|---:|---:|---:|
| G5 | 0.007803542 | 0.017089852 | 0.080904006 | 0.001868090 | 8.348993 |
| E5 | 0.002947800 | 0.003343772 | 0.013106478 | 0.001599506 | 8.478261 |
| G10 | 0.007579310 | 0.017011601 | 0.079290188 | 0.001774146 | 8.294118 |
| D5 | 0.007932623 | 0.006278936 | 0.040511282 | 0.008258055 | 7.633333 |
| M5 | 0.000501538 | 0.002030548 | 0.040913937 | 0.000388184 | 7.633333 |

The 6 s rows are diagnostic populations and do not participate in lap adoption.
The approved rule remains >=10% improvement in at least one metric and no >10%
degradation in either other metric. For positive B use C<=0.9B / C<=1.1B directly;
B=C=0 never qualifies as improvement, B=0,C>0 fails degradation. Missing/nonfinite
metrics or inadequate comparable coverage make adoption inconclusive. No epsilon,
new aggregate score, favorable subset or retrospective threshold was introduced.

G5 and E5 have full first-lap coverage, identical geometry/body-speed source,
initial state and 5 Hz/60 ms treatment. They contain 295/296 native eligible targets,
all eight spatial sectors, almost identical start/end progress and the same two
accepted-tail censorings. The 0.21681 s lap-duration difference is 0.365% and is
reported rather than removed. No material coverage difference preventing comparison
was identified; all samples were used. There are no repeated laps/statistical
confidence claims. The one-factor rate comparison remains separate.

| Metric | G5 baseline | E5 | Relative result | Approved boundary |
|---|---:|---:|---|---|
| Lateral tracking RMS (m) | 0.007803542 | 0.002947800 | 62.2248% improvement | Qualifies |
| Selected prediction RMS (m) | 0.001868090 | 0.001599506 | 14.3774% improvement | Qualifies |
| Mean iterations | 8.348993 | 8.478261 | 1.5483% degradation | Within 10% |

Mathematical prerequisite remains the exact admitted `reference_final` cache,
file SHA `c069ccf05e2c54a1f5b428f1430653d573ae4b8b7c7ea084776fa9051706fff8`,
payload SHA `062591e3daca43ee9a1aba39bb8359f9d6b7914a5323102cb37c7b6c45421d5f`.
It was not regenerated. Its retained normalized full-channel defect ratio is
0.14459996 (85.5400% reduction), maximum utilization 0.18583014 and maximum steering
rate 0.57906656 rad/s; the admitted mathematical/seam/feasibility gate is true.
These are prior cache diagnostics under verified identity, not a newly executed
reference-generation experiment.

Unfavorable nominal channels remain visible: cached heading defect RMS increases
from 0.00046559 to 0.03088834 rad/s and lateral-position derivative defect RMS from
7.55408e-6 to 5.36568e-5 m/s; yaw-acceleration defect remains about 0.4655 rad/s².
The approved full-channel normalized prerequisite still passes. No claim that every
nominal defect improves or that the enriched reference is an exact trajectory is
made. E5's lap is slightly slower and its mean optimizer effort slightly higher.

**Adoption decision: criteria PASS; recommend the exact enriched reference only for
this conservative synthetic scope, pending review.** Operational defaults have not
been changed. This does not extend adoption to gamma-2 or physical APEX.

### Prediction populations, censoring and all six channels

| Case | Accepted packets incl. startup | Eligible original node 4 | Excluded/censored | Eight equal spatial-bin counts | Eligible actual progress (m) |
|---|---:|---:|---:|---|---|
| G5 | 297 | 295 | 3 | `[32, 49, 33, 34, 33, 44, 35, 35]` | 1.044957–154.321993 |
| E5 | 298 | 296 | 3 | `[32, 50, 32, 35, 32, 45, 35, 35]` | 1.019764–154.267583 |
| G10 | 595 | 591 | 4 | `[64, 98, 65, 69, 65, 88, 71, 71]` | 1.045593–154.754843 |
| D5 | 30 | 28 | 2 | `[28, 0, 0, 0, 0, 0, 0, 0]` | 1.044957–17.050426 |
| M5 | 30 | 28 | 2 | `[28, 0, 0, 0, 0, 0, 0, 0]` | 1.044612–17.046733 |

Every exclusion below uses the original target time in seconds:

- G5: plan 295, target 59.460000, accepted: post_termination_or_unrecorded_target; plan 296, target 59.660000, accepted: post_termination_or_unrecorded_target; plan 297, target 59.860000, pending: pending_packet.
- E5: plan 296, target 59.660000, accepted: post_termination_or_unrecorded_target; plan 297, target 59.860000, accepted: post_termination_or_unrecorded_target; plan 298, target 60.060000, pending: pending_packet.
- G10: plan 591, target 59.560000, accepted: post_termination_or_unrecorded_target; plan 592, target 59.660000, accepted: post_termination_or_unrecorded_target; plan 593, target 59.760000, accepted: post_termination_or_unrecorded_target; plan 594, target 59.860000, accepted: post_termination_or_unrecorded_target.
- D5: plan 28, target 6.060000, accepted: post_termination_or_unrecorded_target; plan 29, target 6.260000, accepted: post_termination_or_unrecorded_target.
- M5: plan 28, target 6.060000, accepted: post_termination_or_unrecorded_target; plan 29, target 6.260000, accepted: post_termination_or_unrecorded_target.

All sectors are observed for each full lap. D5/M5 cover only the first sector and
cannot be used as full-lap adoption coverage. G10 naturally has about twice the
sample density; no downsampling manufactured a matched prediction subset.

| Error channel / units | G5 RMS | E5 RMS | G10 RMS | D5 RMS | M5 RMS |
|---|---:|---:|---:|---:|---:|
| vx (m/s) | 0.011441006 | 0.002371345 | 0.015427320 | 0.007631186 | 0.007477903 |
| vy (m/s) | 0.004776847 | 0.003002220 | 0.005286046 | 0.000638424 | 0.002701504 |
| r (rad/s) | 0.055677670 | 0.036703471 | 0.062875990 | 0.017359090 | 0.012521997 |
| e_psi (rad) | 0.005885318 | 0.004828567 | 0.005433710 | 0.006021102 | 0.001144428 |
| s_abs (m) | 0.001946520 | 0.001331152 | 0.002307937 | 0.000801103 | 0.000712160 |
| e_y (m) | 0.001868090 | 0.001599506 | 0.001774146 | 0.008258055 | 0.000388184 |

The archive includes `analysis/<case>_fourth_step_errors.csv` and every original
worker `prediction_metrics.json`, containing each eligible channel error, original
nominal origin/time/node identity and exclusion. The recovered G5 assessment carries
its equivalent records. No acceptance-time substitution or trimmed-node renumbering.

![Native fourth-step prediction populations](figures/lap_prediction_errors.png)

## Solver, constraints, forces and command behavior

All optimizer attempts in every case report Solve_Succeeded and accepted raw/restored
admission. Startup and optimizer work still pending at termination are included in
iteration means. The original numeric output, feasibility diagnostics and restored
decision remain preserved. No measured-state repair or relaxed physical domain.

| Case | Preparations | Iterations min/median/p95/max | Max primal violation | Max slack (m) | Pending plan IDs |
|---|---:|---|---:|---:|---|
| G5 | 298 | 7/8/12/18 | 8.467e-08 | 9.092e-11 | `[297]` |
| E5 | 299 | 7/8/12/18 | 4.454e-08 | 9.092e-11 | `[298]` |
| G10 | 595 | 7/8/11/18 | 9.273e-08 | 9.092e-11 | `[]` |
| D5 | 30 | 7/7/8/18 | 7.121e-09 | 9.092e-11 | `[]` |
| M5 | 30 | 7/7/8/18 | 6.962e-09 | 9.092e-11 | `[]` |

| Case | Min center clearance (m) | Peak front/rear utilization | Min front/rear load (N) | Peak abs beta (rad) | Max force/ax/ay residual (N; m/s²; m/s²) |
|---|---:|---|---|---:|---|
| G5 | 0.327541 | 0.359124/0.289327 | 9.649235/9.522521 | 0.139200 | 4.44e-16/2.22e-16/5.55e-17 |
| E5 | 0.329221 | 0.275811/0.204403 | 9.685848/9.587597 | 0.157751 | 4.44e-16/2.22e-16/2.78e-17 |
| G10 | 0.325532 | 0.378959/0.299175 | 9.644798/9.535806 | 0.140857 | 4.44e-16/2.22e-16/5.55e-17 |
| D5 | 0.432840 | 0.172815/0.162920 | 9.733731/9.676269 | 0.003994 | 2.22e-16/1.11e-16/1.39e-17 |
| M5 | 0.432411 | 0.189662/0.164965 | 9.733249/9.676377 | 0.007192 | 2.22e-16/1.11e-16/6.94e-18 |

These are recorded sample/domain checks and model-internal force consistency,
not measured tire accuracy or swept-body clearance. Utilization is modest and
cannot establish near-limit racing or formal robustness. All scientific slack and
utilization limits remain 1e-5 m and 1+1e-9, respectively.

| Case | Applied steering range (rad) | Applied a_cmd range (m/s²) | Max steering rate (rad/s) | Speed range (m/s) | Min reserve (s) |
|---|---|---|---:|---|---:|
| G5 | -0.365312 to 0.293371 | -1.078045 to 0.602870 | 1 | 1.030681–2.999710 | 0.545 |
| E5 | -0.390445 to 0.303998 | -0.834010 to 0.465569 | 1 | 1.135718–3.009627 | 0.545 |
| G10 | -0.377710 to 0.297080 | -1.028229 to 0.619508 | 1 | 1.009603–2.999706 | 0.645 |
| D5 | -0.018226 to 0.070144 | -0.501490 to 0.286011 | 1 | 2.634765–2.999715 | 0.545 |
| M5 | -0.007255 to 0.069670 | -0.501087 to 0.287817 | 1 | 2.634593–2.999705 | 0.545 |

Floating-point steering-rate results approximately 1.0000000000000004 rad/s are
rounding at the unchanged 1 rad/s bound. Synthetic startup preposition is separate
from these modeled-motion rates. No fallback, handoff rejection, model-invalid stop,
planner miss or imposed-schedule codriver miss occurred in any case. Applied packets,
accepted handoffs, reserves and pending work are retained individually. Actual host
computational threshold overruns are reported separately below.

## 5 Hz versus 10 Hz and complete computation timing

With geometric physics/reference held fixed, G10 improves lateral RMS 2.8735%,
selected prediction RMS 5.0289% and mean iterations 0.6573% relative to G5. Its lap
is 0.027873 s slower. These modest changes require 595 rather than 298 preparations,
nearly doubling total optimizer work. This one-lap comparison does not justify a
general 10 Hz operational claim. Retain the approved conservative operating point;
the proposed gamma-2 P2/P3 comparison remains scientifically useful.

The tables show measured **instrumented host computation**, not imposed physical
availability. Nested stages overlap; do not add them as disjoint durations.
Complete per-attempt preparation/tracker components, CPU observations and tails
are in `analysis/analysis.json`, preparation journals and raw control records.
All new case summaries observed one process thread and successful Accelerate SINGLE
API readback; the API does not report exact active native-worker count. G5's original
process-thread samples were lost before its failed summary and remain unavailable.

| Case | Full prep mean/p95/max (ms) | Prep CPU mean (ms) | Startup prep (ms) | Prep >60 / >100 / >200 ms | Tracker mean/p95/max (ms) | Tracker >10 ms |
|---|---|---:|---:|---|---|---:|
| G5 | 57.265/71.928/168.226 | 56.043 | 104.423 | 64/2/0 | 1.608/2.257/11.159 | 1 |
| E5 | 56.778/70.902/126.491 | 55.690 | 95.708 | 72/1/0 | 1.614/2.286/24.758 | 1 |
| G10 | 56.316/70.791/131.746 | 55.334 | 93.258 | 104/1/0 | 1.619/2.303/11.841 | 1 |
| D5 | 52.817/54.504/95.158 | 51.713 | 95.158 | 1/0/0 | 1.497/1.609/1.724 | 0 |
| M5 | 52.865/54.611/95.281 | 51.794 | 95.281 | 1/0/0 | 1.497/1.617/1.703 | 0 |

Mean preparation components in milliseconds (all detailed tails retained):

| Case | Delay prediction | Geometry | Ref generation | Complete preview | Solver | Postprocessing | Gains | Identified prep evidence writes | Prep minus identified append cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| G5 | 10.041 | 6.991 | 0.299 | 7.307 | 27.550 | 4.131 | 6.640 | 1.003 | 56.262 |
| E5 | 9.978 | 6.962 | 0.363 | 7.343 | 27.203 | 4.016 | 6.674 | 1.000 | 55.778 |
| G10 | 10.140 | 7.042 | 0.302 | 7.360 | 26.644 | 4.065 | 6.551 | 0.978 | 55.338 |
| D5 | 8.875 | 6.411 | 0.300 | 6.726 | 25.127 | 3.985 | 6.492 | 1.010 | 51.807 |
| M5 | 8.909 | 6.410 | 0.300 | 6.725 | 25.208 | 4.008 | 6.441 | 0.963 | 51.902 |

Tracker component mean/p95/max in milliseconds:

| Component | G5 | E5 | G10 | D5 | M5 |
|---|---|---|---|---|---|
| interpolation_time | 0.021/0.032/0.130 | 0.017/0.028/0.167 | 0.018/0.025/2.114 | 0.015/0.020/0.029 | 0.016/0.020/0.036 |
| feedback_time | 0.021/0.029/0.145 | 0.018/0.027/0.537 | 0.018/0.025/0.124 | 0.017/0.019/0.035 | 0.017/0.020/0.031 |
| command_validation_time | 1.561/2.218/11.032 | 1.575/2.251/24.163 | 1.579/2.267/11.755 | 1.461/1.568/1.677 | 1.460/1.574/1.660 |
| kernel_time | 0.042/0.062/0.255 | 0.036/0.056/0.579 | 0.037/0.050/2.245 | 0.033/0.040/0.056 | 0.033/0.040/0.067 |
| cpu_time | 1.603/2.254/4.430 | 1.605/2.285/6.953 | 1.615/2.301/4.881 | 1.497/1.609/1.724 | 1.497/1.617/1.703 |
| total_time | 1.608/2.257/11.159 | 1.614/2.286/24.758 | 1.619/2.303/11.841 | 1.497/1.609/1.724 | 1.497/1.617/1.703 |

A computational overrun does not become a modeled actuator/codriver miss when
tracker latency is explicitly imposed as zero. Likewise, preparations longer than
60 ms do not change the controlled availability in these runs. Both facts remain
reported; this program does not qualify measured-availability 5/10 Hz, Raspberry Pi,
external 50 Hz integration, thermal bounds or WCET.

| Case | Supervisor wall (s) | Worker wall / CPU (s) | Peak RSS (bytes) | Identified total append/serialization/fsync (s) |
|---|---:|---|---:|---:|
| G5 | 151.137770 | 150.589881/149.440902 | 254820352 | 1.176780 |
| E5 | 153.599429 | 153.006933/151.222248 | 284442624 | 1.179838 |
| G10 | 171.455428 | 170.675028/169.420052 | 356892672 | 1.959362 |
| D5 | 21.914447 | 21.658733/21.164724 | 261914624 | 0.122428 |
| M5 | 21.875937 | 21.599384/21.197577 | 278151168 | 0.116454 |

Evidence writes are included in complete preparation/worker costs. Subtracting the
identified append cost does not remove all instrumentation: start writes, physical
checkpoint/object-copy work and final atomic files have additional boundaries.
No unmeasured overhead is set to zero. No timeout, forced kill or budget stop occurred.
Original limits remained 600 s per lap / 180 s per window, 512 MiB aggregate results
and 1 GiB free disk. Final resource values and archive byte inventory are bound in
[the validation record](validation_record.json).

## Disturbance and mismatch observations

D5 applied exactly +0.04 m lateral / -0.02 rad heading at 1 s, with before/after
physical state and matching row audited by the approved completion evaluator.
It observed the full five post-disturbance seconds. Relative to the same-time G5
prefix, peak absolute lateral deviation is 0.04 m and heading deviation 0.02555984
rad. At 6 s, residuals are +2.45759e-5 m lateral and +5.34157e-5 rad heading.
This shows substantial decay in the observed window, not a certified settling time.
No recovery band was predefined; recovery time remains unavailable/censored within
this finite diagnostic rather than reported as zero or chosen retrospectively.

M5 sustained the approved stiffness mismatch throughout six seconds. It remained
feasible; peak difference from G5 is 0.00052942 m lateral / 0.00381685 rad heading.
At the endpoint the differences are -8.31355e-5 m / +0.00069620 rad. This is a
continuous-mismatch response, not a discrete recovery event; recovery time is
not applicable. Its heading tracking RMS worsens from baseline-prefix 0.00109770
to 0.00203055 rad, despite small absolute lateral error; this unfavorable channel
is retained. Prediction vy errors also reflect the mismatch.

Matching G5 prefix tracking RMS is
`[0.0004960805 m,0.0010976979 rad,0.0408090769 m/s]`.
D5 gives `[0.0079326232,0.0062789357,0.0405112824]` and M5
`[0.0005015377,0.0020305477,0.0409139368]` in the same units/order.
The archive provides all six RMS/peak/terminal state differences. These two
small, first-sector windows establish neither lap-wide robustness, near-limit
behavior nor asymptotic/physical stability.

![Diagnostic differences from the retained common G5 prefix](figures/robustness.png)

## Gamma-2 readiness and stopping disposition

**Recommend separate bounded authorization of the existing minimum P1/P2/P3
comparison.** P1 is frozen Performance Synthetic V1/geometric/10 Hz; P2 revised
V2/geometric/10 Hz; P3 V2/geometric/5 Hz. Conservative completion removes the current
execution prerequisite, but does not establish their near-limit outcomes.

**P4 is now conditionally eligible** because E5 meets conservative adoption criteria.
Extending adoption to gamma-2 still requires P4 V2/enriched/5 Hz and its own
identity-bound offline gamma-2 feasibility prerequisite. No gamma-2 enriched cache
was generated or admitted in this task. Infeasibility must be reported without
changing Planning; the conservative cache cannot substitute for it.

Preserve the already reviewed proposal: exact Performance Synthetic V1 gamma2
Planning package, one common zero-progress gamma2 physical state, two seam
crossings, existing 80 s physical ceiling, 35/55/45/25 ms controlled release-delay
pattern, 5 ms tracker latency, unchanged reserve/acceptance rules and 1e-6 m profile
slack gate. P1/P2 are a new controlled reconstruction, not a rerun of historical
s=1 initialization. No matrix expansion is warranted. This is a recommendation
for Primary's next bounded decision; **no gamma-2 case was executed**.

No mathematical/solver/predictor change, controller default change, physical
experiment, GUI/external deployment, Computational Track A1, optimization campaign,
full formal Verification or scientific freeze occurred. Stop here at
WORK_COMPLETE_PENDING_REVIEW for Engineering Review and Primary acceptance.

## Retained evidence and reproduction

[New complete evidence archive](continuation_evidence.tar.gz) contains all four
fresh raw histories, original optimizer outputs, packets/controls/telemetry,
append-only journals, reconciliation and supervisor/preflight/dispatch/exit records,
plus offline recovery/check/audit/report records. It complements the unchanged
[original G5 complete archive](../execution_20261204/numerical_evidence.tar.gz),
which retains its failure and old evidence. [The member/hash inventory](validation_record.json)
binds both archives and every new file. All old historical archives remain intact.

The report calculation source is [analyze_continuation.py](analyze_continuation.py).
It reads the retained observations, checks original identities/common states/cache,
reconciles checkpoints, computes summaries/comparisons and exports all individual
fourth-step rows. It does not compose/solve NMPC, preprocess a reference or propagate
a plant. It refuses an existing derived output directory. For reproduction, use a
fresh scratch checkout/extraction of the exact source and evidence; keep originals
intact and omit only a separate scratch copy's derived `analysis` directory before
running with `VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=scripts:src` and the retained Python
environment. A two-field report-only clarification distinguishes sustained M5
mismatch from D5's discrete recovery event; all numerical results are unchanged
and the original analysis stdout remains archived.
