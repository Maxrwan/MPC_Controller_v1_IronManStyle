# Bounded ASAP root-cause investigation

## Retained ASAP-JIT failure

The strongest supported mechanism is a rate-limited tracking reversal in the
corner. The applied steering stayed behind the changing nominal steering and
feedback during turn-in and unwind. The resulting front/rear force imbalance
first drove yaw below the nominal yaw rate and then above it. Continuous
nominal state stitching and valid optimizer output coexisted with that
physical mismatch.

| ASAP time | Measured progress | Yaw error | Observation |
| ---: | ---: | ---: | --- |
| 3.55 s | 19.812 m | −0.192 rad/s | Earlier mismatch, followed by partial recovery |
| 3.95 s | 21.313 m | −0.031 rad/s | Packet 26 activation. Nominal steering stepped −0.0681 rad |
| 4.10 s | 21.790 m | −0.165 rad/s | Packet 27 activation. Desired −0.426 rad, amplitude clipped −0.400 rad, rate-limited request −0.315 rad |
| 4.25 s | 22.250 m | −0.703 rad/s | Packet 28 activation. Desired −0.061 rad, request −0.289 rad |
| 4.32 s | 22.454 m | −1.118 rad/s | Negative peak near the unwind. Desired +0.168 rad, request −0.219 rad |
| 4.45 s | 22.820 m | −0.067 rad/s | Heading contribution +0.466 rad, desired +0.285 rad, request −0.089 rad |
| 4.55 s | 23.103 m | **+1.268 rad/s** | Packet 30 rejected. Packet 29 retained 0.650 s of horizon |

The error grew over successive application ticks. The steepest changes
followed nominal steering switches, including the +0.0722 rad step at packet
28. That step changed nominal yaw acceleration by +12.50 rad/s² at a
state-continuous stitch. From 3.95 s through the last available tracker
request, 59 of 60 steering requests were rate limited and four exceeded
the amplitude limit before clipping. Application followed each request by
5 ms. There were zero additional application clamps in that interval.
The yaw-rate error was already outside ±1 rad/s between the packet 28
and 29 checks. The terminal stop occurred at the next rejected activation.

![Measured and nominal tracking around the failure](tracking.png)

![Steering authority and combined tire utilization](authority.png)

Using accepted V2 diagnostics with the applied command and held nominal
input, the reconstructed moment balance was
`d(r_meas − r_nom)/dt = (M_meas − M_nom)/I_z` with `I_z = 0.025 kg·m²`.
At 4.25 s the plant moment was +0.055 N·m and nominal was +0.428 N·m.
Actual front/rear lateral forces were −7.90/−8.45 N and nominal were
−5.00/−7.84 N. At the stop the moments were +0.246 and −0.048 N·m,
respectively. That difference corresponds to +11.77 rad/s² at the retained
terminal state.

| Interval | Observed yaw-error change | State | Steering | Longitudinal command | Integration residual |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4.10–4.32 s | −0.953 | +1.284 | −2.245 | +0.008 | +0.001 |
| 4.32–4.55 s | +2.385 | −0.315 | +2.672 | +0.030 | −0.002 |

Entries are in rad/s. Each attribution averages the six possible orders
for substituting measured state, applied steering and applied longitudinal
command for their nominal counterparts in the nonlinear force closure.
This is an instantaneous decomposition integrated over known input holds.
It includes state evolution and does not estimate what a different
controller would have done. The measured speed was 0.125 m/s below
nominal at rejection. The direct longitudinal-force contribution was small
during both swings. Neither physical axle reached combined utilization
1.0 in the observed process.

### Equal-progress comparison

On the common 19.514–23.103 m window, A-JIT's absolute yaw error peaked at
0.552 rad/s and ASAP-JIT's reached 1.268 rad/s. Peak heading errors were
0.122 and 0.222 rad. Peak lateral errors were 0.0305 and 0.0605 m. At
23.103 m, measured-minus-active-nominal errors in canonical order were

