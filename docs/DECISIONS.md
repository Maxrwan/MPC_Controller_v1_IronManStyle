# Architectural decisions

## Levine SDK exploratory numerical diagnostics

The isolated Levine RK4×8 fixture records sampled local stability,
conditioning and refinement warnings without using them as rejection rules.
The former supplementary 0.65 m/s floor is removed from this fixture. Original
optimizer admission, the 0.5–6 m/s domain, interpolation validity, physical
constraints and native execution authority remain hard. The observed
five-second synthetic result leaves formal numerical qualification open.
Frozen M1 and the primary configuration retain RK4×4. See the
[exploratory delivery report](m1_simulation_sdk/LEVINE_EXPLORATORY_RESULT.md).

## Experimental ASAP steering preview

Keep the S2 numerical increment bounds and original TVLQR. Use only committed
future steering holds to limit the present tracker request under discrete slew,
amplitude and command delay. This leaves the unrestricted native optimizer intact.
The [matched screens](computation/architecture_closure/tracking_recovery/REPORT.md)
support evaluating this approach alongside A-JIT. New commitments can change the
forecast. Physical latch checks, scientific gates and operational defaults remain in force.

## ASAP-S request-time steering bounds

The experimental ASAP-S comparison applies steering increments as numerical
bound overrides on the existing unrestricted graph for both IPOPT and
independent admission. All overrides expire when preparation finishes.
The causal scheduler and committed left-limit provenance are shared across
the control and both variants. The matched screens stopped at the existing
physical handoff limits. A-JIT remains the primary reference, and ASAP-S
has no target campaign disposition pending Engineering Review.
[ASAP-S WORK report](computation/architecture_closure/asap_s/REPORT.md)

## A1-JIT optional native benchmark

The recovery uses the same IPOPT problem with CasADi JIT oracle evaluation.
The optional Pi worker follows the accepted A/B/C run. It binds its native
build and timing allowance separately, checks the G2G10 oracles, and reuses
one compiled backend for timing. The existing V1/V2 comparison remains in
the accepted benchmark. See the [A1-JIT recovery report](computation/a1_ext/jit_recovery/REPORT.md).

## A1 final target benchmark — preserve algorithms and isolate optional compilation

Keep one experimental A1 launcher for A/B/C component and joint measurements,
including separate profiles and full-gain/clipping costs. Reuse one backend per
operating point/configuration while restoring each retained warm seed outside
the measured call; identify the actual first backend invocation once. Bind target
source, configurations, counts, dependency versions and resource disposition.
Preserve frozen mathematics and all operational defaults. Optional C-JIT adds
only supported compiled evaluation options to the unchanged IPOPT NLP and uses
a bounded compiler adapter; the single compile hit its prospective watchdog,
so C-JIT is unavailable and excluded without delaying A/B/C. No original RK4
predictor optimization, Fatrop reformulation or full ASAP-MPC implementation.
See [final target instructions](computation/a1_ext/final_readiness/PI_EXECUTION.md).

## 2026-12-10 — Experimental inter-trajectory continuity on prediction-free C

A1-EXT wraps an independently constructed accepted NLP, appending causal old-plan
parameters and localized state/input soft costs only. E/F/G are settings of the
same implementation; disabling both returns the original C problem object.
The existing88 decisions,386 V2 constraint rows, dynamics, objective weights,
limits and solver options remain intact. Measured initialization, full TVLQR
gain construction, progress clipping and original packet authority continue.
Release-known time alignment and eventual progress alignment are distinct and
measured. A shared real pipeline supplies local screening and future complete
Pi computation timing; evidence serialization clocks are separated explicitly.
The accepted historical Pi source seal stays immutable, with an EXT gate for the
one authorized recorder delta. No adoption or full ASAP-MPC implementation.
See [A1-EXT](computation/a1_ext/README.md).

Tasks 001–006; accepted unless explicitly marked provisional.

## ADR-001 — Python simulation-first architecture

Keep early development accessible on macOS without hardware middleware.

## ADR-002 — Generic configurable 1/10-scale race car

Represent unknown physical parameters explicitly; require measurements before simulation.

## ADR-003 — SI units exclusively

Avoid conversion ambiguity at subsystem boundaries.

## ADR-004 — Canonical state ordering fixed

Use named indices for [vx, vy, r, e_psi, s_abs, e_y].

## ADR-005 — Continuous unwrapped progress s_abs

Wrap only geometry queries; preserve multi-lap state.

## ADR-006 — Acceleration command rather than drivetrain torque in v0

Control ordering is [delta, a_cmd]; drivetrain modeling is deferred.

## ADR-007 — Plant and prediction models separated

Allow independently injected equations, parameters and discretizations.

## ADR-008 — CasADi + IPOPT used initially behind solver abstraction

Intended backend only; no solver implementation yet. Preserve alternative solvers.

## ADR-009 — Quasi-static longitudinal load transfer planned for first dynamic model

Start with front/rear axle loading; improved lateral and four-wheel effects are later.

## ADR-010 — No ROS initially

The first platform is a standalone Python simulation.

## ADR-011 — uv used for Python dependency/environment management

Use pyproject.toml and a reproducible lockfile.

## ADR-012 — Closed-track simulation continues across lap boundaries

Lap events never imply termination or truncation.

## ADR-013 — System identification is a first-class project subsystem

Keep learning model updates independent of controllers and trajectory storage.

## ADR-014 — Energy management precedes opponent/defensive racing

Follow the agreed roadmap ordering.

## ADR-015 — Defensive strategy is architecturally separated from low-level vehicle dynamics

Tactics modify planning inputs and controller constraints/objectives.

## ADR-016 — Bootstrap representation and tooling choices

Python 3.12 development pin; NumPy float64 one-dimensional validated vectors; PyYAML safe loading; pytest and Ruff. Protocol context/problem payloads remain deliberately minimal.

## ADR-017 — Conservative configuration readiness validation

Require all numeric template fields before simulation; positive finite values except nonnegative CG height; positive braking-limit magnitude; wheelbase consistency. Axle cornering-stiffness interpretation is provisional and needs confirmation.

## ADR-018 — Periodic cubic centerline interpolation

Task 002 uses SciPy CubicSpline with periodic boundary conditions and raw cumulative
waypoint chord parameter q. Enforce C2 closure and guard degenerate tangent magnitudes.
At least four distinct ordered planar waypoints are required; one repeated endpoint is removed.

## ADR-019 — Numerically arc-length-consistent public progress (choice A)

Integrate spline speed by segment and invert with bounded Brent root finding. Public
length/progress measure numerical arc length, while chord_length is diagnostic only.
This avoids passing chord-parameter distortions into future controller equations.
Quadrature uses 1e-11 absolute/relative tolerances; inversion uses 1e-12/1e-13.

## ADR-020 — Continuity through nearest lap equivalence

Wrapped projection and unwrapped race progress remain separate. Given a previous/expected
s_abs hint, choose the nearest nonnegative lap equivalent; forward wins half-lap ties.
Changes must be below half a lap. Do not enforce monotonicity or infer missing laps.
Recognize represented exact multiples without epsilon-snapping adjacent measurements.

## ADR-021 — Simple planar closed tracks initially

Assume non-self-intersecting centerlines, race-ordered waypoints and first-waypoint origin.
Reverse motion and branch-aware projection are deferred. No full topological validator is
claimed; periodic spline overshoot and offset boundary validity need human review.

## ADR-022 — Independent explicit constant half-widths

Left and right widths are positive SI values supplied by callers, with progress-dependent
query methods for future variation. No physical track widths are invented.

## ADR-023 — Bounded polynomial projection candidates

Rather than sampling a coarse nearest point, solve the distance-stationarity polynomial
on every normalized cubic segment, include endpoints, and select minimum distance.
This removes a coarse-grid resolution assumption at O(segment count) cost. It is not a
real-time performance claim. A previous-progress hint resolves lap number, not branch ambiguity.

## ADR-024 — Canonical angle and immutable coordinate records

Use one wrap_angle utility with (-pi,pi], frozen GlobalPose and FrenetProjection records,
and an expanded immutable TrackSample. The Track protocol accepts arbitrary geometric
progress and exposes explicit widths and point projection. Canonical vehicle state is unchanged.

## ADR-025 — CG-based kinematic bicycle

Task 003 uses the center of gravity as vehicle reference; L=lf+lr. Require only wheelbase/lf/lr through model-specific validation; preserve strict full-vehicle validation.

## ADR-026 — Body-longitudinal vx at the CG

vx is not total speed. vy=vx*tan(beta) and total speed=hypot(vx,vy); do not substitute the latter for vx in the requested equations.

## ADR-027 — Algebraic kinematic vy and r

Integrate only [vx,e_psi,s_abs,e_y]. Reconstruct vy and r at each stage and output; ignore incoming finite vy/r in this model. No fake lateral/yaw acceleration equations.

## ADR-028 — Ideal a_cmd equals dvx/dt

Task 003 directly commands body-longitudinal acceleration; no drivetrain or braking force physics is introduced.

## ADR-029 — Configurable fixed-step RK4

Default dt=0.01 s in one named constant, configurable on construction or each step. Classical RK4 integrates the reduced state; use the exact linear vx result to remove endpoint roundoff.

## ADR-030 — Zero-order-held control

Hold delta and a_cmd throughout each step; recompute stage algebraic quantities from stage vx. Time-script changes take effect at step boundaries.

## ADR-031 — Ideal instantaneous steering

No steering actuator state/rate constraints. Steering changes can instantly change vy/r. Enforce any configured angle bound without clipping; require the principal tangent branch and guard abs(cos(delta))<=1e-8 as a mathematical domain restriction.

