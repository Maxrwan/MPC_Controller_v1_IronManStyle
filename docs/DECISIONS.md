# Architectural decisions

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


## ADR-165 — Preserve accepted Performance refs; specify independent Efficiency research

Primary's revised Task007F-0 authorizes Git preservation and specification only. The frozen
`release/performance-synthetic-v1` branch and annotated `performance-synthetic-v1` tag point to
E4 `48adbdf64d492592d15e23c917aca71fa58aa8a5`; E2 remains the scientifically verified source/profile.
Active exact-ref GitHub rulesets restrict updates, deletions and force pushes without bypass actors.
`research/efficiency` begins at E4; main remains integration/default. No research commit goes to the
frozen release. Git does not back up ignored scientific archives or the installed environment.

Efficiency decisions follow physical/numerical validity, authority/reliability, compute, then
acceptable racing/tracking; use Pareto evidence, no composite score. Complete preparation CPU
per simulated second and p95 wall latency are primary. Numerical performance/operational targets
remain provisional. Profiling precedes separately reviewed overhead/grid/control-horizon/solver
studies. E-G1 is the first proposed nonuniform grid: 68 versus 88 variables, but 32 RK4 substeps
at matched 25 ms resolution and unchanged 0.8 s gain horizon. Scalar timing, cost/slack quadrature,
steering increment timing, warm starts, interpolation and domain coverage require explicit design
and tests; no runtime saving or compatibility is assumed. Accepted A mathematics/defaults remain
unchanged. C70 negative evidence and shared Safety obligations remain intact.

See [specification](TASK007F0_EFFICIENCY_SPEC.md), [Git guide](TASK007F0_GIT_REFERENCES.md) and
[grid audit](task007f/f0/temporal_grid_audit.md). No implementation, profiling, numerical run, Safety
change or next stage is authorized by this specification delivery. Stop for Engineering Review.


## ADR-166 — Record F0 acceptance and specify opt-in Phase A without execution

On **22 October 2026**, record the human-supplied Primary APEX **APPROVED WITH CONDITIONS**
F0 decision separately in [the acceptance overlay](task007f/f0/primary_acceptance.json), bound to
`eaa0a3398515a21f30a850de59a0b44c775fad4d`. Its exact decision date was not supplied.
Preserve original specification/evidence statuses and bytes. Lexicographic objectives, Pareto
metrics and profiling-first order are accepted; no Efficiency controller/profile is implemented.

The approved two-phase structure separates opt-in instrumentation/parity/observer assessment from
later bounded measurements. This assignment prepares only the
[Phase A execution specification](F_PROFILE_1_PHASE_A_SPEC.md) and versioned contracts. Future
pristine/OFF/ON checks require exact numerical/packet/RK4/authority parity under controlled timing;
measured observer overhead and changed readiness are reported, not forced equal or subtracted away.
Full-call/dispatch-envelope accounting preserves legacy fields. Any measured readiness mapping change
requires an independently reviewed policy; no frozen scheduling behavior changes through diagnostics.

The 10x2-second and 10x12-context plan is conditionally approved, with no execution authorization.
Inspected accepted-A captures lack full pre-call optimizer slacks/reset lineage; exact contexts and
faithful warm-start recovery remain blockers or require an explicitly labelled cold-panel amendment.
API/exclusion paths, Phase A fixtures/observer budget, clock allowance and readiness mapping need review.
RMS/TV floors, peak thresholds and nonuniform cost policies wait for their dependent scientific gates.
Native SINGLE, physical/numerical and authority gates, historical negative evidence, frozen Performance
refs and separate Safety S0/S1 work remain binding. Feasibility, accepted authority and application
permission are distinct; this record installs no Safety interface or recovery policy. Stop at
WORK_COMPLETE_PENDING_REVIEW after documentation-only checks and normal research/efficiency delivery.


## ADR-167 — Bound G1 recorder implementation and keep G2 separately gated

**PROPOSED — NOT IMPLEMENTED. WORK_COMPLETE_PENDING_REVIEW.** On 23 October 2026, prepare the
[G1 authorization request](task007f/profile1/g1_implementation_authorization_request.md) after the
human-supplied Primary acceptance with conditions of Phase A delivery
`ff34bd36897c4ed00b850a2d0255132bdebac5fd`. No exact decision date was provided.
This assignment finalizes an implementation-ready API and ten-path future source/test allowlist;
it does not authorize writing recorder/runtime/test code or executing G2.

Preserve the accepted 22-span graph and legacy timer/readiness meanings. The recorder is explicitly
opt-in, worker-local, scalar-only and bounded; OFF adds no capture allocations or instrumented clock
calls. Construction, startup, recurring calls and clock-only probes remain separate populations.
Compare every numerical/packet/RK4/authority leaf strictly except 98 enumerated duration selectors.
Fourteen IPOPT timing keys are evidenced individually; no statistics object is dropped. The original
host-derived deadline boolean is checked against its own total_time/period and changes are reported;
physical deadline/miss/activation/application traces are never waived under controlled timing.

