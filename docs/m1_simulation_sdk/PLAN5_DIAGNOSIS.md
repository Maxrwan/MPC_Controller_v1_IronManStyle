# Levine SDK Plan 5 numerical diagnosis

**WORK_COMPLETE_PENDING_REVIEW. Gate A remains withheld.** The original Plan 5
returned the IPOPT iteration-limit status. Coupled prediction derivatives and
matched proxy solves establish that 25 ms integration can amplify a fast Gym
vehicle mode and materially worsen numerical conditioning at this operating
point. Its interaction with the shifted initializer and increasingly curved
preview is the leading explanation. The actual failed primal, residuals and
nominal request were not retained, so the specific iteration failure cannot be
attributed uniquely. No operational implementation defect was identified.

## Retained request and preview

The delivery at `9c8f8464a61b30478072828e11b2f71b32436173` records four admitted
preparations and exact activations, followed by Plan 5. All times below are
absolute logical milliseconds. Plans 2–5 take their anchors and previous inputs
from the committed nominal packet, even when the packet is queued at release.

| Plan | Release / source sample / stitch, ms | Prior nominal knot, ms | First steering increment bound, rad | Preparation wall, ms |
|---|---:|---:|---:|---:|
| 1 | 10 / 10 / 169.461482 | Startup | 0.09000 | 351.707 |
| 2 | 153 / 150 / 312.461482 | 269.461482 | 0.03870 | 136.569 |
| 3 | 296 / 290 / 479 | 412.461482 | 0.05988 | 135.040 |
| 4 | 460 / 460 / 653.5 | 579 | 0.06705 | 247.058 |
| 5 | 596 / 590 / 779 | 753.5 | **0.02295** | 462.193 |

At the 10 ms reset the ground truth was `[1, 0, .0387729, .249546, 8, −.112152]`
in canonical SI order, with a zero native hold. The archived startup predictor
and events reconstruct Plan 1's anchor at `s_abs=8.154306 m`. Its preview
reaches 8.938046 m with max centreline curvature 0.444388 m⁻¹ and geometric
steering feedforward 0.094344 rad. Plans 2–5 do not retain their nominal
state/hold values, preview parameters, seed bytes, initial decision, iterate
trace or optimizer residuals. The logged source-state vectors and native held
commands do not identify the prior nominal trajectory. The source-stamp
table, first-increment limits, startup reconstruction and Plan 5 input proxy
are independently distinguished in the [offline evidence](plan5/offline.json.gz).
[Original SDK trace](verification/levine-native-journal.jsonl.gz) ·
[Original SDK worker](verification/levine-native-worker.log)

