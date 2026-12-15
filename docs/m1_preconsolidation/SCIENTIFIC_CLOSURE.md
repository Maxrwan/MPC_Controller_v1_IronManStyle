# Milestone 1 scientific closure

Scope is the accepted synthetic controller, the two locally eligible computational
candidates, and the accepted standstill integration in `dc7dab9ed5161d861269c12b28b0bda1ad02ad01`.
Physics V2 executable `2d8697ed5ccb0decc8ec02979328808ae48e1c74` was independently
reviewed and verified before the Primary acceptance checkpoint
`b8d3324fd0135022ab5cc4ea2ad8aba5432061b0`. The accepted operating points are the exact
enriched conservative 5 Hz run and representative gamma-2 geometric 10 Hz run.
Gamma-2 geometric 5 Hz is a feasible observed tradeoff with degraded quality. P4 enrichment
remains unexecuted after its cache admission failure. Computational candidates have their own
5 Hz or completion-driven evidence and do not replace the V2 scope.
[Primary decision](../DECISIONS.md#2026-12-07--primary-acceptance-of-scoped-physics-refinement-v2) ·
[V2 Verification](../physics_refinement_v2/verification_20261206/REPORT.md) ·
[Release identity](../physics_refinement_v2/verification_20261206/RELEASE_IDENTITY.json)

## Shared model, optimizer and feedback

| Subject | Mathematically established or conditional | Evidence and remaining limit |
| --- | --- | --- |
| Plant and predictor | Canonical CG state `[vx,vy,r,e_psi,s_abs,e_y]` in SI, body x forward, y left and yaw CCW. Input is `[delta,a_cmd]`, with `a_cmd=Fx_body/m`. Rigid planar balance gives `vx_dot=a_cmd+r*vy`, `vy_dot=Fy_body/m-r*vx`, `r_dot=Mz/Iz`. Frenet rates are `s_dot=(vx*cos(e_psi)-vy*sin(e_psi))/(1-kappa*e_y)`, `e_psi_dot=r-kappa*s_dot`, and `e_y_dot=vx*sin(e_psi)+vy*cos(e_psi)`. Plant progress stays unwrapped with periodic geometry lookup. Independent NumPy and CasADi implementations share the model, while symbolic shooting freezes preview curvature through each interval and the plant samples geometry along its rollout. | Accepted parity, force balance, and scoped synthetic runs support the formulation. Positive loads, positive Frenet denominator, admitted speed and known input are required. A positive denominator and forward body speed alone do not guarantee increasing progress. The accepted plant requires `vx>=0.5 m/s` with roundoff tolerance. The optimizer uses a 0.01 denominator margin and 0.5–6.0 m/s nominal domain. Level road, quasi-static axle transfer and ideal actuation are assumptions. Low-speed launch, true friction, actuator dynamics, transient load transfer, drag and measured plant fidelity are open. [NumPy plant](../../src/apex/physics_v2/plant.py) · [CasADi model](../../src/apex/physics_v2/symbolic.py) · [Frenet checks](../../src/apex/models/frenet.py) |
| Tire and allocation | With `L=lf+lr`, static loads are `mg*[lr,lf]/L` and the transfer `m*a_cmd*h/L` subtracts from front and adds to rear. Slips are `delta-atan2(vy+lf*r,vx)` and `-atan2(vy-lr*r,vx)`. Per axle `D=mu*Fz`, `Ceff=C0*Fz/Fz0`, `h_alpha=sin(Cshape*atan(Ceff*alpha/(Cshape*D)))` and `Fy=h_alpha*sqrt(D²-Fx²)`. The front inverse enforces the allocated body-x force after wheel rotation. Rear uses its allocated x force directly. | The synthetic combined circle and static stiffness relation follow below. The model is a reduced lateral Magic Formula with analytic force attenuation. Physical combined-slip response, load sensitivity and driven/braked force split await identification. [Tire law](../../src/apex/physics_v2/tire.py) · [Shared profile](../../configs/vehicles/apex_shared_synthetic_v1.json) |
| NMPC | Multiple shooting with 8 × 0.1 s intervals and four RK4 substeps. Stage cost sums weighted errors in `[vx,vy,r,e_psi,e_y]` with weights `[4,4,1,200,200]`, input-reference error with `[25,1]`, and input increments with `[1,0.1]`. Terminal cost is the speed-scheduled lateral quadratic in `[e_y,e_psi,vy,r]` plus `4*e_vx²`. Both boundary slacks pay `1e4*sum(slack)+1e5*sum(slack²)` on all nodes. No progress reward. Shiftable warm starts and terminal weights are numerical design choices. | Enforces initial state, RK4 equalities, nonnegative shooting progress, speed/Frenet checks at nodes and RK4 stages, input boxes, steering increments, positive axle loads and projected longitudinal validity. Track margins use soft node corridors with the 0.08 m tracker allowance. No terminal invariant set, continuous footprint constraint, or obstacle treatment is represented here. [Problem](../../src/apex/control/mpc/problem.py) · [Cost](../../src/apex/control/mpc/cost.py) |
| Admission | The V2 gate checks successful solve and finite raw decision, reevaluates original NLP constraint/equality and variable bounds with tolerances `1e-6` and `1e-8`, respectively, then restores only the first progress to its known value in an owned copy. It reevaluates the same graph, requires exact restored initial progress and checks canonical state, nondecreasing packet progress and downstream domains. Packets also need valid gains, chronology and authority. | An admitted vector supports tolerance-defined feasibility for its original request. It gives no optimality certificate or guarantee that the next request has a feasible solution. The qualification hard stop `max_slack <= 1e-6 m` is separate from the base NLP and its feasibility tolerances. Retained failed and censored histories keep their original disposition. [Admission](../../src/apex/control/mpc/admission.py) · [Controller](../../src/apex/control/mpc/controller.py) · [Admission contract](../physics_refinement_v2/corrective/ADMISSION_CONTRACT.md) |
| TVLQR | At 10 ms sample times, linearize the frozen-preview 10 ms RK4 step with two substeps, keep lateral `[e_y,e_psi,vy,r]` and steering columns, solve a terminal DARE from the last pair, and sweep Riccati backward. The tracker wraps heading error, applies `delta_nom-K*e_lat` and separate `a_nom-Kp*(vx-vx_nom)` with `Kp=1 s⁻¹`, then clips. | This is finite-horizon optimal feedback for the stated idealized lateral linear system and quadratic objective when the terminal solve and recursion exist. Replay observed positive lateral P eigenvalues and small Bellman residuals. Frozen-time eigenvalues and short transition products describe the sampled linearization. Saturation, full-state coupling, timing and switches limit their applicability. [Tracker](../../src/apex/control/trajectory/tracker.py) · [A1-CT analysis](../computation/a1_ct/REPORT.md) |
| Steering and longitudinal application | Shared plant/tracker envelope is ±0.40 rad, 1.0 rad/s and `a_cmd` in [−3,+2] m/s². NLP first and later increments use the request's previous reference and permitted interval. The tracker limits at 10 ms around its preceding input and the actuator boundary must recheck elapsed time from the actual previous latch. Backup applies a rate-compatible proposal from the same acknowledged steering and rounds inside its wire envelope. | The selection check is conditional on a fresh matching latch and no intervening application. Steering magnitude and rate bound the sequence of acknowledged angles if every latch independently enforces both. They do not constrain acceleration increments in the same way, or determine yaw, lateral acceleration or recovery quality. [Tracker](../../src/apex/control/trajectory/tracker.py) · [Backup steering contract](../backup_control_shared/CONTRACT.md#common-steering-at-takeover) |

The force closure follows directly from the source model. Let `q=Fx/D`,
`p=sqrt(1-q²)>0`, `c=cos(delta)>0`, `v=h_alpha*sin(delta)` and
`t=a_cmd/(mu*g)`. The front demand is `c*q-v*p=t`. Inverting the rotation gives
`q=(c*t+v*sqrt(c²+v²-t²))/(c²+v²)` and
`p=(c*sqrt(c²+v²-t²)-v*t)/(c²+v²)`. If `|t|<c`, the second branch has negative
`p` because `c²*(c²+v²-t²)-v²*t²=(c²+v²)*(c²-t²)>0`. The implemented projected
margin enforces that sufficient interior condition. Both axles obey
`Fx²+Fy² <= D²` because `|h_alpha|<=1`, and body-x targets sum to `m*a_cmd`.
At fixed wheel longitudinal force, the zero-slip lateral slope is
`Ceff*sqrt(1-q²)`. The admissible allocation proves a model-domain condition.
Available measured grip and contact forces remain SID questions. [Force closure source](../../src/apex/physics_v2/tire.py)

The ideal lateral Bellman identity is `P_k=Q+K_kᵀ R K_k+Acl_kᵀ P_(k+1) Acl_k`,
where `Acl=A-BK` and `K=(R+Bᵀ P_next B)⁻¹ Bᵀ P_next A`. Along that exact linear
system, `V_next-V=−eᵀ(Q+Kᵀ R K)e`. If the realized next error includes defect
`d` from moving interpolation, coupling, disturbance, clipping or latency, add
`2*dᵀ P_next Acl*e+dᵀ P_next d`. Those terms have no established domination bound.
At a same-state authority change with reference shift `Delta` in a consistent local
angle chart, the jump is
`eᵀ(P_new-P_old)e − 2*Deltaᵀ P_new e + Deltaᵀ P_new Delta`.
Even exact nominal-state stitching only removes the reference-shift terms there.
The A1-CT readback reused methodology at `d284c41ec774e41db2accc92d71a0285f7816a9a`
with a new model applicability assessment. Its observed increases in quadratic tracking energy
and short-horizon amplification do not certify the switched system. [A1-CT Riccati and same-state analysis](../computation/a1_ct/REPORT.md#riccati-candidate-and-finite-time-dynamics)

## Asynchronous authority and architecture-specific evidence

- **Common contract.** Physics and tracking continue while preparation is in flight. A packet's
  finite time coverage, generation, validity and gains govern authority. Completion is distinct
  from activation and application. Existing eligible authority can outlive a failed replacement
  up to its original expiry and other lease limits. Admission uses a 50 ms minimum remaining
  candidate horizon in the closure cases. That is a time budget on an accepted packet. A guarantee
  of future replacement would additionally need bounded preparation, sufficient active coverage
  through handoff, feasible solves and passing handoff checks. There is no such joint bound.
  [Packet and buffer](../../src/apex/control/trajectory/packet.py) ·
  [Runtime protocol](../computation/architecture_closure/RUNTIME.md)
- **A-JIT.** Unrestricted V2 graph, nominal 200 ms schedule with urgent requests and one
  preparation in flight. The nonlinear release-time predictor rolls a cloned tracker with the
  active packet and held/applied anchor to a forecast state, using the rolling latency estimate.
  Actual readiness may differ. A late candidate is sampled/trimmed through the incumbent buffer
  only when still eligible. It does not require ASAP's future left-limit nominal stitch.
  Local gamma-2 nominal and disturbance laps completed in 31.188 s and 31.123 s. Recorded
  periodic misses were 3 and 4, respectively, with minimum tracker-observed reserve 0.460 s.
  The disturbance dwell started 1.380 s after injection.
  [Predictor](../../src/apex/control/trajectory/prediction.py) ·
  [Closure evidence](../computation/architecture_closure/REPORT.md)
- **Time-aware ASAP-R-JIT.** Completion-triggered one-in-flight preparation follows the
  committed future nominal timeline. The first lead is 0.150 + 0.040 s, then median of up to
  five prior successful commit durations (estimator capped at 0.300 s) plus 0.040 s. The release
  fixes the future stitch and its left-limit command and preceding actual nominal knot. First
  steering increment uses `0.9 rad/s * (t_stitch-t_knot)`, including the previous interval at
  an exact knot. The numerical row applies during solve and independent admission. The reserve
  graph uses 80% axle-force utilization and 90% nominal steering, rate and longitudinal
  allowances. Both sides of an internal shooting node are checked under their held input.
  The tire reserve applies at checked endpoints and 16 RK4 stages per interval. A continuous-time
  force bound would additionally need an intersample error/variation bound. Exact nominal state
  stitching gives no physical state-match or gain-continuity guarantee.
  The time-aware symbolic nominal lap completed in 31.090 s and the native disturbance lap
  in 31.091 s. The latter reached qualifying dwell at 1.205 s with 0.620 s minimum active
  reserve and 0.814 rad/s largest handoff yaw error. Its actual disturbance tire utilization
  exceeded the nominal 0.8 reserve. Preserve the earlier unrestricted ASAP-JIT and fixed-lead
  reserve yaw-gate stops. They are evidence of the steering-rate-limited response and limits of
  nominal stitching. [Steering method](../computation/architecture_closure/asap_followup/steering_time/METHOD.md) ·
  [Reserve implementation](../../experiments/a1_closure/reserve.py) ·
  [Native and disturbance evidence](../computation/architecture_closure/prepi_assignment1/REPORT.md)

## Supervisor, Backup and SIRL

The Supervisor patch retains the original seven states and exclusive selection. Normal STANDBY
requests zero, with a bounded, explicitly authorized Backup launch inside STANDBY. Backup uses gap
choice and pure-pursuit steering with obstacle and curvature speed cap, then clips
`Kp*(v_ref-v_wheel)` using independent signed wheel speed. RECOVERY, clean nominal return,
SAFE_STOP, ESTOP and rearm use the accepted interlocks. The selection lease is bounded by
original observations and authority, including authenticated native input. Stopping and physical
command expiry depend on the application endpoint. The scalar Backup fixture has a nonnegative
speed update for nonnegative references and `Kp*dt<=1` under its held scalar law. The coupled
`r*vy` term and actuation dynamics invalidate extrapolating that invariant to physical motion.
The 0.75 s speed threshold, 1.76 s takeover and 0.852 m travel are scalar software observations.
They leave coupled alignment, actual yaw and stopping open. [Launch contract](../standstill_launch/CONTRACT.md) ·
[Backup contract](../backup_control_shared/CONTRACT.md) · [Scalar verification](../standstill_launch/VERIFICATION.md)

SIRL is an advisory reference overlay. Lateral uses a periodic compact-support basis for learned
offset to the nominal line. Velocity fits a squared-speed contour subject to geometric/proxy
feasibility and data gates. Acceleration adds `Phi_a(s)*w_a` to advisory feedforward force/mass,
keeps nominal velocity for acceleration-only composition, and uses a disposable shadow braking
proposal. The backend checks basis and parent/reference lineage, validates candidate admission
before retention, and returns the exact parent at zero weight. This provides a conditional
software identity property with disabled learning and unchanged parent. It supplies no physical
feasibility certificate for an overlay nor closed-loop improvement guarantee. Historical lateral
controlled offline improvement was 46.56% RMS against the fixed-mismatch comparator with the
timing criterion failed. Velocity arms were gated no-ops. Acceleration has focused software
verification and zero genuine efficacy trials. [Lateral evidence](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/8945c2a6a69de5a601a5def86886068f3afd16c5/docs/sirl_w1_b/WORK.md) ·
[Velocity evidence](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/8945c2a6a69de5a601a5def86886068f3afd16c5/docs/sirl_w2_a/WORK.md) ·
[Acceleration backend](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/8945c2a6a69de5a601a5def86886068f3afd16c5/docs/sirl_w2_b1/WORK.md)

## Open properties and acceptance effect

| Unestablished property | Practical implication | Gate affected |
| --- | --- | --- |
| Recursive feasibility or full-domain robustness | A feasible request can be followed by an inadmissible solve, late stitch or expired packet. There is no invariant terminal set or certified tube. | The theorem need not precede scoped synthetic acceptance. Correct inhibition and accepted fault-case behavior do. Any physical envelope that relies on robust feasibility needs separate qualification or bounded fallback evidence. |
| Global, orbital or hybrid closed-loop stability | Tracking errors can amplify and different authorities can switch with distinct reference, gains and force requests. The existing dwell is an eligibility timer. | No theorem is required for scoped synthetic acceptance. Failed prescribed transition or recovery tests block that acceptance. Physical operation needs envelope-specific evidence and a separate decision. |
| Collision avoidance, robust invariance or guaranteed physical stop | Soft center corridor, gap geometry, travel accounting and expiry omit swept body, unobserved interval motion and actual stopping distance. | Collision safety and stop performance block physical qualification. Synthetic runs still require their prescribed center/domain/lease and stopping checks. |
| Timing-independent handoff and sustained real-time execution | Pi computational replay may expose late/expired work, with full closed loop still sensitive to timing and actual plant motion. | Blocks architecture acceptance and timing-dependent synthetic integration evidence until the target and closed-loop gates pass. Physical timing/actuation qualification is separate. |
| Physical model validity and SIRL efficacy | Unmeasured plant parameters and untested overlays can alter response. | Physical model validity blocks physical qualification. SIRL efficacy blocks optional learned-mode approval and is outside disabled-baseline synthetic acceptance. |

The [SID plan](SID_PLAN.md), [verification matrix](SYNTHETIC_VERIFICATION.md) and
[Pi readback procedure](PI_RESULTS.md) assign the evidence required at each remaining gate.