Original numerical outcomes and observer faults remain separate. Failure/overflow cannot mask a
solver error, silently lose evidence or trigger fallback/permission. Report an explicit observer-invalid
stop at the existing reporting boundary, retain partial/censored outcomes and preserve original output.
Clock publication cost has an unmeasured final tail; no zero-cost observer is claimed.

G2 is a separately reviewed proposal: 44 fresh sequential workers and an independent 10-minute cap,
not Phase B's allocation. If clock reconciliation allowance remains unresolved, only a separately
authorized clock worker may run before another review. No ns tolerance or observer threshold is invented.
Phase B historical warm-state/ID blockers remain; no new capture or guessed reconstruction enters G1.
Frozen Performance/main/tag, source/fixtures/dependencies and independent Safety S1 stay untouched.


## ADR-168 — Author bounded G1 instrumentation; retain separate G2 execution gate

Recorded 26 October 2026. Status: `CODE_CREATED_NOT_EXECUTED`, `WORK_COMPLETE_PENDING_REVIEW`.
The explicit human implementation assignment authorizes the previously reviewed API and ten-path
source/test allowlist from `83f360b2a96e8f6d9fe429d2cc2e5447da2f47c8`. It does not authorize imports,
test collection, numerical/observer execution or Phase B. Original ADR-167 proposal/evidence remains
historical. See [implementation handoff](task007f/profile1/g1_implementation_handoff.md).

Use optional worker-local scalar recorder injection with explicit OFF/ON branches, reserved bounded
slots, accepted 22-span tree and separate auxiliary populations. Keep original numerical calls,
legacy timing starts/ends and scheduler consumer. Full/envelope/hypothetical completion fields are
post-run observations only. The final clock-publication tail is unmeasured; no complete-latency claim.

Original preparation outcome and observer validity stay independent. Preserve returned tuples or
original escaping exceptions. Ordinary observation faults latch invalidity and stop at the accepted
startup/end-of-release reporting boundaries; they never grant authority or trigger new fallback or
physical action. Preserve partial/censored evidence and original raw output before exclusive sidecar
publication. Resource caps and best-effort persistence are not memory/fault-infallibility proofs.

Future controlled parity uses exact numerical/packet/warm/gain/RK4/authority data with only the 98
explicit duration selectors and fourteen named IPOPT timing keys. Independently check the original
host deadline predicate and expose cross-build differences. Keep bounded test snapshots in RAM/IPC;
never turn the test harness into persistent warm-history capture. Separate dense parity observation
from minimal C1 observer blocks and M0 descriptive readiness. No automatic 44-worker campaign.

Static source projections/API/anchor/schema/reference/hash/lint checks support design review only.
All G2 numerical/observer/failure/clock/resource checks remain unexecuted; the empirical clock
allowance is unresolved. Secondary reviews the exact revision; Primary separately approves G2.
Frozen Performance refs/profile/evidence, independent Safety and CT-1, and Phase B stay protected.


## ADR-169 — Isolated local Workbench reuses original experiment entry points

Recorded 27 October 2026. Status: `WORK_COMPLETE_PENDING_REVIEW`. The explicit human
APEX Workbench V0.1 assignment separately authorizes local development tooling and focused
functional execution. The earlier Workbench/VIS-2 deferral is acknowledged; this assignment
opens only the isolated tool, not VIS-2, VIS package acceptance, frozen Performance changes,
Efficiency execution or further scientific campaigns.

Use Streamlit/Plotly with a separate tool environment in `tools/apex_workbench/`, leaving core
dependencies and canonical scientific source untouched. Start with Task004's original dynamic
demo CLI and Task005's original LQR/PI `run_case()` function. Expose only their supported inputs;
keep fixed vehicle constants, tires, controller weights and timing composition read-only.
No equations, integrator, solver, fallback or controller are reproduced in tooling. XY display
coordinates use the canonical Frenet API and plots consume retained CSVs.

Fresh subprocesses and exclusive run directories retain requests, source/environment identity,
logs, failures and versioned learner notes. One checkout-local inherited lock serializes Workbench
runs, with repository measurement-guard/disk preflight, native SINGLE configuration and bounded
execution. Sampled RSS/thread/output observations are soft safeguards, not real-time or safety
certification. This tool's ideal zero-delay experiments do not implement new computational
controllers or qualify measured/injected latency. Those adapters need separately bounded gates.

See the [Workbench README](../tools/apex_workbench/README.md),
[capability matrix](../tools/apex_workbench/CAPABILITY_MATRIX.md) and
[focused validation](../tools/apex_workbench/VALIDATION.md). Engineering Review is next;
formal full-suite verification and scientific acceptance remain separate.


## ADR-170 — Correct Workbench ownership, publication and evidence boundaries

Recorded 27 October 2026. Status: `WORK_COMPLETE_PENDING_REVIEW`, not Engineering acceptance.
The explicit R1–R6 correction assignment accepts the failed review as the basis for bounded
corrective WORK only. Preserve the failed review and its evidence unchanged. No new controller,
model, experiment adapter, parameter, dependency, scientific campaign or V0.2 work is authorized.

