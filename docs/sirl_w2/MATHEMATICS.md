# SIRL-W2 mathematical and reference contract

W2 is offline software WORK. Controller source `48adbdf64d492592d15e23c917aca71fa58aa8a5`,
the accepted loader, the W1 lateral learner and all historical evidence remain unchanged.
Equations below are APEX adaptations, not sourced ILC convergence guarantees.

## Coordinates, units and acceleration

The manifest defines `v_ref_mps` as **body-longitudinal velocity**, not centerline progress.
The racing preview fixes nominal `vy=0`, `r_ref=v_ref*kappa_ref`, and advances
`ds/dt = v_ref*cos(e_psi_ref)/(1-kappa_centerline*e_y_ref)`. It explicitly represents a
geometric zero-sideslip reference, not a steady dynamic equilibrium.

For the fixed offset curve `p(s)`, let `D=1-kappa_centerline*y` and
`q=||dp/ds||=sqrt(D²+(dy/ds)²)`. Public centerline station is integrated arc length.
When heading equals the path tangent, `q=D/cos(e_psi_ref)`. At zero nominal sideslip,
path speed equals body-longitudinal speed and `ds/dt=v/q`. Therefore

```text
z0(s) = v_original(s)^2
z(s)  = z0(s) - Phi_v(s) w_v
v(s)  = sqrt(z(s))
a_t(s) = (dv/ds)(v/q) = z'(s)/(2q(s))
```

`w_v` and reconstructed reductions have units m²/s²; `Phi_v` is dimensionless,
`Phi_v'` has units 1/m, `q` is dimensionless and `a_t` is m/s². Lateral coefficients
remain in metres. Both channels have independent identities and vectors.

For the actual dynamic model, `dot(vx)=a_cmd+r*vy`, where `a_cmd=Fx_total/m`.
Neither `dot(vx)` nor actual tangential acceleration generally equals `a_cmd`.
**W2 does not write derived `a_t` into the acceleration pseudo-reference.** Omitted
`a_ref_mps2` still samples zero. Explicit zero is preserved; a nonzero existing
pseudo-reference is rejected for separate review. Preview, load transfer and force allocation
are unchanged. Audit source: frozen `planning_reference/reference.py`,
`planning_reference/speed_polynomial.py`, `control/mpc/preview.py`,
`models/vehicle/dynamic_bicycle.py`, and `track/centerline.py`.

## One increment QP and physical propagation

Reuse the existing periodic cardinal cubic basis at approximately 0.5 m spacing: 310 velocity
weights on this track. Each basis has four-knot support, overlapping continuously through
the seam. This initially resolves the same local regions as W1. Coarser placement is not
introduced without evidence. Basis placement, width or count changes require explicit zero
reset; coefficient transfer is absent. Zero velocity weights call the old reference builder
directly, preserving the lateral-only package and velocity interpolant byte for byte.

For fixed geometry and prescribed positive acceleration/braking magnitudes, solve once:

```text
min_delta  (1/N)||Phi_v delta - desired_reduction||² + lambda_v ||delta||²
lambda_v = eta_v trace(Phi_v.T Phi_v/N)/M, eta_v=0.01

0 <= delta_i <= 0.25 m²/s² per update  [conservative sufficient restriction]
v_min² <= z0 - Phi_v(w_v+delta) <= z_geometry_cap
-2q a_brake <= z0' - Phi_v'(w_v+delta) <= 2q a_accel
```

The implementation uses constant prescribed capability magnitudes, a supported special case
of spatial bounds. No vehicle capability is identified or silently inferred. Geometry caps
also restrict lateral demand and geometric steering rate; steering magnitude is geometry-only
and cannot be repaired by slowing. A conservative aggregate acceleration-circle surrogate
reserves the larger longitudinal capability before allocating lateral demand. It is not a
proof of per-axle force balance, tire utilization or closed-loop feasibility.

Starting at zero, nonnegative coefficient increments and the nonnegative partition-of-unity
basis guarantee `0<=Phi_v*delta<=0.25`, nonnegative cumulative reduction, and ideal-profile
reduction-only order continuously. This sufficient restriction sacrifices some representational
freedom but avoids thousands of redundant active field-order constraints. The actual delivered
speed must additionally remain below both the previous delivered and original profiles; this
is independently certified after serialization, never inferred from coefficient signs alone.

Every constraint interval splits at the original/previous speed, geometry, centerline and
basis knots. Degree-elevated Bernstein controls give sufficient affine whole-cell constraints
on squared speed and its spatial derivative. Lower bounds on both
geometric `q` and the preview-equivalent metric account for the existing approximate heading
convention. Raw centerline polynomials bound curvature through the pinned arc-length mapping.
The QP propagates braking upstream and acceleration recovery downstream in this same update.
It may attenuate an unrepresentable desired reduction; it never waits for another lap to
discover a known braking-distance restriction. Periodic constraints include the track seam.

