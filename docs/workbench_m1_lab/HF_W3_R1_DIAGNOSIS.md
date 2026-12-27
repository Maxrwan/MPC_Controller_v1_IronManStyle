# HF-W3-R1 · Experiment C yaw-mismatch diagnosis

**VERIFIED_AWAITING_ACCEPTANCE for the bounded diagnosis.** The dominant
mechanism was longitudinal scrub from locking both axles when C2 inherited
the SlipX reference spool and switched to AWD. With identical recorded C2
commands, the supported open differential recovered **98.3%** of the
terminal yaw gap to V2. A shorter tire relaxation length recovered **2.3%**.
C2 remains valid evidence of an unsuccessful structural-mismatch smoke.
For a replacement comparison against the synthetic V2 vehicle, propose an
explicit open-AWD treatment with the stock 0.045 m relaxation length.
Retain C2 as the locked-AWD stress case.

## Failure timeline

| Time [ms] | Retained evidence |
| ---: | --- |
| 0 | Common reset: $v_x=2.63477$ m/s, $v_y=0$, $r=0.556505$ rad/s and neutral native input. Plan 1's startup forecast propagates the acknowledged neutral hold to its stitch. |
| 5 | C1/C2 yaw rates are 0.477719/0.265182 rad/s. The plant discrepancy is already present without tracking authority. At 20 ms the rates are 0.301854/−0.024934 rad/s. |
| 143 | Plan 1 commits. Plan 2 releases using the committed plan 1 nominal at its future stitch, including its nominal predecessor command. The plan 2 first state equals this anchor exactly. |
| 159.461482 | Plan 1 activates in both plants. Neutral startup has left C1/C2 yaw rates of 0.004168/0.000002 rad/s. C2's Frenet heading state is 0.0160 rad lower than C1's. |
| 165–295 | Fourteen plan 1 feedback-corrected commands latch at the same times, with identical steering and maximum acceleration difference 0.0002721 m/s². First and last C2 steering are 0.01 and 0.14 rad. |
| 286 | Plan 2 commits and plan 3 releases. The first three prepared packets match across both plants. All three C2 solves succeeded. |
| 302.461482 | Plan 2 expects 1.279271 rad/s. C1 truth is 0.959715 and C2 truth 0.236523 rad/s. C2's comparison uses the 300 ms sample at 0.231839 rad/s. Authority rejects plan 2 with 0.657 s of incumbent reserve. |

The estimate residual decomposes into **−0.319555 rad/s** already present in
C1 relative to the nominal anchor, **−0.723193 rad/s** C2 minus C1 truth,
and **−0.004684 rad/s** from C2 estimate age. The sum is **−1.047432 rad/s**,
against a 1.0 rad/s limit. Exact-time truth also exceeds it at −1.042748.
The nominal predecessor steer was 0.171339 rad, with actual steer at 0.14 rad.
The C1 residual gives the baseline nominal-to-truth difference. The recorded commands differ from the nominal predecessor. V2 driven by
C2's native history finishes within 0.0000054 rad/s of retained C1, isolating
the influence of the small difference between their applied commands.

## Force and yaw accounting

Use body axes positive forward and left. Rotate each front wheel's forces
using the achieved steer, with $F_{x,b}=F_x\cos\delta-F_y\sin\delta$ and
$F_{y,b}=F_x\sin\delta+F_y\cos\delta$. With axle centers at ±0.150 m,
left/right offsets ±0.120 m and $I_z=0.025$ kg·m²,
$I_z\dot r=\sum x_iF_{y,b,i}-\sum y_iF_{x,b,i}$.
C1 has front and rear body-force terms on the centerline.

| Point and model | Front $xF_y$ [N·m] | Rear $xF_y$ [N·m] | Front / rear $−yF_x$ [N·m] | Body $F_x/F_y$ [N] | $\dot r$ [rad/s²] |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reset C1/V2 | −0.21216 | −0.21216 | 0 / 0 | 0 / 0 | −16.973 |
| Reset C2 | −0.21242 | −0.21242 | −0.72996 / −0.72996 | 0 / 0 | −75.391 |
| Stitch 2 C1 truth | +0.48338 | −0.28498 | 0 / 0 | 0.24265 / 5.12243 | +7.936 |
| Stitch 2 C2 final RK stage | +0.56289 | +0.09859 | −0.30659 / −0.30823 | 0.24319 / 3.09530 | +1.866 |
| V2 at that C2 stage motion and input | +0.60370 | +0.12509 | 0 / 0 | 0.24319 / 3.19072 | +29.152 |

