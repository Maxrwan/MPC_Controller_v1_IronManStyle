# HF-W1 SlipX Workbench verification

**VERIFIED_AWAITING_ACCEPTANCE** · 26 December 2026

HF-W1 delivers a selectable headless Workbench plant for SlipX L2
`468490f5cf46386ad9fce463336deedd559b6912` and the supplied
`reference_1_10` sponge/carpet configuration. **Mode A** realizes requested
body-longitudinal tire force through the existing L2 per-wheel force map. **Mode
B** exposes the stock actuator model as an open-loop comparison. The operational
Workbench continues through its existing M1 entry point. HF-W1 changes no frozen
controller, matched bicycle, scheduler, trajectory authority or receipt code.

## Work, review and execution

| Stage | Record |
| --- | --- |
| WORK | [Implementation and local checks](HF_W1_WORK.md). Pinned source archive, Apache-2.0 attribution, reference hashes, isolated build and five focused tests. |
| Independent Engineering Review | PASS on `b722267abd2175932e1f269143700c2444b8789e` for the original matrix. Reviewer audited actual L2 stage forces, transactional failure and native clock compatibility, and read back frozen wheel and baseline policy. Three raw stock one-step cases matched the independent unmodified SlipX build byte for byte. PASS on `0b5300e5b06df9101537e541e82ef0a1e87f4941` for the additive stock-limit pair. The first supplemental trace passed readback before the second was reserved. [Independent parity and readbacks](hf_w1_evidence/independent/) |
| Focused Verification | The [original protocol](HF_W1_PROTOCOL.md) consumed 17 traces, with 15 completed and two expected rejections. The original straight Mode B case stayed below the stock brake torque limit and missed the straight force-gap coverage criterion. Its original readback failure is retained. The [reviewed supplement](HF_W1_STOCK_SUPPLEMENT.md) passed that same coverage criterion with two additional traces. Total consumption **19/20**. The longest trace was 0.600 s. Five adapter tests and 16 optimizer-free M1 baseline/Frenet tests passed. A WORK baseline invocation initially stopped during import for missing Plotly. Installing the ordinary Workbench dependencies resolved it. The baseline source manifest, frozen wheel contents and protected tracked paths matched. |

## Main results

| Evidence | Result |
| --- | --- |
| Mode A realized force | Maximum absolute residual **0.99972 µN**, across **23,455** accepted RK4 stage and endpoint observations (limit 1 µN). Worst accepted inverse used 56 of 66 allowed force-map evaluations. |
| Rejected requests | Seeded braking request −10.5 N, closest bounded trial −9.62868 N, **0.87132 N** shortfall. The separate 0.49 m/s fixture rejected before any force evaluation. Both rejected at zero committed time. |
| Per-wheel physics | Peak ellipse utilization 1.0000000000000002. Maximum body-force rotation discrepancy 7.11e-15 N. Recorded total normal load matched 34.323275 N. Braking, mirrored steering signs and reconstructed yaw moment passed. The independent reader also reconstructed rigid-body velocity RK4 updates to 4.45e-16 in the largest component’s SI unit. |
| Clock and frames | Original raw journal pair was byte-identical on the same build. Mirrored canonical truth agreed exactly. Original independent readback counted 38 off-grid remainders down to 125,351 ns. Seam crossing advanced 0.099998 m in unwrapped Frenet progress. |
| Step refinement | Seven 1 ms versus 0.5 ms pairs stayed inside the prospective component bounds. The largest yaw-rate change was **1.62e-6 rad/s** and the largest state-position change was **3.49e-8 m** at common events. This supports 1 ms for the tested fixtures. |
| Stock Mode B | The original straight case requested −7.7 N, delivered −0.385 N·m and did not exercise regen saturation. In the supplemental straight case the stock ESC clamped torque at **−0.400 N·m**, producing **−8.0 N** of body tire force under the **−10.5 N** request. The 2.5 N gap persisted across all 1,635 braking stage and endpoint samples with tires below saturation (peak utilization 0.483044). |

![HF-W1 braking, steering, grip and refinement plots](hf_w1_evidence/diagnostics.svg)

The [evidence folder](hf_w1_evidence/) holds raw compressed stage journals,
both append-only ledgers, primary and independent readback, original negative
coverage, tests, build identity, plots and checksums. Python 3.12.14, AppleClang
17 and CMake 4.4.5 were used on macOS ARM64. The [Workbench usage](README.md#hf-w1-slipx-headless-plant)
gives a fresh build and a single-trace launch.

## Limits and HF-W2 readiness

HF-W1 supports a bounded follow-on integration review. The measurements are
numerical evidence from a provisional vehicle and local projection fixtures.
They establish neither physical APEX validity nor real-time performance.
SlipX L2 uses quasi-static load transfer, parallel steering and algebraic wheel
speed/slip. The bounded inverse certifies located solutions. An unsuccessful
search does not establish global infeasibility. No accepted fixture unloaded
a wheel. The L2 operating guard admits forward rolling motion and rejects the
near-stop regime. Neither combined tire identification nor loaded APEX
actuator characterization was part of the campaign.

For HF-W2, start with the existing synthetic Grand Prix
[`task007b/gamma_1p000`](../../configs/planning/task007b/gamma_1p000) reference
as the conservative common-reference candidate. Verify pose projection and
force feasibility on the selected racing segment before admission. Compare
a reference-parameter V2 bicycle with SlipX Mode A using one separately
identified experimental controller instance definition for both plants. Match
3.5 kg, 0.050 kg·m², 0.16 m axle distances, 0.060 m CG height, 0.40 rad
equivalent steer travel and 420 N/rad initial axle slopes. Review a single
conservative friction parameter against SlipX’s distinct longitudinal and
lateral peaks. Preserve the controller algorithms, weights, command bounds,
reference, timing and availability rules. Retain the current matched M1
configuration as its regression anchor. Allocation, load sensitivity and
relaxation remain structural differences.

Before any closed loop, review the native admission and history boundary.
The HF-W1 ideal steering ramp enforces a continuous rate. A controller latch
may require the new steering value at a discrete event. Establish compatible
sample semantics or withhold exact-native admission. Preserve the original
receipt identity and verify any force loss after latch cannot create a clipped
receipt. Adapt axle diagnostics explicitly and qualify branch continuity on
the real study track. Mode B stays a separate experiment. No controller trial
or HF-W2 execution was performed.
