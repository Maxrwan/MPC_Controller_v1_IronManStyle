# Committed steering preview under stress

**Recommendation** — characterize this candidate alongside primary A-JIT, pending Primary acceptance.
The two admissible screens passed. The invalid case correctly terminated. The evidence covers
synthetic G2G10 and one disturbance direction. It establishes neither robustness to missed
deadlines nor target timing.

## Exact governor

At tracker time $t$, let $h=0.010$ s, $a=t+0.005$ s, $s=h(1~\mathrm{rad/s})=0.010$ rad
and $p$ be the steering already applied. The [implementation](../../../../experiments/a1_closure/tracking_recovery.py)
starts with

$$I_0=[-0.4,0.4]\cap[p-s,p+s],\qquad d=\bar\delta-Ke,\qquad
e=(e_y,e_\psi,\tilde v_y,\tilde r)^T.$$

Errors are actual minus active nominal with wrapped heading. Ordinary limited steering is
$u_o=\Pi_{I_0}(d)$. Visit future committed zero-order holds in order. Include starts
$t+10^{-10}<b_j\le a+0.200$ strictly before the next committed stitch (same tolerance).
Cut the end $c_j$ at that stitch or the next knot, whichever comes first. For target $q_j$ use

$$m_j=(b_j+c_j)/2,\quad n_j=\max(0,\lfloor(m_j-a+10^{-10})/h\rfloor),\quad
B_j=[q_j-n_js,q_j+n_js].$$

Intersect $I_j=I_{j-1}\cap B_j$. On first empty intersection return the endpoint of
$I_{j-1}$ nearest $B_j$ immediately. Otherwise return $u=\Pi_{I_{last}}(d)$.
Earlier feasible targets retain priority. With no future knots the result is ordinary limiting.
The midpoint gives some time to slew during a hold. It does not require matching the step
at its start. Fractional stitches shorten holds and can leave zero whole moves. If the
midpoint already precedes application, zero moves means aim at the target now, with no
retroactive guarantee.

For each nonconflicting target separately, the chosen command permits a ramp of at most
$n_j$ further moves to that target under fixed timing and an unchanged schedule. Scalar
slew and in-range endpoints suffice by linear interpolation. Visiting **all** targets at
their designated ticks also requires $|q_{j+1}-q_j|\le s(n_{j+1}-n_j)$, sufficient
together with initial reachability in this scalar model. The implementation never checks
that pairwise condition. For example, two different targets on a single future tick
can both be individually reachable from zero. Even a feasible sequence need not be
followed by subsequent projections. Targets drop out after their start, new commitments
can truncate holds, and the active reference may switch during command delay.

Only completed, committed packets enter the timeline. A suffix can be known before it
has authority. Without a suffix the current packet's remaining knots still count. At
an event the runner applies a due command, processes completion and activation, then
samples when due. An intermediate release can refresh the tracker cache while a command
is pending. The next sample resets it from applied steering. Each projection saw no
pending input and used that applied value. Pending commands survive fractional handoffs.
The independent latch uses elapsed application time. This reasoning assumes the tested
5 ms delay below the tracker period. A missed preparation stops at its deadline, and
nonpositive active reserve blocks sampling. Near expiry the preview window can shrink.
Preview creates no trajectory authority or stopping maneuver.

## What the Riccati argument supports

The [actual TVLQR](../../../../src/apex/control/trajectory/tracker.py) takes the four lateral
rows and columns and steering column of the 10 ms, two-substep RK4 Jacobians. It seeds
the backward recursion with the last pair's discrete algebraic Riccati solution. For
$F=A-BK$, $P^+$ the next design matrix and $W=Q+K^TRK$, the design recursion gives
$P=W+F^TP^+F$. Thus the ideal synchronized linear step satisfies
$V^+-V=-e^TWe$ for $V=e^TPe$. This is finite-horizon decrease along that design sequence.

For the actual step write $e^+=Fe+w$ with
$w=B[(u_o-d)+(u-u_o)]+z$. Here $z$ includes latch discrepancy, the effect of holding
the previous input during the first half-step, longitudinal coupling, nonlinear remainder,
and nominal interpolation, curvature and gain-grid defects. This is a residual identity,
not an assumption that a delayed input acts for a full step. Relative to the same
next nominal frame,

$$\Delta V=-e^TWe+2e^TF^TP^+w+w^TP^+w.$$

A switch to matrix $P'$ and error $e^++j$ adds
$(e^++j)^TP'(e^++j)-e^{+T}P^+e^+$, with $j$ the change of reference coordinates.
Count a defect only once. Nominal state continuity makes the instantaneous reset tiny,
but changing gains and cost matrices can still increase storage. Fractional grid offsets
also prevent telescoping the ideal recursion over tracker samples.

Conditionally, if $mI\preceq P\preceq MI$, $W\succeq qI$ with positive constants and
$|w|\le\epsilon$ locally, the design norm contracts by at most
$\rho=\sqrt{1-q/M}$ plus $ \sqrt M\epsilon$ per step. If each change of frame
inflates this norm by at most $g$ plus bounded reset and switches are separated by
at least $N$ steps with $g\rho^N<1$, iterating gives a bounded geometric sum,
provided the resulting tube stays in the assumed domain. Grid errors must be included.
Only the preview increment has an immediate bound of .020 rad from the common interval.
Neither total residual bounds, switch contraction nor an invariant tube were established.
A nonzero intervention at zero error can even destroy exact nominal invariance.

