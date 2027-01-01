# Extended independent Hybrid verification

**HYBRID_INDEPENDENT_VERIFICATION_COMPLETE_AWAITING_PRIMARY_FREEZE**

The one matched exposure, one perturbed-plant timing exposure and one conditional full lap each passed the prospective gates on `35f66b773248110d4874117ae6cc0c4205574d9e`. The experiment used separate G2G10 speed overlay `b87298435b073d1ff6fa06b7bc1a61739262877c9a0ac81035e25f209dec1a2d`, unchanged model and frozen asset admission, and the exact-native synthetic actuator and logical clock. **86 focused deterministic tests** passed on the reviewed source. No additional lap or gain search was run. [Prospective plan](../../tools/hybrid/EXTENDED_PLAN.md) · [Engineering Review](EXTENDED_REVIEW.md)

| Evidence and applicable gate | A matched | B mismatch / late | C full lap |
| --- | ---: | ---: | ---: |
| Exposure [s] | 39.534 | 39.535 | 85.165 |
| Progress reached [m], from 4.5 m | 65.00694 | 65.00136 | 159.27355 |
| Applied switches Lite → M1 → Lite → M1 → Lite → M1 | 5 | 5 | 5 |
| Renewals in each of three dynamic epochs | 72 / 21 / 21 | 70 / 21 / 21 | 72 / 21 / 324 |
| Observed Lite curved spans [m], at least 2 in each | 2.99 / 5.99 | 3.00 / 5.99 | 2.99 / 5.99 |
| Peak lateral error [m], limit 0.22 | 0.02837 | 0.02717 | 0.02837 |
| Peak heading error [rad], limit 0.35 | 0.07231 | 0.07783 | 0.07231 |
| Peak longitudinal speed error [m/s], limit 3.10 | 0.7000 | 0.7000 | 0.7000 |
| Minimum sampled center clearance [m], floor 0.15 | 0.33352 | 0.33382 | 0.33352 |
| Maximum combined tire utilization, limit 1 | 0.60192 | 0.62685 | 0.60192 |
| Maximum steering angle [rad], limit 0.40 | 0.36825 | 0.37674 | 0.36825 |
| Maximum steering slew [rad/s], limit 1 | 1.00000 | 1.00000 | 1.00000 |
| Maximum handoff steering step [rad], limit 0.02 | 0.00771 | 0.00819 | 0.00771 |
| Maximum diagnostic handoff effort step [m/s²] | 0.51721 | 0.49689 | 0.51721 |
| Applied effort range [m/s²], box −3 to +2 | −0.626 to 1.400 | −0.625 to 1.400 | −0.626 to 1.400 |
| Longest applied gap [ms], limit 35 | 20 | 20 | 20 |
| Applied commands / expiry cancellations / terminal-censored slot | 3897 / 56 / 1 | 3895 / 58 / 1 | 8309 / 207 / 1 |

All five switches in each exposure were first applied after 5 ms. In A and C, return-to-M1 threshold waits were 310 ms; in B they were 620/310/310 ms, within the corresponding 700/500/500 ms limits. Both Lite exits met their authority and source-state gates on the qualifying slot. Native magnitude and steering slew use the original units and elapsed-latch rules. The extra longitudinal step gate remained explicitly disabled for this synthetic fixture. Ordinary M1/TVLQR steering and longitudinal execution rules were preserved.

The two slow corners used the 1.05 m/s reference, below the 1.35 m/s exit threshold. Curved exposure was counted from the applied Lite held authority and actual station, speed and reference curvature, with no station-scheduled authority. The ride then accelerated to eligible dynamic operation. The captured close-in handoff command pairs, selected identity, applied receipts and controls appear in each original journal. C traversed the seam from s=154.762706 m to 154.773013 m in dynamic authority. The final s=159.27355 m exceeds the start plus single period, s=159.263454927 m. Continuous unwrapped station and exact-native exclusivity passed. Fixed lease cuts produced single-cycle application gaps and the previous input was held. At each declared endpoint one scheduled slot and one preparation remained pending and were censored.

## Timing gate and comparison

Stage B's genuine first shadow candidate finished in the solver and was withheld until 20 ms after its reserved stitch. The obsolete result did not activate; Lite applied again while awaiting an eligible re-entry. At the later returns to M1 the first renewal retained the 152 ms recurring estimate and used its existing 40 ms margin. The scheduled 138 ms and 161 ms completions left 54 ms and 31 ms of logical margin. Both renewals committed and activated. This closes the reproduced internal estimator-lifecycle issue under the original tested cadence. The old 4.539 ms overrun remains negative evidence for its prior code and exposure.

The prior dynamic-only exact M1 comparison remains applicable for uninterrupted operation. Neither private retirement nor re-entry was exercised by that comparison, and the timing correction leaves ordinary commits and the first cold lead unchanged. The original demanding run and corrective mismatch report were preserved. No comparison here supports a tracking, stability or racing-performance advantage.

Median preparation wall times were 61.21, 61.73 and 60.42 ms for A/B/C, with maxima 77.24, 75.88 and 126.40 ms. Host wall measurements did not set the event timestamps and establish no target deadline guarantee. The isolated process had two observed OS threads; no corresponding Pi, ROS executor or hardware workload was exercised.

## Freeze readiness and limits

Recommend Primary acceptance and freeze of the independent synthetic baseline. Deterministic ownership and stale-result checks, two meaningful Lite corners, sustained recurring NMPC/TVLQR operation, mismatch and late-result handling, full periodic progression, and steering/tracking/clearance gates are satisfied within the stated scope. There is no unresolved critical internal defect in these exposures. External deployment still requires a separate integration assignment, target timing, native steering/longitudinal realization, calibrated physical envelope and authority/expiry qualification at the actual command endpoint. No merge, tag/freeze mutation, ROS implementation, external repository change or vehicle operation was made. [Physical adaptation checklist](CONFIGURATION.md) · [Interface proposal](INTERFACE.md)

[Retained campaign files and checksums](extended-evidence/README.md) · [Matched plot](extended-evidence/A.png) · [Mismatch plot](extended-evidence/B.png) · [Full-lap plot](extended-evidence/C.png)
