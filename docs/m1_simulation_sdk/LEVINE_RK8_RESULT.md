# Levine RK4×8 compatibility result

**Gate A failed at the prospective qualification floor.** The sole five-second
synthetic attempt contained at **1.051 simulated seconds**. All seven optimizations
converged and passed the original frozen numerical admission. Six plans activated
at their exact stitches. The qualification screen rejected Plan 7 because a
predicted RK stage fell below 0.65 m/s. No retry or corrected distribution followed.

The exact tested source was `b3306d9f39433756ca55544951d7fe32716f7f96`, identity
`apex.m1-simulation-sdk/levine-rk8-1`. Its temporary test ZIP hash was
`28f2adb366cf62ed28310d11c19b09cbd2bb0597c69f45579f1455787f190b8d`.
The original exported archive retains SHA-256
`ca111b741028d9a2cb1eb939fd8120c9b61f6e4d3b806b3e774abfa8c7a2776a`.
Frozen M1, Workbench, vehicle, reference, primary RK4×4 configurations and
the historical Plan 5 failure evidence are intact. [Prospective protocol](LEVINE_RK8_PLAN.md)

## Numerical acceptance

The separately identified candidate's eight 12.5 ms nominal steps and 12.5 ms
dense interpolation ceiling preserve the 100 ms shooting interval and 0.8 s
horizon. The 88/123/642 layout repeats the existing speed and Frenet domain
guards at the extra stage states. Common physical and variable bounds,
cost, shifted primal warm start, IPOPT settings and cap, 5 ms startup forecast,
10 ms TVLQR method, and frozen owner/commit/activation/application code were
preserved. IPOPT calls used the pinned CasADi 3.8.1 backend. The fixture's
qualification screen was outside the NLP and left the underlying 0.5–6 m/s
domain intact.

The recorded Plan 7 release, logical visibility and scheduled stitch were
**915, 1,061 and 1,107 ms** absolute, respectively. IPOPT returned
`Solve_Succeeded` in **24 iterations** and max primal violation
**3.8324e−10**. Independent readback reproduced frozen admission and the
screen's first rejection at interval 2, stage 17, using zero-based indices.
That state had $v_x=0.648252$ m/s, $s_{abs}=9.198832$ m and Frenet denominator
0.886157. Its local fast-mode gain was approximately 0.405. The failure was
the declared lower-speed qualification limit. The unapplied trajectory's full
stage minimum was **0.613127 m/s**. This record supplies no basis for broadening
qualification by lowering the limit. Plan 7 never committed or activated.
Plan 6 still had a nominal packet at the containment tick. The fixture stopped
before the next scheduled application.

The new Plan 5 converged in 21 iterations. This candidate's earlier packets
changed its path and optimizer inputs. That outcome leaves the exact cause of
the historical RK4×4 Plan 5 failure non-unique. [Historical failure](VERIFICATION.md) ·
[Diagnosis](PLAN5_DIAGNOSIS.md) · [Exact request and solver records](levine_rk8/worker.log.gz)

## Observed prefix

| Measurement | Result |
|---|---:|
| Logical progress | 1.051 / 5.000 s, from absolute 10 to 1,061 ms |
| Native sequence | 87 exact permit/latch/ACK chains, two stitch cancellations, one pending offer at halt |
| Exact activations | Six, at 169.461482, 312.461482, 479, 653.5, 779 and 956.5 ms absolute |
| IPC and feedback | 397 ordered IPC calls, 222 ticks and 106 genuine 100 Hz observations |
| Applied steering and longitudinal input | −0.003335 to +0.050527 rad, −0.518437 to −0.064923 m/s² |
| Maximum elapsed applied steering slew | 1.000000 rad/s within roundoff |
| Sampled forward speed | 0.785865 to 1.000000 m/s |
| Minimum sampled CG clearance | 0.690348 m |
| Maximum sampled combined grip utilization | 0.065689 |
| Tracking RMS, lateral / heading / speed | 0.004518 m / 0.020440 rad / 0.087895 m/s |
| Peak absolute tracking error, lateral / heading / speed | 0.009911 m / 0.049094 rad / 0.214135 m/s |
| Successful packet qualification samples | 337 per packet for Plans 1–6, min forward speed 0.672915 m/s and max fast substep gain 0.519825 |

The tracking, clearance, utilization and observed-speed metrics above use
the 106 logged 100 Hz observations. They describe the independent NumPy V2
plant run, separate from full footprint clearance, live Gym/ROS or physical
results. The independent native-input readback reproduced all 106 logged states
bit-for-bit. At its 309 integration-boundary and latch-side checks, forward speed
remained at least 0.785349 m/s, peak grip was 0.088462, and the local fast-mode
gain was at most 0.520083. Nominal screening covered all RK stages, terminal and dense TVLQR
sample locations for the accepted packets. [Endpoint journal](levine_rk8/journal.jsonl.gz)

## Timing and verification

The seven optimizations used **0.908462 s** summed optimizer wall time.
Min/median/max were **0.102023 / 0.125517 / 0.167495 s**. Full preparation
with dense gain calculation, capture and screening used **1.320994 s** summed
worker time, min/median/max **0.162163 / 0.180507 / 0.233251 s**.
The inner worker scope used **14.346486 s**, including paced waiting and cleanup.
The all-in outer ledger was **15.944756 s**, within the existing allowance.
Neither watchdog expired. This consumed the sole remaining closed-loop attempt.
The separate single-NLP diagnosis budget was unused in this phase. Native
pools were unenumerated on this Mac and these measurements do not establish
real-time operation. [Expenditure ledger](levine_rk8/launcher.json)

Clean offline install and optimizer-free graph verification passed on native
Darwin ARM64 and emulated Linux AMD64. The coupled geometric reference preflight
passed 915 samples on both, with minimum Frenet denominator 0.776133 and maximum
fast-mode gain 0.777769. A zero-step packaged IPC startup and close passed without
an NLP dispatch. All 23 focused tests passed. Independent Engineering Review
verified the archive and frozen source, then reconciled the raw run and reproduced
the rejected stage. The offline audit recreated exact request inputs, warm
vectors, steering-constrained bounds, frozen admission, predecessor anchors,
stitch times, and native application accounting.

The candidate source and evidence are retained for review. A full five-second
Levine run, live Gym/ROS, commanding Localization, active obstacle avoidance,
and operation across the optimizer's full speed domain remain unqualified.
No RK4×8 recipient distribution was published after the failed gate.
[Machine readback](levine_rk8/readback.json) · [Evidence digests](levine_rk8/SHA256SUMS)
