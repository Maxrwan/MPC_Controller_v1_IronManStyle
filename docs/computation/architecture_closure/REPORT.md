# Computational architecture closure

**A-JIT is the sole candidate for separately authorized Pi 5 qualification.**
It completed the full nominal and disturbed synthetic laps. ASAP-JIT stopped
at the established physical continuity check. ASAP-R-JIT remained unavailable
after its single authorized recovery build reached the compiler watchdog.

## Source and artifact identities

The local racing executable was `3679d48c5d72b699e9182c62cd8a960ea74adf15`.
All 467 scientific bindings, the protected tags, and the accepted A1-EXT
source hashes passed the source gate. The existing solver options, defaults, plant, TVLQR formulation and physical
limits came from the accepted sources.
The separate Pi retry remains at `a975523c7e5a88f6fbdfc4b6424f3c0ca6a9b135`.

A-JIT and ASAP-JIT reused the accepted installed unrestricted artifact from
`0a32f5a4094be7f1f9be3962a6741912824a34a1`. Its graph is
`da68e0214944dbe6e6df857a3db26b91617c06d0f21963899b57239459a8c0d8`
and its installation manifest is
`01e59bc3750bed46838610e8063618404de5b5094ccbcf109b8b014fb42a8c0a`.
Both previous fresh load processes passed the five oracles on all three
fixtures, plus three complete matched preparations each. The stored library,
serialization, generated source and manifest hashes were checked. None of the
three racing workers called the compiler. The earlier qualification remains
available with its individual receipts. [Persistent qualification](REVIEW.md)

The reserve recovery at `4b1e429cb10a6deefa0ebb8ae09ed5f55f4a25b4` used
the unchanged graph from `08fcc6109c23cb1080dbc9c65b026f1e0ca9cf2a`.
Its generated C matched the first reserve attempt after normalizing only the
temporary CasADi symbol prefix. The normalized SHA-256 was
`71e2ef5a93ee9844e5a116c78c7792a58d2825b7208c7f92a6d59a59f7c820c0`.
Compilation stopped at 870.05 s. Worker wall time was 881.84 s and the
isolated stage charged 881.85 s. Peak compiler-tree RSS was 643.61 MiB,
minimum available memory was 1,195.52 MiB, and minimum measured free storage
was 15.05 GiB. Linking and reserve loading were not reached. This outcome
provides installation evidence only. The original failure and consumed build
identity remain in the earlier archive. [Recovery authority](RECOVERY_AUTHORITY.md)

## Controlled nominal and disturbance results

The cases shared the gamma-2 geometric reference and common physical initial
state, V2 plant, 150 ms logical preparation availability, 5 ms logical
application and 100 Hz tracker. ASAP used a 200 ms stitching lead. A used its
original 5 Hz nominal requests, rolling predictor estimate and urgent releases.
No cases were repeated. [Runtime protocol](RUNTIME.md)

| Case | Outcome | Lap or stop time, s | Admitted solves including startup | Recurring activations | Fixed-release misses | Minimum tracker-observed horizon, s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A-JIT | Nominal lap complete | 31.188 | 156 | 155 | 3 | 0.460 |
| ASAP-JIT | Yaw-rate continuity stop | 4.550 | 32 | 29 | Completion-triggered | 0.610 |
| ASAP-R-JIT | Installation unavailable | — | — | — | — | — |
| A-JIT-D | Disturbed lap complete | 31.123 | 156 | 154 | 4 | 0.460 |

No case used fallback. ASAP's 30th proposed activation was the only physical
handoff rejection. Packet 30 was fully optimized and committed. At activation,
the measured-minus-nominal yaw rate was +1.267621 rad/s against the unchanged
1.0 rad/s magnitude limit. The terminal physical progress was 23.102862 m.
Packet 29 retained 0.650 s of horizon, and packet 31 remained unapplied.
Reconstructing packet 30's nominal initial state from packet 29's original
fractional reference gave a maximum channel difference of 1.42e-14.
The original summary's handoff-event counter excludes the diagnostic-only
terminal rejection. The retained readback counts it once and binds its
terminal state, original packet and journal. [Verification readback](verification_readback.json)

Nominal A-JIT attained 4.939 m/s mean and 5.967 m/s maximum planar speed.
The time-weighted lateral reference RMS was 0.04317 m. ASAP's observed
planning-reference lateral RMS was 0.03317 m and its active-nominal lateral RMS
was 0.01735 m over its censored run. A-JIT's full-lap active-nominal lateral RMS
was 0.00440 m. At common progress through 23.089 m, A-JIT and ASAP-JIT recorded
0.03180 m and 0.02846 m planning-reference lateral RMS, respectively. Heading
RMS was 0.03659 rad and 0.04637 rad. The full-lap non-inferiority screen is
inconclusive for ASAP-JIT.

A-JIT's maximum front and rear actual tire utilization was 0.860 and 0.867,
with nominal node/stage maxima 0.841 and 0.867. ASAP-JIT reached 0.888 and
0.884 in the observed plant and 0.808 and 0.814 at nominal checked points.
The maximum nominal steering and acceleration steps at accepted ASAP
activations were 0.08028 rad and 0.33214 m/s². Desired command steps reached
0.08062 rad and 0.33214 m/s². The first applied steps under the new authority
were bounded in the observations by 0.01000 rad and 0.33189 m/s². Exact
nominal state stitching coexisted with finite input, gain and command changes.
The derived analysis retains all six state channels, peak errors, gain jumps,
command variation, saturation and rate clamps, slack, and renewal evidence.
[Local metrics](analysis.json)

A-JIT-D received the approved +0.025 m Frenet lateral perturbation at
23.118314 m and 4.555 s. It entered the 0.010 m lateral and 0.02 rad heading
bands after 1.380 s and met the 0.300 s continuous dwell within the 2 s window.
Peak excess lateral and heading errors were 0.0250 m and 0.0328 rad.
Ten recurring handoffs activated during the recovery window. The
planned ASAP versus ASAP-R disturbance pair was unavailable. These are
one-shot synthetic recovery observations.

## Computation at matched observed time

The first 4.550 simulated seconds yielded 22 A-JIT and 30 ASAP-JIT recurring
preparations that became logically available. These are separate release
populations over the same time window. Wall time is descriptive on the Mac.

| Recurring mean | A-JIT, ms | ASAP-JIT, ms |
| --- | ---: | ---: |
| Complete solution-ready preparation | 66.40 | 49.27 |
| Explicit prediction or nominal sampling | 26.66 | 0.205 |
| Solver stage | 20.91 | 18.74 |
| Gain construction | 7.85 | 17.08 |
| Separate ASAP commitment | — | 0.022 |

The faster preparation of the observed ASAP prefix came with more frequent
planning and a physically rejected activation. Across the respective full
observed nominal cases, accepted activation was 4.97/s for A-JIT and 6.38/s for
ASAP-JIT. The aggregate machine results preserve the original backend timing
separately from the solver stage and split out first invocation. A-JIT provides
the viable retained reference under these synthetic conditions. Actual target
latency, departmental concurrency, timing-informed closed-loop behavior and
physical qualification remain open.