The pure derivative gap near the stitch on C2 history is **−0.68214 N·m**,
larger than the C2–C1 difference on their respective trajectories
(−0.15175 N·m). State divergence offsets much of the direct effect.
Reconstructing 1,216 C2 RK4 stages closes force and moment within
$4.45\times10^{-16}$ SI and interval yaw within $5.56\times10^{-17}$
rad/s across the two independent readbacks. Use RK4 weights 1:2:2:1 and
exclude the fifth, post-step diagnostic. Applied force error stays within
0.993 µN.

| Integrated yaw-rate contribution [rad/s] | Neutral 0–165 ms | First applied packet 165–302.461482 ms |
| --- | ---: | ---: |
| C1 front / rear lateral (trapezoidal) | −0.02661 / −0.52743 | +1.60719 / −0.64936 |
| C2 front / rear lateral (RK4) | −0.14436 / −0.20683 | +1.62513 / +0.14726 |
| C2 front / rear width term (RK4) | −0.10265 / −0.10265 | −0.76708 / −0.76878 |
| C2 lateral minus V2 lateral at matched C2 motion/input | −0.29136 | −0.44812 |

C1 trapezoidal closure is within 0.00163 rad/s. On the first packet,
the C2 width term contributes −1.53586 rad/s, **77.4%** of the matched
C2–V2 yaw-derivative deficit. The remaining −0.44812 is in the lateral
terms. These integrals hold C2's realized motion fixed and quantify
derivative differences. Replay endpoints reflect the
state-dependent physical response as the trajectories diverge.

![Yaw, moment and wheel force reconstruction on the common interval](hf_w3_r1/yaw_diagnosis.png)

The solid vertical guide marks first activation. The dotted guide marks first
native application. C2 force series use RK stage states and the corresponding
held command. C1 force series use retained states and their pre-event command.

## Mechanisms and classification

