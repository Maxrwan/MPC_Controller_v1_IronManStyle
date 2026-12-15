# ASAP tracking recovery with committed steering preview

**VERIFIED_AWAITING_ACCEPTANCE** · Recommend the preview candidate alongside primary A-JIT
for the next Pi characterization, subject to Primary review. The candidate passed both
historical failure regions, a nominal lap and the equivalent disturbance test on G2G10.
No operational change, compilation, target preparation or Pi execution occurred.

![Steering demand, applied steering and actual minus nominal yaw rate and heading through the reversal](reversal.png)

The dotted limits apply at handoffs. The desired traces include TVLQR feedback before limiting.
The nominal staircase is shared through the S2 stop and continues with preview.

## What drove the reversal

[Retained histories](diagnosis.json) over 19.520–22.687 m, sampled at tracker ticks.
Steering values are in radians. Each feedback column is the absolute peak of a single
signed contribution, so the columns need not peak together. Step measures consecutive
sampled nominal commands. Jump measures exact nominal discontinuity at handoff.
Gap is tick-weighted RMS desired minus corresponding applied steering.

| History | Nominal range | Step / jump | Lateral | Heading | Lateral velocity | Yaw rate | Peak feedback | Desired range | Gap |
|---|---|---|---|---|---|---|---|---|---|
| Control | −.287…−.067 | .079 / .058 | .060 | .445 | .015 | .176 | .474 | −.440…+.308 | .176 |
| S1 | −.296…−.067 | .099 / .037 | .052 | .393 | .010 | .147 | .427 | −.427…+.284 | .152 |
| S2 | −.304…−.067 | .090 / .036 | .048 | .347 | .008 | .127 | .370 | −.408…+.231 | .131 |
| A-JIT | −.315…−.063 | .121 / .121 | .013 | .307 | .005 | .059 | .258 | −.502…+.037 | .087 |
| Time-aware ASAP-R | −.285…−.067 | .088 / .033 | .050 | .230 | .008 | .081 | .194 | −.387…+.059 | .070 |

Heading feedback dominated the reversal while nominal steering stayed negative.
The peak heading gain jumps in table order were .067, .067, .066, .248 and .066.
The successful A-JIT run tolerated larger jumps under different prediction and scheduling.
Across S2's observed corner, feedback varied by 1.015 rad in total against .492 rad nominal.
The physical ±.4 rad actuator could change by only .010 rad per 10 ms. At 4.47 s the
heading term alone requested +.402 rad against −.142 rad nominal. The applied command
was −.066 rad. Actual minus nominal yaw moment on the held inputs went from −.051 to
−.031 to +.279 N·m at 4.11, 4.29 and 4.47 s. [Prior attribution](../asap_s/REPORT.md)
over 4.32–4.57 s gives +3.246 rad/s from steering, −1.073 from state and +.030 from
longitudinal mismatch. These are contributions along the observed trajectory.

[ASAP-R](../asap_followup/steering_time/REPORT.md) and S2 both hit the rate limiter
59 times in 92 common ticks. R needed less heading correction and had a smaller peak
moment discrepancy (.175 vs .275 N·m). Its extra grip constraints appear to have
reshaped the trajectory. The actuator-only trials below rule out those boxes alone as
a sufficient explanation. The fixed-state S2 gain study predicted that raising TVLQR
steering effort from 25 to 100 would reduce peak heading gain from 3.336 to 1.891,
peak correction from .379 to .216 rad and RMS gap from .153 to .092 rad across the
observed corner. That calculation held applications fixed. The closed-loop trial still failed.

## Five matched screens

All used S2's time-aware .9 rad/s nominal increments, original physical authority,
initial state, plant, reference, prospective stitch and identical causal logical timing
(136–167 ms cyclic preparation, median of up to five completions, initial 150 ms,
40 ms margin). The 8 s screen covers 23.103 and 25.090 m. The first four stopped
at the 4.575 s handoff on the 1 rad/s yaw-rate gate. All their 32 solves per case passed admission.

| Change from S2 | Result | Peak tracker absolute yaw rate error (rad/s) | Peak absolute heading error (rad) |
|---|---|---:|---:|
| Nominal steering ±.36 rad | Reject +1.428 rad/s | 1.410 | .190 |
| All R actuator reserves including −2.7 to +1.8 m/s² | Reject +1.428 rad/s | 1.410 | .190 |
| TVLQR steering effort ×4 | Reject +1.111 rad/s | 1.125 | .157 |
| NMPC steering increment penalty ×4 | Reject +1.437 rad/s | 1.420 | .191 |
| Committed steering preview | Pass through 36.107 m | .395 | .080 |

[Preview](../../../../experiments/a1_closure/tracking_recovery.py) keeps the original gains.
Every 10 ms it projects the desired command onto the physical magnitude and slew interval,
narrowed by the reachable intervals of committed holds starting within 200 ms of application
(two nominal spacings). Each target allows whole ticks until its hold midpoint after the
5 ms delay. A scheduled suffix truncates the old hold. Conflicts favor the earliest target.
A later commitment can change the forecast. The final latch still enforces physical limits.

This started unwinding earlier. At 4.14 s preview requested −.324 instead of the ordinary
limited −.344 rad on the same state. Over the first 458 ticks the RMS gap fell from
.0780 to .0256 rad against S2. Only 43 of 800 screen commands changed. The passing
candidate needed neither further weight changes nor hybrid prediction and reanchoring.

## Lap and recovery