## ADR-032 — Forward-only stopping event

Reject materially negative vx. Under braking, integrate only until exact t_stop, then hold at zero for the rest of the step. Numerical speed-boundary tolerance is 1e-10 m/s. Physical command bounds are rejected, never silently clipped.

## ADR-033 — Explicit Frenet validity errors

Require 1-kappa*e_y>1e-3 at input, evaluated RK4 stages and final state. Reject negative denominators as outside the chosen regular branch; never clip. This is not race termination or a dense event guarantee.

## ADR-034 — Track injection preserves model protocol

Supply Track to KinematicBicycle constructor, keeping DynamicsModel.step(state,control,dt) unchanged. Diagnostics are a separate frozen record; the demo driver logs directly to CSV without a new framework.

## ADR-035 — Dynamic CG body equations

Task 004 integrates all six canonical channels using the prescribed force/moment balances. No steering-frame force rotation terms are silently added.

## ADR-036 — Axle-aggregate linear cornering stiffness

Cf/Cr are axle aggregate N/rad. Preserve existing front_cornering_stiffness/rear_cornering_stiffness keys, without per-wheel conversion.

## ADR-037 — Exact atan2 slip definitions

Use alpha_f=delta-atan2(vy+lf*r,vx) and alpha_r=-atan2(vy-lr*r,vx). Positive slip generates leftward lateral force; no small-angle slip approximation.

## ADR-038 — Dynamic Fx=m*a_cmd semantics

Dynamic a_cmd=dvx/dt-r*vy. This differs explicitly from Task 003 and drives quasi-static transfer directly; no drivetrain/force-allocation model is introduced.

## ADR-039 — Explicit dynamic low-speed validity

Default v_dynamic_min=0.5 m/s is configurable. Values materially below it raise LowSpeedValidityError; a 1e-10 m/s tolerance accepts roundoff without changing vx. No epsilon regularization or automatic switch.

## ADR-040 — Quasi-static longitudinal load transfer

Use the specified front/rear loads with a_cmd, CG height and shared configurable default g=9.81. Reject actual/static loads <=1e-9 N rather than clamp or simulate axle lift.

## ADR-041 — Provisional load-scaled stiffness

C_eff=C*Fz/Fz0 is an educational first-order approximation only, not a complete tire load-sensitivity law.

## ADR-042 — Friction coefficient diagnostic only

mu is optional metadata. When supplied, report lateral abs(Fy)/(mu*Fz); absent mu yields None. This ratio excludes longitudinal force and does not alter forces.

## ADR-043 — No tire-force saturation

Task 004 intentionally has no friction-circle, combined-slip or nonlinear saturation. Large-slip finite outputs do not establish physical validity.

## ADR-044 — Dynamic RK4 default 0.005 s

Use independent pure RK4 integration with held input and freshly evaluated state-dependent components at every stage plus final validation. Keep kinematic dt=0.01 unchanged.

## ADR-045 — Replaceable tire/load components and shared geometry guard

Use minimal evaluate protocols and immutable axle results. Extract the existing Frenet denominator rule into a shared helper without changing kinematic behavior. Expose NumPy derivative independently of stepping.

## ADR-046 — Centerline baseline

Task 005 tracks e_y_ref=0 to establish a benchmark, without racing-line optimization.

## ADR-047 — Perfect state feedback

Use estimated_state=true_state; no estimator/noise claims or algorithms.

## ADR-048 — Requested lateral error ordering

Use [e_y,e_psi,vy-vy_ref,r-r_ref]. Preserve raw e_psi; document the homogeneous design's
neglected affine vy_ref and expected steady bias rather than silently shift heading state.

## ADR-049 — Nominal steady linear cornering references

Solve static-stiffness lateral-force/moment balance at current vx and local curvature.
No nonlinear equilibrium solve; references remain approximate on the nonlinear plant.

## ADR-050 — Dynamic curvature feedforward

Use L*kappa+m*vx²*kappa/L*(lr/Cf-lf/Cr); log atan(L*kappa) as comparison only.

## ADR-051 — Cached speed-scheduled discrete LQR

Exact ZOH and DARE at construction; linear gain interpolation online, with only the
scheduling variable clamped outside the grid and explicit clamp diagnostics.

## ADR-052 — Synthetic schedule nodes 1/2/3 m/s

Validate these development speeds; they are not physical APEX operating limits.

## ADR-053 — Controller 100 Hz, plant 200 Hz

Hold commands for two RK4 plant steps. Do not modify model default rates globally.

## ADR-054 — Bryson initial cost

Q=diag(100,100,4,1), R=25 from supplied SI design scales. No weight tuning/optimization.

## ADR-055 — Independent longitudinal PI with anti-windup

Kp=1, Ki=.5 synthetic; conditional integration, configured [-braking,+acceleration]
saturation and explicit reset. No hidden cancellation of dynamic r*vy coupling.

## ADR-056 — Nonlinear Task 004 validation plant

Preserve existing dynamic physics while the controller uses a small-slip design model.

## ADR-057 — Generic runner and explicit failure accounting

Integer rate ratios, optional reset/diagnostic callbacks, continuous s_abs, duration cap
and optional travelled-lap target. Sample CG boundary violations without implicit stop;
model failures retain last valid sample and explicit failure type/message.

## ADR-058 — Transparent command limiting and metric windows

Clip steering/acceleration in the controller; plant raw-input validation remains strict.
Enforce steering rate only if configured; otherwise report diagnostic differences from
previous command (initially zero). Report full-run metrics alongside fixed t>=5 s metrics.

## ADR-059 — Nonlinear tracking MPC

Task 006 uses nonlinear tracking MPC; racing and progress optimization remain Task 007.

## ADR-060 — Independent CasADi prediction

Transcribe approved Task 004 equations independently and gate closed-loop work on NumPy parity. Never use symbolic prediction as the validation plant.

## ADR-061 — Direct multiple shooting

Use canonical state/input nodes with explicit initial-state and RK4 shooting equalities.

## ADR-062 — Nominal MPC release at 20 Hz

Fixed 50 ms release clock, independent of solver completion and plant integration.

## ADR-063 — Twenty-step horizon

One-second horizon with twenty independent control actions; no control blocking.

## ADR-064 — Five symbolic RK4 substeps

Each prediction interval uses five 10 ms RK4 steps; physical plant retains at most 5 ms integration steps.

## ADR-065 — Centerline tracking reference

Use ey_ref=0 and epsi_ref=0 exactly; reuse steady body cornering references without inventing a heading correction.

## ADR-066 — No progress objective

s_abs selects geometry but receives neither tracking penalty nor direct reward in Task 006.

## ADR-067 — Reuse Task 005 cornering utilities

Generate nominal vy/r/feedforward from speed-reference preview; curvature is frozen per shooting interval.

## ADR-068 — Hard configured actuator limits

Use synthetic steering ±.4 rad and acceleration [-3,+2] m/s²; validate returned commands.

## ADR-069 — Synthetic steering rate

Constrain increments to ±.05 rad at nominal 50 ms, including actual previous steering. The 1 rad/s development value requires physical measurement later.

## ADR-070 — Explicit soft track constraints

Independent nonnegative left/right slacks at every node, linear/quadratic penalties 10000/100000. Flag every nonzero slack; physical boundary monitoring stays separate.

## ADR-071 — IPOPT through solver abstraction

Backend calls/options/timer belong to the adapter. SolverResult carries statistics; controller independently rejects invalid output.

## ADR-072 — Shifted primal warm starts

Shift successful X/U/slack trajectories one stage and replace sampled X0; clear after failure. No dual warm-start claim.

## ADR-073 — Application-time baseline fallback

On failed solve, assess the current application state and baseline domain, then use rate-limited baseline or terminate cleanly. No hidden emergency law.

## ADR-074 — Three distinct clocks

Separate physical time, fixed release schedule and monotonic solver wall duration; also log total controller computation separately.

## ADR-075 — Plant advances during computation

Replay the full solve latency with unchanged prior input before making the new result available; split plant steps at exact events.

## ADR-076 — Skipped fixed deadlines

No overlapping solves. Releases while busy, including exact completion ties, are missed; next solve starts at the strictly subsequent nominal release.

## ADR-077 — Normalized staleness

Log all raw state differences and the specified five-channel normalized index excluding progress. It is dimensionless, not distance.

## ADR-078 — Zero measured and injected modes

Zero for algorithm comparison, measured for host-dependent timing, deterministic injection for reproducible latency degradation.

## ADR-079 — Mandatory future latency tests

Future computational controllers must retain plant-motion, command-hold, staleness, deadline and deterministic-latency tests; wall timing is not an exact CI threshold.

## ADR-080 — Prediction-domain and metric policy

Hard speed/denominator guards at all RK4 evaluation states and shooting nodes, positive loads per input. Use physical-time-weighted metrics for all controller comparisons.

## ADR-081 — Preserve linear reference

LinearAxleTire semantics and legacy constructor defaults remain unchanged; racing composition explicitly selects grip.

## ADR-082 — Smooth combined-force envelope

Add SmoothCombinedGripTire as an engineering approximation, not a named fitted tire model.

## ADR-083 — Friction capacity

Use configured positive mu times current axle normal load; never fabricate missing mu.

## ADR-084 — Idealized axle allocation

Use replaceable normal-load proportional longitudinal allocation in synthetic racing configuration; this is no physical AWD claim.

## ADR-085 — Smooth tanh saturation

Fy=capacity*tanh(C_eff*alpha/capacity); retain provisional load-scaled stiffness and exact small-slip slope.

## ADR-086 — No hard lateral clipping

The primary force law remains differentiable; no clip corners or hidden sqrt max regularization.

## ADR-087 — Longitudinal demand rejection

