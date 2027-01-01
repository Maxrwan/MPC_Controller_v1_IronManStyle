# Corrective architectural viability verification

**Matched architectural viability demonstrated. Full replacement verification failed on mismatch renewal timing.**

Executed the [prospective plan](../../tools/hybrid/CORRECTIVE_PLAN.md) once on reviewed `1c188807729cd50a671d52b6aa4dc080b217aaac`. **82 focused deterministic tests passed**, including bidirectional application under the explicit synthetic longitudinal opt-out, retained steering, magnitude and state rejection, ownership, and existing M1 checks. The [original failed campaign and dynamic-only parity](VERIFICATION.md) retain their original disposition.

| Measure | Corrective matched, pass | 5% front-axle stiffness reduction plus late work, partial |
| --- | ---: | ---: |
| Elapsed time / final progress | 7.670 s / 16.009 m | 6.360 s / 13.428 m |
| Applied Lite → M1 → Lite → M1 | All three | All three |
| Applied native commands / lease cancellations | 758 / 9 | 633 / 3 |
| Peak lateral / heading / speed reference deviations | 0.000538 m / 0.003288 rad / 0.700000 m/s | 0.001370 m / 0.003368 rad / 0.700000 m/s |
| Minimum sampled center clearance, floor 0.15 m | 0.549462 m | 0.548630 m |
| Maximum combined tire utilization | 0.142757 | 0.142757 |
| Peak elapsed-latch steering slew, limit 1 rad/s | 0.280962 rad/s | 0.248789 rad/s |
| Native longitudinal range, box [−3, +2] m/s² | [−0.973058, +1.400000] m/s² | [−0.980489, +1.400000] m/s² |
| Minimum trajectory reserve at activation, required 0.050 s | 0.800 s | 0.800 s |
| Longest observed application gap, limit 35 ms | 20 ms | 20 ms |
| Renewal after final return to M1 | 9 accepted | First renewal deadline missed |

### Handoff behavior

Times are relative to fixture start. Every first application followed the switch by 5 ms. The threshold-to-switch waits were 310/0/310 ms in the matched case and 620/0/310 ms in mismatch, including the deliberate stale first attempt. The respective limits were 500 ms and 700 ms for the first delayed passage.

| Applied transition | Matched time | Signed steering / longitudinal step | Mismatch time | Signed steering / longitudinal step |
| --- | ---: | ---: | ---: | ---: |
| Lite → M1 | 0.545 s | −0.002492 rad / −0.087419 m/s² | 0.855 s | −0.002354 rad / −0.071648 m/s² |
| M1 → Lite | 2.055 s | +0.000689 rad / +0.805457 m/s² | 2.065 s | +0.000640 rad / +0.782370 m/s² |
| Lite → M1 | 6.215 s | −0.000621 rad / −0.083664 m/s² | 6.205 s | −0.000626 rad / −0.084599 m/s² |

Original prior, nominal, desired and reachable command pairs are retained in `handoff_candidates`; selected proposal identity and actual latched pair are retained in `handoff_applied`. The largest step was the release of braking on return to Lite. In the first 100 ms after that application, peak speed-reference deviation was 0.0518 m/s matched and 0.0569 m/s mismatch; peak lateral error was below 0.00030 m in both. The measured synthetic response stayed within the remaining signed tracking and actuator gates. These observations apply to this corridor, step, model and logical event schedule.

### Mismatch stopping event

The genuine plan 1 solver output arrived 20 ms after its original 0.540 s stitch. It was rejected and Lite continued to apply eligible commands. Plan 11 also completed after M1 authority had retired on the return to Lite and was never applied. Both later eligible cold activations and all three first applications completed.

After the last return to M1, recurring plan 13 was released at 6.200 s with a stitch at 6.359461482 s. The preserved initial renewal budget was 159.461482 ms. At its phase in the original visibility cycle, plan 13 was scheduled visible at 6.364 s, **4.538518 ms after the stitch**. At the original stitch deadline the frozen service marked preparation overdue. The valid incumbent plan 12 still had coverage, but M1 no longer reported nominal readiness. The harness stopped on `PUBLICATION_AUTHORITY` at 6.360 s, before the scheduled visibility. The solver output exists in the evidence; its completion was censored by this stop. This is a logical renewal deadline and readiness failure. The retained measured preparation timing did not drive it. No unsafe command or envelope violation was observed before the stop.

Median preparation wall times were 62.25 ms matched and 63.92 ms mismatch. Median local service / publication / application-permit measurements were 2.64 / 2.67 / 2.64 ms matched and 2.75 / 2.77 / 2.75 ms mismatch. They describe the isolated host and do not qualify target timing. Preserve the failed outcome and do not rerun or retune under this assignment.

### Scope and disposition

The original racing exposure never activated either prepared start and later crossed its clearance floor. The corrective corridor, with the explicit synthetic effort-step opt-out and unchanged steering gates, demonstrates conditioned bidirectional switching and ordinary renewal in the matched plant. It also demonstrates all three handoffs and stale-result rejection in the perturbed plant. Full replacement acceptance remains blocked by the first post-return renewal deadline in mismatch. The viable matched case does not dispose of the mismatch failure. A future engineering decision would address the post-retirement renewal timing epoch and its bounded scheduling evidence. No physical threshold, force realization, trajectory deployment or robust-stability claim follows.

[Review](CORRECTIVE_REVIEW.md) · [Original steering readback](CORRECTIVE_DIAGNOSIS.md) · [Campaign index](corrective-evidence/campaign.jsonl.gz) · [Matched journal](corrective-evidence/corrective-matched.jsonl.gz) · [Mismatch journal](corrective-evidence/corrective-mismatch-late.jsonl.gz) · [Checksums](corrective-evidence/SHA256SUMS)
