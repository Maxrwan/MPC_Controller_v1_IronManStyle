# PRIMARY APEX — SIRL-W2-B0
## Acceleration-Reference Learning and Cross-Controller Compatibility

**Decision: REDIRECT LONGITUDINAL SIRL DEVELOPMENT TOWARD ADVISORY ACCELERATION-REFERENCE LEARNING.**

Repository: `Maxrwan/MPC_Controller_v1_IronManStyle`

Working branch: `codex/sirl-w1`

Reviewed SIRL delivery:
`107d0b9b4b0e647e3fab18b8066b59bbce9683be`

Frozen legacy controller:
`48adbdf64d492592d15e23c917aca71fa58aa8a5`

Physics V2 scientific candidate:
`2d8697ed5ccb0decc8ec02979328808ae48e1c74`

### 1. Objective

Investigate and prepare an acceleration-reference SIRL extension that influences NMPC through its existing longitudinal input-reference objective.

The learned reference shall remain advisory. NMPC retains full authority to optimize the feasible control trajectory.

Do not introduce hard learned speed constraints, direct actuator corrections or an additional runtime controller.

### 2. Preserve existing work

Preserve:

- Demonstrated lateral SIRL.
- Squared-velocity learning implementation.
- Existing QP and physical propagation implementation.
- All historical evidence and numerical ledgers.
- Original W2-A no-op dispositions.

Do not remove squared-velocity functionality.

### 3. Retained-data diagnosis

Use the existing W2-A recordings to assess:

- Planning versus NMPC nominal versus realized speed.
- Nominal and applied acceleration.
- Longitudinal feedback contribution.
- Reference acceleration and braking gradients.
- Spatial preview mismatch.
- Longitudinal and lateral tire utilization.
- Whether excessive speed appears responsive to reference acceleration changes.

Distinguish correlation from demonstrated causation.

No new controller trials are authorized during this assessment.

### 4. Cross-controller reference contract

Inspect the exact legacy and Physics V2 implementations.

Both controllers already consume an acceleration reference in their existing input-reference objective.

Investigate a common source-independent correction:

`a_ref(s) = a_base(s) + Phi_a(s) @ w_a`

The coefficient units are m/s².

Support the appropriate nominal reference providers:

- Legacy omitted or explicit acceleration-reference channel.
- Physically derived geometric acceleration feedforward.
- Physics V2 enriched acceleration reference.

Preserve the external force-over-mass input semantics.

For the current dynamic models:

`a_cmd = dot(vx) - r*vy`

Do not silently equate actual tangential acceleration with longitudinal force demand outside justified assumptions.

### 5. Acceleration learning formulation

Reuse the existing periodic cubic basis architecture wherever appropriate.

Investigate a conservative initial acceleration-learning law that encourages earlier braking or reduced acceleration in regions with repeatable excessive dynamic demand.

Initially keep the original Planning velocity target unchanged.

Account for upstream braking influence, downstream velocity consequences, acceleration-reference bounds, smoothness, periodicity and interaction with lateral learning.

Investigate whether the existing squared-speed correction and its spatial derivative provide a useful physically informed acceleration proposal.

Distinguish an independent advisory acceleration correction from a dynamically consistent paired velocity/acceleration correction.

Do not simply substitute acceleration error into the lateral ILC law without justification.

### 6. Architectural restrictions

Do not migrate or merge the SIRL branch into Physics V2.

Prepare a shared learning backend with narrow controller/reference-specific adapters.

Do not modify the frozen legacy controller or Physics V2 scientific source.

Do not change NMPC objective weights, solver structure, prediction horizon, TVLQR gains or command authority.

Do not mutate an existing Physics V2 enriched reference cache or transfer its original physical-consistency certificate to a modified reference.

Zero acceleration-learning weights must preserve the selected nominal reference behavior.

### 7. Experimental design

Prepare a bounded staged comparison that isolates:

A. Original zero or existing acceleration reference.

B. Physically consistent nominal acceleration feedforward without learning.

C. Acceleration SIRL with the velocity profile unchanged.

D. Optional consistent squared-velocity and acceleration-reference adaptation.

Hold the controller and plant configuration fixed within each causal comparison.

Measure actual velocity-reference authority, braking behavior, target-relative tracking, tire utilization, lap-time penalty and existing nondegradation metrics.

Do not claim acceleration learning effectiveness before actual closed-loop evidence exists.

Prioritize one controller for the initial numerical demonstration while preserving software compatibility with both.

### 8. Deliverable and stopping point

Return a concise formulation and compatibility report, proposed update law, observation requirements, minimum implementation scope, focused test plan and bounded numerical protocol.

Identify any decisions requiring Primary APEX review.

Do not launch a new numerical campaign or spend the remaining W2 allocation.

Keep Workbench integration, physical estimation, safety development and independent Verification outside this assignment.

Stop at WORK_COMPLETE_PENDING_REVIEW.

**End of assignment.**
