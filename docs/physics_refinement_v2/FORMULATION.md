# APEX PHYSICS-REFINEMENT-V2 mathematical reference

Version `physics-refinement-v2.1`. **Experimental synthetic formulation.**
Primary accepts this mathematical direction for continued development; scientific
freeze remains pending. The [corrective admission contract](corrective/ADMISSION_CONTRACT.md)
restores only the first optimized progress coordinate to the known NLP initial
progress after raw feasibility checks, then independently revalidates the complete
decision. It changes no equation, measured state, canonical validation or solver
tolerance. The authorized conservative and representative numerical programs are
now complete. Final independent review and [scoped formal Verification](verification_20261206/REPORT.md)
pass on exact scientific source2d8697ed5ccb0decc8ec02979328808ae48e1c74.
Primary subsequently [accepted and froze the scoped synthetic reference](acceptance_20261207/README.md)
on2026-12-07, with the acceptance record distinct from the exact executable source.
This changes no equation, runtime default or historical release;
the [original closure results](gamma2_20261205/RESULTS.md) retain their WORK-stage history.
This document owns the V2 mathematics; historical specifications continue to own
legacy reproduction. The mission authorization is implemented on a branch from
SIM-READY-V1 `840df0c0d31173791c7f22ded70e2763ef8dcf34`, whose ancestor is the
frozen scientific baseline `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
No accepted release is replaced. [Validation protocol](VALIDATION_PROTOCOL.md),
[results/disposition](WORK.md), [historical index](EVIDENCE_INDEX.md),
[modeling register](DEFERRED_MODELS.md) and [integration contract](INTEGRATION.md)
provide the evidence and remaining obligations.

## Experimental selection proposed after representative validation

No mathematical equation or parameter in this reference changes at closure.
Proposed exact source: `2d8697ed5ccb0decc8ec02979328808ae48e1c74`, with
[all configuration identities](gamma2_20261205/FREEZE_PROPOSAL.json) and a
[minimal formal Verification plan](gamma2_20261205/VERIFICATION_PLAN.md).
Retain corrected front-force rotation, reduced Pacejka/circle, the one authoritative
SID-ready synthetic registry, N8/dt0.1/RK4x4, current terminal penalty and TVLQR,
progress disabled, and existing nonlinear A delay predictor pending later A1.

The independently confirmed conservative comparison supports the exact enriched
reference at 5 Hz in that scope: lateral/prediction RMS improve 62.2248%/14.3774%,
mean iterations worsen 1.5483%, satisfying the unchanged adoption policy.
Representative gamma-2 P1/P2/P3 each completed two laps and passed their scientific
and evidence gates. Revised V2 at 10 Hz improves whole-run lateral/prediction RMS
28.1265%/17.4303% over the legacy complete configuration, with a 1.1843% speed-RMS
degradation. This compares different synthetic plants, not measured tire accuracy.

Prefer **10 Hz geometric for this gamma-2 Planning reference**: 5 Hz reduces
preparations 49.1987% but worsens lateral/prediction RMS 20.0468%/35.9734%, with
larger subsequent technical-section errors, six urgent releases (two immediate,
four deferred) and one skipped
planner opportunity. Both frequencies pass hard gates; no retrospective frequency
threshold or adaptive switching policy is introduced. The intended universal 5 Hz
preference is therefore narrowed to supported conditions. No operational default
or external contract is changed.

The single unchanged gamma-2 enriched-cache method failed at an inadmissible
acceleration trial near s0.599858 m. P4 is NOT_RUN_INFEASIBLE and adoption is
inconclusive; six roots completed, all later generation/dense diagnostics are
censored. This is not proof that no admissible root exists. No alternate guess,
speed, path, tire setting or generator was attempted. The terminal formulation
showed no demonstrated incompatibility requiring a change in these completed
cases; this is numerical support, not stability certification.

Maximum observed combined utilization is 0.896671; physical/near-limit claims
cannot extend beyond observed demand. All results remain synthetic, under the
declared imposed latency and startup conventions. Physical SID, drivetrain/tire
assumptions, estimation, robustness transfer, hardware and stability obligations
remain deferred as recorded below and in the modeling register.

## Scientific foundation and inspected sources

Classifications used below: **LAW** (mechanics/geometry), **THEORY** (control or
numerical theory), **LITERATURE APPROXIMATION**, **SYNTHETIC ASSUMPTION**,
**EXPERIMENTAL SELECTION**. Agreement between NumPy and CasADi establishes
implementation consistency, not physical accuracy. No measured APEX tire,
drivetrain, inertia or geometry has been inferred.

1. Rajamani, *Vehicle Dynamics and Control*, project PDF, inspected ch.2
   sec.2.3, printed pp.27-29, Eqs.(2.19)-(2.25); ch.13 sec.13.5, printed
   pp.365-366, Eqs.(13.15)-(13.18); sec.13.7 printed pp.379-380,
   Eqs.(13.43)-(13.46), and sec.13.9 printed pp.385-386. Local PDF pages
   54-56, 392-393, 406-407, 412-413. In particular, (13.18) supports BCD as
   small-slip stiffness. Its tire sign/notation must be mapped to APEX's
   positive force-generating slip convention. The full front-wheel force
   transformation below is derived from a planar rotation, not attributed to
   Rajamani's small-angle lateral-only bicycle.
2. Liniger, Domahidi, Morari, *Optimization-Based Autonomous Racing of 1:43
   Scale RC Cars*, OCAM 36(5), 2015, pp.628-647, [author preprint](https://arxiv.org/abs/1711.07300),
   sec.II.A, preprint pp.4-5, Eqs.(1d-f),(2a-b); sec.II.B, Eq.(3).
   The reduced lateral law is adopted as a functional form. Their identified
   rear-drive motor/tire coefficients, neglect of load transfer, and treatment
   of combined slip are **not** copied as APEX physical facts. They assume no
   front longitudinal force; APEX retains an explicit synthetic two-axle allocator.
3. Rawlings, Mayne, Diehl, *Model Predictive Control: Theory, Computation,
   and Design*, project PDF, sec.2.4.2, printed p.114, Assumption 2.14,
   local PDF p.162, inspected visually. [Author's current edition](https://sites.engineering.ucsb.edu/~jbraw/mpc/MPC-book-2nd-edition-5th-printing.pdf)
   has the same assumption at printed p.114 / PDF p.164. Sec.2.4.5 addresses
   time-varying problems. The terminal conditions below are a review checklist,
   not a proof that this implementation satisfies them.
4. Milliken & Milliken, *Race Car Vehicle Dynamics*, project scanned PDF:
   accessible; preface printed p.iv inspected visually. It emphasizes matching
   analytical models with instrumentation and tire data. No numerical
   coefficient or numbered equation is attributed to uninspected scanned pages.
   Rajamani and the author preprint provide the inspected equation sources.

The project copies remain under `/Users/marwansaber/Grad_proj/References/`;
no copyrighted books are redistributed. Classical RK4, discrete LQR and the
DARE/Riccati recursion below are standard numerical/control theory; their
APEX discretization, weights and scheduling are engineering selections supported
only by the studies indexed separately.

## Coordinates, state and external input

**LAW / established contract.** The body frame is centered at CG, x forward,
y left, z/yaw counterclockwise. Positive steering turns left. World coordinates
are planar SI. The canonical state is

`x = [vx, vy, r, e_psi, s_abs, e_y]`,

with units `[m/s, m/s, rad/s, rad, m, m]`. `e_y` is left of the track centerline,
`e_psi = psi_body - theta_track`, and `s_abs` is unwrapped centerline progress.
Both `vy` and `r` remain independent dynamic states. The control is

`u = [delta, a_cmd]`, units `[rad, m/s^2]`,

where **a_cmd = (sum of body-longitudinal tire forces)/m = dvx/dt - r*vy**.
It is neither wheel-frame longitudinal-force sum/m nor the body-coordinate
speed derivative. Positive/negative values request net forward/braking force.
This meaning is preserved exactly. The kinematic model's different input
meaning is unchanged and must not be mixed with this interface.

Mass m [kg], yaw inertia Iz [kg m^2], lf,lr,h [m], L=lf+lr [m], gravity
`g=9.81 m/s^2` and friction coefficient mu [1] describe a level-road synthetic
bicycle. All configured vehicle values are synthetic or explicitly unknown;
[the versioned registry](../../configs/vehicles/physics_refinement_v2.json)
is authoritative for this candidate. Axle stiffness is aggregate [N/rad],
never a single-wheel value. Parameters and model identities bind every cache.

## Slip angles and tire selection

**LAW kinematics / LITERATURE APPROXIMATION constitutive relation.**

`alpha_f = delta - atan2(vy + lf*r, vx)`

`alpha_r = -atan2(vy - lr*r, vx)`.

Slip angles are radians in the wheel frames; positive alpha generates positive
wheel-lateral force. `atan2` preserves the established forward-speed convention.
No denominator regularization or wheel-speed state is introduced. The admitted
forward domain is vx>=0.5m/s; the prediction fidelity sample covers 1.1-5.5m/s,
not a new qualification of every point near 0.5m/s.

For axle i, define

`K_i = K_i0 * Fzi/Fzi0`, `D_i = mu*Fzi`,

`B_i = K_i/(C_i*D_i)`, `h_i(alpha)=sin(C_i*atan(B_i*alpha))`,

`Fy_pure_i = D_i*h_i(alpha)`.

K is stiffness [N/rad], D [N], B [1/rad], C [1]. This separates cornering
stiffness from the similarly named Pacejka shape factor C. `dFy_pure/dalpha(0)
= B*C*D = K_i`. Nominal Kf0=Kr0=45N/rad and mu=1 are the existing synthetic
anchors. Front and rear C are independently configured; C=1.3 is a **synthetic
design assumption**, studied over [1,1.6], not a fitted literature coefficient.
The empirical functional form is literature-supported; those numerical shapes
are not claimed to be measured or representative of the eventual car.

For C=1 the curve is monotonic. For 1<C<=1.6 the peak occurs at
`alpha_peak=tan(pi/(2*C))/B`, and the large-slip limit is
`D*sin(C*pi/2)`; symmetric post-peak decline is possible. These tails describe
the chosen synthetic law, not demonstrated drift validity. E=0 and zero shifts
are selected because there is no identifying evidence for a curvature factor,
camber or asymmetry; adding them would introduce unidentifiable parameters.
Normal-load proportional stiffness and peak amplitude are provisional: they
make B load-independent at fixed mu and imply no sublinear tire load sensitivity.

**Alternatives and selection.** Historical tanh uses
`Fy=A*tanh(K*alpha/A)`, `A=sqrt((mu*Fz)^2-Fx^2)`. It is smooth, bounded and
retains K as the combined small-slip slope; its constitutive shape has no fitted
tire interpretation. The Fiala/parabolic-brush comparison uses

`Fy = K*tan(alpha) - K^2/(3D)*abs(tan(alpha))*tan(alpha)
      + K^3/(27D^2)*tan(alpha)^3`, for `abs(tan(alpha))<=3D/K`,

and `Fy=D*sign(alpha)` beyond sliding. This is Rajamani's parabolic-brush
form after substituting the low-slip stiffness and APEX sign convention.
It provides an interpretable adhesion/sliding transition and no post-peak tail;
its branch and `abs` give different higher-derivative behavior from the smooth
reduced MF. The linear low-slip law `Fy=K*alpha` is the unsaturated reference,
not a feasible racing model. These alternatives are evaluated in retained
force slices only. One V2 production candidate is maintained: reduced MF/circle.
Legacy classes/configurations remain available solely for historical reproduction.
No data currently establish superior *physical* tire accuracy for any option.

## Combined forces and exact force-demand closure

**LITERATURE-inspired envelope / APEX HYBRID ENGINEERING APPROXIMATION.**
For a specified wheel-frame longitudinal force, use

`A_i=sqrt(D_i^2-Fxi^2)`, `Fyi=A_i*h_i(alpha_i)`.

This guarantees `Fxi^2+Fyi^2<=D_i^2`. The combined small-slip slope becomes
`K_i*sqrt(1-(Fxi/D_i)^2)`, unlike the legacy tanh law. It is a force-demand
friction-circle approximation, **not** a calibrated combined-slip Magic
Formula, longitudinal-slip model or drivetrain. A friction ellipse would need
separately justified longitudinal/lateral capacities. No such data exist.

Complete front-axle wheel-to-body rotation gives

`Fxf_body = Fxf*cos(delta) - Fyf*sin(delta)`,

`Fyf_body = Fxf*sin(delta) + Fyf*cos(delta)`.

The rear wheel axes align with the body. Blindly retaining
`Fxf+Fxr=m*a_cmd` would violate the external meaning. Instead define the
synthetic allocator in **net body x**:

`lambda_f=Fzf/(Fzf+Fzr)`, `Fxf_body=lambda_f*m*a_cmd`,

`Fxr=(1-lambda_f)*m*a_cmd`.

This is a documented internal allocation change. Normal-load proportional
wheel forces and normal-load proportional body projections are distinct.
It retains the idealized allocator's intent and exact external input contract;
no physical torque split is asserted. Rear-only compensation or a wheel-sum
input would be alternatives, but would change the allocator or input semantics.

The coupling `Fxf*cos(delta)-h_f*sqrt(Df^2-Fxf^2)*sin(delta)=Fxf_body`
is an implicit algebraic relationship if written directly. The selected hybrid
has the following explicit solution. With

`t=a_cmd/(mu*g)`, `c=cos(delta)`, `s=sin(delta)`,

`v=h_f*s`, `H=c^2+v^2`, `rho=sqrt(H-t^2)`,

`Fxf = Df*(t*c + v*rho)/H`,

`A_f = Df*(c*rho - t*v)/H`, `Fyf=h_f*A_f`,

`Fxr=Dr*t`, `A_r=Dr*sqrt(1-t^2)`, `Fyr=h_r*A_r`.

Derivation: set q=Fxf/Df and p=A_f/Df>=0. Solve `c*q-v*p=t`
and `q^2+p^2=1`. Selecting the positive p branch yields the formulas.
The sufficient admitted domain `abs(t)<c`, c>0 ensures `c*rho-t*v>0`:
`c^2*rho^2-t^2*v^2 = H*(c^2-t^2)>0`. Consequently the positive-capacity
branch is unique there and solves the original unsquared equation. The other
quadratic branch has negative capacity and is excluded. This is an exact
algebraic elimination for the chosen approximation, not another approximation.
It requires elementary functions, with no online nonlinear root solve.

The implementation uses the analytic A_f expression rather than subtracting
nearly equal squares. `abs(t)<= (1-1e-4)*cos(delta)` provides a strictly positive
projected-demand reserve; 1e-4 is a numerical-domain assumption, not a tire
safety margin. It is **not** the actual front wheel Fx utilization. The actual
wheel ratios and combined utilization are separate diagnostics. Absolute values
and force norms in those reported utilizations are nondifferentiable at zero;
they are not differentiated as NLP constraints. The admitted dynamics/force
closure is smooth. No clipping
or smooth extension is used to disguise infeasible demand.

## Loads and Newton-Euler balances

**LAW balances / quasi-static SYNTHETIC ASSUMPTION.** Level-road pitch balance
with no angular pitch acceleration gives

`Fzf0=mg*lr/L`, `Fzr0=mg*lf/L`,

`Fzf=Fzf0-m*h*a_cmd/L`, `Fzr=Fzr0+m*h*a_cmd/L`.

Loads [N] sum to mg; acceleration unloads the front, braking loads it. The
acceleration driving transfer is the inertial acceleration projected on body x,
`dvx/dt-r*vy=a_cmd`, not `dvx/dt`. Because body-force demand is preserved exactly,
load transfer stays explicit: evaluate loads, then normalized tire laws, then
the analytic allocation. A wheel-sum input would couple actual body acceleration
back into these loads and require an additional solution/approximation.
Injected load models must conserve mg and provide positive actual/static loads.
Pitch dynamics, lateral transfer, banking, grade and aero downforce are absent.

Planar Newton-Euler mechanics give

`dvx/dt = (Fxf*cos(delta)-Fyf*sin(delta)+Fxr)/m + r*vy`,

`dvy/dt = (Fxf*sin(delta)+Fyf*cos(delta)+Fyr)/m - r*vx`,

`dr/dt = [lf*(Fxf*sin(delta)+Fyf*cos(delta))-lr*Fyr]/Iz`.

The Coriolis signs follow differentiation of velocity in a rotating body frame.
The front moment arm is lf along body x, so the **body lateral** front force,
including the longitudinal force's steering projection, generates yaw moment.
At delta=0 the transformations reduce to identity and the usual bicycle balances
are recovered with the selected tire law. Steering reversal together with
(vy,r,e_psi,e_y) reversal mirrors lateral/yaw motion. Asymmetric lf/lr/stiffness
require no symmetry assumption. Tire and force diagnostics explicitly distinguish
wheel and body forces. `fx_total` reports actual total body x, not wheel Fx sum.

Evidence: `test_physics_v2.py`, `model_analysis/rotation_ablation.json`, independent
CasADi parity and before/after slices. Rotation-only tanh evidence uses an
**offline** scalar inverse, isolating the rotation/allocation correction from
the new tire constitutive law; it is not a second supported controller model.
These tests establish force bookkeeping and numerical consistency only.

## Frenet kinematics and integration

**LAW geometry.** With track curvature kappa [1/m] at wrapped s,

`d=1-kappa*e_y`,

`ds_abs/dt=(vx*cos(e_psi)-vy*sin(e_psi))/d`,

`de_y/dt=vx*sin(e_psi)+vy*cos(e_psi)`,

`de_psi/dt=r-kappa*ds_abs/dt`.

Require d>1e-3 in the plant, with the existing stronger d>=0.01 NMPC guard.
Progress is not racing-line arc length. Body heading and course heading only
coincide when beta=atan2(vy,vx)=0. No small-beta approximation is made here.
Center-boundary constraints do not certify the footprint or continuous sweep.

**THEORY / EXPERIMENTAL SELECTION.** Held-input classical fourth-order RK4 is
`k1=f(x,u)`, `k2=f(x+h*k1/2,u)`, `k3=f(x+h*k2/2,u)`,
`k4=f(x+h*k3,u)`, `x_next=x+h*(k1+2k2+2k3+k4)/6`.
The independent plant retains 5ms steps and samples geometry at each stage;
NMPC retains dt=0.1s with four RK4 substeps, freezing sampled curvature within
each shooting interval. TVLQR uses 0.01s with two substeps; delay prediction
uses steps up to 5ms with interval-start curvature sampling. These geometry
semantics are unchanged and explain nonzero variable-curvature residuals.
Only equivalent geometry handling should give roundoff transition parity.
DOP853 with tight tolerances supplies an independent numerical-fidelity reference.
Neither RK4 nor stage constraints prove continuous-time constraint satisfaction.
Computational optimization or reduced integration resolution is deferred.

## Offline reference preprocessing and cache

**APEX approximation / EXPERIMENTAL SELECTION pending lap evidence.** Planning
provides a fixed racing line, its course/tangent heading `chi`, curvature kr,
body-longitudinal speed vx(s), and optional force-demand feedforward. It does
not provide a measured body heading or sideslip. For beta!=0,

`V_path=vx/cos(beta)`, `vy=vx*tan(beta)`,

`psi_body=chi-beta`, `e_psi_body=e_psi_course-beta`.

The prototype solves a bounded two-variable nonlinear quasi-steady equilibrium
for beta(s),delta(s), setting `dvy/dt=dr/dt=0` at each station using V2 mechanics.
For this equilibrium `r=V_path*kr`; with fixed vx(s),

`sdot=V_path*cos(e_psi_course)/(1-kappa_track*e_y_ref)`,

`a_ref=(dvx_ref/ds)*sdot-r*vy_ref`.

The last equation enforces longitudinal dynamics at sampled nodes and uses
Planning's speed derivative rather than inventing a=0 when absent. Between
stations, periodic cubic interpolation introduces a further measurable defect.
The local equilibria do **not** imply that the resulting varying reference has
zero lateral/yaw acceleration: generally beta_s and r_s are nonzero. Complete
residual evaluation uses `f(x_ref,u_ref)-x_ref_s*sdot` for all six channels,
with longitudinal, lateral and yaw force consistency reported separately.
The yaw defect remains a limitation. Full spatial reconstruction and constrained
trajectory-consistency optimization are alternatives, required only if this
simpler approximation proves insufficient; they are not automatically added.

Preprocessing is offline before movement, within the forward model domain;
no standstill solve is attempted. Only periodic interpolation occurs during
racing. The 11-row MPC preview already supports vy,r,body-heading,steering and
longitudinal feedforward. Legacy providers still produce the original geometric
pseudo-reference. V2 providers supply explicit enriched fields; progression
uses both vx and vy. Path/speed are never optimized or altered to hide infeasibility.

The cache binds the exact Planning channel/manifest content, track SHA, all
vehicle parameters, independent tire configuration, preprocessing version and
grid. A payload checksum detects corruption; cache admission rejects changed
identities. Model changes require a preprocessing version update and regeneration.
The grid and periodic channels are validated, including dense midpoint tire and
steering checks; value and first-derivative seams agree by periodic construction.
A checksum is integrity evidence, not scientific approval. Gaps in physical
parameter/Planning truth remain external to this cache.

## NMPC objective, constraints and terminal disposition

**APEX engineering design, supported historically, newly tested only as stated.**
N=8, dt=0.1s, horizon=0.8s; current direct multiple shooting, IPOPT backend,
exact Hessian/default options and shifted primal warm start are retained.
The nonlinear symbolic predictor is injected independently of the plant.

With `e=[vx-vx_ref,vy-vy_ref,r-r_ref,e_psi-e_psi_ref,e_y-e_y_ref]`,

`Q=diag(4,4,1,200,200)`, `R=diag(25,1)`, `W=diag(1,0.1)`,

`J=sum_k[e_k'Qe_k+(u_k-u_ref_k)'R(u_k-u_ref_k)
        +(u_k-u_(k-1))'W(u_k-u_(k-1))
        +1e4*sum(slack_k)+1e5*||slack_k||^2] + J_terminal`.

Slack penalties also apply at the terminal node. Progress reward stays zero.
The numerical weights carry the reciprocal squared SI units needed to form
compatible scalar costs; they are design penalties, not energy. Increment
penalties are not input-derivative penalties and are not rescaled by changing
release frequency. Costs/constraints/prediction dt stay fixed at 5Hz release.

Multiple-shooting equality is `x_(k+1)=RK4(x_k,u_k,kappa_preview_k)` with measured/
predicted application state x0. Constraints retain speed 0.5..6m/s, steering
|delta|<=0.4rad, force demand -3..2m/s², steering increment <=0.1rad per prediction
interval, positive axle loads, Frenet denominator, nonnegative corridor slack,
and the 0.08m tracker margin. Actual runtime feedback uses its 100Hz rate clamp.
Bounds come from the configuration; these numbers describe the baseline fixture.

For V2 the projected longitudinal-domain constraint is `abs(a/(mu*g*cos(delta)))
<=1-epsilon`, with epsilon=1e-4. A conservative input box
`abs(a)<=mu*g*cos(delta_max)*(1-epsilon)` keeps every optimizer trial in the
square-root domain for all admitted steering and slip, including line-search
trials; existing axle-load boxes preserve positive loads. This extra box is
inactive under baseline -3..2m/s² limits. It is an explicit conservative domain,
not an assertion that all physically possible combinations are represented.
The circle envelope is then guaranteed analytically; independent NumPy validation
checks realized wheel/body diagnostics. State domains remain guarded at RK4
stages, not only shooting nodes. Trial-state vx may leave its physical domain
before convergence; the smooth symbolic transcription remains defined there,
but acceptance requires the original domain checks. No softened tire feasibility.

Terminal cost is retained:

`J_terminal=z'P(vx_ref_terminal)z+4*(vx-vx_ref)^2`,

