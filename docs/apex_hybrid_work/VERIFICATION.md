# Focused software verification

**HYBRID_WORK_COMPLETE_FOCUSED_VERIFICATION_FAILED**

Executed one prospective exact-native campaign at `8e28bca8a971da13a51a6e7c2d3d0482ce04f0b5`. The source and gates were reviewed before the run. All **76 focused deterministic tests** passed, including both handoff directions, sequence-qualified withdrawal, stale asynchronous completion and unchanged M1 unit/chronology checks. The moving campaign stopped on the first failing case. The independent-plant parameter-mismatch/late-completion exposure was not run.

| Case | Outcome |
| --- | --- |
| Stock M1, 1.200 s | Passed. 7 activations and 102 applied commands, 2 applications cancelled on lease expiry. |
| Hybrid initially dynamic, 1.200 s | Passed. Deterministic logical event digest matched stock exactly: `97cc93aa22bffc6b37eb5136036f800e97c2d280eab6f38f94f40542456002b6`. Same native chronology and no internal switches. |
| Matched plant, repeated handoffs | **Failed at 6.300 s** with sampled center clearance 0.147270 m against the prospective 0.150 m floor. Both Lite-to-M1 preparations completed before their stitch and staged, but neither activated. No moving transition or return was verified. |
| Front stiffness mismatch and intentionally late result | **Unexecuted** under the predeclared stop rule. |

## Retained-record diagnosis

| Attempt | Stitch relative to fixture start | Previous native effort | First bounded TVLQR effort | Absolute change |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0.570 s | 0.677282 m/s² | 2.000000 m/s² | 1.322718 m/s² |
| 2 | 0.880 s | 0.356945 m/s² | 2.000000 m/s² | 1.643055 m/s² |

These are readbacks from retained applied holds, first nominal values and the frozen longitudinal tracking law. Both violate the signed 0.70 m/s² handoff step limit. They establish sufficient incompatibility for refusal even without attributing every possible lateral gate. Neither reconstructed command was applied. The mismatch had no opportunity to run.

Lite produced 550 applied commands. At 5.500 s its retained state evaluated to 10.3607 m/s² under the fixture lateral-demand screen, above the configured 10.0 m/s² limit. The fixture recorded 80 subsequent unavailable slots and held the last native pair until the clearance stop. Peak lateral error reached 0.60295 m. This sequence exposes that the selected fixture never demonstrated enough overlap to admit a first command before the Lite envelope ended. The moving fixture has no Supervisor braking/recovery implementation, so subsequent motion under the held command is not evidence of the deployed recovery chain.

In the paired 1.200 s cases, stock/Hybrid dynamic median local service, publication and application-permit times were 0.0009/0.0028 ms, 1.6108/1.6424 ms and 0.7591/0.7757 ms respectively. Median solve preparation was 63.675/63.676 ms. Local wall times are descriptive, were not used for visibility, and cannot establish deadline compliance on Pi or ROS.

No threshold was relaxed and no second moving attempt was made. A follow-on needs a prospective reachable operating segment and an explicit decision on conditioning the first nominal longitudinal move under the same signed continuity limit. Preserve the rejected plans as negative evidence. Keep external recovery, endpoint/expiry, deployed clock and physical overlap qualification separate.

[Prospective protocol](../../tools/hybrid/PLAN.md) · [Engineering Review](ENGINEERING_REVIEW.md) · [Journal checksums](evidence/SHA256SUMS)

The compressed originals are the [campaign index](evidence/campaign.jsonl.gz), [stock comparison](evidence/stock-short.jsonl.gz), [Hybrid dynamic comparison](evidence/hybrid-dynamic-short.jsonl.gz) and [failed matched exposure](evidence/matched.jsonl.gz).