Keep the existing subprocess design. Pass the same flock descriptor through supervisor to worker;
the worker retains it until process exit and independently monitors supervisor identity, cancellation
and the existing limits. Verify PID creation time, full command, role and run path before signalling
a worker. Reconcile abandoned corrected records only under the execution lease; legacy records
remain read-only. Interrupted/uncertain execution cannot become a successful scientific outcome.

Publish initial metadata/status together and complete learning-note versions atomically. Record
scientific outcome in an exclusive receipt; commit evidence validity separately, with the artifact
manifest hash published in final status last. Retain evidence failure and interrupted finalization.
Validate selected artifacts before plotting, and classify comparisons using recorded scientific
identity/composition/geometry/timing/schema/units and explicit input differences. Documentation-only
Git revisions do not alone invalidate controlled comparisons. No statistical framework is added.

See [correction handoff and evidence](../tools/apex_workbench/CORRECTIONS.md). These are local
process/data integrity mechanisms, not physical safety, hardware watchdog or real-time guarantees.
The exact corrected revision needs a new Engineering Review before a separately authorized
Verification gate. No source, profile, historical result or failed-review promotion is implied.


## ADR-171 — Proposed Vehicle Dynamics Laboratory composition boundary

Recorded 28 October 2026. **Proposed; V0.2_DESIGN_COMPLETE_PENDING_SCIENTIFIC_REVIEW.**
The V0.2-A assignment authorizes source audit/design documentation only. It does not authorize
parameter semantics, numerical experiments, implementation or a new scientific operating envelope.

Propose one open-loop `dynamic_lab` adapter reusing canonical immutable `VehicleParameters`,
`DynamicBicycle`, existing `SimulationRunner` and track/Frenet APIs within the verified V0.1
worker/lifecycle/integrity pipeline. Keep the original Task004/Task005 V0.1 entry-point paths and
exact default behavior unchanged. New lab nominal/perturbed cases use one explicitly versioned
integer-tick profile; do not imply byte identity with the demo's shortened-step/terminal-input rules.
No new engine, equations, solver, automatic equilibrium or frontend framework.

Initially propose reviewed synthetic mass/inertia/front/rear stiffness, independent initial vx/vy/r
and prescribed constant/step held inputs. Keep geometry, CG height, friction, model thresholds,
actuator limits, track and tire/load choice fixed. Capture full base/effective parameters, every
override/derivation, initial tuple, actual applied schedule and composition identity. Treat a_cmd
as Fx/m; never add implicit constant-speed feedback or infer an inertia/mass/geometry relationship.

A lab-only declared single-factor treatment contract may support parameter sensitivities after
scientific review. It must not remove effective parameters from compatibility checks or relax
historical V0.1 classifications. Missing/changed evidence and failed coverage remain invalid.
Alternative grip physics requires a separate reviewed domain/allocation contract, not a silent swap.

See [V0.2-A audit and design](apex_workbench_v0_2_a/README.md). Scientific review must approve allowed
cases/envelopes, geometry policy, initialization/input/validity semantics, clock/export contract
and controlled-treatment interpretation before a separately authorized implementation stage.
No canonical source, configuration, profile, dependency, old result or V0.1 tool is changed by this ADR.


## ADR-172 — Approved laboratory policies; finite numerical contract proposed

Recorded 28 October 2026. **V0.2_PARAMETER_CONTRACT_PENDING_SCIENTIFIC_ACCEPTANCE.**
The user's V0.2-A2 instruction approves D1 independent synthetic mass/Iz/Cf/Cr counterfactuals,
D2 fixed geometry/CG height, D3 independent body initial states and prescribed constant/step inputs
with fixed pose/no reconstruction, D4 canonical SimulationRunner/fixed RK4/integer-tick held-input
profile with unchanged V0.1 parity, and D5 single declared treatment per otherwise identical pair.
These policy decisions supersede ADR-171's pending policy language; no invented coupling law,
new physics, arbitrary valid slider range or self-approval of numerical assumptions follows.

Propose a five-case registry: shared nominal plus increased Iz, steering amplitude, front stiffness
and rear stiffness. Use one common zero-slip seed, fixed synthetic track/linear-load composition and
short step schedule. Full immutable snapshots and every value's origin are in the
[case contract](apex_workbench_v0_2_a/PROPOSED_CASES.md). Nominal grid/refinements, thresholds and
sampled interpretation filters are explicit engineering proposals; see the
[three outstanding scientific decisions](apex_workbench_v0_2_a/DECISION_SUMMARY.md).
The minimum first release selects named cases rather than implements unrestricted editors/sweeps.
Mass and additional state/input case families remain deferred without reopening approved semantics.

Keep configuration admissibility, execution outcome, artifact validity, numerical qualification,
model limitations and comparison eligibility as separate axes. Immediate analytical values are
independent future test oracles, never executed/golden trajectories or physical measurements.
All numerical/full-path claims remain unqualified. Reuse existing ownership, atomic publication,
source/effective-composition provenance, manifest integrity and scientific safeguards unchanged.

This ADR authorizes no implementation/experiment. Primary acceptance/amendment of the numerical
contract precedes separately authorized V0.2-B WORK, bounded qualification, Engineering Review and
exact-SHA Verification. A2 changes design documentation only; canonical/Workbench/launcher code,
tests, configurations, frozen profiles, dependencies and historical results remain untouched.