| Metric | Preview | [A-JIT](../REPORT.md) | [Time-aware ASAP-R](../asap_s/REPORT.md) |
|---|---:|---:|---:|
| Nominal lap (s) | 31.084 | 31.188 | 31.090 |
| Peak nominal-lap tracker yaw-rate error (rad/s) | .395 | .942 | 1.012 |
| Disturbed lap (s) | 31.085 | 31.123 | 31.091 |
| Recovery dwell start after injection (s) | .800 | 1.380 | 1.205 |

A-JIT uses predictive reanchoring and a different release schedule. R used a symbolic
nominal run and native disturbance run with 658 constraints. These retained comparisons
are descriptive. Preview averaged 4.951 m/s and passed all five [quality limits](../../a1_ct/PROTOCOL.md).
Planning-reference RMS lateral, heading and longitudinal speed errors were .0269 m,
.0586 rad and .348 m/s versus A-JIT's .0432, .0903 and .365. Active-nominal lateral
RMS was worse (.00804 vs .00440 m), with .0653 m peak and .200 m peak progress mismatch.
After 8 s, absolute tracker yaw-rate error stayed below .214 rad/s.

Each lap had 208 admitted results, 205 activations and no rejection, miss or fallback.
Peak accepted yaw-rate and heading errors were .308 rad/s and .0784 rad. Maximum nominal
stitch discrepancy was 5.69 × 10⁻¹⁴ in canonical SI components. Minimum trajectory reserve
was .615 s at state samples and .620 s at tracker ticks. Nominal-lap actual front/rear
utilization peaked at .848/.843 and planned utilization at .818/.815. No 80% cap applied.
Of 3,108 nominal-lap commands, two hit amplitude clipping, 318 would have hit ordinary
slew clipping on those states, 64 changed with preview and 327 reached the slew boundary.
No latch correction exceeded the existing 10⁻⁸ rad threshold. The raw exact-inequality
flag fired 281 times with a maximum difference of 1.09 × 10⁻¹³ rad. These sets overlap. Use metrics.json for separate counts.
The steering trace's tracker_rate_saturated flag includes preview shaping.

The +.025 m perturbation occurred at 4.555 s and 23.1193 m. Equal-progress excess
peaks were .025 m lateral, .0151 rad heading and .099 rad/s yaw rate. The .010 m
and .020 rad bands held for .300 s starting .800 s after injection within the 2 s window.

## Computational case

MacBook mean iterations and median wall milliseconds. Ready ends at solution readiness.
Complete includes release work and commitment excluding journal writes. Backend includes
startup. Recurring preparation excludes startup. Populations differ across stopped screens and laps.

| Case | Iterations | Backend | Prediction or sampling | Gains | Ready | Complete | Tracker |
|---|---:|---:|---:|---:|---:|---:|---:|
| Steering box | 14.44 | 12.28 | .147 | 12.76 | 36.48 | 36.71 | 1.643 |
| All actuator boxes | 14.41 | 12.38 | .146 | 12.72 | 36.33 | 36.61 | 1.608 |
| TVLQR effort | 14.41 | 12.26 | .149 | 12.91 | 36.41 | 36.65 | 1.661 |
| Increment penalty, symbolic | 14.44 | 41.95 | .149 | 12.92 | 66.12 | 66.44 | 1.614 |
| Preview screen | 12.30 | 10.85 | .148 | 12.84 | 34.87 | 35.17 | 1.636 |
| Preview lap | 12.19 | 10.88 | .149 | 13.04 | 35.63 | 35.89 | 1.684 |
| Preview disturbance | 12.19 | 10.97 | .150 | 13.17 | 35.75 | 36.01 | 1.687 |
| Retained A-JIT lap | 12.41 | 13.73 | 29.895 | 7.65 | 65.48 | — | 1.854 |

Gain construction cost more than A-JIT and matched S2's 12.84 ms on the screen.
Avoiding physical prediction outweighed that cost. Even at 206 vs 155 preparations,
summed recurring ready time per simulated second was .238 vs .347 s. Native disturbed
ASAP-R took 63.61 ms median to ready. Preview nominal complete p95/max were 39.98/45.37 ms,
with median 38.55 ms including journaling. Tracker p95/max were 2.345/6.515 ms.
Two calls exceeded the imposed 5 ms application delay. Target timing remains open.

Only the penalty trial changed the objective graph and required symbolic screening.
The others reused the sealed Darwin ARM64 A-JIT artifact in load-only mode. The
[identity checks](../asap_s/REPORT.md) cover serialized graph, parameters, base bounds,
options, ABI, dependencies, mapped image and payload. The graph SHA-256 is
`da68e0214944dbe6e6df857a3db26b91617c06d0f21963899b57239459a8c0d8`
with 88 decisions, 123 parameters and 386 constraints. Request-specific numerical
bounds also governed raw and restored admission. Linux artifact compatibility is unverified.

## Review and Verification

[ASAP-S closure](../asap_s/VERIFICATION.md) preserves all three prior failures.
Independent Engineering Review passed for the four screens at `a825a0a` and preview
at `9e51ad7`. Verification on the latter passed [72 focused checks](focused.log)
covering ASAP, steering time, ASAP-S, pre-Pi, persistence, reserve, admission and recovery.
Both protected tags and 467 frozen bindings were intact. Verification checked all 87
[member hashes](manifest.json) in the [archive](screens_and_laps.tar.gz), then ran
[readback](verify.py) for the [request and command audit](verification.json). All 598 backend/admission pairs
reconciled. Commit times and knots reproduced 7,016 preview commands including delay,
activation and physical slew. [Worker accounting](ledger.json) used 268.374 of 500 s,
taking cumulative usage from 2,137.328 to 2,405.702 of 3,000 s. Stop for Primary acceptance.