`z=[e_y,e_psi,vy_error,r_error]`.

P is the existing 100Hz DARE schedule from a reduced, static-load, linear lateral
bicycle at 1,2,3m/s, interpolated entrywise and clamped outside that range.
No terminal set/equality exists. The nominal-straight V2 small-slip lateral
linearization has the same leading stiffness terms, but on curved trajectories
rotation, combined demand, load transfer, lateral/longitudinal coupling and
saturation change the relevant local dynamics. The 100Hz terminal design does
not match the 0.1s shooting interval; up to 6m/s scheduling is clamped.
These are limitations of a useful historical penalty, not hidden stability facts.

A 0.1s Riccati schedule covering 0.5..6m/s would improve design consistency but
change penalty magnitude and potentially the short-horizon tradeoff. A local
reference linearization is more faithful but adds state/reference dependence
and may not admit a stabilizing reduced four-state DARE everywhere. A terminal
controller/region requires admissibility, positive invariance (or its time-varying
counterpart), `Vf(f(x,kf))-Vf(x)<=-ell(x,kf)`, recursive feasibility and compatible
handoff/delay assumptions. None is established for APEX. A simple terminal
tracking penalty is theoretically honest but lacks evidence of improvement here.
Historical scale 0/.5/1/2 results favor keeping scale1 over removing the penalty.
This assignment therefore retains the terminal formulation pending evidence;
it does not add a restrictive terminal constraint or claim a full stability proof.
Poincare/Floquet/hybrid analysis is deferred as authorized.