| Case | vx (m/s) | vy (m/s) | r (rad/s) | heading (rad) | progress (m) | lateral (m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A-JIT | −0.0014 | +0.0041 | +0.1521 | +0.0042 | −0.0001 | −0.0011 |
| ASAP-JIT | −0.1250 | +0.0660 | +1.2676 | −0.1725 | −0.1149 | −0.0201 |

The comparison uses linear progress interpolation only inside retained
coverage. A-JIT uses its actual acceptance trims and resamples from its
predicted physical start at renewals. ASAP-JIT instead keeps the committed
nominal state continuous. The different reference motion is part of the
observed architecture comparison. This experiment does not isolate the plant
motion counterfactual of replacing either reference alone.

### Implementation disposition

| Hypothesis | Disposition | Evidence |
| --- | --- | --- |
| Delayed, rate-limited steering explains the sign changes and the yaw stop | **Supported** | Requests and applications reconcile. Steering dominates the integrated moment difference through both swings. |
| Actuator saturation means the physical tires exceeded their domain | **Contradicted** | Retained combined utilization remained below 1.0, including peak front/rear 0.888/0.884. The steering rate was the binding actuator limit. |
| Longitudinal force allocation independently drove the yaw error | **Contradicted as a dominant direct contribution** | The longitudinal channel accounts for +0.008 and +0.030 rad/s in the two intervals. Speed history still affects the state and tire forces. |
| Fractional RK4 sample or future-prefix selection was wrong | **Contradicted for the reconstructed events** | The 200 ms anchors used the next committed packet before activation, including packet 29 as source for packet 30. Plant and symbolic yaw moments agreed on reconstructed nominal states. The rejected stitch's state discrepancy was 1.42e-14. |
| Gain indexing or Riccati calculation produced an incorrect steering request | **Contradicted for retained rows** | Rebuilt gains for packets 26–30 and every retained steering feedback sum match. The gain/grid changes occur at the expected nominal boundaries. |
| Incorrect pending-command or activation order caused the mismatch | **Contradicted for retained rows** | All requests reconstruct using the recorded preceding applied command. The 5 ms application delay is present. Releases around the failure had pending tracker commands, while the accepted activation events occurred with the previous command already applied. |
| Nominal input transitions increased tracking demand | **Supported** | Packet 26 and 28 steering changes of 0.068 and 0.072 rad followed the previous nominal knot by 50 ms. The nominal NLP enforces increments on its 100 ms stages. The actual tracker still enforces 1 rad/s. This is a discrepancy between the nominal zero-order-held profile and available physical slew, with no evidence that the configured constraint was misapplied. |
| Preview curvature mismatch caused the yaw moment discrepancy directly | **Contradicted as a direct mechanism** | The accepted yaw-moment map depends on vehicle state and inputs. Preview and physical curvature enter Frenet motion, so an indirect effect on tracking and future reference remains unresolved. |
| Zero-delay unsaturated local stability implies correct tracking in this maneuver | **Contradicted** | The reconstructed ideal frozen-time spectral radii were 0.953–0.982. The scaled chronological ideal lateral map reached singular gain 1.078. The actual trajectory evolves with saturation, 5 ms delay and moving nominal dynamics. These linear computations describe the ideal response only. |
| A different correction or command policy would prevent the failure | **Unresolved** | The retained data identify authority loss under the implemented law. They cannot show a counterfactual trajectory. |

The reconstructed evidence does not identify a defect in gain selection,
fractional interpolation, applied chronology or future-reference authority.
No corrective source change and no corrective ASAP-JIT short attempt were made.

## ASAP-R symbolic screen

Both exact reserve optimizer fixtures passed. Startup was solved from the
original physical initial state. The corner-entry check reused the retained
ASAP packet 26 anchor and the packet 25 warm seed. Peak nominal front/rear
utilization across checked shooting nodes, RK4 stages and endpoints was
0.655/0.632 at startup and 0.769/0.800 in corner entry. No constraint or
admission tolerance was changed.

The sole short attempt used the exact existing reserve problem, 150 ms
imposed preparation availability, 200 ms stitching lead, 100 Hz TVLQR and
5 ms application delay. It passed the original stop location and then
rejected packet 35 at **5.300 s and 25.090 m**. Measured-minus-nominal yaw
rate was **+1.0782 rad/s**, above the unchanged 1.000 rad/s limit. Packet 34
remained active with 0.650 s of horizon. Its nominal splice into packet 35
agreed to 1.07e-14 in the recorded state. All 37 optimizations were admitted,
34 recurring handoffs activated, and the candidate awaiting physical
authority was rejected once. The original event-list metric counts the 34
accepted rows. The terminal diagnostic records the single rejection.

| Reserve short-screen check | Observed |
| --- | --- |
| Maximum nominal combined utilization, front/rear | 0.799997 / 0.800000 |
| Maximum measured-plant combined utilization, front/rear | 0.867 / 0.862 |
| Largest nominal steering increment | 0.090000 rad |
| Largest primal infeasibility | 4.14e-8 |
| Largest admitted slack | 9.09e-11 m |
| Remaining tracker-observed horizon, minimum | 0.610 s |
| Final 450 ms steering requests rate limited | 43 of 44 |
| Largest final-window desired-to-applied steering gap | 0.328 rad |
| Recurring complete preparation mean / p95 | 207 / 245 ms |
| IPOPT backend mean / p95 | 180 / 224 ms |

The computational observations use the local symbolic backend and describe
wall time. They are separate from the imposed 150 ms logical preparation
schedule. The complete-preparation population excludes startup and the
preparation still pending when the attempt stopped. No hardware timing
can be inferred.

![Equal-progress comparison including the symbolic reserve screen](reserve_comparison.png)

In the shared 19.518–23.103 m window, reserve tightening reduced the
peak yaw error from 1.268 to 0.972 rad/s and yaw RMS from 0.440 to
0.356 rad/s. Peak lateral error changed from 0.0605 to 0.0574 m and
lateral RMS from 0.0310 to 0.0307 m. At the original stop location the
reserve yaw error was +0.924 rad/s. The two ASAP cases reached that point
at 4.550 s and 4.552 s and had almost the same mean planar speed across
the progress window, 3.375 and 3.375 m/s. The one-shot improvement at that
location did not coincide with a materially slower passage. Measurement at
equal progress and the similar local pace help rule out a simple timing
offset. They cannot isolate robustness from the changing nominal force and
feedback histories. At the reserve stop progress, A-JIT's retained yaw
error was +0.070 rad/s.

Tightening reduced the original yaw excursion and moved the failure
approximately 1.99 m farther along the track. Continued steering rate
saturation shows that this reserve profile did not give TVLQR sufficient
corrective authority through the whole short screen. Physical tire
headroom alone did not resolve the steering slew requirement.

## Disposition

- **ASAP-JIT — reject for this operating envelope.** Preserve the original
  implementation as experimental evidence. The retained record supports an
  achieved-tracking limitation under this fixed nominal and feedback policy.
- **ASAP-R — defer.** Keep the feasible symbolic formulation and its partial
  improvement. The short screen failed the physical continuity gate. The
  full lap, disturbance comparison and native compilation prerequisites were
  therefore unmet. No new generated-code investigation or compiler attempt ran.
- **A-JIT — retain the accepted primary path.** Its prepared Pi program stays
  pinned to its existing executable and separate authorization. One
  synthetic scenario and one attempt per configuration are insufficient for
  a broader operational conclusion.

[Verification and resource ledger](VERIFICATION.md) ·
[Retained diagnosis](diagnosis.json) · [Reconciled machine readback](verification_readback.json)
