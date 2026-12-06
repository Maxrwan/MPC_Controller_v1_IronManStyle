# Authoritative parameter ownership

`configs/sim_ready/v2/corrective/parameter_ownership.json` is the machine register. Values remain
separate; an approximate mapping or recent report is not authority to substitute prediction parameters.

| Set | Owner / meaning | Current disposition |
| --- | --- | --- |
| A - APEX prediction | Primary/Control synthetic profile: m2kg, Iz0.025kgm², L0.30m, lf=lr0.15m, h0.04m, Cf=Cr45N/rad, mu1 | Authoritative; unchanged |
| B - actual Simulator | Simulation's deployed equations, origin and parameter dictionary | Unknown; must be supplied |
| C - upstream reference | Pinned Gym: m3.74, I0.04712, lf0.15875, lr0.17145, h0.074, mu1.0489, C_Sf4.718, C_Sr5.4562 | Source-confirmed upstream defaults only |
| D - historical mapping | Phase7 analytical prediction equivalence: L0.3302, Cf94.27424262155307, Cr100.94891169196734 with mapped mass/inertia/offsets | Historical context, not actual plant identity |
| E - integration/actuator/experiment |100Hz feedback/tracker/application,10Hz nominal,100ms availability; explicit externalcaps and physical actuator settings | Owned separately;1m/s reference is no actuator cap |
| F - unconfirmed | ModifiedCGblend, actual PID/buffer/caps/observations, AMD64binaries, startup andmotion owner | Explicit unknowns, no guessed defaults |

Upstream C_Sf/C_Sr are normalized coefficients under its equations, not dimensional axle stiffness.
The Phase7 archive's selected IPOPT tolerances1e-9 are not adopted. Selected options remain tol1e-7,
acceptable_tol1e-6 and all other effective options in the authoritative V1 profile. Q=[4,4,1,200,200],
R=[25,1], inputincrement=[1,0.1], slacklinear1e4/quadratic1e5, N8/dt0.1/fourRK4substeps and the
existing terminal schedule remain. TVLQR retains Q=[100,100,4,1], R25, dt0.01 and longitudinalgain1/s.

Original source/profile/resource admission is reused. The numerical factory matches all effective
configuration against the frozen profile, checks imported source origins and records vehicle/profile
hashes. The external ZIP is extracted outside the active import path; its native/src/apex is never
imported and its historical benchmark is never executed. See external_materials.json for ZIP/PDF and
member hashes; see external_reference_comparison.json for byte and semantic comparisons. Track
geometry/boundary/YAML bytes match the existing resources; external corrected reference CSV/manifest
bytes differ and do not replace the admitted1m/s reference. No research candidate or simulator-aligned
prediction proposal is promoted in this task.
