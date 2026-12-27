# HF-FINAL · Paired higher-fidelity qualification

**Campaign complete. Verified evidence awaiting Primary acceptance.**
The frozen 2 kg APEX NMPC–TVLQR controller completed the specified gamma-1
racing lap against C2-FINAL, an independently developed nonlinear
four-wheel SlipX L2 plant. The exact matched V2 bicycle control completed
the same lap. Both satisfied the prospective scientific gates. The result
supports simulated structural robustness for this vehicle, reference and
reset under the Mode A exact-native interface.

## Evidence progression

| Stage | Scientific outcome | Simulated endpoint | Worker wall [s] |
| --- | --- | ---: | ---: |
| 1 · C2-OPEN | Retrospectively accepted under Primary disposition. Original formal STOP retained. | 3.000 s, 8.55562 m | 28.780 |
| 2 · C2-FINAL smoke | Passed | 3.000 s, 8.55886 m | 28.785 |
| 3 · C2-FINAL section | Passed the 41.1 m crossing | 17.455979 s | 61.915 |
| 4 · C2-FINAL lap | Passed one 154.763455 m lap | 59.451194 s | 160.398 |
| 5 · Matched V2 lap | Passed one 154.763455 m lap | 59.451445 s | 138.833 |

The original C1 matched smoke passed. C2-SPOOL stopped at plan 2 because
its dual-axle spool developed a large longitudinal yaw-resisting moment.
The HF-W3-R1 analysis isolated this mechanism. With the differential as the
only plant change, C2-OPEN reduced the plan 2 sampled yaw residual from
−1.04743 to −0.35319 rad/s and renewed through plan 19. Its physical trace
met the 3.000 s smoke gates. The terminal NumPy Boolean prevented the
original JSON summary and left the original exit 1 and formal STOP intact.
The separately reconstructed summary meets the time endpoint with
`endpoint_reached=false` and `lap_s=null`. The corrected writer and
retrospective disposition enabled Stage 2 without another Stage 1 attempt.
[Original result](HF_FINAL_RESULT.md) · [Yaw diagnosis](HF_W3_R1_DIAGNOSIS.md) ·
[Retrospective audit](hf_final_stage1_retrospective.json)

C2-FINAL combines open AWD with 0.182 m tracks, 0.038 m wheel radius,
68.6 N per unit slip per tire, and 0.020 m tire relaxation. Both configurations
passed the original optimizer-free parameter, receipt, force, frame and
refinement checks. These are synthetic assumptions. The 3 s C2-FINAL
smoke achieved 0.03071 m lateral RMS versus 0.03329 m for C2-OPEN and
0.02842 m for retained C1. This comparison concerns the whole parameter
package. The 41.1 m section included the straight approach, right hairpin,
acceleration transition and left-hand corner. Its actual native endpoint
was 41.11152 m at 17.460 s. The reported section time is the interpolated
crossing. [Parameter register](HF_FINAL_PARAMETERS.md) ·
[Smokes](hf_final_continued/smokes.png) · [Section](hf_final_continued/section.png)

## Matched uninterrupted laps

Both attempts used the frozen graph and V2 controller parameters, the
original gamma-1 profile and rolling state, the same logical availability
sequence, and the exact-native application contract. The V2 plant retained
its original configuration. The true native finish samples occurred at
59.455 s for both plants. The 0.251 ms difference in interpolated lap time
falls inside the same 5 ms native interval and supports no performance
ranking.

| Measurement | C2-FINAL SlipX L2 | Matched V2 bicycle |
| --- | ---: | ---: |
| Lap time [s] | 59.451193843 | 59.451445308 |
| RMS lateral error [m] | 0.01033 | 0.01009 |
| RMS heading error [rad] | 0.01912 | 0.01867 |
| RMS speed error [m/s] | 0.08089 | 0.08080 |
| Peak lateral error [m] | 0.07909 | 0.07297 |
| Peak heading error [rad] | 0.11715 | 0.11117 |
| Peak speed error [m/s] | 0.38740 | 0.38679 |
| Minimum center-point clearance [m] | 0.32782 | 0.32710 |
| Minimum forward speed [m/s] | 1.007937 | 1.007586 |
| Peak absolute sampled stitch yaw residual [rad/s] | 0.44385 | 0.46338 |
| Peak absolute exact-time stitch yaw residual [rad/s] | 0.44591 | 0.44799 |
| Active nominal-to-truth yaw RMS [rad/s] | 0.04280 | 0.04097 |
| Minimum trajectory reserve [s] | 0.624 | 0.624 |
| Steering travel margin [rad] | 0.01207 | 0.02333 |
| Successful solves / activations / applications | 395 / 393 / 5,731 | 395 / 393 / 5,731 |

RMS in the table uses the worker's left-event time integral. The aligned
comparison regrids to common time 0–59.451193843 s and common progress
0–154.763455 m. The actual trajectories differ by 0.000607 m lateral RMS
and 0.00745 rad/s yaw RMS on common time, and by 0.000596 m and
0.00645 rad/s on common progress. The active nominal-to-truth error in the
table compares each plant with its own committed trajectory. Both runs
retained all 198 expected lease cuts. All 395 release times and all
5,731 native receipt times matched. Feedback yielded maximum inter-plant
command differences of 0.01463 rad steering and 0.00334 m/s² acceleration. The 1.0 m/s floor was passed with
little margin in both plants.

The SlipX lap closed the requested net body force within **0.999995 µN**
through 297,295 diagnostic stages, with 15,946,763 force-map
evaluations, positive normal loads throughout and zero saturation flags.
Peak individual wheel utilization was 0.49678 with loads of 4.1826–5.6241 N.
The peak bicycle axle indicator was 0.37429, using its own aggregation and
tire budget. The four-wheel force rotation and lateral/longitudinal yaw
terms are in the accompanying readback. [Paired lap performance](hf_final_continued/laps.png) ·
[Wheel dynamics and yaw](hf_final_continued/4-final-lap-dynamics.png) ·
[SlipX native commands](hf_final_continued/4-final-lap-commands.png) ·
[V2 native commands](hf_final_continued/5-v2-lap-commands.png) ·
[Aligned metrics](hf_final_continued/analysis.json)

## Resource use and scope

The campaign consumed **five reservations, 142.359 simulated seconds and
418.711 worker-wall seconds**, including the original Stage 1 attempt.
The continuation consumed 389.931 worker-wall seconds of its 2,971.220 s
authorization. SlipX/V2 lap solver totals were 10.835/10.737 s, total
preparation 20.870/20.682 s and plant intervals 77.357/49.971 s. SlipX plant
intervals include force inversion and projection. Latch preflight calls
totaled 0.06695 s. An exclusive stage inversion timer is unavailable.
These are host observations. Preparation visibility used the prescribed
logical timing.

The numerical evidence covers the bounded 1 ms versus 0.5 ms checks at the
approved configuration. The racing evidence covers one deterministic pair
on one reference, with center-point clearance, sampled native steering,
constrained body-force matching and no injected disturbances. Packaging
and reporting verification do not generalize that result to other
parameters, torque-actuator dynamics, hardware timing, full-footprint
clearance, or physical vehicle readiness. The 3.5 kg studies, adaptive
integration, and measured APEX characterization remain separate.

[Campaign ledger, complete journals and reproduction](hf_final_continued/README.md) ·
[Engineering review and verification](hf_final_continued/VERIFICATION.md) ·
[Workbench continuation](HF_FINAL_WORKBENCH.md)
