# HF-W1 prospective verification protocol

Primary accepted HF-P0 at `77b9ee7dbcb597e6bb8af584e430f564a0903126`. Apply this
protocol to the reviewed WORK revision and SlipX L2 at
`468490f5cf46386ad9fce463336deedd559b6912`. Use the shipped
`reference_1_10` RWD/spool vehicle and sponge/carpet pairing. The reference is
provisional. The campaign measures numerical and interface behavior.

## Admission

Use the headless M1 plant laboratory. Controllers, publication ports and receipt
state are absent from this path. Start only after independent review of the
implementation and prospective criteria. Reserve each trace in an append-only
ledger before launch. The exact matrix in `higher_fidelity/cases.py` contains
17 traces with a 0.600 s maximum. Stop on an unexpected outcome and retain partial
artifacts. Two cases are expected to reject without committing an interval. The
budget counts those attempts, repeat and refinement. A fresh directory is
mandatory. The three unused slots are outside the matrix.

The combined case uses a seeded rolling state and short braking command, selected
using algebraic feasibility probes rather than time-evolving pilot traces.
An additional seeded state exercises force-unavailable rejection inside the M1 box.

## Prospective criteria

| Check | Criterion |
| --- | --- |
| Force matching | Absolute Mode A residual ≤ 1 µN at k1, k2, k3, k4 and the accepted endpoint. The tolerance is below 3e-8 of vehicle weight, yet above roundoff in the force-map search. A maximum of 66 evaluations per stage covers one direct trial, 33 grid points, and 32 bisections. A target with no certified crossing/solution is rejected with the best trial retained. |
| Force and moment identities | Independent four-wheel rotation gives body forces within 1e-10 N and yaw moment within 1e-10 N·m. Reconstructed acceleration including resistance and body transport agrees within 1e-10 m/s². Reconstructed yaw acceleration agrees within 1e-10 rad/s². Front axle unloads with straight positive Mode A force and loads during braking. Left/right turn changes yaw and lateral signs with matching magnitudes. |
| Contact budgets | Per-wheel loads and force limits are nonnegative and total load agrees with 3.5 × 9.80665 N within 1e-10 N. For positive loads, the independent recomputed ellipse utilization is ≤ 1+1e-12. At zero load the force must vanish and utilization is unavailable. An unload invalidates a stage. Combined braking must retain at least one feasible braking stage flagged saturated. |
| Actuation and motion | Mode A steering ≤ 0.4 rad with a 1 rad/s limit at each stage and endpoint, excluding only 1e-12 roundoff. B stock road angle respects the same travel and the upstream 10 rad/s rate at endpoints. B shows different commanded/achieved steering during the step and different demanded/realized body force in straight operation. All integrated and projected state values are finite. |
| Rejections | Low speed rejects with domain status. The seeded combined force shortfall rejects with force-unavailable, finite candidate forces, saturation and a force error larger than 1 µN. Their clocks remain at zero, with no committed plant interval. No equivalent input or receipt can be generated from either outcome. |
| Clock and frame | Every scripted command hold starts at its integer-ns event. Substeps cover each interval contiguously within the ceiling, including a non-zero off-grid remainder in each straight trace. Each accepted substep has four RK stages plus endpoint. Left/right cases mirror truth with ≤ 1e-8 absolute mixed-unit deviation. The closed-chart case crosses the lap seam with increasing unwrapped progress and finite heading/lateral error. |
| Determinism and refinement | Repeat the identical Mode A straight fixture after reset and require byte-identical journals on the same build. Compare half-step traces at every common event endpoint. Component bounds for `[vx,vy,r,e_psi,s_abs,e_y]` are `[0.002,0.002,0.008,0.001,0.001,0.001]` SI. These are engineering screening bounds, not convergence-order claims. They keep discretization error small relative to the 1 m/s-scale transients, the 0.16 rad step and the Workbench’s decimetre-scale tracking checks. |
| Preservation | Compare protected files to the accepted parent. Validate the baseline source manifest, pinned wheel readback and focused headless baseline/Frenet tests with optimizers inactive. Mode B readback must preserve a raw stock step within the admitted domain. |

Use upstream RK4 with at most 1 ms and split at Workbench-style event boundaries.
Mode A evaluates the ideal rate-limited angle at each stage. The body force
identity is enforced by selecting the existing demand passed to SlipX’s two load
passes. Stock B uses the upstream drivetrain and servo. For both modes the
adapter is forward-only at the CG and wheel level. The scope covers the stated
local Frenet charts and no track-boundary or vehicle-geometry acceptance.

Report exact build and reviewed source, raw stage logs, rejected trials, metrics
and plots. Use an independent readback to reconstruct forces and check the
prospective limits. Finish at Primary review. HF-W2 is a later authorization.