- **Unjustified configuration assumption.** Stock SlipX justifies its spool
  for the reference car's locked **rear** axle. Its single differential
  selector applies to both driven axles in AWD. At reset each inner wheel
  delivers +3.0415 N and each outer wheel −3.0415 N. With equal unsaturated
  contacts, $v_{L/R}=v_x\mp rT/2$, and zero axle demand, the two spools
  give $M_{z,x}=-c_\kappa T^2r/v_x=-1.45993$ N·m. That is 77.5% of
  C2's reset yaw moment. Across the retained stages, algebraic
  $(1+\kappa)v_{wheel}/R$ agrees left/right within $2.14\times10^{-14}$
  rad/s on each axle. At the stitch the wheel-frame $F_x$ values are
  [+1.469, −1.085, +1.476, −1.092] N. No dynamic stage requires tire
  clipping. Tracks of 0.240 m and the 120 N per unit slip stiffness are
  inherited values that set the scrub magnitude.
  [Pinned differential and wheel model](https://github.com/ibrahimsel/slipx/blob/468490f5cf46386ad9fce463336deedd559b6912/src/core/slipx_core/src/l2_double_track.cpp)
  · [Pinned parameter rationale](https://github.com/ibrahimsel/slipx/blob/468490f5cf46386ad9fce463336deedd559b6912/src/core/slipx_core/include/slipx/params.hpp)
- **Legitimate structural mismatch.** SlipX uses (v_x-r y_i) per wheel,
  two-pass load transfer and lagged slip. The episode spans 4.628–5.178 N
  per wheel, $|\kappa|\leq0.02535$, geometric front
  $|\alpha|\leq0.09845$ rad and rear $|\alpha|\leq0.03250$ rad.
  Lag differs from geometry by up to 0.02124 rad, or 0.01827 rad after the
  first latch. On identical retained stages, substituting equilibrium
  slip angles changes the tracking yaw integral by +0.44676 rad/s.
  Opening the differential changes it by +1.53087 rad/s. The width
  term's steering-projection portion is about −0.00500 rad/s.
  These local substitutions preserve the sampled motion. The relaxation
  time constant is about 17 ms near episode speed.
- **Correct nominal parameter mapping with different tire laws.** Both
  axle slopes are 45 N/rad at their own static loads by centered
  finite difference. The SlipX contact receives 22.5 N/rad with a 4.903325 N
  static load versus the C1 split-contact equivalent of 4.905 N.
  V2 applies a load-linear slope and smooth combined-force attenuation.
  SlipX has C=1.68, E=0.42, load exponent 0.15 and an ellipse that leaves
  pure lateral force intact below clipping. The diagnostic comparison
  matches tire-frame $F_x$, load and slip magnitude with opposite slip
  signs. At nominal load and zero $F_x$ the front contact curves differ
  by 0.01146 N at 0.09845 rad. The maximum matched difference at sampled
  C2 tuples is 0.1571 N per wheel. The grid spans each axle's measured
  slip, loads and demand fractions and includes combinations whose
  extrema did not coincide. C2's 50:50 wheel-axis allocator differs
  from V2's load-proportional body allocation. At the stitch C2's front
  body force is −0.141 N versus +0.121 N in V2 on the C2 command.
  These effects remain in the open-differential replay.
- **No confirmed implementation or initialization error in the audited
  force and authority paths.** The neutral reset is reference-derived
  and out of lateral equilibrium for both plants. SlipX's initial lag
  equals its geometric tire slip. Its free-rolling wheel-speed seeds
  represent the reset state. The first algebraic stage recomputes the
  locked speed directly from motion, load and demand. The seeds do not
  drive Mode A forces. The retained timing and authority comparisons
  close. Physical drivetrain type, track, slip stiffness, relaxation
  and a dynamically consistent physical startup are unresolved for APEX.

## Controlled comparisons

All four traces start with the same retained state and use the same 14 C2
native commands on the exact event grid. The reproduced C2 matches all six
retained state channels bit-for-bit. The trace budget consumed four times
0.302461482 s simulated and 1.607 aggregate worker-wall seconds. The shorter
relaxation treatment uses the supported 0.015 m positive length on both
axles. It measures sensitivity to this change. Instantaneous equilibrium
was evaluated as a zero-duration force probe because the source rejects a
zero length. No optimizer or closed-loop execution was performed.

| Diagnostic configuration | $r$ at 5 ms [rad/s] | $r$ at stitch 2 [rad/s] | Common-input terminal gap recovered | Truth minus retained plan 2 node [rad/s] |
| --- | ---: | ---: | ---: | ---: |
| Original C2 spool | 0.265182 | 0.236523 | 0% | −1.042748 |
| Open, 0.045 m | 0.472117 | 0.947448 | 98.30% | −0.331823 |
| Spool, 0.015 m | 0.268356 | 0.253388 | 2.33% | −1.025883 |
| V2 on C2 inputs | 0.477719 | 0.959710 | reference | −0.319561 |

The open variant still differs from V2 in lateral velocity and heading at
the stitch (−0.0131 m/s and −0.0144 rad). Its yaw result meets the
[prospective dominance criterion](hf_w3_r1/PROBE_PROTOCOL.md) for this
episode. It does not exercise activation with new feedback, packets or
authority. The single-change effects are conditional on the episode and
cannot be added as independent contributions.

## Recommendation and proposed replacement gate

Approve the **open-AWD synthetic comparison** as a separately labeled test
configuration. Retain the same mass, inertia, geometry, reference, tire law,
relaxation, Mode A seam and event timing. It is the smallest treatment that
removes an unsupported two-spool assumption while preserving double-track
physics. For hardware established to use a locked axle, retain the lock and
first evaluate a drivetrain-aware handoff forecast offline against
held-out histories and the unchanged activation bounds. Separate error
from nominal versus applied commands, state-estimation age and plant
prediction. Any controller or authority change requires a new review.

1. Pin the approved variant and frozen C1/C2 assets. Verify the new register
   differs from C2 in differential only. Reuse HF-W3's source, frame, seam,
   modal and native gates where applicable. For the variant, verify equal
   wheel-frame $F_x$ in the neutral/open reset, body-force closure through
   the native event, and short interval 1 ms versus 0.5 ms convergence at
   the existing $10^{-5}$ component-wise SI tolerance. Read back the
   retained diagnostic replay and fixed timing before admitting a smoke.
2. Reuse the retained C1 smoke as control if the exact comparison inputs and
   environment qualify. Otherwise preregister one C1 smoke before the open
   candidate. Allow one 3 s open-AWD smoke, 225 worker-wall seconds at most
   per attempt and 450 total if both are needed. Atomically reserve each
   attempt in a dedicated ledger before launch. Keep the original 1 m/s
   floor, ≥0.08 m clearance, ≤0.25 m peak lateral error, ≤0.35 rad peak
   heading error, packet activation, applied authority and all original
   native, solver, numerical and authority gates. Require plan 2 activation,
   journal the exact-time and sampled residual for every stitch, and retain
   all stopped evidence.
3. Stop after the first unexpected result or the 3 s completion. Review
   the yaw and force evidence before authorizing further operation.

## Evidence and review

Independent Engineering Review reconciled the pinned differential, tire and
reset source with a separate stage rotation, yaw quadrature and matched
derivative readback. The reviewer also checked all saved replay commands,
the baseline reproduction, dominance calculation and plot. Focused
verification read the accepted HF-W3 hashes, regenerated the analysis from
the saved replays and checked the evidence artifacts and repository diff.
The initial postprocessing pass counted the fifth stage in RK4 quadrature
and stopped after the replays had finished. The reader was corrected and
used the saved traces without repeating any probe. No controller or plant
source was changed. Broad regressions, hardware qualification and closed-loop
execution are outside this verification.

[Reproduction and evidence](hf_w3_r1/README.md) ·
[Accepted C evidence](HF_W3_RESULT.md) ·
[Preserved numerical investigation](HF_W3_NUMERICS.md)