Reserve dimensionless1e-6 of longitudinal capacity; reject excessive requests. Matching NLP constraints and acceleration bounds protect trial-domain evaluations.

## ADR-088 — Combined utilization diagnostics

Expose longitudinal/lateral forces, limits, remaining capacities, utilization, slips, loads and stiffness; keep lateral-only legacy fields.

## ADR-089 — Independent matched prediction

Transcribe grip physics independently in CasADi and gate use on derivative/force/utilization/RK4 parity.

## ADR-090 — No fitted tire model yet

Pacejka/Fiala/Dugoff fitting, wheel slip/speed dynamics and measured identification remain unimplemented.

## ADR-091 — No lateral transfer or force rotation change

Preserve current axle longitudinal transfer and body balances; steering-frame rotation remains a documented limitation.

## ADR-092 — Preserve computational baseline

No cost tuning or solver optimization. Save grip results separately and profile construction, solve/evaluation statistics and sparsity for Task006.2.


## ADR-093 — Stage tuning before architectural change

Task006.2 screens the unchanged synchronous grip NMPC in stages A–G. Preserve physics,
independent models, direct multiple shooting, IPOPT and held-input latency semantics.
Asynchronous planning and alternative codrivers remain future tasks.

## ADR-094 — Pareto selection without weighted score

Use nondominance on solve p95 and lateral/heading/speed RMS after explicit quality,
feasibility and prediction-accuracy gates. Keep rejected data. Select role-specific
A/B/C/D candidates; no claim of a global optimum or guaranteed real-time execution.

## ADR-095 — Horizon screening

At20Hz with5RK4 substeps compare N8,10,12,15,20,25 on one complete oval lap;
confirm finalists on two laps, circle and disturbance rather than expanding every setting.

## ADR-096 — Independent prediction-fidelity gate

Compare1/2/3/5RK4 substeps with high-accuracy integration of the independent NumPy
plant over seeded frozen-curvature intervals. Equal-step parity alone does not establish
integration accuracy. Retain inaccurate cheap settings as rejected observations.

## ADR-097 — Frequency and exact event clocks

Compare10/15/20/25Hz with one-second coverage. Keep the literal selected substep count;
if it fails accuracy at a larger interval, separately test the least refined passing count.
Permit fractional release/plant ratios only on the event runner; keep plant steps<=5ms.

## ADR-098 — Grouped sensitivity and terminal separation

Screen lateral/heading,vy/r,speed,R,W one factor at a time with at most one promising
combination. Scale the complete terminal term separately at0/.5/1/2. Preserve stage-sum
semantics and the existing terminal schedule; report frequency-dependent cost coupling.

## ADR-099 — Explicit nested timing decomposition

Time preview, reference/geometry subparts, warm preparation, parameter packing, backend,
adapter, validation/postprocessing and total compute. Keep solver-call physical latency
for Task006 comparability and disclose its end-to-end optimism. No symbolic rebuild was
found in the control loop. Serialized local timings do not establish Pi feasibility.

## ADR-100 — Evidence-led synchronous handoff

Candidate C is chosen after measured-latency confirmation, with explicit quality and
missed-release gates; if no candidate qualifies, state that limitation. Export exact
configuration, trajectory timing/reserve and baseline workload data for Task006.3.
Do not implement asynchronous buffers or Task006.4 linear MPC in this study.

The completed study selects `ipopt_warm_flag_d5e0d799d8`: 10 Hz, N=4, four RK4 substeps,
lateral/heading scale2, other scales1, current terminal term, exact Hessian and the ordinary
warm-start flag. Two-lap measured oval RMS lateral error was4.147mm with15.848ms solver
p95,19.898ms total p95 and no missed releases. Preserve the20Hz,N20 reference separately.
This is a synthetic host-specific starting point, not a real-time or safety guarantee.

## ADR-101 — Retain a verified single-thread baseline

Task006.2.2 retains deterministic native single-thread execution for debugging, comparisons
and tests. The Mac Accelerate SINGLE mode is set before numerical imports and read back.
Fresh-process repeated C solutions match bitwise. This is a benchmark control, not a change
to controller equations or an unconditional cross-platform backend API.

## ADR-102 — Configure the detected numerical backend explicitly

Inspect active BLAS/LAPACK, IPOPT and its linear solver before choosing thread controls.
The installed stack uses Accelerate; record native mode and requested ceilings separately
from measured active cores. Do not claim that OMP/OPENBLAS variables activate parallelism.
Do not add an OpenMP/solver thread knob without evidence the active build supports it.

## ADR-103 — Isolate timing conditions in fresh serial subprocesses

Apply startup environment controls before native initialization. Each benchmark condition
uses a fresh worker and one serially invoked optimizer. Warm up, use deterministic frozen
inputs, randomize condition order, repeat and retain raw data. Never overlap latency
benchmarks with one another or tests. Cache settings must match and failed runs remain
visible. psutil/threadpoolctl are development-only observation dependencies.

## ADR-104 — Distinguish intra-solve latency from task concurrency

Independent simultaneous solves are throughput experiments, not evidence of reduced
latency for one optimization. No manual optimizer worker pool, mapped-stage redesign,
asynchronous planner or codriver is adopted in Task006.2.2. Later task-level concurrency
must measure contention and latency semantics explicitly.

## ADR-105 — Recommend one native thread for current development evidence

Across 24 conditions / 2,880 solves, C/D do not meet the predeclared 10% p95 improvement
gate at higher ceilings. Measured effective core use remains approximately one.
T1, Tbest-latency, Tbest-efficiency and Trecommended are all one. Keep C frozen at 10 Hz,
N=4 with four RK4 substeps and the selected Task006.2 costs/solver policy. Retain the
4-ceiling closed-loop missed release and total-compute spikes as evidence, not discarded
outliers. This decision can be revisited only with a verified different execution path.

## ADR-106 — No unsupported target CPU or deadline claims

Export workload dimensions, sparsity, callback counts, CPU/core-time, memory and deadlines
for Pi benchmarking. Mac measurements establish neither Pi utilization percentages nor
transferred thread scaling. Any relative-performance sensitivity relation is analytical.
Measure target libraries, thermals, sustained timing tails and joint subsystem contention.
Desktop p95 margin is not a hard-real-time guarantee; solver-only simulated latency also
does not certify total-compute deadline compliance.

## ADR-107 — NMPC owns trajectories, not runtime actuator commands

Task006.3 wraps the existing constrained optimizer as a nominal trajectory planner.
The buffer owns accepted immutable packets, the codriver owns local feedback and the
independent NumPy plant owns actual state. Synchronous control remains a comparison path.

## ADR-108 — Preserve Candidate C at 10 Hz

Keep N4,0.4 s horizon,four RK4 substeps, selected Q/R/W and terminal cost, exact Hessian
and shifted-primal/IPOPT warm-start policy. No timing-motivated retuning. The explicit
tracker margin in ADR119 is the sole requested planner-bound change.

## ADR-109 — Retain one native planner thread

Apply and verify Accelerate SINGLE mode before numerical imports in isolated experiment
workers. Task006.2.2 found no useful intra-solve scaling. Do not call one optimizer concurrently.

## ADR-110 — Begin with a 100 Hz codriver

Use a fixed10 ms release grid, independent of the100 ms planner grid. Count missed planner
and codriver releases separately. Measure the full update and kernel costs plus modeled physical application
latency; ordinary planner overruns must not skip otherwise available codriver events.

## ADR-111 — Use nominal feedforward plus trajectory-aware TVLQR

Linearize the approved grip model at nominal X/U, discretize at10 ms and prepare finite-horizon
four-state/one-steering-input Riccati gains on the planner side. Reuse Task005 design weights.
Runtime work is interpolation and local feedback. Longitudinal correction is proportional
speed feedback plus nominal acceleration, common to the future Task006.4 comparison.

## ADR-112 — Use explicit physical-time packets and buffer

Packets own timestamped X/U, curvature/gain schedules, source/forecast state and computation
metadata. Interpolate unwrapped heading and absolute progress; hold nominal inputs/gains.
Reject stale, invalid or insufficient-reserve packets. Trim expired prefixes at handoff.

## ADR-113 — Emulate asynchronous physical chronology deterministically

Actual OS concurrency is unnecessary for this development task. Compute the candidate,
withhold availability until its physical completion, and advance the real plant under the
old trajectory and continuing codriver. Measured planner latency includes state forecasting
and gain preparation. Never pause moving physics during runtime computation.

## ADR-114 — Predict the intended actuation-time state

Use a replaceable rolling-median delay estimate initialized at17 ms, plus an independent
symbolic-model forecast driven by a clone of the active local tracker. Log delay and
state-prediction errors. Refuse forecasts that require extrapolating an exhausted trajectory.

## ADR-115 — Never overlap planner solves or grow an urgent queue

Fixed releases during a pending solve are missed and counted. Urgent requests retain one
pending bit and execute only when idle. A completed early packet waits for its nominal
start. All optimizer work remains serial.

## ADR-116 — Make trajectory reserve a first-class quantity

Reserve=end−physical time. Healthy≥0.20 s; warning[0.05,0.20); critical(0,0.05); exhausted≤0.
Require50 ms reserve for new acceptance. Log active reserve continuously and at completions;
do not count completion under fallback as uninterrupted trajectory operation.

## ADR-117 — Planner failure does not remove valid real-time control

Reject failed optimization/forecast/gain output while continuing the previous valid packet.
Retain failure evidence and retry at future eligible releases. No stale optimizer command is
substituted for current-state feedback.

## ADR-118 — No indefinite extrapolation; explicit development fallback

