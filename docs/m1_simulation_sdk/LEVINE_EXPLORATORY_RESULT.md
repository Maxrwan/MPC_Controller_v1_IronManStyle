# Levine RK4×8 exploratory SDK delivery

**VERIFIED_AWAITING_ACCEPTANCE for synthetic integration. Formal numerical
qualification remains open.** One isolated global-reference, ground-truth run
completed 5.000 simulated seconds. The exact packaged candidate used 65.956 s
all-in against the 240 s aggregate ceiling. Execution stopped after the first
attempt. No separate diagnostic solves or other closed-loop attempts ran.

## Outcome

| Check | Observed |
|---|---:|
| Ground-truth samples at 100 Hz | 501 |
| IPOPT successes and valid admitted packets | 34 / 34 |
| Consecutive exact activations | 32 |
| Genuine independent-plant native latch receipts | 471 |
| Expiry cancellations and final outstanding proposal | 13 and 1 |
| Minimum sampled center-of-gravity clearance | 0.37687 m |
| Peak combined axle utilization at evaluated boundaries and latches | 0.19223 |
| Plant forward speed at integration boundaries | 0.58564–1.22142 m/s |
| Peak applied steering rate | 1.00000 rad/s |

The first activation was 159.461482 ms after the 10 ms origin. Plan 32 held
authority at the endpoint. Plan 33 was valid with a stitch after the endpoint.
Plan 34 also solved and was retained, with both its scheduled visibility and
stitch after the endpoint. Every activated plan had exact stitch correspondence.
Every native receipt matched the permit, command, local identity, 5 ms apply
offset and live lease. The plant continued through 39 ground-truth samples
below the former 0.65 m/s threshold, from 1.330 to 1.710 simulated seconds.

| Tracking error | RMS | Peak absolute |
|---|---:|---:|
| Lateral | 0.02490 m | 0.05022 m |
| Heading | 0.05638 rad | 0.13016 rad |
| Forward speed | 0.19139 m/s | 0.41433 m/s |

## Numerical evidence

The old Plan 7 raw decision and parameters reproduce the admitted trajectory
and nominal dense sample times. Its minimum stage speed was 0.613127 m/s.
The peak 12.5 ms fast-mode RK4 gain was 0.47025. On the scales specified in the
[execution protocol](LEVINE_EXPLORATORY_PLAN.md), the peak shooting state and
combined sensitivity gaps were 0.000145 and 0.00542. The dense interpolation
gaps reached 0.01109 and 0.17245. Local RK stage sensitivity disagreement
reached 0.62788. Replaying the historical plant through containment gave a
maximum one-step refinement gap of 0.0000292. In the new run, Plans 1–7 matched
the old requests apart from epoch identity, with byte-identical optimizer
initial decisions, parameters, bounds, options and native output arrays.

The new run had 3,663 projected warning points across Plans 1–14. Each
point retains severity, time and measured values in the worker log. The
readback groups points into sampled spans and records plan authority and
subsequent observed operation. Warning metrics were state and sensitivity
agreement. The last projected warning was at 2.204 simulated seconds.
Plan 15 activated 100 ms later, and 274 native receipts followed that projected
warning time. Predicted warning times can fall outside the issuing plan's active
interval. None of the observed plant probes emitted a warning.

| Peak diagnostic over all captured preparations | Scaled state gap | Scaled state/input sensitivity gap |
|---|---:|---:|
| Shooting interval endpoint | 0.000751 | 0.03300 |
| Dense interpolation from the shooting knot | 0.01476 | 0.20802 |
| Local 12.5 ms map at an RK stage state | 0.06830 | 0.76795 |
| Fine-versus-finer local map at an RK stage state | 0.0000639 | 0.000673 |

The smallest predicted stage speed was 0.57745 m/s and the peak coupled
fast-mode RK4 gain was 0.61072. Peak scaled shooting-state map condition
number was 94,302, below the warning value of 100,000. The independent
plant step vs eight subdivisions had peak scaled state gap 0.0001093.
The combination of damped coupled modes and sizeable local sensitivity
disagreement limits any inference of numerical adequacy beyond this run.

## Expenditure and verification

| Wall time | Min / median / max | Total |
|---|---:|---:|
| Native IPOPT per preparation | 0.097 / 0.118 / 0.179 s | 4.155 s |
| Prediction diagnostics per preparation | 0.368 / 0.395 / 0.704 s | 14.468 s |
| Total preparation | 0.529 / 0.566 / 0.928 s | 20.416 s |

All 34 solves returned `Solve_Succeeded`. Iterations were 14 / 16 / 24
min/median/max out of the original 100 cap, 573 in total. The fixture uses
12× wall pacing. These timings establish no real-time throughput claim.

Independent Engineering Review checked the correction boundary, reconstructed
the retained Plan 7, compared the first seven matched solver transactions and
reconciled the final run. Focused verification passed 24 SDK and M1 tests, a
clean Darwin ARM64 install, a read-only patch-application check against
Simulation revision `a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14`, and an
optimizer-free replay from the captured optimization and real native-hold
inputs. Replay checked all 34 exact requests, original admission, projected
diagnostic events, plant states, ground truth and application chronology.

## Package and replacement worker

The [exact tested ZIP](levine_exploratory/APEX_M1_Simulation_SDK_Levine_RK8_Exploratory.zip)
has SHA-256 `ce8face5122ea47c04f5e1ca0435c10bffe708d73aa04a6e4777a9a9c3e2c19f`
and source revision `6e3c78c2683446f0d88b403c46dd1abe5e459c89`. Its profile
is `apex.m1-simulation-sdk/levine-rk8-exploratory-1`. It can be rebuilt
byte-for-byte with `tools/build_m1_simulation_sdk.py --revision <revision> <archive>`.
The [frozen release](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/apex-control-m1-v1.0.1)
and the earlier SDK archive and evidence are preserved.

Extract the full ZIP and run `sh install.sh` in the extracted directory.
The replacement executable is `apex_sim.py` with the SDK's Python 3.12
environment. For the pinned Simulation repository, point
`APEX_SIM_SDK_ROOT` at the extracted directory and
`APEX_SIM_SDK_PYTHON` at its `.venv/bin/python`. Apply the bundled
`compat/simulation-a888fb5.patch` after `git apply --check`. Start the
existing Humble coordinator with a fresh output directory and keep its original
native bridge, ground-truth source and guards. The archive README
contains exact commands and the existing bounded-mode selectors.

The delivered evidence is for the isolated synthetic NumPy plant and native
hold endpoint. Live Gym/ROS, commanding Localization, active obstacle avoidance
and physical vehicle operation remain separate qualification stages. The original
0.5–6 m/s domain is unchanged. This run covers the measured speed range above.
Frozen M1 and the primary controller retain RK4×4.

The [evidence directory](levine_exploratory/) contains the byte-preserved worker
log and event journal, launcher ledger, optimizer-free readback and historical
Plan 7 recheck. Use the hashes in `SHA256SUMS` to verify the copies.