## ADR-173 — Finite Vehicle Dynamics Laboratory under provisional qualification criteria

Recorded 28 October 2026. **WORK_COMPLETE_PENDING_REVIEW.** The V0.2-B assignment supplies Primary
acceptance of contract `0cc7e4f626311aec05977bd3beda40c346fa4214`: five finite synthetic cases and
the existing composition; timing/refinements, excitation and sampled filters are provisional versioned
qualification criteria, not established accuracy or physical guarantees. No numerical criterion changes.

Implement a tool-local finite registry, immutable canonical composition and integer-tick prescribed
provider through SimulationRunner. Preserve legacy entry points/defaults. Capture the full accepted
snapshot/seed/schedule/base/source identity, verify source stability around lab execution, retain raw
runner CSVs before derived export and consume lab artifacts under the existing manifest pipeline.
Use the actual injected track for XY/geometry. No duplicated dynamics or new controller/actuator law.

Only the four explicit BASE/treatment pairs may be controlled candidates. Complete verified evidence,
exact resolved inputs/source/environment/units and nominal timing are required. Keep numerical
qualification unavailable; a successful execution or observed signal does not confer it. Read-time
snapshot/tick/schema/summary checks reject falsely asserted qualification. Independent canonical-runner
parity and real-worker/UI focused tests are software evidence, not a numerical qualification campaign.

Nominal lab admission is enabled; refinement execution and qualification-record ingestion remain
separately authorized work. The accepted provisional criteria are recorded unchanged. No arbitrary
sliders/sweep framework, canonical/configuration change, rewritten historical artifact, new dependency,
NMPC/async/hardware campaign or automatic formal Verification is introduced. See
[implementation scope and retained evidence](apex_workbench_v0_2_b/WORK.md). Stop for Engineering Review.


## ADR-174 — Qualification records remain separate from immutable execution evidence

Recorded 29 October 2026. V0.2-C authorizes C1–C3 corrections, qualification infrastructure and
focused software tests, followed by an exact-candidate separate-context review. It does not authorize
the17-trajectory campaign or formal Verification. Scientific cases/criteria at
`0cc7e4f626311aec05977bd3beda40c346fa4214` remain unchanged.

Use an explicit versioned scientific dependency inventory at admission/consumption. Require exact
equality for redundant canonical sampled aliases, with canonical per-sample track metadata; do not
calculate new physics in readers. Successful process completion implies valid full coverage, while
noncompleted processes may retain complete integration data without comparison promotion.

Keep interactive admission nominal-only; refinement/reference runs require an explicit qualification
purpose. Mark functional refinement tests as software-test-only, ineligible for scientific qualification.
The future fixed17-slot coordinator reuses existing leased bounded workers; no sweep framework,
new integrator/controller or automatic tuning/retry mechanism is introduced.

Calculate the accepted shared-time convergence/native-window/yaw criteria independently of evidence
publication. Fixture arithmetic has no evidence authority. A real qualification document references
17 distinct verified source-run manifests, exact repeat/reference exports, source/environment and
unchanged criteria. Distinct captured run IDs, verified worker PID/birth identities and manifest
hashes are required independently of path names; copied directories cannot supply fresh executions.
Numerical case status, interpretation filters, excitation, pair/family decisions
and physical validity remain distinct. Recheck artifacts/source identities and applicability without
rewriting source runs. See [V0.2-C WORK](apex_workbench_v0_2_c/WORK.md).


## ADR-175 — Proposed engineering workspace over accepted scientific execution

Recorded 29 October 2026. **PROPOSED DESIGN — V0.3_ENGINEERING_MVP_DESIGN_COMPLETE_PENDING_REVIEW.**
Primary accepts V0.2 for its verified finite synthetic scope and makes practical engineering the
Workbench priority: simulation, inspection, comparison, replay, debugging and reproducible export.
Learning/prediction remains optional supporting functionality. This direction authorizes no new
implementation or experiment under the V0.3-A documentation assignment.

Propose one coherent Streamlit/Plotly engineering workspace over existing workers, validators,
verified readers, comparison/qualification and launcher protections. Begin with discovery/run inspection
and actual existing metrics, then common-time/multi-run comparison, known-software replay, failure
archives and useful exports. Retain advanced control-theory/profiling and future physical monitoring
on the roadmap with their own scientific/departmental gates. Do not create another lab-page hierarchy,
simulator, controller implementation, plugin framework or broad frontend migration.

Current qualification binds 56 source files including the legacy app/plots. The initial implementation
proposal adds a thin primary presentation/catalog while leaving those files intact, retaining legacy
compatibility and full provenance of added tooling. It does not relax current-source enforcement or
inherit presentation verification automatically. Any required frozen-source/provenance migration needs
a separate explicit disposition; do not silently requalify changed source or repeat a campaign.

Recorded playback is read-only and profile/version-specific, initially consuming existing Workbench
contracts/native samples/stored XY. Preserve missing/partial/censored data and per-pair scientific
classification. A canonical plant vector is not a physical sensor schema; future Perception/Embedded
clocks, frames, measurements and authority are separate contracts. No actuator or Safety-command path.