At exhaustion use existing Task005 LQR/PI only within its1–3 m/s and in-track domain;
otherwise terminate cleanly. Fallback is latched for the run, with no automatic planner re-entry.
Before launch, hold the vehicle unreleased, prepare and preposition the first plan/command,
then begin the validated2 m/s dynamic state. No standstill dynamics are invented.

## ADR-119 — Apply the provisional tracker margin explicitly

Add MPCConfig.tracker_margin with backward-compatible zero default; async experiments
explicitly request0.08 m per side. Preserve original physical track widths and slack costs.
Measure the tracking envelope before making any robust-margin claim.

## ADR-120 — Trigger one urgent replan after sustained tracking deviation

Two consecutive codriver samples above0.05 m lateral or0.10 rad heading trajectory error
request an early replan if idle, otherwise set one pending bit. Log the request, busy state
and eventual release. Retain fixed10 Hz planning as the normal mechanism.

## ADR-121 — Separate algorithm CPU accounting and future comparison boundaries

Report planner preparation, codriver update including command validation, and their summed
core-seconds/s separately from simulation integration/logging and periodic plant diagnostics. Export full timing distributions,
memory and matrix dimensions. Task006.4 may replace only lateral correction while retaining
the same planner, buffer, longitudinal policy, actuator semantics and experiments. No Pi
percentage or real-time deployment guarantee follows from M1 measurements.

## ADR-122 — Small MPC only owns local lateral correction

Task006.4 adds a four-error-state, one-steering-correction controller. The high-level Candidate C
trajectory remains authoritative. No speed profile, racing line or global planner is added.
The selection thresholds are written before experimental selection in LINEAR_MPC_CODRIVER_STUDY.md.

## ADR-123 — Use approved discrete Jacobians and retain the nominal affine defect

Linearize the existing grip-model RK4 map at the100Hz nominal trajectory. Retain the residual
between a nonlinear nominal step and the next interpolated reference. Condense the four-state
recursion into N corrective inputs; use the same Q/R priorities and local DARE terminal cost.
Compare frozen and varying Jacobians without changing the physical plant or packet reference.

## ADR-124 — Persistent OSQP workspace with independent residual validation

Use OSQP1.1.3 behind a small solver protocol, fixed CSC structure and online numerical updates.
Shift the primal solution; measure against zero-start operation. Main workspace construction
occurs before launch, shortened-horizon workspaces are cached. Adaptive rho every25 iterations
resolved a fixed-rho convergence problem without relaxing physical residual checks.

## ADR-125 — Local failure replaces only the current correction

QP status, nonfinite output, unacceptable residual or a postvalidation deadline overrun
selects the exact TVLQR replacement for this update. Log it; preserve elapsed physical latency.
This never independently requests global Task005 fallback. The predictor clones the active
tracker, including an independent local solver, so its forecast reflects the new control law.

## ADR-126 — Freeze the longitudinal controller

Both codrivers use a_star+1.0*(vx_star−vx) with identical physical clipping. No extra longitudinal
states, integrator, optimization or retuning are introduced.

## ADR-127 — Use paired packet replay before closed-loop planning

Replay the exact saved Task006.3 packet arrays and availability, retaining validation gates.
Suppress new high-level replan scheduling only in this explicitly frozen replay phase.
Then run full unchanged planning; differences in actual state legitimately change new plans.
Controlled planner-delay comparisons retain zero simulated codriver latency, with measured
callback overruns and local QP replacements separately visible; primary runs use measured delay.

## ADR-128 — Export portability requirements instead of Pi utilization claims

Report full-update time, core-seconds/s, QP dimensions/nonzeros and memory separately.
Use T_target≈T_M1/rho for10ms/5ms throughput requirements. Pi4/Pi5 hardware timing, thermal
policy, scheduling and native solver/backend behavior remain unmeasured; no Pi percentage.

## ADR-129 — Select N=8 LTV as the experimental MPC candidate

N=8 is the smallest horizon within 5% of the best MPC fixed-packet RMS. Larger horizons,
rate penalties and LTI approximation did not earn a tracking/cost advantage. Freeze W=0,
Q/R and DARE settings; shifted warm start is measured, not assumed beneficial. The fixed-input
warm benchmark was slightly slower than cold; no post-hoc retuning changes published runs.

## ADR-130 — Retain TVLQR for the pre-Task-007 review

MPC improves nominal full-loop steering variation 20.2% but worsens identical-packet tracking,
adds 55.2% total architecture CPU demand and offers no material disturbance/stress recovery
benefit. Retain TVLQR, longitudinal P and 0.08 m margin. Keep local MPC experimental; do not
implement a hybrid or Task 007. Planning supplies the offline racing reference per
PRE_TASK007_CONTROL_REQUIREMENTS.md; Control consumes and validates it.

## ADR-131 — Planning owns the offline racing line and velocity profile

Both global products belong to Planning and are generated before vehicle motion. APEX consumes
serialized versions and may reject them; it does not become an online global Planning optimizer.

## ADR-132 — Temporary synthetic Planning is independent test infrastructure

scripts/task007a/generate.py produces deterministic fixture files under configs/planning.
It is never imported by the runtime controller. Future department files use the same schema.

## ADR-133 — Versioned centerline-progress Planning interface

Schema 1 supplies s_track_m, e_y_ref_m, e_psi_ref_rad, kappa_ref_1pm and v_ref_mps with
explicit SI/frame/speed/heading semantics, track hash, period and interpolation convention.
Optional a_ref means Fx_total/m. Loader rejects malformed or infeasible inputs before launch.

## ADR-134 — Purpose-built synthetic Grand Prix validation circuit

Use documented periodic control points scaled to the synthetic 0.30 m vehicle, with hairpin,
medium corner, large sweeper, direction change, two straights and technical/return sections.
The 154.76 m lap retains feature separation rather than forcing literal real-circuit scaling.

## ADR-135 — Distinguish centerline dynamics from racing geometry

Frenet dynamics, domain checks and trajectory packet curvature retain centerline curvature.
Racing-reference curvature schedules nominal yaw and geometric steering. Extend preview only
in explicit racing-reference mode; preserve the original seven-row Task 006 representation.

## ADR-136 — Explicit conservative reference-state approximation

Use vx=v_ref, vy=0, r=v_ref*kappa_ref, supplied ey/epsi and atan(L*kappa_ref) steering.
This zero-sideslip geometric construction is not exact steady nonlinear tire equilibrium.
APEX solves the local dynamics; document residual limitations before near-limit work.

## ADR-137 — APEX always active, TVLQR fixed for Task 007A

Keep Candidate C 10 Hz N4, four substeps, exact Hessian, native SINGLE, warm start and all
original costs/limits/policies. Keep 100 Hz TVLQR and longitudinal gain 1. Preserve measured
physical-time chronology and 0.08 m margin. Do not bypass APEX in the primary baseline.

## ADR-138 — Observe difficulty; defer adaptive codriver and architecture-value experiments

Log errors, curvature, tire/actuator use, age/reserve and timing. No signals switch controllers.
Future cached-feedback/TVLQR/MPC supervision requires evidence and hysteresis design. A future
direct-reference versus APEX-mediated comparison can share the loader API but is not run now.

## ADR-139 — Conservative interface baseline precedes Task 007B

Use synthetic offline curvature/acceleration feasibility passes, not near-limit tuning. Separate
startup from two complete comparable measured laps. Review reference-state approximations,
sector evidence and timing before progressively increasing difficulty in Task 007B.

## ADR-140 — Planning supplies nominal intent; APEX owns local feasibility adaptation

Task007B is explicitly authorized after acceptance of007A. Planning still owns the offline
line and speed profile, which need not form a dynamically exact six-state trajectory.
Always-active APEX finds a constrained short-horizon realization; TVLQR tracks its valid packet.

## ADR-141 — Optional terminal progress on existing unwrapped state

Use -lambda_s*(s_N-s_0)/(v_max*N*dt), with lambda_s default0. No new variable and no wrapped
progress. Normalization is a scale, not a hard upper bound. Do not reward tire utilization
or constraint activity. Preserve Q/R/W, terminal/slack terms and all existing hard constraints.

## ADR-142 — Separate hard reference validity from feasibility diagnostics

The default007A loader remains strict. Explicit007B advisory mode still rejects malformed
schema/geometry, wrong identity, corridor/margin violations and invalid speed domain. It reports
conservative lateral, steering/rate and acceleration/braking conflicts without repairing them.
Offline cap-crossing polynomial serialization preserves exact capped nominal speed intent.

## ADR-143 — Controlled aggression and experimental progress-weight selection

Scale only the accepted speed profile, preserve line/heading/curvature and freeze the geometric
nominal-state construction pending evidence. Run B0–B4 in order, retain failures, and select
Pareto-efficient candidates rather than one aggregate score. Prefer the smallest safe weight
with meaningful repeatable benefit. No silent slack, reference-state or codriver retuning.

## ADR-144 — Two first-class error layers and required telemetry

Evaluate Planning→APEX deviation at each predicted node's own unwrapped progress. Keep it
separate from logged vehicle-minus-active-packet errors. Export all objective groups, sideslip,
model defects, domain/constraint margins, timing and reserve. Required full-trend and cross-case
PNG dashboards support review; summary RMS alone is insufficient.

## ADR-145 — Frozen TVLQR and deferred supervisor through Task007B

Keep TVLQR100Hz and APEX10Hz always active. Log prospective supervisory observations without
an index or switching. Measured physics/latency chronology and supported native SINGLE workers
remain mandatory, with serialized benchmarks and separate zero/injected supporting evidence.

## ADR-146 — Scope the progress-weight recommendation to demonstrated behavior

