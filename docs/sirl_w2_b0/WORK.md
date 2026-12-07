# SIRL-W2-B0 — advisory acceleration learning preparation

**WORK_COMPLETE_PENDING_REVIEW. Diagnosis and design only; no acceleration-learning backend,
controller trial, cache regeneration or W2 budget spending. Acceleration efficacy is untested.**

Reviewed SIRL: `107d0b9b4b0e647e3fab18b8066b59bbce9683be`; branch `codex/sirl-w1`.
Exact legacy: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
Exact Physics V2 candidate: `2d8697ed5ccb0decc8ec02979328808ae48e1c74`.
[Source inspection and hashes](SOURCE_AUDIT.md), [retained-data diagnosis](diagnosis.json),
[measured overlays](retained_diagnosis.png), [reproducible assessment](diagnose_retained.py).
No migration, frozen-source edit, objective/gain/horizon change or removal of squared-speed SIRL.

## Retained-data diagnosis

Four W2-A complete baseline recordings were checked, scoring their second laps. Original and
retained lateral geometries are denoted A/B here. At codriver decision samples with actual
combined utilization >0.8, the following quantities reproduce exactly between repeats:

| Quantity, mean unless specified | Original geometry A | Retained lateral B |
|---|---:|---:|
| Decision samples in this diagnostic region | 110 | 89 |
| Actual minus Planning body speed [m/s] | +0.229191 | +0.246738 |
| NMPC nominal minus Planning at actual station [m/s] | +0.233694 | +0.250579 |
| Actual minus NMPC nominal body speed [m/s] | −0.004503 | −0.003841 |
| Nominal force/mass input [m/s²] | −0.072405 | −0.067979 |
| Longitudinal feedback correction [m/s²] | +0.004503 | +0.003841 |
| Resulting applied input at next 5 ms latch [m/s²] | −0.067902 | −0.064138 |
| Front longitudinal / lateral utilization | 0.056117 / 0.846195 | 0.039074 / 0.838180 |
| Body-rotation term r·vy [m/s²] | +0.137998 | +0.143818 |

The region above is diagnostic, not the empty W2-A learning mask (19/17 spatial utilization
trigger stations; zero stations pass all original learning gates). Every original no-op remains.
There was no acceleration clipping: requested input equals nominal plus feedback and the recorded
next-latch input. Current held input and the 5 ms later application are aligned separately.

The codriver closely follows NMPC's nominal speed even when that speed exceeds Planning.
This locates most recorded excess in nominal-versus-Planning tracking, rather than a large
codriver tracking deficit. Both complete references supplied **a_ref=0 everywhere**. Planning's
body-speed gradients reach −0.5655/+0.4372 s⁻¹ (A); the corresponding computed zero-sideslip
feedforward spans −0.7832/+0.5776 m/s². Those calculated values were never executed.
Lateral tire demand dominates the utilization peaks; adding braking at the peak can consume
remaining combined-grip reserve, motivating upstream action rather than direct actuator bias.
The non-negligible r·vy term also prevents equating body-speed derivative with force demand.

Pure replay of the frozen preview arithmetic on saved packet initial states finds nominal-node
versus preview-station differences up to +0.2786/−0.1763 m (A), +0.2766/−0.1555 m (B).
The resulting Planning-speed phase contribution reaches 0.0832/0.0818 m/s in magnitude across
all reconstructed horizon nodes. At codriver decision time its RMS is much smaller:
0.000120/0.000113 m/s. These are **reconstructed previews**, not separately persisted original
preview telemetry. The report does not assign causation to preview phase or isolate model error.

The cost supplies a structural path for changing braking preference, but these constant-zero
reference data contain no intervention from which acceleration-reference sensitivity can be
identified. Earlier braking, lower utilization and improved tracking remain hypotheses.

## Common reference contract

Both revisions use preview row 10 in the identical soft term
`R_a (a_cmd − a_ref)²`; R_a=1 and speed-error coefficient=4 in the retained configuration.
Changing the reference by δ changes this stage term by
`R_a[−2δ(a_cmd−a_ref)+δ²]`. This alters the optimizer's preference, not its constraints,
feasibility checks or command authority. The tracker follows the optimized packet with unchanged
`a_requested = a_nominal − k_p(vx−vx_nominal)`, k_p=1 s⁻¹ here.

