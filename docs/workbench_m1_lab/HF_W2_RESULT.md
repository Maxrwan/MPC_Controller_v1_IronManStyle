# HF-W2 · Closed-loop admission blocked by prediction discretization

**BLOCKED_BEFORE_CLOSED_LOOP**. The independent Engineering Review confirmed
the stop on exact qualification revision
`ba27b4d0abbbe3f09714bd4eaad28022fe143f71`. The prospective protocol and the
qualified numerical findings are complete. The A1/A2 controller runner,
discrete steering adapter, and closed-loop performance work stopped at the
prerequisite. The ledger shows **0 smoke attempts, 0 lap attempts and 0
closed-loop worker-wall seconds**. [Prospective protocol](HF_W2_PROTOCOL.md) ·
[Attempt ledger](hf_w2_evidence/attempt_ledger.json)

## Regeneration, parameter matching and startup

The Task 007A generator uses the accepted control points, periodic spline
geometry, six fixed Gaussian apex treatments, and a 0.05 m maximum sample
spacing. Its cyclic pass estimates curvature demand with **1.5 m/s²** lateral,
**0.4 m/s²** acceleration and **0.6 m/s²** braking envelopes, then respects its
**3.0 m/s** sample speed cap. These are historical fixture settings. Task 007B
gamma-1 preserves the generated geometry and speed, with the original
serialized values. Neither generator consumes mass, inertia, CG height,
wheelbase, steering, tire stiffness or friction. The code contains no
parameter-to-speed or performance calibration for the SlipX vehicle. The
regenerated reference uses the original algorithms and settings. Its track
and CSV match the historical package byte for byte. Its manifest identifies
the new vehicle and generator source. [Historical generator](../../scripts/task007a/generate.py) ·
[Gamma pipeline](../../scripts/task007b/references.py) · [Regenerated reference](hf_w2_evidence/reference/)

The existing strict Planning check passed. With the approved **0.320 m**
wheelbase, the geometric steering check reached **0.36969 rad** and
**0.63111 rad/s**, within sampled travel and rate limits. The reference minimum
boundary clearance was **0.32965 m**. All 68 sampled world/Frenet round trips
passed, including three around the seam, with maximum progress error
**2.90e−13 m**. Exact cubic speed extrema are **1.113975–3.000849 m/s**. These
are geometric and reference checks. They leave dynamic track feasibility for a
later authorized test. [Strict validation](hf_w2_evidence/reference/planning_validation.json) ·
[Raw qualification](hf_w2_evidence/qualification.json)

The V2 plant and frozen controller classes were instantiated with the approved
physical substitutions. SlipX used the pinned RWD/spool reference with its only
YAML change **`mu_y0: 1.10 → 1.05`**, retaining **`mu_x0: 1.05`**.
Each matched axle starts with **420 N/rad** small-slip slope and **17.1616375 N**
static load. SlipX uses **210 N/rad** per contact at **8.58081875 N** per wheel.
The common nominal grip coefficient is **1.05**. Actual combined grip still
differs through load sensitivity, lateral relaxation, load transfer,
differential behavior and force allocation. Both plants admitted a zero-native
force probe at the identical reference-derived rolling initial state
(`vx=2.63476525459 m/s`, `r=0.55650477196 rad/s`). Peak initial utilization was
**0.65013** in the V2 axle metric and **0.75023** in the SlipX per-wheel metric.
SlipX starts with geometric lag angles and zero initial longitudinal slip in
the hidden wheel speeds. The algebraic spool force evaluation reports
opposing rear longitudinal forces with zero net body-x force in the seed
probe. [Experiment parameters](../../configs/planning/hf_w2/experiment_a.json) ·
[Derived SlipX profile](hf_w2_evidence/slipx_reference/)

## Governing numerical evidence

The frozen NMPC uses 8 shooting nodes at 100 ms, with four RK4 substeps per
node. For symmetric axles at zero slip, the continuous decay modes are
`λ_vy=−240/vx` and `λ_r=−430.08/vx`, in s⁻¹. The Jacobian from the installed V2
wheel agrees with these small-signal modes. The frozen map's multiplier is
`R(0.025 λ)^4`, where `R` is the classical RK4 stability polynomial.

