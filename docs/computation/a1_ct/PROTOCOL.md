# A1-CT prospective protocol

Accepted source `c4976f8b94eb28d651d95522d8dc8afdb42a6097`. This assignment uses the
unchanged V2 G2G10 controller and reference constructor, with the P2/P3 common initial
state and zero preceding acceleration/steering. P2/P3 already separate release
period from the 8 × 0.1 s NMPC grid with four RK4 substeps. The plant advances in
event-clipped steps of at most 5 ms. TVLQR computes every 10 ms and its command becomes
eligible 5 ms later. Release periods are 100 ms and 200 ms, with urgent release and
packet acceptance unchanged. Use 60 ms constant logical availability delay for both
frequencies and all variants. This is the previously exercised A1-EXT challenge. A
100 ms availability delay fits the 10 Hz grid for regular releases only. An off-grid
urgent release would necessarily overlap the next fixed renewal at that delay.
Handoff occurs at availability or when the packet becomes valid and passes its
checks. Gated startup has no elapsed physical computation time. Host costs are
measured separately. A historical variable-delay full lap establishes context,
while the constant-delay campaign needs its own matched samples.

One crossing, 40 s simulated ceiling. The retained gamma-2 and A1 runs place a lap
around 30–32 s. Compare 23.117573633 m (old nominal-only B's failing state, 2.477 m/s,
heading error −0.201 rad against its candidate) and its ±1 m neighborhood. Compare
one-lap metrics only on completed laps. For a stopped pair compare the common
recorded spatial prefix using its actual support, and report both dispositions.
No post-stop extrapolation. The current B is the error-corrected architecture.

## Prospective screening

All inherited strict physical domain, feasibility/admission, slack ≤ 1e-6 m, startup,
continuity, reserve and no-fallback hard checks apply. An actual rejected candidate
or loss of authority stops the case. A missed nominal release stays visible and is
a separate scheduling outcome. Record urgent releases and misses per event and per
simulated second. Startup is reported separately. Candidate and baseline must both
complete a lap for a passing non-inferiority screen. An incomplete comparison is
inconclusive even if the common valid part is favorable.

Against A at the same frequency, screen lap time with allowed increase
max(2% of A, 0.10 s), lateral and heading RMS with max(10% of A, 5 mm and 0.01 rad
respectively), longitudinal speed RMS with max(10%, 0.05 m/s), and per-second missed
renewals with at most 0.05/s added. Two percent identifies a practically meaningful
pace change for a synthetic 30 s lap. The RMS allowances follow the existing 10%
adoption framing and use floors well below continuity and track margins to avoid
unstable ratios near zero. The missed-event allowance is approximately one or two
events per full lap and does not excuse any rejection, safety limit, infeasible
plan or fallback. Report utilization, maxima, other channels, handoff jumps and
command clamping in full, regardless of screen outcome.

C-JIT has the same prospective hard checks relative to C, with additionally matched
source graph and native oracle parity before each backend is used. Compare all
release types, warm-start/iteration and admission outcomes, actual chronology, and
physical trajectories on a common progress grid. Treat RMS differences ≤5 mm for
lateral, ≤0.01 rad for heading, ≤0.05 m/s for longitudinal speed and ≤0.10 s lap time
as practically small only if hard outcomes agree. Classify any larger deviation or
distinct rejection as consequential. Subthreshold divergence can still require
investigation if concentrated near a tightened bound, a switching surface or an
urgent release. This is a software/behavior comparison on retained synthetic physics.

## Perturbation

Prefer 10 Hz if both A and C-JIT complete with all health gates and traverse the
historical failure section. Otherwise consider the matched healthy 5 Hz pair.
Use C only if JIT is unavailable before racing, not to replace a failed racing
result. Require both members to enter the ±0.10 m neighborhood of 23.118 m before
injection. Select the nearest nominal relative 5 ms off-codriver-grid event for
each architecture, so they encounter the same position with intact histories.
Justify measured injection location against nominal and report actual progress.
Inject a +0.025 m change in Frenet lateral displacement only. This moves across
about one third of the 0.08 m tracker margin and is below the 0.15 m handoff limit.
Require the perturbed point to stay strictly within track widths, nominal tire
utilization < 0.95 and at least 0.05 m of remaining width on the perturbed side.
Check the actual post-injection domain in the unchanged plant. Compare deviations
from each own nominal run at equal progress. Define recovery as |excess lateral
error| ≤0.010 m and |excess heading error| ≤0.02 rad for 0.30 s, within 2.0 s of
injection, with continuous authority and no new violation. Keep short/unavailable
recovery windows censored. No extra lap for return analysis.

## Resources

Maximum 10 one-use simulation attempts, 900 s each, 5,400 s aggregate, 300 s per
native compile via the reviewed wrapper. Start above 4 GiB free, continuously
monitor 1 GiB free and 1 GiB total new output plus temporaries. Use one fresh
native SINGLE subprocess per case. The reviewed compiled backend lives in its
constructor process and currently has no qualified cross-process reload, so each
necessary C-JIT process builds once and validates its oracles outside recurring
timing. Do not repeat a compiler failure under another identity. Bound each
dispatch by remaining time and retain 480 s for readback, analysis, review and
export. Priority order follows Primary. Historical two-lap A1 runs used about
1602 s for six attempts and shared replay/readback. One lap with no offline
paired forecasting is conservatively budgeted at 150–300 s per regular run
plus at most 300 s per necessary compilation. At about 0.04–0.08 s of solution
generation per renewal, ~320 regular calls per 10 Hz lap account for 13–26 s of
that projection. Compact single-copy journal output is conservatively sized at
20–60 MiB per case, plus native artifacts and 100 MiB for analysis and packaging.
Record actual usage. Keep original checkpoints and backend records, including
partial evidence. No raw-history duplicate in the delivered archive.

## Analysis and applicability

Reuse CT-1 branch `d284c41` methodology with V2 and the actual clipped authority.
Reconstruct the same lateral TVLQR gain grid, curvature, four-dimensional
[e_y,e_psi,vy,r] subsystem, steering input and terminal DARE. Longitudinal feedback
is the actual independent proportional law. Progress has no direct feedback.
Validate on source-bound original nominal samples. Use CT-1 full scales
[0.5 m/s, 0.5 m/s, 1 rad/s, 0.1 rad, 0.75 m, 0.1 m] and the associated lateral
subscales. The common energy is the squared norm of full normalized error.
Compare Riccati energy across handoffs at the same physical state, separating the
old weighting applied to the new error and the change in weighting itself. Use
active suffix times mapped back to original packet gain indices. Between renewals
use actual observed error, which includes nonlinear motion, rate limits and lag.
Ideal local analysis uses the model's frozen-curvature 10 ms RK4 map with two
substeps. Report lateral Riccati/controllability and full block feedback separately.
Finite products are formed on individual original packet spans. Only interpret
products on the corresponding active intervals. Cross-check AD against independent
central differences at strictly qualified interior anchors and retain censored
stencils. The single lap per run cannot establish a return map.

Use [Boyd's finite-horizon LQR notes](https://ee363.stanford.edu/archive/lectures/dlqr.pdf)
for the backward recursion and [Tedrake's trajectory LQR notes](https://underactuated.csail.mit.edu/lqr.html)
for local tracking interpretation. A decrease in empirical quadratic energy or
contraction of an idealized transition product is not a full closed-loop stability
certificate.