The complete conservative laps confirm lambda=2 as the smallest screened weight exceeding
the predeclared 0.2% benefit criterion; lambda=1 does not. This is a gamma=1 synthetic-case
selection, not a universal progress setting. At gamma=2 neither weight improves the complete-lap
mean. At gamma=2.5, lambda=1 produces planned oscillation and lambda=2 material margin slack.
Retain and reject those cases without changing costs, physics, reference states or TVLQR.
Progress remains disabled by default. Review planner/reference quality before authorizing any
future supervisor or nominal-state redesign; local tracking alone does not explain the rejection.

## ADR-147 — Diagnose APEX before changing the codriver

Task007C explicitly accepts Task007B and first requires reproduction of six anchors, including
rejected high-demand behavior. Failure to reproduce blocks formulation experiments. TVLQR,
Planning and physical plant remain frozen. Adaptive codriver and Task007D remain deferred.

## ADR-148 — Question Control-owned dynamic pseudo-reference penalties

Planning supplies geometric and velocity intent; Control constructs vy_ref=0 and r_ref=v*kappa.
After the reproduction gate, isolate their reference-tracking penalties with nonnegative
alpha_vy/alpha_r multipliers, default one. States, nonlinear dynamics, physical constraints and
logging remain present. Regenerate the separate terminal DARE Q/P consistently while preserving
its geometric priorities and construction method; never zero arbitrary P rows or columns.

## ADR-149 — Sideslip and oscillation are first-class diagnostic outputs

Report planned/actual beta distributions and relationships to demand, tires and cost multipliers.
Report variation, reversals, rate activity and peak-to-peak motion individually, without a scalar
difficulty score. Distinguish within-prediction activity from successive active-plan handoffs.
Use common physical sectors and a common 0.4 s prediction prefix for horizon comparisons.

## ADR-150 — Isolate horizon and static progress hypotheses

Test N4/N6/N8 with dt=0.1 s and integration substeps fixed, independently of dynamic-state
cost ablation. Compare behavioral gain against measured solver, preparation, deadline and CPU
costs. Map static progress weights separately; do not freeze a production scheduling function.
Any optional temporary gate requires clear static-map evidence and remains diagnostic only.

## ADR-151 — Separate region and failure-source interpretations

Hairpin, rapid direction changes and fast sweeper receive separate zooms and analyses.
Distinguish excessive Planning demand, undesirable APEX formulation behavior, local codriver
tracking limitations and unresolved interactions. Neither nonzero sideslip nor a nominal-intent
deviation alone is a failure. Do not infer codriver failure from accurately tracked bad plans.

## ADR-152 — Stop Task007C at a failed reproduction prerequisite

All six unchanged anchors and one extra measured repeat of each rejected E/F were retained.
Neither E run reproduced the original severe sweeper heading variation and persistent rate
activity. Neither F run reproduced the original material slack and physical-margin shortfall.
Stop C1–C4 before any runtime formulation modification, as required by the Task007C brief.
Retain offline diagnostics, quantitative comparisons, sector plots and chronology verification.
Matching E/F source, fixtures, configurations and startup does not prove a timing-only cause;
measured latency is an unresolved candidate for a separate controlled reproducibility study.
Do not relax the gate retrospectively or select only a convenient run. TVLQR remains frozen,
adaptive codriver and Task007D remain deferred. The study is incomplete, not a successful
formulation ablation or evidence that the original pathology has disappeared.

## ADR-153 — Resolve reproducibility before Task007C formulation ablation

Task007C-R is authorized to isolate timing, exact-NLP, warm-start and state sensitivity.
Physical computation delays are part of closed-loop state history. Add opt-in recorded/fixed
availability schedules while preserving default measured behavior and all mathematical choices.
Startup remains gated; trace exhaustion stops explicitly without extrapolating missing history.
Capture exact numeric requests and serialized NLP graphs for solver repeatability, keeping
instrumentation overhead visible. No retuning, adaptive codriver or C1–C4 before this gate resolves.

## ADR-154 — Task007C-R resolves reproduction with controlled physical timing

Original E/F availability-history replay reproduces original states, optimized predictions,
commands and handoffs exactly. Fixed histories are deterministic; selected identical NLPs and
fresh solver reconstructions agree exactly. Measured timing varies physical outcomes, including
unsafe F outcomes. Single ready-delay interventions alter subsequent history with unchanged
pre-intervention states and unchanged selected-update solution. Treat timing history as an
experimental input, distinct from solver nondeterminism. Sampled warm/state probes do not find
alternative local branches; this does not prove global uniqueness or absence of sensitivity.

Task007C's reproducibility gate is scientifically resolved. C1–C4 may resume under their
original intent, with controlled timing comparisons and serialized measured repetitions. They
are not part of Task007C-R and remain unexecuted. Always-active APEX/fixed TVLQR remain frozen;
adaptive switching is deferred. No physical safety acceptance follows from this gate: deterministic
fixed-history F and some measured/cross-history F cases cross the boundary.

Retain finite-trace censoring and distinguish ready time from accepted handoff. Availability
events also partition the unchanged RK4 integrator and update the delay estimator; R7 is a
causal intervention on the implemented availability history, not a proof isolating all
continuous-time effects. Record exact NLP inputs before attributing differences to a solver.

## ADR-155 — Resume C1–C4 with independent pseudo-reference weights and robustness priority

The user authorizes original C1–C4 after Task007C-R, with matched deterministic histories,
representative retained histories and sequential measured repetitions. Preserve all prior evidence
and keep a separate resumed result directory. Add alpha_vy/alpha_r, default1, only to NMPC stage
tracking importance and its independently generated compatible DARE terminal schedule. Nonlinear
states/constraints and TVLQR are unchanged. Validate zero-weight DARE cases and exact default
compatibility. No simultaneous horizon/cost retuning or production default change.

Physical safety and model/solver validity precede smoothness, timing robustness, tracking and
lap performance. Finite replay histories remain censored without fabricated tails. Future
committed-prefix/fixed-handoff timing changes and the post-identification workbench/real-time
checkpoint are documented, not implemented. Stop after C1–C4 recommendations for review.

## ADR-156 — C1–C4 review recommendation retains costs and changes only horizon

The resumed study rejects global vy/yaw cost weakening and static positive progress pressure
near the limit. N6 is the smallest broadly beneficial mathematical extension, but its measured
gamma2 trajectory-exhaustion failure remains in the five-run outcome record. Recommend N8,
dt0.1s, baseline alpha1/lambda0 at the demonstrated synthetic gamma2 point for engineering
review. Do not change production defaults or infer a continuous operating envelope. N8's
higher compute cost is measured, while residual steering reversals and rare deadline misses
remain explicit limits. N6 gamma2.2 performance does not override its failed gamma2 outcome.

The exact measured-failure replay reproduces N6's failure. N8 retains positive reserve only
through the finite transferred trace; no completed recovery or arbitrary stall tolerance is
claimed. This supports a separate later timing-architecture review, not an implementation now.
Keep TVLQR fixed. Complete C1–C4 review before adaptive codriver, LMPC, SI, energy or opponents.

## ADR-157 — Optional release-known actuator prefix, without timing-architecture activation

Task007D-D1 specifies a frozen actuator snapshot: release time, applied command, last actual
application time and an optional already-computed pending request/application time. Extend
the existing predictor loop and RK4 map; preserve legacy arithmetic when the snapshot is
absent. Pin the release-active trajectory, replay the known application with elapsed-time
steering limiting, skip busy codriver ticks, then predict future TVLQR under the existing
ideal-latency assumption. Predicted feedback is not a known committed actuator sequence.

At the target, a due committed application precedes handoff; new feedback on that tick
follows handoff and is excluded from the returned preceding command. Capture occurs after
the release-time codriver tick/skip. No future measured durations or physical truth enter
prediction. The explicit duration supports later estimated (B) or scheduled (C) targets,
but neither integration is activated. No AsyncRunner, planner, packet, model, NMPC or default
changes. See TASK007D_COMMITTED_PREFIX_CONTRACT.md. D1 passed 85 focused tests and scoped
Ruff checks; stop for Engineering Orchestrator review before any D2 integration.

## ADR-158 — Opt-in committed-prefix runtime integration retains variable handoffs

Task007D-D2 authorizes `AsyncConfig.committed_prefix_prediction`, a strict boolean defaulting
to False. A retains the existing planner/predictor calls. B captures immutable release-known
actuator state in the shared normal/urgent release function after the current event pass's
codriver processing. Preserve a new zero-latency request as pending at that same timestamp;
do not apply it early. Forward the snapshot through an optional planner keyword, retaining
release plus estimated delay as the target. Startup is unchanged and receives no snapshot.
Reject incompatible B planner signatures explicitly rather than silently using A.

Add architecture/mode, pending-command timing and predicted preceding input diagnostics;
reuse state/target/readiness/preparation fields. Readiness mismatch is not aligned handoff
error. Scheduler ordering, rates, RK4, packet authority/reserve/fallback, D1 predictor and
NMPC/controller mathematics are frozen. Exact default-A parity and deterministic B tests
pass; 101 focused tests and scoped Ruff checks pass. No racing/timing improvement claim.

The user also establishes the permanent scoped commit-and-push workflow in AGENTS.md,
superseding old handoff notes requiring separate commit permission. Complete and push D2,
then stop for Engineering Orchestrator review. No Architecture C or next subtask is included.

## ADR-159 — D3 matches prediction targets using offline causal release snapshots

Add an optional AsyncRunner release observer (default None) after existing same-timestamp
codriver processing and before preparation/readiness lookup. Pass detached frozen release
state, active packet, prefix and TVLQR parameters/configuration; never pass future timing,
future measured controls or plant history into either predictor. Evaluate A/B offline with
private buffers/trackers; the active architecture alone controls NMPC preparation. No scheduler,
plant partition, predictor mathematics or authority changes. Keep the default A path unchanged.