For context see [Tedrake on trajectory LQR](https://underactuated.mit.edu/lqr.html)
and [Garone, Di Cairano and Kolmanovsky on constrained governors](https://merl.com/publications/docs/TR2016-102.pdf).
This actuator projection lacks a recursively invariant admissible set for the plant.

## Three prospective tests

1. **Irregular** repeated 155, 119, 175, 136, 171, 129, 163, 187 ms. This alternates
   around the historical 155 ms Pi C mean, extending both sides of the accepted
   136–167 ms sequence and crossing the historical 171.4 ms maximum. These are
   [scale references](../asap_s/REPORT.md) from different workloads. The schedule
   was checked for admissibility before dispatch. Observed commit margins were 2–84 ms,
   activation separations 101–193 ms and elapsed nominal knot intervals 1–93 ms.
   The screen reached 36.172 m in 8 s. Peak yaw and heading were close to the
   [accepted preview](../tracking_recovery/REPORT.md) (.395 rad/s and .080 rad).
   Peak lateral error increased from .065 to .076 m.
2. **Late** changed only release 28 at 4.064 s from 167 to 210 ms to withhold the
   suffix at the reversal. Packet 27 activated at 4.114 s. The final tracker samples
   at 4.230 and 4.240 s could use only its remaining holds while the baseline had
   packet 28 committed at 4.231 s for the latter sample. Applied steering agreed
   within 10⁻⁸ rad through termination. AC-ASAP-DEADLINE-01 stopped at 4.247 s
   before availability at 4.274 s. Packet 28 was discarded before commitment, packet
   27 retained .667 s. This is correct fault handling and a censored racing failure.
3. **Early** injected +.025 m lateral at 4.095 s (21.7895 m), off tracker tick before
   unwind. Positive lateral gain makes this correction more negative against the
   impending positive slew. The retained clearance and utilization checks passed.
   At 4.100 s feedback was −.129 vs baseline −.115 rad, yet ordinary slew already
   masked the difference. At 4.140 s projection changed −.344 to −.324 rad.
   Applied steering first differed from baseline at 4.235 s, 140 ms after injection.
   Both ordinary limiting and preview restricted response. A causal estimate of delay
   attributable solely to preview would require a separate counterfactual.
   Equal-progress peak excess yaw rate and heading were .189 rad/s and .0119 rad.
   Lateral and heading excess stayed within .010 m and .020 rad for .300 s beginning
   1.325 s after injection, inside the 2 s window. The 8 s screen reached 36.096 m.
   The prior .800 s recovery used a different injection point.

| Observed metric | Irregular | Late prefix | Early |
|---|---:|---:|---:|
| Tracker samples / activations | 800 / 51 | 425 / 27 | 800 / 52 |
| Peak absolute active yaw rate error (rad/s) | .392 | .295 | .396 |
| Peak absolute heading error (rad) | .078 | .053 | .084 |
| Peak absolute lateral / forward speed errors (m / m/s) | .076 / .072 | .064 / .057 | .087 / .069 |
| Peak front / rear utilization | .860 / .852 | .848 / .843 | .848 / .843 |
| Minimum sampled authority (s) | .611 | .615 | .615 |
| Ordinary slew / amplitude clips | 144 / 10 | 59 / 2 | 136 / 3 |
| Changed commands / longest consecutive duration (ms) | 53 / 160 | 14 / 90 | 43 / 140 |
| Empty intersections, strict / gap above 10⁻⁹ rad | 30 / 6 | 11 / 1 | 28 / 3 |
| Median optimizer / complete preparation (ms) | 11.20 / 35.89 | 12.47 / 37.00 | 11.02 / 35.65 |
| Median tracker including instrumentation (ms) | 1.679 | 1.665 | 1.672 |
| Projection median / p95 (µs) | 6.12 / 10.04 | 6.21 / 9.82 | 6.13 / 9.62 |

Maximum steering intervention was .020 rad in each case. Largest interval gaps were
.040, .00434 and .030 rad. Strict tests include touching endpoints separated by roundoff.
The descriptive gap threshold changes no decision. Maximum stitch difference was below
8 × 10⁻¹⁵ in canonical SI components. No additional application clamp exceeded 10⁻⁸ rad.

Projection timing covers the original function between clock reads, excluding the history
assertion and logging. It estimates incremental computation, excluding wrapper overhead.
Preparation excludes evidence writes. The imposed schedule is independent of Mac wall
time. **Two accepted nominal tracker calls exceeded the simulated 5 ms delay** (maximum
6.515 ms). This unresolved timing risk warrants comparative measurement before adoption.

## Independent review and Verification

**VERIFIED_AWAITING_ACCEPTANCE** at `3f662783f78b4c9fc5b6ca648700f680b564519d`.
Independent Engineering Review passed. The accepted controller and sealed Mac A-JIT
artifact were unchanged. All 467 bindings and both protected tags matched. Of 73 focused
checks, 71 passed initially and the two sandbox-blocked process monitors passed with
local child inspection enabled. No compilation, lap repeat, Pi work or default change.

[Archive](screens.tar.gz) and [manifest](manifest.json) retain all five receipts.
Two instrumentation partials at `b393977` ended at .280 and .150 s on an erroneous
pre-refresh cache assertion. Both are charged. Only the check location and accounting
changed for completion of the same scenarios. Total 112.222 of 180 worker seconds,
cumulative 2517.924 of 3000. No unresolved controller defect was observed.

[Readback](audit.py) takes extracted stress_complete and the accepted recovery lap
directory. It reproduced 2,025 commands from committed packets and checked 137
request/admission pairs, plus seven admissions retained in the partial summaries.
Each intervals.json row records time, latest committed ID, active ID, targets
(start, end, steering, lower, upper), final bounds, signed intersection gap,
strict conflict and preview minus ordinary request. Rows include later targets
for diagnosis even when the implementation returns early. Recovery is evaluated
separately from screen completion. All 59 archived file digests were verified.
