# Comparative robustness and non-inferiority

**CONSEQUENTIAL_ROBUSTNESS_DEFICIT · Keep A-JIT primary.** Preview met the
nominal racing targets and maintained authority in every matched run. It missed
the prospective recovery, clearance and local lateral tracking criteria. Faster
Pi preparation alone cannot resolve these differences. If A misses the Pi timing
or authority requirements, keep selection open. Neither method is qualified for
physical operation here.

[Prospective contract](PROTOCOL.md) · [All differences and signed margins](matrix.json)
· [Evidence, reuse and costs](EVIDENCE.md) · [Command and admission checks](checks.json)

**VERIFIED_AWAITING_ACCEPTANCE** following independent Engineering Review and
focused Verification. The decision covers these synthetic conditions only.

## Paired results

Every cell with two values gives A-JIT / Preview. RMS is true lateral error
against Planning. N uses lap time and time-weighted RMS. Other rows use
traversal time and spatial RMS over 19–26 m, except H at 31–39 m.
Clearance is the worst sampled CG-to-boundary distance over the entire run.
All sixteen histories completed their assigned horizon without a hard stop.

| Challenge | Time (s) | RMS (m) | Clearance (m) | A busy skips | Outside comparison limits |
|---|---:|---:|---:|---:|---|
| N · one lap | 31.179 / 31.084 | .0473 / .0269 | .282 / .307 | 5 | None |
| E · +.025 m | 2.262 / 2.240 | .0816 / .0618 | .323 / .302 | 3 | Dwell and clearance |
| F · friction ×.90 | 2.270 / 2.244 | .0885 / .0567 | .325 / .300 | 4 | Clearance |
| B · localization bias | 2.239 / 2.213 | .0734 / .0476 | .350 / .338 | 3 | None |
| I · irregular availability | 2.163 / 2.221 | .0521 / .0528 | .324 / .307 | 2 | None |
| D · −.025 m | 2.252 / 2.219 | .0662 / .0440 | .324 / .311 | 3 | None |
| M · coupled mechanical | 2.287 / 2.265 | .0872 / .0696 | .336 / .299 | 4 | Clearance |
| H · held-out combined | 1.781 / 1.769 | .0212 / .0344 | .299 / .281 | 2 | Lateral peak and RMS |

Nominal Preview minus A differences were −.09579 s, −.02039 m lateral,
−.03574 rad heading and −.01628 m/s longitudinal speed RMS. Corresponding
allowances were +.62359 s, +.005 m, +.010 rad and +.050 m/s. Active-trajectory
lateral RMS instead rose from .00527 to .00804 m. A had five urgent releases
and five fixed skips (.160/s), with 155 activations against Preview's 205.
No equivalent fixed renewal exists for Preview, so no .05/s rate comparison.

## Recovery and falsification

| Impulse | First .300 s dwell start (s) | Peak excess lateral (m) | Heading (rad) | Yaw rate (rad/s) |
|---|---:|---:|---:|---:|
| E | .435 / 1.325 | .1341 / .0250 | .1828 / .0119 | 1.611 / .189 |
| D | 1.290 / .495 | .0250 / .0250 | .0276 / .0141 | .102 / .136 |
| H | 1.145 / .495 | .0262 / .0267 | .0749 / .0349 | .938 / .518 |

![Sampled recovery](recovery.png)

E and D struck at 4.095 s, 21.802 / 21.789 m and 3.040 / 3.007 m/s.
E gave the worst normalized comparison margin, −.690/.200 = −3.45.
The sign check D reversed the recovery advantage. Both recovered at both
sampled levels, as well as H (+.015 m, +.030 rad and +.15 rad/s at
32.991 / 32.981 m, 4.280 / 4.251 m/s). These three points support no
monotonic threshold or continuous recovery region.