See [audit and revision ledger](apex_workbench_v0_3_a/ENGINEERING_CAPABILITY_AUDIT.md),
[roadmap](apex_workbench_v0_3_a/MVP_ROADMAP.md) and
[bounded first task / scientific triggers](apex_workbench_v0_3_a/DECISIONS_AND_NEXT_TASK.md).
Independent Engineering Review and applicable Verification precede acceptance of future implementation.


## ADR-176 — Additive engineering workspace with read-only qualification archives

Recorded 29 October 2026 under the authorized V0.3-B WORK and independent-review scope.
Implement a thin primary Home / Run / Inspect / Compare workspace using existing Streamlit/Plotly,
validators, leased workers, verified readers and classification. Preserve all 56 accepted dependency
files and their current-source enforcement. New presentation modules enter unchanged full provenance;
they require their own Engineering Review and later Verification. Legacy app.py remains available.

Use a non-authoritative catalog of the owned root and accepted qualification reference paths.
Group captured execution aliases without creating new executions. Prefer original archive sources;
disclose conflicting aliases and withhold ambiguous owned lifecycle controls. Archive access is pure
read-only: no reconciliation, cancel, notes writes, migration or resealing. Use the frozen pure lab
comparison reader directly so the legacy wrapper cannot mutate archive lifecycle status.

Display existing metrics, actual channels/references and units, source/environment, native rows and
coverage. No new metric or physics semantics. Compare exactly two records at native timestamps;
retain candidate/qualified synthetic/illustrative/invalid distinctions. Optional notes remain
append-only for owned runs. Verified export rechecks artifact bytes and stable status/manifest anchors.
The launcher changes only the application target and matching-listener identity, preserving owner,
loopback, reuse, port-conflict and shutdown rules. See [WORK](apex_workbench_v0_3_b/WORK.md).

V0.3-B final independent Engineering Review passes exact `ca3ef9605df3472001302dbf70c0e2815c020d1c`.
Two bounded correction iterations bind comparison display to evidence/qualification anchors and
preserve distinct conflicting archive paths with stable unique keys; exact copies still deduplicate.
All56 frozen scientific sources and accepted qualification remain unchanged. Failed reviews are retained.
Formal functional Verification remains separately authorized; see the
[final review](reviews/apex_workbench_v0_3_b/iteration_3/REVIEW.md).


## ADR-177 — Native recorded-time inspection and bounded pairwise multi-run workspace

Recorded 29 October 2026, V0.3-C WORK. Preserve all 56 accepted scientific dependencies and production
comparison/qualification policy. Add only presentation, a description catalog and verified snapshot/
viewer helpers around the unchanged engine. Existing version-2 Workbench SI profiles replay native
state ticks; each other source requires an exact recorded timestamp. No interpolation, clock shift,
previous-control inference, coordinate reconstruction or reintegration. Terminal informational and
partial/attempted input meanings remain explicit. Unknown profiles retain static/raw access.

Use one shared fragment/cursor for signal, control, diagnostic and stored-XY inspection. The viewer
clock is bounded sample advancement, never a plant/control clock. Bind views to mounted and per-read
status/manifest/Q epochs, stop on invalidation, and preserve original archive read-only handling.
Admit 2–4 selected executions with accepted per-pair classifications; no group qualification or new
metric. Optional owned notes remain append-only. Proposed racing scenarios are design documents,
with consequential Primary decisions and separate execution authorization. See [WORK](apex_workbench_v0_3_c/WORK.md).


V0.3-C independent review passes with conditions at `8cff10bca8475f0992221d2cebf8862414210056`.
One bounded correction validates optional metadata shapes in the additive snapshot and contains
malformed-data exceptions while retaining literal raw/export access; frozen readers stay unchanged.
N1 retains two UI deadline failures and the separate bounded completion evidence for formal
Verification. No responsiveness criterion or source-identity migration is introduced. See the
[final review](reviews/apex_workbench_v0_3_c/iteration_2/REVIEW.md).


V0.3-C N1 correction (30 October 2026) reuses verified native frames only during the current
presentation operation and moves cursor actions into callbacks, preserving artifact/epoch guards.
Compare provenance loads explicitly on demand. No persistent qualification cache, frozen-reader
change or new acceptance criterion. Profiling separates workspace work from AppTest overhead;
original deadlines stay intact. See [responsiveness report](reviews/apex_workbench_v0_3_c/RESPONSIVENESS.md).


## ADR-178 — Primary acceptance of V0.3-C within verified engineering scope

Recorded 30 October 2026. **V0.3_C_ACCEPTED_WITHIN_VERIFIED_SCOPE.** Primary APEX accepts corrected Workbench V0.3-C at exact reviewed code revision `34f98a4894e457900d2fae3b2fd09ead4f5ba5a0`, following independent N1 PASS and one complete formal Verification: 1,069 passed, 17 separately gated G2 skips, zero failures/errors. Acceptance is limited to local Run/Inspect/Compare, supported native software replay, pairwise two-to-four-run comparisons, retained source/evidence handling and previously accepted finite synthetic experiment scope. Original failed timing evidence remains retained and does not yield a hard responsiveness/real-time claim. See [Primary acceptance](reviews/apex_workbench_v0_3_c/PRIMARY_ACCEPTANCE.md).