Score forecast-minus-physical state at release+estimated delay, wrapping heading residuals.
Use recorded event states when available; otherwise reconstruct a held-command partial RK4
step with the existing independent plant and explicitly label it. Check full-bracket closure,
report step-doubling differences, reject discontinuities and censor missing coverage. Keep
readiness and accepted-handoff time mismatch, and same-time handoff continuity, separate.
Never reinterpret the old readiness-state mismatch as aligned prediction error.

The bounded fixed 35 ms planner / 15 ms driver synthetic pilot (gamma 2.0/1.8, two seconds each A/B)
clears all gates and improves per-state matched RMS in all four host histories. It does not
justify changing production defaults. Fifteen new focused cases plus 101 existing tests pass;
exact physical and RK4 capture parity is retained. See TASK007D_AB_PILOT.md for numerical
limits, preserved fixture-path launch failure, compact evidence and reproduction. Wider short
A/B coverage requires a new assignment; fixed handoffs and measured campaigns remain excluded.


## ADR-160 — Opt-in fixed commitments with approved urgent grid gating

Task007D-C's original .255 s urgent-release conflict is preserved. Primary APEX approved fixed-mode
urgent latching until an eligible global 10 ms tick after planner completion. Nominal releases
retain priority and explicitly service pending demand. Separate busy, grid and fixed-offset waits;
never round an already launched release/target, cancel a late solve or launch overlapping solves.

`AsyncConfig.fixed_handoff_offset=None` preserves variable defaults and legacy serialized packets.
Fixed mode uses only unchanged predictor A with the prescribed release-plus-offset target. Optional
`valid_from` agrees with the packet's nominal start/intended handoff and is omitted in legacy
serialization. Ready packets wait; completion at the deadline precedes eligibility; late work misses
at the deadline and is discarded at actual completion while busy rules persist. Apply already due
old commands before handoff, preserve pending old-command authority, and retain validity/reserve/
fallback policies. Completed fixed commitments are held individually until their own deadlines so
an urgent completion cannot overwrite an earlier waiting commitment; computation remains single-pending.

C0 plus bounded C1–C3 authorize research only. The 70/80 ms pilot jointly changes forecast target and
handoff timing relative to variable A. Readiness can still split RK4 without changing authority;
record numerical divergence rather than altering integration. A remains default, B experimental,
P0/P1a/P1b unselected. No production choice or later campaign is authorized by this decision.

Legacy offline deserialization permits absent optional `valid_from` metadata; required historical
fields remain required. This minimal shared-reader compatibility repair changes no historical evidence.


## ADR-161 — CX WORK separates matched jitter reuse from fresh measured feasibility

Primary's Task007D-CX specification is retained verbatim; the later WORK authorization limits
execution to Studies 1–2 and defers full regression to Engineering Review → VERIFICATION.
No runtime architecture changes. Reuse accepted C70 C1 evidence only after fixture/source audit
and exact current-source recorded-packet replay checks causal release inputs, states, controls,
chronology and RK4 segments. The two accepted urgent-bookkeeping differences are inactive in
these histories. Fresh variable A uses identical imposed histories; fixed-target and authority
changes remain distinct from numerical readiness partition effects.

Fresh ten-repetition A/C70/C80 comparison uses actual complete measured preparation availability,
matched imposed 5 ms codriver delay, two seconds gamma2, frozen N8 mathematics and sequential
fresh SINGLE workers. Preserve every measured tail/miss and compare common observed coverage,
per-state errors, nominal/applied smoothness, deadline reliability, reserve and responsiveness
without a composite score. Predeclare gates and criteria before outcomes.

All physical/chronology gates pass; fixed C70 greatly suppresses matched sub-deadline jitter.
C70 misses 10/189 and C80 3/185; all recover, with max preparations 120.735/337.787 ms and minimum
recorded reserves 0.501/0.304 s. Mean steering TV/tracking improve but heading variation/peaks
and individual tail cases expose tradeoffs. Recommendation for review is insufficient evidence
to freeze an architecture. A remains production reference; C70/C80 remain challengers. Study 3,
final selection, Performance freeze and all Efficiency/B/lightweight work remain unexecuted.
See TASK007D_CX_RESULTS.md and TASK007D_CX_REPRODUCTION.md. A pushed WORK delivery is not
formal verification or acceptance and authorizes no next study.

## ADR-162 — VIS-1 candidate scientific export is independent of Workbench and runtime

The VIS-1 Workbench acceptance addendum conditionally accepts apex-run/0.1.0. Control owns
the research-only export adapter; the separately supervised Workbench owns ingestion and UI.
Required native histories, partial event phases/source identity, explicit missing/censored data,
accepted authority intervals and physical command applications remain distinct. Preserve canonical
SI ordering, immutable fixture/source hashes, native RK4 endpoints and separate scientific/export
revisions. No runtime observer, scheduler or controller change is needed. An unobserved terminal
request stays unknown under applied_records_plus_available_release_snapshots with an incomplete
unapplied tail. The first seam crossing from s_abs=1 m is partial, never a completed lap.

Four retained-evidence packages pass adapter validation; final contract acceptance awaits
Workbench ingestion. A first VIS parity physical run exactly matches C3, but its offline snapshot
writer failed. Retain the failed attempt and missing metadata, test the bounded export correction
and stop before C70 parity or long runs for Engineering Review. No scientific architecture
conclusion or production change follows. See TASK007D_VIS1_RESULTS.md and APEX_RUN_INTERFACE_0_1_0.md.

## ADR-163 — Close VIS-1 execution with its scientific stop; retain acceptance gates

Primary APEX authorizes Task007E-0 to close the VIS-1 experimental campaign, preserving three
completed long pipelines, one measured C70 trajectory-exhaustion stop followed by a separate
offline export failure, and two unexecuted cases. Closure does not certify evidence or freeze
APEX Performance. Architecture A remains the intended synthetic Performance configuration;
C70 remains an experimental candidate for future Efficiency research, without new execution
authorization. Preserve incomplete coverage, null observations, all misses/outliers and prior
negative findings; do not infer full-lap success or host root cause from censored evidence.

Existing controller mathematics, defaults, scheduling, models and research executables remain
unchanged. E-0 only reconciles provenance, evidence and verification applicability. Fallback-domain
audit, exact Performance manifest, formal current verification, Primary acceptance, hardware/safety
gates, Efficiency research and Workbench ingestion remain separate authorized stages. The
[closure report](TASK007E0_VIS1_CLOSURE.md) records the native endpoint speed timestamp erratum
without rewriting the historical report. Earlier CX formal passes do not verify newer VIS code.

## ADR-164 — Primary accepts APEX Performance Synthetic v1 with limitations

On **2026-10-17**, Primary APEX accepted E3 **Recommendation B**: Architecture A is the accepted
**APEX Performance Synthetic v1** bounded scientific research baseline. Verified source/profile
`e603672b209985f11ed26b6f44d3949ffd5675c5` and E3 delivery
`ecbbc5cdb6d182557dfdd0bca7caa215cc1355c9` remain the exact acceptance basis (750 tests passed,
zero failed/errors/skipped). This decision records scientific scope, not hardware readiness or
production-default selection.

The [separate acceptance overlay](task007e/e4/primary_acceptance.json) binds the original
manifest SHA256 `5299adca29d5c5bd383252cd2c299a392dd6872dc6bb72d1a4dd7ecfb8dd1ebf`.
That immutable proposal and its historical pending/frozen flags remain unchanged. The overlay
is the authoritative subsequent decision; earlier reports/ADRs preserve their historical status.
No derivative profile, runtime loader, controller/configuration change or Git tag is introduced.

Recommendation B retains all technical limitations: no guaranteed availability/recovery or proactive
reserve rescue; fallback admission at 1–3 m/s and center-corridor containment without independently
verified eligibility at every delayed application; no standstill braking, independent watchdog or
continuous swept-body/collision-safety guarantee. Parameters remain synthetic/non-identified,
measured C70 export incomplete, unseen-track generalization and embedded certification absent.
The exact limitations register and mandatory pre-hardware gates remain bound by the overlay.

C70 remains an experimental future Efficiency candidate, not a Performance replacement.
Efficiency specification is next only under separate authorization; shared Safety is pending;
Workbench and VIS-2 remain deferred. See [acceptance report](TASK007E4_PERFORMANCE_ACCEPTANCE.md).
This resolves Primary acceptance for Synthetic v1 without accepting broader VIS package completeness
or authorizing a new execution stage.

## ADR-165 — W1 local nominal-output boundary

Under the separately approved PRE-INT-W1 plan, add a local Python lifecycle/validation facade
around unchanged Performance Synthetic v1. Return explicit no output on invalid nominal
state/authority; do not export recovery or stop policies. Preserve the original runner chronology
and distinguish its observations from a separate explicit application-check API. New W1 artifacts
have new provenance. No S1-A/runtime, scientific formulation, external contract or physical policy
is adopted. See `docs/pre_sid/preintegration/LOCAL_INTERFACE.md` and the W1 WORK report.


W1 outcome: the first genuine G0 failed on the diagnostic tracker's type boundary after startup.
The typed-adapter correction is software checked only; G1/smoke remain unrun and the milestone
candidate is not met. No scientific acceptance or replacement numerical budget is implied.


PRE-INT-W1 corrective dispatch (2026-11-04): prerequisite admission distinguishes completed
execution from scientific/authority/chronology checks and requires a normal-exit witness for
finalized result/index/ledger accounting. This is local evidence-boundary engineering;
controller mathematics, track limits, simulator scheduling and physical policies are unchanged.
Native tracker, delegate and runner timing populations are reported separately. Conditional
replacement execution requires independent corrective review PASS on a clean committed producer.