Use `a_ref(s)=a_base(s)+Phi_a(s) w_a`, coefficient units m/s². The external channel is net
body-longitudinal force/mass: `a_cmd=dot(vx)−r*vy` in both current models. Let
`σ=(vx cos(e_psi)−vy sin(e_psi))/(1−k_center*e_y)>0` and `q_x=vx/σ`.
A longitudinally consistent nominal provider satisfies
`a_base=vx'(s) σ−r*vy=z'(s)/(2q_x)−r*vy`, z=vx².
This is not general path-tangential acceleration.

| Selected nominal provider | Required adapter behavior |
|---|---|
| Legacy omitted or explicit channel | Preserve its exact zero or declared force/mass channel. |
| Geometric feedforward | Under explicit vy=0/body-heading=course assumptions use `v v'/q_geom`, `q_geom=(1−k_center e_y)/cos(e_psi)`; qualify interpolation, seam and bounds. This provides longitudinal consistency, not full tire/yaw equilibrium. |
| V2 enriched reference | Preserve its supplied vy/r/body-heading/steering and `vx' σ−r vy`; validate original binding and mathematical gate. Do not replace it by the geometric shortcut. |

An immutable overlay delegates speed and every other nominal field and adds only a_ref to a
copied sample dictionary. At zero weights return the selected nominal provider unchanged.
Fingerprint provider/model/geometry/basis separately; changing provider or basis requires reset
or separately reviewed transfer. Keep w_a distinct from lateral weights and w_v (m²/s²).

**V2 certificate boundary:** passing a duck-typed wrapper directly to `compose` would skip its
`isinstance(EnrichedReference)` parent check. The future adapter must explicitly validate and
compose the original nominal parent first, then admit/attach the advisory overlay separately.
Its manifest must state **modified advisory reference: physical consistency NOT CERTIFIED**.
Never mutate the parent cache, impersonate EnrichedReference or inherit its physical certificate.
This is a proposed adapter contract, not implemented cross-controller integration.

## Proposed initial law — one acceleration-learning pipeline

Reuse M310 periodic cardinal cubic basis placement (h≈0.5 m, support≈2 m), with a new acceleration
channel identity. Keep Planning velocity and lateral weights fixed. Only w_a is persistent
learned state in this arm; a temporary squared-speed field is a proposal aid.

From two eligible complete laps, define a new, prospectively reviewed acceleration-demand mask:
repeatable positive body-speed excess together with excessive combined demand and significant
repeatable target error. Retain source/chronology/coverage/repeatability gates. Unlike W2's
speed-learning mask, it must admit excessive speed; this is a **new proposed eligibility rule**,
not retrospective relaxation of W2-A. Suggested floors: utilization >0.8; lateral error
>max(2 mm,5×scatter); speed excess >max(0.005 m/s,5×speed scatter), same sign on both laps.
Require error scatter ≤0.1 mm and utilization pair difference ≤0.03. No demand gives a no-op.

Form a bounded nonnegative squared-speed proposal ρ from repeated positive
`min(vx_1²,vx_2²)−v_base²`, capped at 0.25 m²/s² and weighted by the new mask. Reuse the existing
regularized constrained W2 QP/propagation to fit this **disposable shadow proposal**, leaving
its algorithm and the commanded velocity unchanged. From its smooth derivative propose
`t_a(s)=min(0,−ρ'(s+ell)/(2q_x,base(s)))`, with a fixed periodic upstream shift ell.
The shift acts on a periodic proposal, not on fabricated seam observations. The derivative
amplifies short-scale noise; basis resolution, derivative bounds and conservative projection
remain necessary. If the shadow QP or reference checks fail, retain the previous reference.

Reuse of W2's geometric feasibility bounds is qualified for the initial legacy case. A V2
adapter must supply its enriched nominal σ/q_x and qualify the shadow bounds separately;
the original zero-sideslip certificate is not a V2 force-feasibility certificate. This remains
a V2 implementation prerequisite, not an assumption that the existing geometric bounds transfer.

