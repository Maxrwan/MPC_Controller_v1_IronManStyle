# CR-NIQ • prospective contract

At 4a5774ff9733d41c60d458355075949b8ee3cf97 use G2G10 from rest of the gated startup clock
(common rolling initial state), unchanged A-JIT and time-aware S2 with committed Preview 200 ms.
Same preparation duration by recurring request ordinal, in ms, cycling
143/164/136/167/152/146/161/138 unless stated. No phase locking in physical time.
Keep A's own rolling prediction, 5 Hz and urgent releases, and Preview's median plus
40 ms stitches. Plant advances during logical delay, tracker 100 Hz, latch +5 ms.
Machine workload is descriptive. Preserve every strict domain, initialization,
admission (including slack ≤1e-6 m), physical, continuity, deadline, age and reserve
gate. Require continuous authority, no fallback, rejection, codriver miss or invalid
application. Distinguish fixed busy skips from a late stitch. No new recovery policy.

## Pair order and support

1. N. Supply the missing A lap (40 s cap) against the verified Preview lap.
   Only this pair tests full pace. Use these own histories for equal-progress recovery.
2. E. +.025 m at 21.7895 m before steering unwind, 8 s, reuse Preview early.
3. F. Both at 90% friction, 8 s. Ten points probe much of the historical
   ~14 point utilization headroom without assuming linear tire response.
4. B. Both with +.010 m lateral and +.010 rad heading observation offset from
   2 s, 8 s total. Bias at one and half a recovery band respectively. Apply to
   planner and tracker inputs, keep independent physical protection and truth.
5. I. Supply A against verified irregular Preview, 8 s, cycling
   155/119/175/136/171/129/163/187 ms to probe low deadline slack.
6. D. Opposite −.025 m at E, 8 s to check directional asymmetry.
7. M. Coupled weaker steering response at the reversal, 8 s. Increase mass and yaw
   inertia together 5% (fixed radius of gyration), reduce both axle stiffnesses
   5%, reduce realized steering per latched angle 5% (static gain, preserves slew,
   no delay change). Use half those changes if F loses authority or either
   architecture consumes ≥90% of a handoff envelope under F. This modest joint
   direction compounds under-response. It cannot identify individual derivatives.
8. H. Fixed holdout, 10 s. At 33 m in the faster positive bend inject +.015 m,
   +.030 rad, +.15 rad/s together toward increasing lateral error (10–15% of
   continuity limits). Test transfer of recovery beyond the first reversal.

After the core use signed margins to prioritize remaining pairs, retain H for last.
A missing nominal region censors dependent injections. No bisection or retry.
Inject at nearest own nominal 5 ms off-tracker tick within .10 m, utilization
<.95, >.05 m width after offset, check domain. Match speed within .5 m/s and
yaw rate within 1 rad/s (continuity scales), report actual offsets. Require
pre-event nominal agreement. Do not alter the nominal model. Synthetic levels
are deliberate stressors without distributional or perception calibration.

## Decision before observation

For completed laps apply [A1-CT](../a1_ct/PROTOCOL.md) using time-weighted
planning-reference RMS. Increases allowed over A are max(2%, .10 s) lap,
max(10%, .005 m) lateral, max(10%, .010 rad) heading and max(10%, .05 m/s)
longitudinal speed. Additional misses ≤.05/s only for homologous release clocks
(absent here). Report A busy skips, Preview commit slack and both activation counts.

For screens compare truth on common progress at .01 m spacing (linear interpolation
of errors). Use 19–26 m around the reversal, 31–39 m for H, also report any
shorter observed overlap as censored. Require coverage and time to traverse
within .10 s (one nominal knot). Allow added spatial RMS .010 m, .020 rad,
.10 m/s (one recovery band, one fifth speed continuity). For all pairs compare
absolute planning peaks on common support, allowing twice those increments to
separate short transients from sustained loss. Compare worst observed clearance
loss ≤.020 m (quarter tracker allowance), combined utilization increase ≤.05
(about one third historical headroom), minimum active reserve loss ≤.100 s
(one knot) across whole histories. No allowance overrides a hard gate.
Use axis-specific raw headroom, including .4 rad magnitude, elapsed slew at
1 rad/s, unit utilization, positive width and horizon, continuity component
limits and stitch slack. Normalize by respective limits (.08 m width, .8 s
horizon, .040 s stitch, .010 rad slew, comparative allowances for NI).
Zero is binding, preserve strict inequalities and distinguish floating arithmetic.

For each impulse compare to own nominal by interpolation at actual progress.
Require |excess lateral| ≤.010 m and |wrapped excess heading| ≤.020 rad
for .300 s of uninterrupted samples entirely within 2 s. Report first dwell
start and worst margins, censor missing support. Allow at most .200 s added
recovery (one A cycle) and .010 m/.020 rad/.20 rad/s additional excess peaks
(one band or one fifth yaw gate). Require recovery at every tested level A
tolerates and independently pass absolute requirements. No continuous envelope.

A matched Preview-only hard failure or an observed comparison exceeding a
practical bound on valid matched support constitutes consequential deficit.
Require all planned pairs healthy and within bounds for support. Otherwise
inconclusive. Censored comparisons and failures of A alone cannot establish NI.
Report every adverse difference separately, including on unfavorable prefixes.

## Method and cost

Use [Dirckx et al.](https://arxiv.org/abs/2402.06263) for asynchronous stitching,
[Annapureddy et al.](https://home.cs.colorado.edu/~srirams/papers/sTaliro-tacas11.pdf)
for margin-guided counterexample search, [Garone et al.](https://merl.com/publications/docs/TR2016-102.pdf)
to distinguish projection from invariant-set governance, and
[NASA-STD-7009B](https://standards.nasa.gov/standard/NASA/NASA-STD-7009)
for decision-specific pedigree and uncertainty disclosure. Reuse the
[local Riccati and reachability argument](../architecture_closure/preview_stress/REPORT.md).
This deterministic finite study offers neither formal guarantees nor population inference.

Separate 600 worker-wall seconds, ≤16 trials including partials, serial supervised
fresh SINGLE workers, 4 GiB free at start, 1 GiB floors and output ceiling,
sealed Darwin ARM64 load only. Count each claim once. Reserve paired capacity
before starting new pairs. Historical ledger remains separate. No Pi or adoption.
