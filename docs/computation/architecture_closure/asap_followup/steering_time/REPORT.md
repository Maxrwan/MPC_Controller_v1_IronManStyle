# Continuous ASAP-R with a time-aware steering bound

**VERIFIED_AWAITING_ACCEPTANCE.** The time-aware variant passed the 8 s
screen and completed the one authorized nominal lap in **31.090 s**. The tests
qualify this implementation under the declared synthetic availability sequence.
The retained A-JIT nominal lap was 31.188 s. A-JIT remains the primary path.

## Implementation

The first recurring solve uses a 150 ms preparation estimate. Subsequent
estimates use the median of the five most recent completed logical
release-to-commit intervals, or all available completed intervals when fewer
than five exist. The estimate is capped at 300 ms. Before each solve,
`t_stitch = t_release + estimate + 40 ms`. The simulation cycles through the
prospectively pinned 143, 164, 136, 167, 152, 146, 161 and 138 ms complete
logical availability durations. The estimator receives the observation only
after commitment. The next solve starts at that same logical timestamp.
The candidate activates at its original stitch. The inherited deadline
and authority checks reject overdue or invalid work.

At the stitch, the existing committed timeline supplies the left-limit
command and the preceding original input knot. The first inequality uses
the symmetric bound `0.9 rad/s × (t_stitch − t_knot)`. The symbolic graph,
all 467 scientific bindings and the remaining inequality rows are preserved.
IPOPT and raw/restored admission see the same bound. Start-up prepositioning,
subsequent 100 ms bounds, the 800 ms prediction horizon, TVLQR gains and
the 5 ms command-application delay retain their existing semantics.
[Prospective method](METHOD.md) · [Timing protocol](PROTOCOL.json)

## Short screen and lap

| Outcome | 8 s screen | Nominal lap |
| --- | ---: | ---: |
| Simulated endpoint | 36.101 m at 8.000 s | Lap in 31.090 s |
| Admitted solves, including gated startup | 54 | 208 |
| Accepted recurring activations | 52 | 205 |
| Rejected activations or fallbacks | 0 | 0 |
| Minimum tracker-observed horizon | 0.620 s | 0.620 s |
| Maximum physical handoff yaw error | 0.953 rad/s | 0.953 rad/s |
| Maximum tracker-sample yaw error | 1.012 rad/s | 1.012 rad/s |

At 23.103 m, corrected yaw error was +0.888 rad/s versus +1.268 rad/s
for unrestricted ASAP-JIT. At 25.090 m it was +1.012 rad/s versus
+1.078 rad/s for the previous reserve case. The corrected variant had two
tracker samples just above 1.0 rad/s near the second site. The actual
activation at 5.321 s measured +0.953 rad/s and passed the unchanged
handoff gate. The corrected and previous reserved runs reached both
locations within approximately 1 ms of one another.

| Equal-progress range and comparison | Peak yaw error, before → after | RMS desired-to-applied steering gap, before → after | Rate-limited requests, before → after |
| --- | ---: | ---: | ---: |
| 19.52–23.103 m, unrestricted ASAP-JIT | 1.268 → 0.893 rad/s | 0.189 → 0.072 rad | 70/106 → 73/107 |
| 19.52–25.090 m, fixed-lead ASAP-R | 1.078 → 1.012 rad/s | 0.144 → 0.128 rad | 140/181 → 147/181 |

Yaw and the steering discrepancy improved around the original stops.
Rate-clamp frequency increased locally. Over the complete laps, the
corrected architecture had 428 steering rate clamps versus 647 for A-JIT.
It completed 0.098 s sooner than A-JIT. Planning-reference lateral RMS
was 0.0276 m versus A-JIT's 0.0432 m. Active-reference lateral and yaw
RMS were 0.00925 m and 0.140 rad/s, versus 0.00440 m and 0.126 rad/s for
A-JIT. The two controllers renew different nominal references, so
planning-reference and active-reference errors answer different questions.

![Steering authority and yaw error at equal physical progress](comparison.png)

Maximum nominal combined tire utilization was 0.7999998 front and
0.7999999 rear across the retained nominal nodes, internal RK4 stages and
endpoints. The physical plant peaks were 0.866 and 0.859. The original
admission checks passed on all admitted solves, including their unchanged
safety margins. The readback verified first-step bounds and the original
remaining bounds against all 262 backend requests. The maximum accepted
nominal-state stitch discrepancy was 5.69e-14 in the canonical state vector.

| Timing observation | Range |
| --- | ---: |
| Actual logical separation between releases | 136–167 ms |
| Separation between physical activations | 125.5–177.5 ms |
| Estimated complete logical preparation | 143–153.5 ms |
| Observed complete logical preparation | 136–167 ms |
| Prospective stitching lead | 183–193.5 ms |
| Time since preceding nominal steering knot | 25.5–90 ms |
| First steering-increment bound | 0.02295–0.08100 rad |
| Time between commitment and prospective activation | 16–57.5 ms |

![Causal preparation, prospective lead and nominal steering bounds](timing.png)

The symbolic planner's recurring solution-ready wall time averaged
182 ms during the lap. In 55 of 206 completed recurring preparations,
that measured component alone exceeded the corresponding logical lead.
It includes the incumbent optimizer, admission and gain construction
path. Commitment is timed separately. The logical deadline result
therefore establishes scheduling behavior under the declared availability
sequence, with target execution and real-time adequacy still open.

This one comparison changes the first steering bound and the prospective
stitch timing together. It cannot isolate their individual contributions.
Steering-rate saturation remains a limiting mechanism near the second
corner event. The nominal bound applies to a sampled steering sequence
with held inputs. Continue to treat the variant as research evidence.

## Engineering Review and Verification

Six focused checks passed. They cover exact and fractional steering knots,
positive elapsed time, command provenance, causality, early and overdue
preparation, immediate renewal, future committed reference selection,
continuous nominal state and physical application chronology. A numerical
V2 graph fixture admits a 0.060 rad first step under the original 0.090
rad bound, rejects it under a 0.045 rad time-aware bound, and admits a
0.040 rad step at that same bound. All other rows match.

Both genuine runs used executable
`0aba1d637484ab7c46f4316aa05a513bec7c35d2`. Their journals reconciled to raw
histories, and the retained-only readback reproduced actual timing and
published state continuity. The equal-progress comparison integrates errors
over both traces' observed progress knots so short excursions remain visible.
The accepted A-JIT executable and Pi package retain their separate identities.

| Accounted work | Wall seconds |
| --- | ---: |
| Prior cumulative consumption | 1720.096523 |
| Focused checks | 2.070 |
| One short worker | 39.536 |
| One full-lap worker | 109.703 |
| Two retained-only analysis readbacks | 6.970 |
| Archive creation and member verification | 1.060 |
| **Additional subtotal** | **159.339 of 300** |
| **Cumulative consumption** | **1879.435 of 3000** |

The evidence archive has 41 verified members, 42,668,395 uncompressed
bytes, and SHA-256
`4136a4fd263762ffc4f71aef981ad85594bbbbd7084534fbe684ed174b9e7826`.
[Machine readback](readback.json) · [Evidence manifest](manifest.json)
