# Steering and longitudinal readback · original failed campaign

This readback uses the original reviewed campaign at `8e28bca8a971da13a51a6e7c2d3d0482ce04f0b5`. It leaves the [original failure](VERIFICATION.md), acceptance gates and compressed evidence intact. Neither incoming dynamic command was issued or applied. There were no new moving runs for the readback.

The original path runs `DynamicSession._activate`, `_assess_startup`, then `HybridSession.startup_gate` and `_conditioned`. Each successful preparation was staged before its stitch. The retained data include its initial nominal knot, selected output history, prior applied input, original estimate at the stitch, gains and control sequence. Reapplying the original tracker correction, committed steering preview and application reach calculation gives the counterfactual first commands below. The original journal records staging and absence of activation; it does not separately name each failing term. The nominal target is checked before the desired target and individual terms short-circuit.

| Native steering [rad] | 0.570 s stitch | 0.880 s stitch |
| --- | ---: | ---: |
| Previous applied | +0.008245489 | −0.024854298 |
| Incoming nominal | −0.020478293 | −0.007148631 |
| Desired TVLQR | +0.133780754 | −0.001102803 |
| Preview-proposed and reachable | +0.018245489 | −0.014854298 |
| Absolute reachable step from previous | 0.010000000 | 0.010000000 |
| Absolute reachable deviation from nominal | 0.038723782 | 0.007705667 |
| Absolute reachable deviation from desired | 0.115535265 | 0.013751495 |
| Margin to 0.020 rad compatibility, previous / nominal / desired | +0.010000000 / −0.018723782 / −0.095535265 | +0.010000000 / +0.012294333 / +0.006248505 |
| Remaining steering box travel | 0.381754511 | 0.385145702 |

The applied anchor was 5 ms before each stitch and the intended application 5 ms after it. Both prospective commands used the full 0.010 rad available under the 1 rad/s slew. Plan 1 independently fails both steering target residual checks. Plan 2 passes the reconstructed steering checks.

| Native longitudinal effort [m/s²] | 0.570 s stitch | 0.880 s stitch |
| --- | ---: | ---: |
| Previous applied | 0.677282369 | 0.356944662 |
| Incoming nominal | 1.999999828 | 1.999999820 |
| Desired TVLQR | 2.021854300 | 2.009475176 |
| Existing magnitude-bounded result | 2.000000000 | 2.000000000 |
| Absolute change | 1.322717631 | 1.643055338 |

Both changes exceed the old 0.70 m/s² criterion. The additional longitudinal gate covered reachable-to-previous and reachable-to-target checks. Setting `HybridConfig.transition_effort=None` disables only those two comparisons. The native magnitude constraints, original tracker amplitude clipping, model/tire limits, steering slew and residual criteria, state consistency, and all authority and first-receipt checks remain in force. The original fixture retains its numeric 0.70 value and original failure.