Review correction: durable result/receipt publication alone cannot grant successors. A single
live, non-resumable conditional driver retains predecessor grants only after final bookkeeping
and kernel-observed supervisor exit. A terminated driver leaves consumed claims and evidence,
with no resumable grant. Numerical workers still initialize in fresh execs; the controller and
accepted scheduling/scientific policies remain unchanged.

Corrective result: producer `e577f2c00bde2092f6bd1bd403b72aa9ca10713a` received independent
corrective Engineering Review PASS, then completed one replacement G0, one G1 and one 2.0 s
measured smoke with valid scientific/finalization gates. Milestone candidate is met pending
Engineering/Primary disposition. Original failures and claims remain. No formal Verification,
external Simulation integration, physical Safety or embedded qualification is implied. All
conditional numerical allowances are now consumed.

## ADR-166 — SIM-READY-V1 extends W1 without changing scientific source

2026-11-22. Primary authorizes a dedicated W1-derived Linux Control integration module,
explicit simulation held-feedback mode and conditional single2s Levine smoke. The fresh
branch starts at W1 Verification delivery19073ddb; candidate90e20cb and executablee577f2c
remain distinct from accepted scientific baseline48adbdf. Existing scientific and W1 files
are preserved, as are original resource folders and historical evidence.

The additive Session subclasses W1 only for explicitly configured20/10ms sample admission
and restoration of the actual previous applied command after proposal-only tracker calls.
Strict default timing delegates unchanged to W1. Native tracker equations, gain lookup,
prediction and packet buffer are reused. A facade holds the genuine local preparation token
until a separate release+100ms availability event; Simulation owns scheduling/physics/latching.
One pending preparation, same-event exact checked native-pair caller reports and explicit
inhibition bound authority. No concurrent worker is needed for offline simulation time.

Levine uses unmodified supplied providers and exact copied byte identities, with original
Frenet clipping, reference signs, unwrapped progress and0.08m tracker margin. The original
N8/0.1s/four-substep synthetic composition is preserved with a separately identified reference.
R1–R3 and moving-start/actual-input approval remain open; no moving run is admitted by loading.

A separate Primary patch-version amendment permits individually verified Linux ARM64
CPython3.12.14 without replacing3.12.16 or Darwin admission. The available Pi image is a
distinct alternative to the absent supplied MPC sidecar; exact image/executable/runtime-only
distribution identities are pinned separately. Original solver options remain unchanged.
Native admission checks actual RECORD/import/ELF/plugin/backend/thread identities; version
matches alone are not binary equivalence. Host tooling is separate from the runtime closure.

Implementation/test/handoff detail: [SIM-READY-V1 guide](sim_ready/README.md). This decision
does not accept an external closed loop, waive clearance, authorize extra numerical tests,
or change model parameters, physical safety requirements, ROS adapters or engine conversion.

Focused Engineering Review corrections: require complete100Hz gain coverage before packet
insertion, preserving old authority on rejection; expose the original plan0 prelaunch nominal
preposition as a separately checked and endpoint-reported gated step with explicit unmodelled
wall duration before moving commands. Retain original urgent demand observation/latching and
expose eligible genuine-state release requests to Simulation's scheduler. The Git-free alternative
image uses an explicit host-Git-verified source export, anchored by a separately supplied SHA256;
there is no implicit fallback or source-admission weakening.

Final focused Engineering Review passed implementation4fe3a45. Fresh Verification passed94
software tests and a bounded Linux ARM64/Python3.12.14 native/interface probe with original
N8 symbolic composition and denied optimization. Installed/native file hashes, IPOPT/MUMPS
availability and actual SINGLE observations are retained. The distinct3.12.16 policy rejects
that image; the supplied sidecar remains absent/unverified. Control delivery does not consume
the conditional moving-smoke allowance or resolve external adapter/Planning/Safety decisions.

## ADR-167 — Close standalone Control with a source bundle and separate offline case

2026-11-23. Primary final closure accepts the existing Control design, supplied Levine
boundary representation and existing synthetic vehicle. No corridor, reference, controller,
solver, prediction or tire equation is changed. The required runtime is the already verified
Linux ARM64/Python3.12.14 imagec0bc422a682f; other Simulation environments remain external.

The final bundle contains the host-Git-admitted source export, a standalone stdlib Docker
wrapper, explicit image/runtime/source manifests and handoff instructions. It mounts source
read-only and diagnostics separately. The numerical image is neither rebuilt nor represented
as redistributed. The actual package must pass its container interface check.

A distinct one-use claim authorizes one offline2s original-NMPC/TVLQR case with the approved
state[1,0,-0.002733,-0.008398,0,-0.493774] and actual synthetic input[0,0]. A separate test
owner advances the original independently constructed NumPy plant at5ms internal substeps,
emits genuine20ms feedback, preserves10ms held-state callbacks and owns actual modeled latches.
Startup remains gated through genuine solve, packet acceptance and observed nominal preposition.
The local sampled0–3m reference screen and every substep model/corridor observations establish
only bounded compatibility. Original soft constraints/margin remain; their diagnostics are
reported without recasting them as full-track physical clearance. R1–R3 remain documented.

Independent review and actual packaged interface/native admission must pass before the claim.
The fixed host ledger and exclusive worker-start record prevent automatic retry/resume. This
case does not consume/reset any historical W1 or unused external moving-smoke allowance.
Failure stops numerical work and remains evidence; software packaging can still complete.

Closure outcome: exact reviewed implementationb66788b passed independent Engineering Review,
112 focused software checks and packaged Linux native/interface Verification. Its sole approved
offline 2 s case passed with 20 genuine preparations/19 recurring handoffs, the complete
200-decision/100-application history at 100 Hz/50 Hz and original independent 5 ms NumPy
plant stepping. Finalized
evidence, caps and cleanup passed both programmatic and independent read-only reconciliation.
The new claim is consumed without retry; no historical or external allowance was changed.
Standalone Control handoff is complete; external Simulation and physical/clearance acceptance
remain separate. See [closure report](sim_ready/CLOSURE_VERIFICATION.md).

## 2026-12-04 — PHYSICS-REFINEMENT-V2 experimental formulation

Status: WORK_COMPLETE_PENDING_REVIEW; candidate adoption/freeze blocked by the
retained full-lap startup validity stop. This does not replace any accepted
release or authorize another experiment, verification stage or compute track.

Preserve the external a_cmd=net body-longitudinal tire force/m contract while
implementing complete front-wheel force rotation. Define the synthetic ideal
allocator for normal-load-proportional **body x projections**; eliminate its
coupling to reduced MF/circle lateral forces analytically on a strict positive-
capacity domain. Retain independent NumPy plant and CasADi model and inject the
latter explicitly into NMPC, delay prediction and100Hz TVLQR. Reject V2 configs
passed to legacy plant/prediction constructors. Keep legacy laws/configurations
available for historical reproduction; no wheel-sum input is silently redefined.

Use reduced Magic Formula with independently configurable synthetic axle shape
C=1.3 (studied1..1.6), BCD anchored to existing stiffness, and a friction-circle
force-demand hybrid. It is not identified combined-slip Pacejka. Tire/load/
drivetrain limitations and required SID measurements are explicit. Keep horizon,
RK4, solver/options, weights, packet authority and feedback separation unchanged.
5Hz is an experimental release preference,10Hz historical comparison; neither
V2 nor5Hz is qualified on Pi or the external50Hz endpoint.

Implement offline quasi-steady reference enrichment with fixed Planning body-vx
and fixed path, correct course/body/beta transformation, residual/feasibility
checks and a source/config/dependency-bound periodic cache. Its nominal defect
improvement and bounded smoke do not establish sustained tracking benefit;
matched full-lap comparison is NOT_RUN_NOT_PASS after the startup stop. Retain
existing terminal P as a documented heuristic; no stabilizing set, recursive
feasibility or full asynchronous stability proof is claimed.

The failed full-lap attempt solved startup but returned s_abs=-5.4479e-55 at
s=0, admitted by optimizer tolerances and rejected by the strict state validator
before motion. Preserve it and obtain an explicit reviewed bound/admission
policy before a separately authorized repeat; do not clamp or shift launch to
bypass the gate. Independent remaining review work does not alter that stop.

The separate Workbench GUI and frozen Pi/vendor/Simulation releases remain
preserved. A separately named experimental runner/report and precise GUI/
Simulation/Pi integration specification accompany the candidate. See
[work disposition](physics_refinement_v2/WORK.md),
[mathematical reference](physics_refinement_v2/FORMULATION.md) and
[evidence index](physics_refinement_v2/EVIDENCE_INDEX.md). No computational
Track A or Track B implementation is included or authorized next.

## 2026-12-04 — V2 optimizer-output initial-progress restoration

WORK_COMPLETE_PENDING_REVIEW, based on reviewed 88ddfe3. Primary accepts the V2
mathematical direction as provisional synthetic development, not scientific freeze.

Resolve the mismatch between tolerant optimizer admission and strict canonical
progress without relaxing either contract: raw output must satisfy original full
NLP/bounds checks, then only its first progress may be restored to the exact
supplied NLP initial value. Preserve original output in owned diagnostics and
independently re-evaluate the copied decision against original NLP, bounds and
initial equality. Reject any post-restoration or downstream domain failure.
Measured state, canonical validation, solver tolerances/options and all vehicle/
tire/controller equations remain unchanged. This is numerical boundary restoration,
not a general state clamp or repair of infeasible optimization results.