## TVLQR, longitudinal feedback and asynchronous prediction

**THEORY recursion / APEX reduction and scheduling.** At each 100Hz nominal
sample, differentiate the V2 RK4 map by AD, then select lateral indices
`[e_y,e_psi,vy,r]` and steering input to obtain A_k,B_k. Frozen nominal vx,
longitudinal force and geometry are scheduling data, not independent dynamic
states in this reduced feedback design. Terminal P solves the local discrete
DARE at the final packet sample using the same lateral weights as before:

`Q_lqr=diag(100,100,4,1)`, `R_lqr=25`,

`K_k=(R+B_k'P_(k+1)B_k)^(-1)*B_k'P_(k+1)A_k`,

`P_k=Q+A_k'P_(k+1)A_k-A_k'P_(k+1)B_k*K_k`.

Steering is `delta=delta_nom-K_k*e_lateral`, with heading error wrapped,
actuator bounds and elapsed/rate limits. Longitudinal feedback remains
`a=a_nom-kp*(vx-vx_nom)`, kp=1/s. It tracks body speed, not course speed or
kinematic acceleration. V2 changes all Jacobians through the injected model;
there is no legacy-tire gain preparation in a V2 composition. Retaining the
lateral/longitudinal separation is an approximation: cross-coupling and constrained
feedback saturation are not captured by independent LQR/P gains. Controlled
mismatch/disturbance evidence bounds observations only.

