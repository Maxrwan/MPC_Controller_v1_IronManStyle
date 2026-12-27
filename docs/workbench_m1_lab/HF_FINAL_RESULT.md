# HF-FINAL · Open-AWD evidence and campaign stop

**Campaign status: stopped at Stage 1 on terminal journal serialization.**
**Verification status: focused verification complete, awaiting Primary
acceptance of the stopped campaign record.**

The frozen M1 NMPC–TVLQR maintained simulated tracking and valid authority
through 3.000 s against C2-OPEN, an independently developed four-wheel
model with open AWD. That is positive evidence over the initial gamma-1
segment. The revised C2-FINAL package passed optimizer-free checks. Its
closed-loop performance on the smoke, representative section and full lap
remains untested.

## Evidence progression and consumption

| Stage or evidence | Outcome |
| --- | --- |
| Retained matched C1 V2 | Passed the 3.000 s HF-W3 smoke, reaching 8.5611 m. |
| Retained C2-SPOOL | Stopped on plan 2 continuity at 0.302461482 s. HF-W3-R1 identified dual-axle spool scrub. The case is preserved without a new attempt. |
| 1 · C2-OPEN differential-only smoke | Reached 3.000 s and 8.5556 m with valid authority. Terminal summary write raised a serialization exception. Campaign verdict STOP. |
| 2 · C2-FINAL revised smoke | Unreserved. |
| 3 · C2-FINAL representative section | Unreserved. The prospective endpoint was 41.1 m. |
| 4 · C2-FINAL full lap | Unreserved. No full-lap result. |
| 5 · Matched V2 full lap | Unreserved. Historical gamma-1 and frozen gamma-2 laps are context. |

One of five possible closed-loop attempts was reserved, with **28.780
worker-wall seconds** of the 3,000 s budget and **3.000 simulated seconds**.
The ledger records exit 1, a failed verdict and the stage-gate stop.
Execution revision **100f523b1bd10e21ab89d7f1787368eba8ce61b2**.
[Prospective protocol](HF_FINAL_PROTOCOL.md) ·
[Attempt ledger](hf_final_evidence/ledger.jsonl)

## Differential isolation under closed-loop feedback

The first request, scheduled second stitch and plan 2 first state match the
retained HF-W3 evidence. With the differential as the only plant change,
C2-OPEN activated plan 2 at 302.461482 ms. Its sampled and exact-time yaw
residuals were **−0.353193** and **−0.331821 rad/s**, versus **−1.047432**
and **−1.042748 rad/s** for C2-SPOOL. The frozen sampled yaw bound was
1.0 rad/s. C2-OPEN renewed through plan 19. Across its accepted stitches,
peak absolute sampled and exact yaw residuals were 0.40256 and 0.40979
rad/s. The complete 3.000 s physical trace includes 20 successful optimizer
inspections, 19 valid activations and 275 exact-native applications.
Nine planned lease cuts were recorded.

| Common 0–3 s tracking | Retained matched C1 | C2-OPEN |
| --- | ---: | ---: |
| RMS lateral [m] | 0.02842 | 0.03329 |
| RMS wrapped heading [rad] | 0.03316 | 0.03785 |
| RMS speed [m/s] | 0.04672 | 0.04698 |
| Peak lateral [m] | 0.07297 | 0.08664 |
| Peak wrapped heading [rad] | 0.11117 | 0.12471 |
| Peak speed [m/s] | 0.10237 | 0.10277 |
| Minimum center-point clearance [m] | 0.37003 | 0.35847 |

On common progress 0–8.55562 m, lateral RMS was 0.02748 m for C1 and
0.03216 m for C2-OPEN. On the shorter common 0–0.302461482 s support,
C2-SPOOL/C2-OPEN heading RMS was 0.09765/0.08521 rad. On their common
0–0.78166 m spatial support it was 0.09753/0.08508 rad. State-to-state
differences between plants and nominal-to-truth prediction residuals are
separate measurements. The C2-OPEN active-nominal yaw RMS error was
0.14162 rad/s across 599 retained state events with an active prediction.

The C2-OPEN trace retained 15,020 wheel diagnostic stages across 632 plant
intervals. Peak individual wheel utilization was 0.3930, minimum normal
load 4.3492 N and peak geometric-to-relaxed slip angle gap 0.02293 rad.
All stage force requests closed within **0.999564 µN**, with 764,440
inverse evaluations and zero wheel saturation flags. Compare V2 axle
utilization and SlipX wheel utilization within their respective definitions.

Solver wall time summed to 0.521 s across 20 solves, with 7–11 iterations.
Complete preparation summed to 1.029 s. The 632 measured plant intervals
summed to 3.809 s and the 276 reset/latch preflights to 3.215 ms. Interval
time includes integration, inversion and projection. The pinned build
reports inverse evaluation counts and preflight wall time but lacks an
exclusive per-stage inversion timer. Host worker costs are distinct from
logical activation timing.

[Common early support](hf_final_evidence/common-reset.png) ·
[Three-second tracking](hf_final_evidence/smokes.png) ·
[Four-wheel dynamics, yaw moment and stitch residuals](hf_final_evidence/1-open-smoke-dynamics.png) ·
[Nominal, feedback and applied commands](hf_final_evidence/1-open-smoke-commands.png) ·
[Machine readback and spatial comparisons](hf_final_evidence/analysis.json)

## Qualification scope and software stop

Both loaded open-AWD configurations passed static load, nominal 45 N/rad
axle stiffness, wheel force budgets, neutral yaw accounting, hidden reset,
discrete steering and production native receipt checks. The qualification
used 4,633 force-stage checks per configuration. Maximum absolute 1 ms
versus 0.5 ms differences across all six canonical channels and the
screened segments were **8.33e−9 SI** for C2-OPEN and **3.50e−8 SI** for
C2-FINAL, within the declared 1e−5 component-wise tolerance. Both rolled
through the 154.76345 m projection seam. These are bounded numerical and
interface checks. [Effective parameter and geometry register](HF_FINAL_PARAMETERS.md) ·
[Qualification certificate](hf_final_evidence/qualification.json)

At 3.000 s the worker retained the terminal state and cleared its terminal
tracking gate. It then constructed the new summary field
`endpoint_reached=x[4] >= finish_progress`. Because the state is a NumPy
array, the comparison returned a NumPy boolean. The JSON writer rejected
that value before appending the summary. A scalar-only readback reproduces
the error. The formal stage gate requires a successful worker exit and
its summary, so the raw trace establishes the physical and authority
observation without satisfying formal Stage 1 admission. The executed
source, exception, raw journal and ledger remain available for review.
[Worker error](hf_final_evidence/1-open-smoke.stderr) ·
[Independent review and verification](hf_final_evidence/VERIFICATION.md)

The bounded corrective action is to convert the terminal field to a native
Boolean at the journal boundary and test the generated terminal write for
both time-limited and spatial completion. Any renewed execution requires
Primary disposition of the consumed Stage 1 slot. The 3.5 kg experiments,
adaptive integration and hardware qualification remain deferred. These
results support simulation-based robustness over the tested open-AWD
prefix. Physical drivetrain, tire and full-lap behavior remain open.

[Reproduction and raw evidence](hf_final_evidence/README.md) ·
[Workbench continuation](HF_FINAL_WORKBENCH.md)