For the acceleration increment solve one constrained regularized fit:

```text
min_Δw  ||Phi_a Δw − gamma_a t_a||²_W + lambda_a ||Δw||²_2
w_next = w_current + Δw
W = spatial quadrature normalized by lap length
lambda_a = eta_a trace(Phi_a.T W Phi_a)/M
```

The basis is dimensionless; both residual terms have units m²/s⁴. Use a QP/linear-system
solver, never an explicit inverse. Regularization penalizes the increment; accumulated correction
is limited separately. Proposed research settings for Primary review: gamma_a=0.25, eta_a=0.01,
ell=1 m, per-update |Δa_ref|≤0.10 m/s², accumulated |a_ref−a_base|≤0.25 m/s²,
|correction'|≤0.10 s⁻², |correction''|≤0.20 m⁻¹s⁻². Initially bound each Δw in [−0.10,0] and each accumulated weight in [−0.25,0]
(m/s²), giving a sufficient nonpositive field bound; enforce reconstructed continuous bounds, nominal-plus-correction input
bounds and model-specific reference admission. These are proposal limits, not identified vehicle
capabilities. Planning's +0.65/−0.85 m/s² geometric limits remain unchanged and are not silently
reinterpreted as force/mass limits. The accepted model/controller command domains remain authoritative.
Use smooth scalar backtracking before testing, preserving the basis; no Gaussian post-filter,
pointwise output clipping, actuator correction or post-trial rescue tuning.

This is a physically motivated **reference-fitting heuristic**, not the gradient of closed-loop
tracking loss. Negative reference increments need not produce negative actual command increments;
response can be coupled, delayed or locally unfavorable. Basis C2 smoothness applies to the
correction; total smoothness inherits the selected nominal provider. No convergence claim follows.

For optional paired mode D, `z_new=z_base−ρ` gives geometric
`a_new−a_base=−ρ'/(2q_geom)` only when that zero-sideslip geometry is fixed. It includes positive
downstream recovery. Generally recompute `q_x,new`, r_new and vy_new, using
`a_new=(z_base'−ρ')/(2q_x,new)−r_new vy_new`; V2 needs a new separately validated enriched package.
With unchanged target speed, upstream shift and removal of the positive edge, mode C is
intentionally advisory and dynamically inconsistent with the original nominal state derivative.
NMPC must restore feasible dynamics. Its negative periodic bias can be counteracted elsewhere
by the optimizer; it has no periodic-energy or pointwise-speed guarantee. Do not call C a
consistent velocity/acceleration pair or transfer a nominal certificate to it.

## Minimum next implementation and focused test plan

Backend implementation is proposed, not performed in B0. A subsequent bounded implementation
would add a source-independent acceleration core, nominal-provider/overlay adapter, continuous
admission/lineage record and narrow execution/observation adapters under `experiments/sirl`.
The core receives validated aligned arrays and nominal q_x/bounds, not controller or cache objects.
Reuse the existing basis evaluation, shadow QP and source-pinned worker mechanics; do not alter
lateral/velocity learning or either frozen controller. Inspect V2 in its own pinned runtime;
no branch merge is needed. Prioritize legacy for the first demonstration because its exact
baseline/composition is retained; V2 compatibility is presently source-contract analysis only.

| Focused checks before any later trial | Required result |
|---|---|
| Units, basis, constraints | Exact reconstruction/derivatives/seams, negative increments, bounded accumulated fields, noisy/empty signal no-op or rejection; no copied lateral-unit limits. |
| Both source pins, all nominal providers | Zero-weight behavior unchanged; only preview row 10/cost reference changes; speed, geometry, controller bounds, horizon, objective weights and TVLQR unchanged. |
| Physical semantics | `vx' σ−r vy`, geometric special case, signed ρ derivative/upstream shift; no equality between general tangential acceleration and force demand. |
| V2 provenance | Parent validated before overlay; stale/mutated cache and certificate laundering rejected; source/cache bytes unchanged. |
| Record authority/chronology | Complete native support, reference/provider/configuration identities, decision and latch times, actual held input; no padded observations. |
| Progression | Independent health, signed response, no-op/rejection rollback, paired reproducibility, exact ledger accounting and hard scientific stops. |