Architecture A uses the existing nonlinear closed-loop delay predictor with
the same V2 symbolic derivative and tracker/configuration. It advances state
under held/predicted feedback during preparation; it never observes future
commands/readiness. Packet interpolation remains linear in unwrapped state,
with zero-order-held controls/gains; it is not an exact nonlinear dense flow.
The active accepted packet continues tracking while the planner is busy;
missed fixed release opportunities are skipped, with no catch-up and no paused
physics. Urgent replan, packet authority/acceptance/reserve and handoff semantics
remain unchanged. Planner misses and tracker/application misses stay separate.

The original experimental release preference was 5Hz (200ms). The closure proposal
retains that frequency for the validated conservative enriched scope, and prefers
10Hz for the representative gamma-2 geometric reference after the observed tradeoff.
TVLQR is 100Hz. The SIM-READY external contract stays 50Hz for genuine feedback/
application, with held intermediate calls as previously documented. Internal
AsyncRunner cases do not qualify that external contract for V2. Neither 5Hz nor
complete preparation is claimed qualified on Raspberry Pi. Original Pi results
show why IPOPT-only timing is insufficient; see the evidence index.

## Implementation ownership and limits

NumPy: `apex.physics_v2.plant.DynamicBicycleV2`; CasADi:
`apex.physics_v2.symbolic.SymbolicBicycleV2`. They share configuration and standard
kinematics/integration infrastructure, not the tire/body-force implementation.
`apex.physics_v2.composition.compose` passes one explicit model identity to NMPC,
delay prediction and TVLQR, and independently constructs the plant. It admits
separate plant parameters for controlled mismatch. Legacy classes, release
manifests and historical benchmark/vendor copies are not silently redefined.
The fallback linear design is a small-slip approximation with its inherited
1..3m/s domain; V2 experiments fail closed on any fallback rather than treating
it as independently qualified V2 recovery. See the deferred register and
integration contract for the remaining GUI, external engine and Pi obligations.

All experimental support is synthetic. No physical accuracy, deployment readiness,
recursive feasibility, formal stability or real-time guarantee follows from this
candidate. Independent Engineering Review and exact-revision Verification are
required before scientific adoption or a frozen release.
