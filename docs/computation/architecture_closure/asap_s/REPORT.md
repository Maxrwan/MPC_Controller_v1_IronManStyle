# ASAP-S steering-aware asynchronous MPC

**WORK_COMPLETE_PENDING_REVIEW.** Keep A-JIT as the primary reference and
leave ASAP-S out of the next Pi campaign. Both steering-aware variants reduced
the initial steering tracking discrepancy and negative yaw excursion. Both
then exceeded the existing 1.0 rad/s yaw-rate handoff limit at the same
corner exit. The full-lap and disturbance prerequisites closed.

## Matched screens

Control, S1 and S2 shared the G2G10 synthetic reference, initial condition,
plant, TVLQR and actuation limits, eight-second screen and causal release
sequence. The first 30 prospective release, availability and stitch
timestamps matched. The target screen extended past both historical
failure sites at 23.103 and 25.090 m. Each run stopped at its first
scientific rejection.

| Metric | Control | S1 | S2 |
| --- | ---: | ---: | ---: |
| Nominal steering rate (rad/s) | 1.00 | 1.00 | 0.90 |
| First recurring bound (rad) | 0.100 | 0.0255–0.0900 | 0.02295–0.08100 |
| Stop time (s) | 4.414 | 4.575 | 4.575 |
| Stop progress (m) | 22.726 | 23.177 | 23.171 |
| Gate crossed | Heading | Yaw rate | Yaw rate |
| Signed heading error at rejected handoff (rad) | −0.219 | −0.152 | −0.113 |
| Signed yaw error at rejected handoff (rad/s) | −0.544 | +1.489 | +1.428 |
| Peak absolute yaw error at 100 Hz tracker samples (rad/s) | 1.188 | 1.435 | 1.410 |
| Lateral / heading RMS against planning reference (m / rad) | 0.0343 / 0.0422 | 0.0351 / 0.0599 | 0.0345 / 0.0555 |
| Lateral / heading RMS against active nominal (m / rad) | 0.0187 / 0.0277 | 0.0178 / 0.0460 | 0.0175 / 0.0400 |
| Peak actual front / rear combined tire utilization | 0.893 / 0.887 | 0.887 / 0.882 | 0.884 / 0.875 |
| Peak nominal front / rear combined tire utilization | 0.804 / 0.815 | 0.821 / 0.818 | 0.818 / 0.815 |
| Peak planar speed (m/s) | 5.967 | 5.967 | 5.966 |
| Admitted optimizer requests | 31 | 32 | 32 |
| Accepted / rejected physical handoffs | 28 / 1 | 29 / 1 | 29 / 1 |
| Minimum tracker-observed trajectory reserve (s) | 0.620 | 0.620 | 0.620 |
| Prior trajectory reserve at rejection (s) | 0.633 | 0.639 | 0.639 |

Accepted nominal state stitches agreed within 7.11 × 10⁻¹⁵ in canonical
state components. Each rejected activation retained its preceding authority.
There were zero fallbacks, tracker deadline misses or additional
application-time rate clamps. The full histories include the desired,
nominal, amplitude-limited, rate-limited and applied steering, along with
each command's request/application timestamps. No lap or recovery metric can
be inferred from these censored screens. Peak speed was practically equal
in the observed section, and full-lap pace remains unresolved.

## What changed at the corner

In the shared 19.520–22.687 m tracker coverage, the absolute magnitude of
the negative yaw peak fell from 1.188 to 0.949 and 0.803 rad/s. The
progress-weighted RMS desired-to-applied steering gap fell from 0.158 to
0.137 and 0.118 rad. Amplitude clipping fell from 11 to 6 and 1 observations.
The steering slew limiter still engaged on 60/93, 60/93 and 59/92 requests
in that interval. S1 and S2 reached beyond the control stop but both had
positive tracker yaw excursions over 1.4 rad/s before the next rejection.

From 4.320 through 4.570 s in S1 and S2, actual-minus-nominal yaw rate rose
by 2.374 and 2.186 rad/s. Replaying the existing order-averaged moment
decomposition on the held inputs attributes +2.953 and +3.246 rad/s to the
steering mismatch, −0.604 and −1.073 rad/s to the state term, and +0.033
and +0.030 rad/s to the longitudinal command. The residual magnitudes
are below 0.017 rad/s. This is an attribution along the observed
trajectories. A smaller first nominal jump eased the early excursion, but
the sustained rate-limited reversal still drove the later positive swing
while both axles retained combined-grip headroom.

The smallest next investigation would use these same corner histories to
reconstruct the steering excursion demanded by nominal zero-order-hold
changes and TVLQR feedback separately, against the available 1 rad/s slew
over the whole reversal. That can identify which demand persists across
knots before committing to another closed-loop variant. [Readback](READBACK.json)

## Retained references and computation