The retained failure is regression-tested without replacing its evidence or
launching another lap. Prepare common-state G5/E5/G10/D5/M5 and retain the original
criteria; explicitly resolve prediction-RMS operational definition before adoption.
Provide an additive execution-disabled GUI preset and prepared owning-GUI hook,
leaving V1 presets and external Simulation/Pi packages unchanged. Block numerical
case entry in this corrective revision until independent review and separately
specified Primary authorization. No computational follow-on or release promotion.

See [contract](physics_refinement_v2/corrective/ADMISSION_CONTRACT.md),
[WORK](physics_refinement_v2/corrective/WORK.md) and
[independent review handoff](physics_refinement_v2/corrective/REVIEW_HANDOFF.md).


## 2026-12-04 — V2 case completion, scientific stop and durable evidence

WORK_COMPLETE_PENDING_REVIEW, correcting independently reviewed d0bfe9b. Keep
accepted admission restoration and all vehicle/tire/reference/controller math
unchanged. Gate success by case-specific physically reconciled lap/window coverage,
not merely absence of fallback/solver failure. Expose confirmed terminal state for
completion audit without inserting it into historical prediction truth.

Add opt-in model-invalid handoff stopping to the V2 scientific environment and
retain operational recovery defaults and authority checks. Detach observational
callbacks from runtime-owned data. Distinguish original optimizer-stage success
from failed packet/gain preparation and preserve early output before those stages.

Use simple fsynced append-only structural evidence and bounded physical delta
checkpoints. Reconcile ordinary returns; forced termination reports only the last
persisted boundary and unavailable in-flight/torn data. Supervisor retains logs and
exit/resources, reserves bounded cleanup inside the existing wall budget and never
grants scientific pass. Separate append overhead from complete preparation cost;
no computational-performance claim follows.

Bind the existing original reference_final cache by file/payload/model identities;
reject ambiguous/stale selection without regenerating numerical reference data.
Reuse Primary's Task007C original accepted fourth-step lateral RMS with all six
errors, startup inclusion, original timestamps and coverage/censoring. Retain exact
10%/10% criteria and explicit zero/missing denominator policy. Gate remains closed.
See [corrective WORK](physics_refinement_v2/final_contract/WORK.md) and the
[targeted review handoff](physics_refinement_v2/final_contract/REVIEW_HANDOFF.md).

## 2026-12-07 — Primary acceptance of scoped Physics Refinement V2

Primary accepts the independently reviewed and formally verified synthetic source
2d8697ed5ccb0decc8ec02979328808ae48e1c74. Record subsequent acceptance separately
from immutable source/proposal/evidence identities, following the existing release
overlay and annotated acceptance-checkpoint convention. Preserve48adbdf and its
performance-synthetic-v1 tag. No equation, parameter, default or historical release
changes. Conservative exact enriched5Hz and representative geometric gamma-2 10Hz
remain scoped selections; gamma-2 geometric5Hz is a feasible tradeoff, and P4 remains
blocked/inconclusive. Physical/deployment limitations are retained.

Primary authorizes isolated A1 candidate implementation and focused non-driving
checks, with numerical comparisons proposed for later approval. No automatic
frequency/reference selection, production predictor choice, physics rerun or
SIM_READY_V2/Gym consolidation is authorized. See the
[acceptance and boundaries](physics_refinement_v2/acceptance_20261207/README.md).

## 2026-12-07 — Isolated A1 state prediction candidates

Recover only nominal sampling and constant six-channel release-error correction
through the existing experimental predictor/release-observer seams. Inject the
accepted V2 symbolic model explicitly, since historical lightweight code constructs
the older tire formulation. Keep nonlinear A's actual previous-input value and
legacy API unchanged; do not enable committed-prefix mode to repair the baseline.
Estimate B/C preceding applied input separately with release-known pending work
and existing actuator/feedback laws. Snapshot/timer costs belong to computation;
evidence recording remains distinct. No accepted implementation, scheduler,
authority or default changes. No adaptive/P1b candidate, new campaign or integration
merge is authorized. The [six-case proposal](computation/a1/PROTOCOL.md) requires
Primary numerical authorization before execution, with no production selection.

## 2026-12-08 — Bounded A1 campaign instrumentation

Use existing V2 composition, original planner/runner and bounded evidence/supervisor
seams. Scope timing aliases to original capture calls, preserve both capture layers
and separate evidence spans from controller-required work. Bind a fresh independent
readiness receipt before six one-shot cases; preserve all accepted sources and
prospective criteria. Compare complete strategies, retaining the A versus B/C
pending-input difference; no extra ablation or production savings inference.
See [readiness handoff](computation/a1/campaign_20261208/REVIEW_HANDOFF.md).

Readiness correction: preserve failed raw backend answers via a campaign-local
callable observer that returns the original answer unchanged, with separately
recorded admitted vectors. Prefix/first capture and private binding stay timed
as controller work; replay-only decoding is outside the timer. A durable export
boundary lets the supervisor charge the entire post-run export/reconciliation
window to the shared allocation. Bounded startup/timeout outcomes retain partial
evidence and point-specific continuation; shared integrity failures halt.
See [correction record](computation/a1/campaign_20261208/CORRECTIONS.md).

## 2026-12-09 — A1 retained negative adoption evidence

Independent numerical Engineering Review and focused formal Verification cover
the six consumed cases and single paired pass without new experiments. Neither
lightweight predictor qualifies under the original two-point criteria. Retain
G2G10-B's continuity stop and C's point-specific compute savings with its quality
and event regressions; select no production predictor. Accepted mathematics,
operational defaults and independent integration work remain unchanged. Status is
VERIFIED_AWAITING_ACCEPTANCE, with Primary acceptance still required. See the
[Verification report](computation/a1/campaign_20261208/verification/REPORT.md).

## 2026-12-09 — Isolate prediction-free handoff and target-side cost preparation

For the authorized A1-Pi investigation, retain the original production predictor
as A and use previous experimental C as comparator B, with its adoption failures
explicit. New C optimizes from the solve-start authoritative state, then clips the
unchanged nominal solution at unique forward absolute progress and translates
state/input/gain timing together. Full original gains are generated before
clipping. An opt-in pending packet proxy feeds the original handoff checks and
hands an ordinary immutable packet to the buffer; no production module/default
changes. A solver-boundary sentinel exercises actual preparation without solves.
Separate Pi backend timing compares frozen legacy and V2 formulations under
matched inputs/settings and own-formulation warm seeds. Source/fixture binding,
thread/resource guards and a disabled focused comparison contract keep this
separate from adoption and broader execution. See [A1-Pi](computation/a1_pi/README.md).


## 2026-12-15 — Prepare A-JIT target qualification after computational closure

Reuse the source-bound linked unrestricted IPOPT installation across local
A-JIT and ASAP-JIT. A-JIT completed nominal and disturbed synthetic laps.
ASAP-JIT committed future nominal packets before activation and stopped on the
existing yaw-rate continuity limit on the 30th attempted recurring activation.
The reserve graph exhausted its recovery compiler watchdog before linking.

Prepare A-JIT alone for native Pi 5 installation, two compiler-blocked loading
qualifications and one sustained retained-state replay in each proposed workload
condition. Use external retained states for the computational test so it
requires no local plant workload. Primary acceptance, target grants, timing-informed
closed-loop validation and any operating decision remain distinct.
[Closure report](computation/architecture_closure/REPORT.md)

## 2026-12-16 — M1-C1 selects ASAP Preview

Primary accepts the CR-NIQ evidence and overrides the recommendation to retain A-JIT.
The original `CONSEQUENTIAL_ROBUSTNESS_DEFICIT` is retained. ASAP Preview is the
single synthetic Milestone 1 architecture. [Decision and specification](m1_consolidation/README.md)
supersede earlier candidate-selection plans. Implementation begins under M1-C2 only after
Primary accepts the specification.

## M1 startup timestamp alignment

Use the existing held-input V2 prediction from the source estimate to the initial
ASAP stitch. A release snapshot assigned to that later time left persistent
progress error. Preserve the original activation checks, nominal-only recurring
anchors and prospective lease cuts. See [recovery protocol](m1_consolidation/recovery/PLAN.md).

## M1 Simulation SDK Levine initialization binding

Primary authorizes the SDK's distinct `apex.m1-simulation-sdk/levine-1` composition.
It admits the pinned Gym-derived vehicle and Levine global reference at initialization.
The frozen wheel remains authoritative for Physics V2, M1 optimization and tracking,
eligibility, ASAP release and stitches, original warm starts and exact-native history.
Separate initialization wires the new parameters through every parameter-dependent
component and identifies its 88-variable, 123-parameter, 386-constraint graph.
The public boundary exposes only observations, serialized events, proposals, native
permits and receipts, diagnostics and lifecycle. Selection and application remain
external. The fixture records host timings independently of logical availability.
The role of the original M1 family token inside `ControlSession` is unchanged.
The SDK handshake identifies the deployment, including reference, geometry and graph.

The current Levine derivative is experimental and lacks driving approval. The
existing Simulation native bridge and containment remain external dependencies.
Typed Localization ingestion is separate from ground truth. Active local reference,
obstacle execution authority and scheduler changes are outside this composition.

## Levine-only RK4×8 numerical compatibility candidate

Primary authorized an RK4×8 variant solely for the experimental Levine SDK.
The nominal predictor and dense interpolant use a 12.5 ms step ceiling.
The horizon, model, weights, original constraint types and bounds, IPOPT
options, seed policy, startup and TVLQR methodology, handoffs and authority
rules are preserved. The 642-row NLP includes the original domain guards
at the additional stages. A separate prospective screen contains the
synthetic qualification outside the optimizer. Frozen M1, Workbench and the
primary racing and intended physical configurations retain RK4×4.