Record original Planning, nominal and realized velocity; actual preview positions/rows; optimized
packets; nominal/reference/requested/applied acceleration; feedback, r/vy and geometry; axle
longitudinal/lateral/combined utilization with source eligibility. Synthetic forces are not physical
telemetry. No physical estimator is added. Validate source, plant, controller, timing and initial
protocol comparability. Preserve host deadlines and inherit applicable unchanged timing/chronology
checks; controlled offline evidence cannot qualify measured real-time or physical execution.

## Bounded numerical protocol — proposal only

A/B/C below are new causal configurations, distinct from W2-A's geometry labels. Freeze the
legacy source, original geometry/zero lateral weights, mu 0.25 plant/nominal stiffnesses and
existing controlled timing. Planning velocity stays unchanged in A/B/C.

| Stage | Proposed comparison and gate | New attempts |
|---|---|---:|
| A | Reuse the two exact W2-A original zero-a_ref complete baselines only after authority/composition reconciliation. | 0 |
| B | Geometric nominal feedforward without learning: existing 18–31 m health section with approach/preview/exit, then two complete laps. Stop for any independent health/nondegradation failure. | 3 |
| Direction | Derive one candidate from complete B observations; freeze mask, weights and limits. Test equal/opposite bounded advisory probes against B's health pilot. These are sign diagnostics, not partial-lap learning or retained updates. Stop for adverse, unresolved or unrepeatable response. | 2 |
| C | Two full laps with that admitted acceleration-learning candidate; velocity target and all other composition fixed. Compare C to B to isolate learning; A to B measures nominal feedforward. No tuning or second candidate. | 2 |
| D, optional | Consistent velocity plus acceleration, new package/admission and its own repeated baseline/candidate comparison. Deferred to separate review/allocation; not squeezed into C's budget. | 0 now |

Propose at most **7 new attempts / 2,400 s** including preparation, subject to future Primary
authorization and measured-throughput admission. This fits within the unchanged remaining W2
2,476.739142 s / 8 attempts; **none is allocated or spent by B0**. Retain existing per-trial
resource limits; no borrowing, reset or model/force clipping. If evidence reuse fails, stop for
review rather than silently add replacement attempts.

Before future dispatch, freeze B's new acceleration-demand region. Suggested first-C retention:
positive speed-excess RMS improvement >max(0.005 m/s,2×baseline scatter), target-error RMS
improvement >max(0.1 mm,2×scatter), fixed-region utilization P95 improvement
>max(0.005,2×baseline pair difference), repeatability and every existing independent health,
tracking peak/P95, clearance, steering/activity, peak/near-saturation and ≤5% lap-time-penalty
gate. Empty demand is a valid no-op. Short probes cannot establish global response; full repeated
results remain mandatory. These are prospective proposals requiring Primary approval.

**Primary decisions:** approve the nominal provider/legacy-first composition; approve the new
acceleration eligibility rule, shadow-proposal use, negative-only policy and numerical limits;
approve the V2 parent-validation/uncertified-overlay boundary; approve a later implementation and
exact experimental acceptance/budget before any execution. Optional paired D needs separate review.

The retained-data assessment asserts packet/feedback decomposition, force/utilization identities,
repeat equivalence, exact source bindings and all 138 W2-A indexed files unchanged. Optimizer,
controller, model derivative/step/diagnostics and simulator execution were denied. No future
backend tests or scientific Verification were run. Ledgers remain W1 1,807.435470 s /13 and
W2 1,123.260858 s /6, byte-identical. Workbench, estimation, safety development, deployment and
independent Verification remain outside scope. Stop here for Engineering Review.

The [derived-data archive](evidence.json) contains the four retained-record diagnoses, arrays,
logs and validation record. Original native recordings remain in the unchanged W2-A archive.
