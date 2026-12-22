# Levine RK4×8 compatibility smoke protocol

Primary authorized this distinct SDK candidate from
`606f21ef2f561c49e4414dc9121c56eac9b60b20`. The frozen wheel, primary RK4×4
configuration and original Levine archive are preserved. The Plan 5 diagnosis
does not identify a unique historical optimizer cause or reconstruct the lost
exact seed. [Plan 5 diagnosis](PLAN5_DIAGNOSIS.md)

## Prospective numerical screen

The five-second synthetic test starts at the existing projected Levine rolling
pose near 8 m with zero native hold. Its qualification neighborhood requires
centreline progress 7.9–17.0 m, body forward speed 0.65–1.50 m/s and Frenet
denominator at least 0.50. The domain covers the startup pose, the approximate
5 m travel at the supplied 1 m/s reference, and the 0.8 s nominal horizon plus
margin. The prior proxy's minimum admitted stage speed was approximately
0.78 m/s. The lower qualification speed provides room below that observation
while staying above the 0.5 m/s straight-state amplification case.

At each qualification sample use the exact six-state continuous Jacobian with
its local curvature and held input. Require $|R(0.0125\lambda)|<1$ for every
mode with $\operatorname{Re}\lambda\le-20\,\mathrm{s}^{-1}$, where $R$
is the classical RK4 stability polynomial. This screens local fast dissipative
modes. It does not prove stability of the nonlinear time-varying system.
The plant samples include initialization, held-input changes and every
integration boundary. Nominal qualification includes all 256 RK evaluation
states, the terminal node and the dense points used by the 10 ms TVLQR.
The admitted anchor is among those screened points. Check the geometric
reference preflight at 183 progress values and five speeds spanning both
bounds, using the native feedforward and this identical coupled test.

Out-of-neighborhood results inhibit the qualification. The plant/runner checks
and nominal post-solve screen are separate from optimizer bounds and Control
authority. The original 0.5–6.0 m/s optimizer domain remains in the graph.
The unchanged 5 ms startup prediction and 10 ms TVLQR RK4×2 design remain
separate from the new 12.5 ms nominal integration and interpolation ceiling.
Clearance is signed sampled CG distance. Grip is the modeled maximum combined
axle utilization. The run makes no swept-footprint or physical claim.

## Admission and expenditure

The 88/123/642 graph uses the same objective, variable bounds, common
constraint bounds and warm-start transfer. The 128 extra RK stage evaluations
reuse the original forward-speed and Frenet domain constraints. Preflight and
source review must pass before the smoke. One attempt is authorized, with the
existing 12× host pacing and unchanged logical release, visibility, selection
and handoff policy. Run the packaged example for exactly 5.000 logical seconds
if it fits the wall budget.

The previous worker spent about 12.7 s through containment. Reserve 22 s in
the 120 s original aggregate cap to include its bounded cleanup and timer
uncertainty. The new five-second attempt has a 75 s outer process-group
watchdog, including worker creation and cleanup, and keeps the example's
65 s inner watchdog. The former diagnostic single-NLP budget was separate.
Time the attempt and retain any failure. No second attempt or recovery solve.

Require a full five seconds, successful consecutive renewals once active,
identical-time scheduled stitches and successful acknowledged native
applications, original steering/force/slew limits, positive sampled clearance,
grip utilization no greater than 1 within numerical roundoff, and the
qualification neighborhood. A result released at close may drain off-owner
without acquiring authority. Record its status separately from the committed
sequence. Record tracking errors without inferring an additional tracking
performance threshold from this single qualification. Retain exact requests,
bounds, seeds and parameters, effective IPOPT options, raw results and
statistics, frozen admission and dense gains. Reconcile the trace offline
before claiming a pass or publishing the archive.

The run is a source-exact independent NumPy V2 fixture and actual packaged
AF_UNIX worker. Live Gym/ROS, commanding Localization, obstacle avoidance,
the full speed domain and real-time timing are outside this gate.