S1/S2/S3 new racing scenario decisions remain **pending**. No newly qualified NMPC/TVLQR runtime adapter, vehicle telemetry ingestion, physical Safety path, numerical racing experiment, tuning or expanded scientific claim is approved. V0.3-D may advance through separately scoped M4 engineering WORK for source-bound C0/async archive inspection and practical exported engineering evidence; exact archive profile semantics require independent review before implementation. Preserve frozen main/Performance and normal WORK → Engineering Review → Verification.

## ADR-179 — One source-bound historical P archive inspection profile

30 October 2026. V0.3-D adds a read-only `apex-run/0.1.0` presentation adapter for the exact
P/VIS-1R `controlled_A` archive after [independent contract review](reviews/apex_workbench_v0_3_d/contract/REVIEW.md).
The externally pinned25-file inventory binds original manifest/raw/export/fixture bytes, with
full rehash before publication and no persistent cache. Historical8dbd1c5 source is distinct from
current Workbench source. Native state and independent computation/application clocks, producer
reconstructions, partial event ordering and original coverage remain explicit. Sector selection
filters original progress samples; unconnected sector markers avoid false continuity, while
streams without native progress remain full-run. No execution, lifecycle, qualification-reader,
scientific equations, replay-derived event or accepted-data changes. Copies remain the same
historical identity; G/C70 and cross-profile comparisons stay unavailable.

Source-linked offline HTML is a derived inspection document with exact view/source provenance,
not a new evidence package or scientific execution. A Home oval shortcut only prepares the
existing accepted LQR/PI interface. RBT-0.1 remains an unimplemented [scientific proposal](apex_workbench_v0_3_d/ROLLING_RESPONSE_PROPOSAL.md);
new component accuracy budgets and scientific scope need Primary review. The successful P case
does not close broader M4 failure-archive inspection. Exact-source Engineering Review and
separate formal Verification remain required; no new scientific campaign is authorized.

## ADR-180 — User acceptance of V0.3-D and bounded C0 task preparation

30 October 2026. **V0.3_D_ACCEPTED_WITHIN_VERIFIED_SCOPE.** The user formally accepts exact
implementation `c5f3db6852af8f8ffccf4e5e9e6f11d01fa861b4` after independent review and one full
formal Verification: 1,089 passed, 17 separately gated G2 skips, no failures/errors. Acceptance is
limited to the verified software scope; [acceptance](reviews/apex_workbench_v0_3_d/PRIMARY_ACCEPTANCE.md)
and [machine record](reviews/apex_workbench_v0_3_d/primary_acceptance.json) retain the embedded-browser
automatic-download limitation and route-dependent terminal exit/signal observations. Local HTML
generation/reopening and safe owned launcher cleanup are verified. Historical observations are not
assigned a wider cause or guarantee, and the original Verification reports remain unchanged.

The [prepared next task](apex_workbench_v0_3_d/NEXT_C0_TASK.md) targets the original retained
synthetic C0 availability-failure fixture. Its first assignment is read-only producer/archive
contract audit, followed by separate independent contract review before an explicitly assigned
adapter WORK stage. Preparation does not execute that task or approve its unresolved provenance.
Reuse existing Workbench infrastructure; no new simulation or scientific campaign. RBT-S/N/V,
numerical budgets, future G/P execution and frozen/hardware work remain separately gated.

## ADR-181 — One descriptive-only C0 record, separate from scientific executions

31 October 2026. Primary authorizes bounded adapter WORK against the independently reviewed
`c0-original155-descriptive-only/1` contract at `5bf6cce22816bc8fd5a7d7bf84cefef87c69e358`,
review delivery `79c450f28a2715e3a5284c8815b49e0b07bd9123`. G1 remains OPEN.
An additive Home/Inspect path reads only the pinned original155 bytes. It does not manufacture a
Workbench execution identity, enter the run catalog or offer comparison/qualification. Existing
execution, P inspection, native replay, comparison and legacy entrypoints retain their interfaces.

The standard-library reader verifies bytes plus contemporary contract/review/profile identities,
then validates explicit conditional key sets, scalar types and nested dimensions. Numeric tokens,
source pointers, source order, present-null and absence remain distinct. Operation-local bytes
feed marker-only plots, literal tables and standalone HTML using the existing Streamlit/Plotly
surface. Rehashes before publication and after rendering/export withdraw the scoped view on any
change. No cache, producer, scientific model, worker or controller is used by this inspector.
The structural profile is contemporary parsing metadata, never a historical producer schema.

Focused software tests and independent exact-candidate Engineering Review precede the separately
authorized formal Verification gate. No contract/scientific change, simulation, qualification,
RBT, frozen campaign or hardware work follows. Draft PR #1 remains unmerged.


## ADR-182 — Thin NMPC Scratch profile, native observers and bounded WORK access

