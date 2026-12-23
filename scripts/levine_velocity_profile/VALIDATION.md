# Levine offline reference validation

The variable profile spans **1.0355–6.0000 m/s**. The nominal lap estimate is
**19.752 s**, versus **62.766 s** for the delivered 1 m/s line. Lap time integrates
the SDK's nominal zero-sideslip progress rate over the full period. It is a
reference calculation.

| Check on the reloaded reference | Observed | Limit or remaining margin |
| --- | ---: | --- |
| Body-longitudinal reference speed | 1.0355–6.0000 m/s | At least 0.5355 m/s above the model floor. Reaches its 6 m/s ceiling. |
| Spatial acceleration, SDK progress convention | −2.4152 to +1.5975 m/s² | 0.5848 m/s² braking and 0.4025 m/s² drive margin against −3 and +2 |
| Spatial acceleration, reconstructed offset metric | −2.4127 to +1.5962 m/s² | Also within −3 to +2 m/s² |
| Lateral point-mass demand | 2.9377 m/s² peak | From signed racing-line curvature and speed |
| Combined point-mass demand | 3.7604 m/s² peak | 6.5293 m/s² below the level-road μg budget of 10.2897 m/s² |
| SDK geometric steering magnitude | 0.394720 rad peak | 0.005280 rad below 0.4 rad |
| SDK geometric steering rate | 0.898362 rad/s peak | 0.101638 rad/s below 1 rad/s |
| Derived nominal yaw rate | −0.26446 to +1.90529 rad/s | Uses the same interpolated speed and signed curvature as SDK preview |
| Lap seam | 6.0000 m/s and zero one-sided spatial acceleration | Shared endpoint in the periodic loader, with a flat speed interval on each side |

The Task 007A cyclic forward/backward squared-speed method was reused on the
endpoint-excluded SDK grid. The curvature and steering-rate caps use the
delivered linear geometry channels. Acceleration and rate checks account for
the centerline-to-racing-line distance conversion. For conservatism, the
generator uses the smaller of the reconstructed offset-curve metric and the
SDK preview metric and checks both after serialization. The rate, longitudinal
and combined demand calculations use the existing shared-configuration
reserve factors of 0.9, 0.9 and 0.8, respectively. The original 0.5–6 m/s
domain applies. The check uses 32 subdivisions per cell, including both
one-sided slopes at knots. It is a sampled offline test. The linear speed
interpolant permits acceleration jumps at interior knots. Jerk and actuator
response were outside this reference calculation.

The SDK schema carries only `s_track_m,e_y_ref_m,e_psi_ref_rad,kappa_ref_1pm,v_ref_mps`.
Frozen preview derives `r_ref = v_ref * kappa_ref` and assumes nominal zero
sideslip. Its adapter supplies a zero native acceleration target under the
existing contract. Spatial acceleration is the derivative of the chosen speed
along the line. In V2, `a_cmd = F_x_body/m = d(v_x)/dt - r*v_y`.
Even with nominal zero sideslip, sourcing the spatial derivative as a native
target would change the SDK contract. The derivative is therefore evaluated
offline and is absent from the runtime CSV.

## Geometry and physical limitations

**Local steering limitation.** The preserved line reaches |κ| = 1.261608 m⁻¹
at centerline progress 40.865545 m. The SDK's steering surrogate
`atan(wheelbase * κ)` passes its angle bound there. Applying the rear-no-slip
kinematic model at the actual CG instead gives
`atan(wheelbase * |κ| / sqrt(1 - (lr * κ)^2)) = 0.403296 rad` at the same
point, above the 0.4 rad steering limit by 0.003296 rad. Slowing cannot fix
this discrepancy in the no-slip CG geometry. This is a limitation on exact
geometric tracking under that model. Dynamic slip and transient behavior in
V2 require separate assessment. The aggregate friction check cannot establish
individual axle force balance, V2 steering feasibility, clearance under
tracking error, or closed-loop behavior. The prior cause of braking remains
unproven. The profile reaches the model ceiling, with zero upper margin where
it does so. Existing lower and upper runtime gates still apply.

## Source and compatibility

Control base `507288434a612bdde7ed20f3997e527dd09e72f9` delivers the pinned
original SDK archive named in the README. Its installed track definition,
centerline and boundaries match the pinned Simulation export byte for byte.
The Gym `vehicle.json` is identical. The effective SDK shared vehicle profile
differs only by its SDK profile ID and its eight rather than four prediction
substeps. The standalone Simulation `constant_1mps_v1` asset is a distinct
geometry export (CSV SHA-256 `66ba1606ae965866f2f0a95fa58fde98de38187b572875d20bf790952da7a63f`).
The SDK uses the footprint-restored asset present at the Simulation handover
path `handover/mpc_current/payload/runs/planning_mpc_integration/phase01_planning/integration/`
(CSV SHA-256 `5766760c2bc85f0475bb8a82266be489bd50632154ce5343d0670750f79f0180`).
All four geometry/progress fields, track files and Gym configuration in the
derivative are preserved from the effective SDK. The source wheel, RK4×8
prediction graph, bounds, clock and controller code are preserved.

Repackaging binds the new asset and provenance in the SDK's nested checksum
chain, composition-manifest anchor and existing IPC reference identity. The
historical bounded smoke evidence applies to the original reference. Its
progress and speed neighborhood does not qualify this full-lap profile. The
package is for a separately authorized synthetic Planning–Control experiment.