The increment constraint reserves 2e-5 m²/s² below its 0.25 ceiling for serialization error;
the actual delivered increment is still checked against 0.25. Numerical residual checks use
2e-8 in each stated SI constraint channel. A parent contour is certified before solving,
including no-op proposals; an invalid parent is not silently repaired into an eligible baseline.
The QP also reserves 1e-6 m/s² inside each acceleration/braking limit for export; the delivered
profile is checked against the original prescribed capability, without relaxing that gate.

The existing OSQP dependency solves this convex fixed-geometry QP; no matrix inverse is formed.
Only a solved status with independently checked constraint residual is admitted. Tiny negative
solver roundoff is projected to zero within the same residual tolerance, and every constraint
is rechecked afterward. Iteration-limit and inaccurate-solve statuses remain rejected. Increment
regularization limits change, not accumulated slowing; reduction-only learning cannot undo
earlier accepted slowing except explicit rollback. This is a projected demand approximation,
not the gradient of the actual coupled tracking problem. No complete vehicle-dynamics convexity,
monotonic tracking improvement or global convergence claim follows.

## One conservative demand signal

Use two comparable, full, native-supported, offline-eligible laps at the same reference and
plant composition. Let `rho_rep=min(rho_1,rho_2)` be observed combined axle utilization.
Require same-sign repeatable lateral error above max(2 mm, five times measured scatter),
error scatter <=0.1 mm, utilization difference <=0.03, realized body speed within 5% of
commanded speed, and nontrivial curved-path demand `v²|kappa|>=0.5 m/s²` in both laps.
Only where `rho_rep>0.8`, propose

```text
desired_reduction = min(0.25, 0.25*v_previous²*max(0,1-0.8/rho_rep))  [m²/s²]
```

The local `rho~v²` approximation is a heuristic for fixed curvature, not a sensitivity model.
Steering magnitude/rate, yaw response, lateral velocity/force acceleration, requested/realized
speed and actual force commands remain diagnostics. Steering activity or speed error alone
does not establish excessive speed demand. Nonpositive/invalid utilization, unsupported
timing scope, incomparable laps or poor repeatability reject the signal. No qualifying evidence
returns an exact no-op. All thresholds are provisional research choices requiring Primary review.

Combined tire utilization and force-derived lateral acceleration come from the **synthetic
plant**. Physical telemetry could supply pose, body velocities, yaw rate, measured steering
and its rate, and commanded speed; utilization requires independently validated sensing or
estimation that is not implemented here. There is no online identification mechanism.

## Serialized contour and coupling

`sqrt(z0-Phi_v*w_v)` is generally not cubic. Export a periodic C1 cubic Hermite approximation
through the loader's already-supported `speed_polynomial.json` format; CSV speeds agree with
that polynomial. At most eight local refinement levels bound speed approximation error to
1e-6 m/s and squared-speed spatial-derivative error to 1e-8 m/s². Export knots closer than
1e-7 m to an original knot are omitted to avoid unstable Hermite divided differences; the
basis is unchanged and every true original/basis breakpoint remains in certification.
Reload with unchanged strict PlanningReference, then certify every span: original/previous
speed ceilings, minimum speed, squared increment, asymmetric acceleration/braking, curvature,
steering rate, aggregate grip surrogate, basis export residual and explicit C0/C1 joins/seam.
No sampling-only overshoot claim is made. Floating numerical allowances are recorded; this
is conservative polynomial analysis, not independently verified interval arithmetic. Failure
rejects the package and leaves retention to the previous accepted reference.
Ideal squared speed remains C2; delivered speed is periodic C1. Higher derivative/jerk
qualification is not claimed.

Modes are disabled, lateral-only, velocity-only and combined. A velocity update fixes lateral
geometry; a changed lateral geometry requires new admission rather than silently reusing its
velocity certificate. Velocity changes also invalidate empirical response assumptions behind
previous lateral weights. Combined testing freezes the lateral weights and evaluates actual
tracking anew. History forbids simultaneous changes of both vectors and distinguishes reference
admission from scientific retention. The offline `velocity.prepare.prepare` function composes
comparable demand observations, the QP and actual package admission into a proposed reference,
an exact no-op or an indexed rejection. It never executes a controller or retains a scientific
iteration. This WORK creates no numerical execution entry point.

Implementation API references: [OSQP Python interface](https://osqp.org/docs/interfaces/python.html)
and [SciPy polynomial conversion](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BPoly.from_power_basis.html).
No published ILC guarantee is transferred to this new velocity signal.