8 November 2026. Primary authorizes NMPC Lab V1 from4f398cf with a graphical-scope amendment.
The editor covers eight existing CostScales fields and one named native disturbance only. A small
source-controlled experiment profile references frozen configuration/vehicle/tire/Planning sources;
versioned documents bind profile hash and scientific revision. Canonical dataclasses remain the
configuration implementation. Broader assumptions/domain and deployment promotion need explicit
scientific review. No alternate configuration framework or general physical/numerical GUI is added.

Scratch mounts the verified48adbdf frozen scientific cache read-only and writes separate disposable
outputs. Original M5-A authorization/evidence stay untouched. Existing worker lease, owner identity,
cancellation, manifest commit and unchanged resource caps are reused. A single flat access document
records the initial three reviewed WORK attempts; after independent PASS only those attempts may
run. Repeatable interactive access needs explicit later Primary acceptance; no per-run immutable
review chains or automatic numerical retries/campaigns are introduced.

Read-only observers retain genuine predictions/packets and the native10ms TVLQR Jacobian/gain
associations without changing its mathematics. Local F=A−BK products/eigenvalues are nominal-packet
lateral diagnostics, not nonlinear/hybrid stability guarantees. Canonical geometry/Planning conversion
produces racing-reference errors at actual recorded progress; raw Frenet and TVLQR-packet errors stay
distinct. Recorded replay never advances a model. Physical error/effort metrics compare controlled
cost treatments; differently weighted objective totals are not performance ranks. Source/evidence
changes withdraw views. No scientific qualification, ROS2 exporter or physical deployment is implied.

9 November addendum: the separate Development Bench35f6fa5 is a read-only presentation reference.
Retained N=8 horizon-node selection, objective breakdown and explicit availability/value classes
extend existing Streamlit/Plotly panels only. No N=4 assumptions, replay interpolation, alternate
scientific runtime or new experiment is adopted. Nominal completion prediction errors retain their
native target/comparison clocks; differently weighted objectives remain explanatory, not rankings.

## ADR-183 — Elapsed browser time for read-only Scratch playback

9 November2026. Replace one-native-sample-per-Streamlit-rerun playback with a small local component
using the existing Streamlit dependency and Canvas2D. Transfer one verified reduced payload per
evidence epoch, then nonce-bearing validity heartbeats. Capture/check the original member hashes
before and after publication; latch invalidation and clear browser data on a missed4.5s lease.
The browser advances display time independently of30fps rendering. Exact native seek/step and
discrete state/command/packet channels remain separate from labelled visual XY interpolation;
known kicks stay discontinuous. No scientific equations, scheduling, optimizer execution, source
cache, accepted configuration or scientific metrics change. Details render on demand, and ordinary
research classification uses a restrained caption. Expanded execution and exporter work stay gated.

## ADR-184 — Separate bounded V2 lap composition, preserving accepted V1 identities

10 November2026. Primary authorizes extended5/10/20s and finite full-lap Workbench development
from accepted511b0a8. Keep all V1 source-hashed producers/launcher/profile/access bytes unchanged.
Use a separate small Streamlit entrypoint and independent finite limits with the existing shared
execution lease and frozen48adbdf source/import guard. Reuse original AsyncRunner, dataclasses,
Planning GP gamma2, N8 NMPC, TVLQR and controlled availability; change only selected duration.
Native two-crossing termination excludes the partial first crossing from s_abs1m and measures one
complete boundary-to-same-boundary lap. No scientific equations or initial-state reconstruction.

Chunk native/derived histories, stream partial plant/preparation/request observations, omit repeated
full Jacobian dumps and reuse the accepted10s-window browser replay. Retained scientific samples
remain complete; display-only reduction does not enter metrics. Four equal-arc spatial sectors,
native-clock prediction association, explicit missingness and controlled-coverage labels replace
no scientific acceptance criteria and introduce no racing score. Independent review precedes one
baseline10s pilot and one pilot/host-budget-gated full lap, without retries. Final Primary acceptance
is required before ordinary repeatable V2 experiments. V1 remains accepted and operational.

V2 corrective addendum: a window-aware transport bridge binds each native replay window to its
own component key/epoch and full evidence anchor, with one payload per presentation operation and
warm validation heartbeats. Run identity and the accepted V1 component/source remain unchanged;
quarantine is shared across a run's windows. Terminal completed/valid pilot evidence with exit0
is required independently of raw coverage; unavailable sector slack remains missing.

## Workbench V2 presentation isolation (2026-11-10)

Keep the reviewed long-run producer/execution/analysis and accepted V1 UI byte-identical. Add a
V2-only engineering presentation layer with a single CSS token source shared by host, Canvas and
Plotly. Copy the accepted native replay clock exactly, retaining browser pacing, native authority,
application clocks, disturbance holds, full artifact checks and run-wide quarantine. Bind bounded
native windows and renderer assets into display epochs; do not cache mutable artifact checks.
Applied front steering is recorded application delta, with an optional separately labelled native
tracker nominal from that request; no hardware ratio is inferred. Offline Planning XY comes only
from the captured immutable source/hash. Full scientific records remain separate from bounded
display payloads. Existing production validators and versioned draft mechanisms remain the only
configuration framework. Include UI assets in the V2 producer inventory without resealing the old
policy or altering its consumed claims/resource gates. See [UI WORK](workbench_v2_ui/WORK.md).