| Qualification | Result |
| --- | --- |
| NMPC yaw mode at rolling startup | **898.255×** amplification over 100 ms for the small-signal yaw mode. The continuous local multiplier is **8.1450e−8**. Independent symmetric perturbation of the frozen nonlinear map recovered **898.255×**. |
| NMPC yaw across regenerated speed envelope | Even at **3.000849 m/s**, the local mode grows **85.03×** per node. At **1.113975 m/s**, it grows **3.8863e9×**. The frozen 25 ms RK4 yaw stability boundary is **3.86028 m/s**, above the full reference envelope for this low-slip probe. These multipliers describe local map sensitivity. |
| Actual startup hold for one 100 ms prediction node | Frozen 25 ms substeps produced **0.16855 rad/s** final yaw rate and **2.12915 rad/s** peak stage magnitude. The 1 ms diagnostic produced **5.08e−8 rad/s** final yaw rate and **0.55650 rad/s** peak stage magnitude under the same state and zero input. |
| TVLQR | Its separate 10 ms update uses two 5 ms RK4 steps. Both tested decay modes contract, but worst absolute damping error against the continuous mode is **0.07660**, above the prospective **0.05** screen. At minimum speed the yaw multiplier is **0.09765** versus **0.02105** continuously. The 2.5 ms diagnostic gives **0.02241**. The original gain computation and terminal schedule returned finite values on the selected samples. |

![Regenerated reference overlays and discrete-mode checks](hf_w2_evidence/reference_and_stability.svg)

The first optimizer-free invocation reached the regenerated reference and
hit a projection-harness error because its previous-progress hint was negative
at the origin. The corrected fixture uses a nonnegative hint without changing
the projection, thresholds or plant. Its exact revision was independently
reviewed. The original stderr, exit code and partial file hashes remain
available. The final qualification exited 2 with the numerical stop.
Verification reproduced the analytical multipliers from retained data,
confirmed the zero-attempt ledger, and rechecked the protected Workbench
source manifest and installed frozen M1 wheel. A1/A2 tracking, reliability,
lap time and computational comparisons require a closed-loop campaign.
[Independent readback](hf_w2_evidence/readback.json) ·
[Original harness failure](hf_w2_evidence/initial-harness-console.txt) ·
[Environment and baseline](hf_w2_evidence/environment-and-baseline.txt)

## Smallest corrective alternatives and HF-W3 handoff

Request a separate numerical-only comparison of smaller integrator substeps
for NMPC and TVLQR while retaining the node spacing, horizon, tire law, costs,
plant, timing and Planning reference. The simple RK4 yaw stability bound
requires **at least 14** substeps per 100 ms at the reference minimum and
**at least 31** at the existing 0.5 m/s domain floor. Stability alone leaves
substantial damping error at those counts. Candidate resolutions such as
20/40 substeps on the reference envelope can be compared with a finer
reference, then checked over the wider admitted domain and for computation
cost. A stiff-stable discrete map is a secondary option with a larger
validation burden if explicit refinement costs too much. Reference speeds
and controller integration settings in this delivery retain their prior
values. Any candidate settings require Primary approval before implementation.

For a future authorized A1/A2 campaign, reuse the regenerated common package,
apply the approved discrete Mode A steering at the authorized native event,
and qualify receipt identity and force preflight before a rolling smoke.
The original Mode B servo remains available. Closed-loop A1/A2 remains
pending numerical clearance.

- **Experiment B, combined mismatch.** Use frozen 2 kg M1 against the 3.5 kg
  SlipX reference. Treat the comparison as combined structural and parameter
  mismatch. Qualify the exact pairing independently.
- **Experiment C, historical synthetic vehicle.** The original 2 kg reference,
  track, controller and evidence are preserved. C is ready for a proposal,
  with a separate numerical gate, a friction coefficient of 1.0 on both
  SlipX axes, and explicit provenance for track widths, wheel quantities,
  load sensitivity, tire relaxation and drivetrain details absent from the
  bicycle. Use matching reference, timing and metrics for historical readback.
- **APEX-specific AWD.** Build a separately identified configuration using
  team physical data and bounded assumptions with explicit provenance.
- **Application realism.** Compare continuous steering, stock drivetrain and
  calibrated longitudinal realization separately. Use observed applied-input
  semantics for any future native history.

The supported graduation finding is a **numerical integration limit** of the
frozen controller configuration under the approved provisional parameters.
Structural performance and physical vehicle validation remain open.