| Retained case | Outcome | Comparison differences |
| --- | --- | --- |
| A-JIT | Nominal lap 31.188 s. Disturbed lap 31.123 s and recovery dwell began after 1.380 s. | Predictive, variable handoff with a nominal 200 ms planner release. Retained full laps versus new censored screens. |
| Unrestricted ASAP-JIT | Rejected at 23.103 m, +1.268 rad/s yaw error. | Fixed 150 ms preparation and 200 ms lead. |
| Fixed-lead symbolic ASAP-R | Rejected at 25.090 m, +1.078 rad/s yaw error. | Reserve graph and fixed preparation/lead, with a symbolic backend. |
| Time-aware ASAP-R / ASAP-R-JIT | Symbolic screen and 31.090 s nominal lap passed. Native disturbed lap 31.091 s, recovery dwell began after 1.205 s. Nominal handoff/tracker yaw peaks 0.953/1.012 rad/s. | Same causal timing for the time-aware symbolic nominal run, with an additional 80% tire reserve and nominal amplitude bounds, a 0.9 rad/s rate, and a different graph. Native disturbance uses the reserve binary. |

[Original comparison](../REPORT.md) · [Root-cause follow-up](../asap_followup/REPORT.md) ·
[Time-aware ASAP-R](../asap_followup/steering_time/REPORT.md) ·
[Native disturbance evidence](../prepi_assignment1/REPORT.md)

| MacBook clock | Control | S1 | S2 |
| --- | ---: | ---: | ---: |
| Mean optimizer iterations | 13.84 | 13.84 | 14.41 |
| Backend median / p95 (ms, all invocations) | 11.64 / 15.39 | 11.70 / 15.46 | 12.46 / 15.52 |
| Recurring solution-ready median / p95 (ms) | 35.35 / 38.84 | 35.74 / 39.00 | 36.62 / 39.24 |
| Median nominal sampling / gain build / commitment (ms) | 0.146 / 12.78 / 0.011 | 0.147 / 12.89 / 0.011 | 0.149 / 12.84 / 0.012 |

The bounds preserved the low measured cost of the unrestricted graph on
this workload. The historical Mac medians for A-JIT and native disturbed
ASAP-R were 65.48 and 63.61 ms solution-ready, from different release
schemes, locations or populations. The 136–167 ms logical availability
sequence is an imposed simulation input. The latest available comparative
Pi record is package verification with zero target dispatches. The
earlier genuine Pi C measurements were 155 ms mean recurring and
171.4 ms maximum, for a different solver/controller path.
[Comparative Pi record](../prepi_assignment2/VERIFICATION.json) ·
[Earlier Pi measurements](../CORRESPONDENCE.md)

## Graph and artifact disposition

All three cases used the unrestricted 88-decision, 123-parameter,
386-constraint graph, SHA-256
`da68e0214944dbe6e6df857a3db26b91617c06d0f21963899b57239459a8c0d8`.
S1 changes only the first recurring steering row to the physical rate
times the elapsed time from the previous original nominal knot. S2 applies
0.9 rad/s to that row and the other nominal steering rows, including the
existing startup increments. The shared release logic takes the
left-limit command from the already committed timeline and preserves the
immutable prospective stitch. The tracker and actuator keep 1.0 rad/s.

The sealed A-JIT artifact was reused on Darwin ARM64 without compilation.
The loader verified the serialized graph, native ABI and dependency
digests, solver options, base numerical bound hashes, problem and vehicle
configuration, payload hashes, mapped library and solver/oracle
signatures. The retained readback checked numerical `p`, `lbg` and
`ubg` values and independent raw/restored admission, with frozen graph
evaluation against all 95 returned solutions. Non-steering rows and
decision bounds matched exactly. The reserve graph has 658 constraints
and a separate artifact.

The archived Mac image embeds its original installation path. The first
two attempts ended before any optimizer invocation. The first needed
CasADi scratch-file creation in the staged directory. The second detected
that dyld mapped the original install path. The completed screens used
an isolated Darwin library search path, and the unchanged loader observed
the sealed staged image. A Linux binary would need its own sealed
platform/dependency identity and load verification. No installed Pi
A-JIT payload was available for that check.

## Delivery and stage disposition

The three scientific screens and two pre-solve loader stops charged
**85.884 of 300 worker-wall seconds**. The retained cumulative ledger was
2,051.444 of 3,000 seconds before dispatch and 2,137.328 seconds after
these workers. The focused WORK suite passed 69 checks on executable
`1f64a414ca91ebd1d6fe9168b52cd480d60930f8`. All 467 frozen bindings and
both protected tags passed the source gate. No additional variant reached
the lap, disturbance or Pi gate.

The scientific stops and source changes are ready for independent Engineering
Review. Formal Verification is pending that review and its explicit
disposition. [Evidence manifest](EVIDENCE.json) · [Raw evidence archive](retained_asap_s.tar.gz)