## Final V2 display and resource admission (2026-11-11)

Use the unchanged native replay clock with display-only smooth camera translation/zoom. A client-only
12:1 illustrative wheel ratio maps actual applied delta; it never enters configuration or commands.
Derive horizon reference/error geometry with the original frozen PlanningReference/coordinate/angle
APIs in a bounded read-only process; retain complete source/dependency checks and explicit derived
classification. Cache only immutable captured inputs/results, never mutable evidence checks. Prefetch
one next window and recheck the full anchor at publication; pause at boundaries until verified rather
than inventing elapsed scientific time. Retain nine states/eight intervals and terminal command absence.

Authorize only the Full Lap900s wall/720s CPU profile delta. Preserve the original pilot's profile hash
through a narrowly checked read-only legacy path; new runs require current identity. Explicitly bind
new WORK authority/review/source/profile to exact prior-policy bytes and consumed history. Source and
approved environment preflight precede the one claim. A pending acceptance decision must fail closed;
ordinary repeatable V2 execution remains a separate Primary acceptance transition.

## V2 failed-native read-only recovery (2026-11-11)

Keep normal ingestion strict. Explicit recovery admits only Primary's original run/status/manifest
hash tuple, verifies every member and provenance, retains failed lifecycle and leaves summary absent.
Use an annotated in-memory observation view through the existing renderer/metrics. Fail closed on
epoch or file-membership changes; exclude recovery from controlled comparisons and all execution/
acceptance admission. Convert native NumPy binary floating scalars locally for lap durations; retain
global JSON validation and frozen science. See [recovery WORK](workbench_v2_recovery/WORK.md).

## V2 source-bound manual laboratory admission (2026-11-11)

Retain spent research budgets immutably and separate them from accepted manual experimentation.
Bind conditional one5s smoke and subsequent explicit Primary acceptance to exact reviewed Git
producers, profile, historical policy/evidence and successful smoke. Keep every new experiment's
own immutable admission/configuration/source/host/outcome records; never increment/reset historical
slots for ordinary user clicks. Check full-lap capacity once at explicit launch, under the shared
scientific lease, excluding harmless UI/reference processes. Preserve runtime caps and source guards.
Allow verified complete-enough failed operational evidence to be inspected descriptively without
inventing summary or success. See [operational WORK](workbench_v2_operational/WORK.md).

## WB-M1 uses a separate frozen laboratory

WB-M1 reuses Workbench V2 presentation with a separate journal adapter and
scratch worker. It composes the released M1 wheel with the explicit local
numerical backend and an independently injected frozen V2 plant. Native
journal order governs authority, events and applied commands. Historical
Workbench policies remain attached to their original execution paths.

## WB-M2 keeps optimizer accounting in the laboratory

The exact composer retains its release graph and backend-injection seam.
Experimental weights build an isolated problem and gain builder from the
same frozen classes, with an explicit local backend and distinct run
identity. Lab capture observes the submitted NLP request and tracker outputs.
The microscope reuses the original evaluation expressions after the solve.

## WB-M3 treats vehicle, feedback and timing independently

The experimental runner builds each V2 vehicle side from a validated registry
over the frozen baseline. Track and Planning identity remain shared. State
kicks enter the runner's event queue and observation perturbations enter the
feedback sample path. Logical availability changes completion visibility
while the native M1 coordinator retains release and deadline authority.

## WB-SID fits fixed offline input histories

Workbench SID uses genuine V2 propagation in a straight chart with synthetic
truth separated from the training observation interface. The estimator fits
training records only and reports local sensitivity separately from held-out
prediction and synthetic parameter recovery. Its offline candidate export has
its own identity. SID and racing workers share one execution lock.

## HF-P0 proposes an independent double-track plant (pending Primary review)

Use SlipX L2 as an opt-in reference plant, with the matched V2 bicycle as the
regression baseline and a separately sourced future APEX-specific profile.
First establish bounded body-longitudinal force realization with plant truth and
honest latch history. Stock SlipX actuator characterization and a calibrated APEX
actuator endpoint require distinct experimental identities. See the
[HF-P0 recommendation](workbench_m1_lab/HF_P0_RECOMMENDATION.md).

## HF-W1 isolates higher-fidelity plant execution from controller authority

Use a pinned SlipX L2 patch to solve the existing wheel-demand map at each
RK4 stage. A failed force or domain check rejects the trial without advancing
the committed plant state. Use integer-nanosecond holds and log stage forces
and canonical Frenet truth. Mode B retains the stock upstream actuator model.
The opt-in headless path carries no controller receipts or solver activity.
See the [HF-W1 protocol](workbench_m1_lab/HF_W1_PROTOCOL.md).

## WB-W1 — Unified Workbench integration

Use the pinned M1 native event driver with a source-checked composition for
independent plant and reference selection. The archived replay and wheel
panels read native journal observations and remain available without optional
SlipX. Browser transport reads retained history on a separate display clock.
Use additive scenario and replay adapters so historical worker, V2 renderer
and research evidence identities remain available for audit.