**A's early dwell hides a later excursion.** Applied steering in E first
departed from own nominal after .430 / .140 s. A entered the band almost
immediately after its first changed latch and subsequently left it. Its
1.611 rad/s excess is against its own nominal run at equal progress, distinct
from the instantaneous handoff error. Preview's early correction competed
with the committed unwind and ordinary slew, as in the
[stress diagnosis](../architecture_closure/preview_stress/REPORT.md).
It held smaller peaks. The first-dwell rule still fails. Physical reanchoring
shows no consistent recovery advantage. Prediction, steering constraints,
urgent releases and commitment all vary together.

## Where the margin went

![Observed extrema](sensitivity.png)

The smallest E, F and M clearance margins relative to the .020 m loss allowance
were −.00135, −.00531 and −.01761 m. All three minima occur near 34 m,
downstream of the reversal. In the undisturbed first 8 s Preview already ran
.01711 m farther toward the left edge there. Under M that gap grew to .03761 m.
F consumed at most about half the Preview handoff envelope and A stayed below
90%, so the predeclared M challenge used the full 5% changes. Mass and inertia
rose together, both stiffnesses and steering transmission fell. Here,
lower actual utilization under M coincided with less Preview clearance.
The final-second active lateral biases were −.0063 / −.0055 m under M
and −.0190 / −.0323 m under B. These are transient averages.

In H the added lateral RMS and peak were .01318 and .02015 m against
.010 and .020 m. The peak miss is only .00015 m and sensitive to sampling.
The [nominal 31–39 m comparison](local.json) already gives .01712 / .02956 m
RMS and .02987 / .05043 m peak. H confirms a local path discrepancy despite
comparable incremental lateral sensitivity. It does not isolate a disturbance
mechanism. The minimum absolute clearance in any trial was .28098 m.

| Worst sampled headroom | A-JIT | Preview |
|---|---:|---:|
| Steering magnitude (rad) | 0 | .05291 |
| Latch slew (rad per application, within roundoff) | 0 | 0 |
| Combined tire fraction | .07702 | .10524 |
| Handoff yaw rate (rad/s) | .58566 | .55024 |
| Handoff heading (rad) | .15667 | .10290 |
| Active trajectory (s) | .450 | .611 |
| Commit to stitch (s) | No fixed stitch | .002 |

I left Preview just 2 ms, 5% of its timing margin. A skipped two releases.
Neither lost authority. N required 734 / 327 slew-bound latches. Preview
changed 64 N requests by up to .020 rad, longest stretch .140 s. There
were four empty interval intersections above 1e-9 rad in N and six in I.
No consecutive target pair independently exceeded its inter-target slew
budget at that tolerance. Current steering can still make targets unreachable.

The [local Riccati decrease](../architecture_closure/preview_stress/REPORT.md)
assumes synchronized unconstrained tracking. Using the A1-CT common squared
normalized error instead, peak N energy was 3.326 / .989. The largest
positive instantaneous switch change across cases was .0593 for A in H
and below 4e-14 for Preview. Continuity of the stitched state leaves this
common norm almost unchanged while saturation and delay affect subsequent
motion. This proxy omits changing Riccati weights. No recursive feasibility,
global stability or invariant set follows.

## Decision limits, in priority order

1. Only one synthetic track and sparse challenges. The smallest plausible
   follow-up for the clearance loss is a local extra lateral reserve near
   34 m in future Preview planning. Numerical bound changes could keep graph
   dimensions fixed, but active sets, iterations, feasibility and recovery
   would need requalification. For E, investigate a state-error-triggered
   reanchor separately. It adds prediction work and can erode the timing gain.
   Neither change was implemented.
2. Matched logical availability by request ordinal leaves different wall-clock
   exposure. N median release-to-ready was 52.8 / 35.6 ms, summed .266 / .238 s
   per simulated second. Different sessions and instrumentation limit this
   comparison. Two retained Preview tracker calls exceeded 5 ms. Await actual Pi
   workload, latch and authority findings.
3. Synthetic parameter directions, static steering gain and perfect protective
   state checks limit transfer. B biases planner and tracker only. No measured
   localization distribution, isolated yaw/heading sensitivities, actuator lag
   or individual mechanical derivatives were established. No population inference.