Plan 5's exact 590 ms sample was `[.943281809, −.002741064, −.012163168,
.213602817, 8.554134679, .022159741]`. Phase 16G.4 records nearly the same
schedule and measurement from a separate episode. Its rounded reconstruction
gives a proxy anchor `[.910521, .021218, .179361, .187422, 8.726696, .057620]`
and previous nominal input `[.072157, −.218416]`. These values constrain a
representative test. The SDK's exact Plan 5 inputs remain unknown. The nine
proxy nodes run from 8.726696 to 9.606208 m. Centreline/racing curvature reach
1.294/1.198 m⁻¹, left/right widths remain at least 0.696/0.815 m, minimum signed
reference-point clearance is 0.523 m, and the minimum reference Frenet
denominator is 0.776. The supplied preview keeps 1 m/s, sets lateral velocity and normalized
body-force feedforward to zero, and uses (r_{ref}=v_{ref}\kappa_{ref}).
Geometric steering rises from 0.0393 to 0.3766 rad. Track-boundary, reference
and input constraints remain as delivered. These channels describe tracking
targets with no claim of dynamic-equilibrium or swept-footprint clearance.
[Historical reconstruction](https://github.com/mowafy44/APEX/blob/a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14/docs/Phase16G4_Solver_Convergence.md)

Plan 4 starts at 653.5 ms, and Plan 5 stitches 125.5 ms later. The warm
initializer advances one 100 ms column and replaces only the first state.
Old controls and the shifted tail can therefore mismatch the new first slew
allowance and the new shooting map. Plan 5's solver result was available at
763 ms while Plan 4 remained active and before the 779 ms stitch deadline. Recurring requests were released by the original commitment
path. The trace supports nominal lineage and timing, while the actual
predecessor's state and input continuity at 779 ms remain unreconstructible.

## Conditioning and backend

The [offline output](plan5/offline.json.gz) retains the (6\times6) state and
(6\times2) input Jacobians of the exact V2 continuous model and the actual
nonlinear 100 ms maps, including Frenet couplings at fixed interval curvature.
Independent high-resolution comparisons use RK4×128 with RK4×64 agreement
checked. State/input matrix error is measured in dimensionless coordinates
using scales `[1 m/s, .5 m/s, 1 rad/s, .1 rad, 1 m, .1 m]` and
`[.2 rad, 1 m/s²]`. The fast continuous eigenvalue at the SDK Plan 5 release
observation and acknowledged hold is −119.52 s⁻¹. Under the classical RK4
polynomial its amplification per substep is **1.351 (25 ms)** versus
**0.274 (12.5 ms)**. The actual 100 ms nonlinear body block has a spurious
eigenvalue magnitude of **2.209** on RK4×4, while RK4×8's two fast body magnitudes
are approximately **0.00381** and **0.000031**. The near-neutral body mode is
reported separately. At the rounded Plan 5 anchor and prior nominal pair the
fast rate is −123.43 s⁻¹ and the RK4×4 body-block gain reaches an eigenvalue
magnitude of 6.479. This uses both coupled lateral/yaw modes and the full
longitudinal and Frenet derivatives. It is a local numerical stability test.

Gym ((C_f+C_r)/m) is 52.20 m/s² per rad versus 45.00 for the frozen synthetic
vehicle. The yaw factor ((C_f l_f^2+C_r l_r^2)/I_z) is 113.40 m/s² versus
81.00. The corresponding low-speed terms scale with (1/v_x). In the
coupled straight-state sweep at 1.00 m/s, fast substep gain is 1.065/0.281 for
Gym RK4×4/×8 and 0.342 for the frozen vehicle on RK4×4. At the unchanged
0.50 m/s model floor, even Gym RK4×8 gives **1.090**. RK4×8 therefore needs
qualification within a prospectively specified Levine operating neighborhood.
The main SDK speed domain remains unchanged.

At the 1 m/s terminal reference, the same positive-definite DARE matrix
applies to every request. Its residual is 1.55e−11 in infinity norm and the
design closed-loop radius is 0.990 at 10 ms. The matrix condition is
(9.56\times10^3) in unscaled coordinates and 97.0 with original lateral
design scales. Those results support terminal-design consistency. The frozen
TVLQR packet gain calculation occurs only after optimizer admission.

Accepted host and SDK paths both use Darwin ARM64 CPython 3.12.14,
CasADi 3.8.1 / IPOPT, NumPy 2.5.3 and SciPy 1.18.1. They use the same adapter,
100-iteration cap, `tol=1e-7`, `acceptable_tol=1e-6`,
`constr_viol_tol=1e-7`, zero bound relaxation and original bounds. Both set
`warm_start_init_point=yes` and pass a primal `x0` without dual multiplier seeds.
The SDK wheel links IPOPT to CoinMumps and Accelerate. All 31 pinned solver
library bytes matched the available local Workbench environment. The accepted
host receipt lacks individual binary and effective resolved solver records
sufficient to attest bit-for-bit parity with that historical process. No native
pools were enumerated on this Mac. The return status establishes iteration-cap
termination, while the actual failed primal feasibility and scaled dual
error remain unknown. [Frozen host record](../m1_consolidation/recovery/README.md) ·
[IPOPT termination and tolerances](https://coin-or.github.io/Ipopt/OPTIONS.html)

## Three isolated calls

The Plan 4 precursor uses the retained plant state passively propagated from
650 to 653.5 ms under the actual hold, and that held input stands in for the
unavailable nominal input. The standard cold initializer had zero initial
constraint and variable violations on this proxy. IPOPT exhausted 100 iterations
with 0.007066 max shooting violation in the yaw-rate component and scaled dual
error 0.05996. The failed iterate was discarded. Both Plan 5 comparisons used
the exact same 88-element shifted primal from the precursor's original feasible
rollout and the same 123-element parameter vector and bounds semantics. This
proxy shift retains a 0.01293 rad violation of the tightened first increment
in both cases. The actual SDK Plan 5 initial violations are unknown.

| Same proxy inputs and original IPOPT cap | RK4×4 | RK4×8 |
|---|---:|---:|
| Initial maximum shooting defect | 0.39168 | 0.20775 |
| Scaled equality-block condition at common seed | 28.01 | 19.93 |
| IPOPT iterations | 88 | 20 |
| Final max constraint violation | 5.06e−10 | 8.78e−13 |
| Final IPOPT scaled dual error | 5.49e−9 | 1.03e−12 |
| Mean constraint evaluation, per call | 71.7 µs | 132 µs |
| Mean constraint Jacobian evaluation, per call | 0.649 ms | 1.280 ms |
| Optimizer wall | 0.318 s | 0.123 s |
| Isolated preparation with frozen gain calculation | 0.350 s | 0.152 s |

Both returned points passed frozen admission on their own discretization with
max corridor slack below (10^{-6}) m. At the *same* accepted RK4×4 decision,
the scaled shooting equality-block condition is **771** with RK4×4 and **19.4**
with RK4×8. Cross-evaluating the returned points produces 0.221/0.237 maximum
shooting defects across the two maps, showing materially different predictions
despite the same continuous equations. These are equality Jacobian conditions
and SI component residuals. They do not measure the IPOPT KKT system. RK4×8
increases nonlinear constraint work per evaluation and was faster overall in
this pair through fewer iterations. This pair is insufficient to project live
timing. Gain timing retained the original dense sample step for both tests and
does not measure a consistent RK4×8 runtime. [Single-NLP inputs and outcomes](plan5/) ·
[Optimizer-free cross-model readback](plan5/readback.json.gz)

Integration Phase 16G.4 reports a warm Plan 5 failure and an 83-iteration
cold success for its reconstructed request. Its shifted-control rollout also
failed, which argues against treating initial shooting defects as the sole
mechanism. Phase 16G.5 reports a separate cold-start Plan 6 failure at 100
iterations, convergence at 123 with a diagnostic larger budget, and 21 with
RK4×8 under the original cap. Its larger qualification used cold starts. The
upstream raw G.4/G.5 arrays cited by those reports are absent from the pinned
handover. The later 925-row safety envelope is a different experimental
profile. These prior outcomes support discretization and initializer sensitivity
and do not authorize either change in the primary controller. [Phase 16G.4](https://github.com/mowafy44/APEX/blob/a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14/docs/Phase16G4_Solver_Convergence.md) ·
[Phase 16G.5](https://github.com/mowafy44/APEX/blob/a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14/docs/Phase16G5_Gym_M1_Numerical_Qualification.md)

## Primary decision

Propose a separately identified **Levine SDK numerical compatibility
candidate** with eight 12.5 ms steps across each original 100 ms shooting
interval and a consistent nominal interpolant step ceiling. Keep the horizon,
continuous V2 equations, vehicle/reference, objective, native bounds and
original constraint types. The 128 additional RK stage states each have the
existing forward-speed and Frenet guards (386 → 642 rows). Keep the 100-iteration
cap, shifted warm policy, 10 ms TVLQR method and all asynchronous owner and
handoff rules. Retain RK4×4 for frozen M1, Workbench, racing simulation and the
intended physical controller. Establish the physical RK4×4 operating envelope
after SID with identified vehicle parameters and full coupled sensitivities.

**Keep the remaining closed-loop smoke withheld.** First approve the candidate
identity and qualify its operating neighborhood with consistent dense sampling
and the unchanged shifted policy. Add exact capture of request lineage, packed
(p/x_0), effective bounds, options and iteration/admission evidence for the
next execution. The proxy test is insufficient to replace those checks. No
scientific settings or runtime files changed in this task.

Three workers used **5.607961 s** aggregate wall, including child startup and
output, within the 15 s cap. No closed-loop or benchmark campaign ran. The
remaining issued smoke and its budget were preserved. Independent Engineering
Review verified the reconstruction limits, coupled derivative checks, identical
proxy inputs, admission/residuals and accounting.

For optimizer-free readback, decompress `offline.json.gz` alongside the three
solve and ledger JSONs in a scratch directory. Use the delivered SDK's CPython
environment and run the [diagnostics script](../../tools/diagnose_m1_sdk_plan5.py)
with `--sdk /path/to/extracted/sdk --output /scratch/check.json --read-back`.
The archived hashes are in [SHA256SUMS](plan5/SHA256SUMS).
