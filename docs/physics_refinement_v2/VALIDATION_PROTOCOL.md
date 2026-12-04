# V2 bounded validation protocol (defined before experiments)

Status: WORK protocol; evidence is SCRATCH or RETAINED, never QUALIFIED here.
Start: SIM-READY-V1 `840df0c0d31173791c7f22ded70e2763ef8dcf34`, descendant of
`48adbdf64d492592d15e23c917aca71fa58aa8a5`. Existing release profiles, exports,
large archives and other worktrees are preserved.

## Mathematical prerequisites

Require force/moment/load closure <1e-10 SI for ordinary test cases, independent
derivative parity <1e-10 SI, matched constant-curvature RK4 parity <1e-10 SI,
AD versus central finite differences within 2e-5 relative/2e-6 absolute SI,
finite Jacobians throughout the admitted domain, tire utilization <=1+1e-12,
positive normal loads and exact command semantics. Include symmetric/asymmetric
geometry, both steering signs, acceleration/braking, shape C in {1,1.3,1.6},
very small positive capacities and projected longitudinal domain boundaries.
Finite-difference steps must remain inside the domain. Pure-slip BCD=C_alpha;
combined slope attenuation is explicitly different from legacy tanh.

## Sequential experimental gates

1. RETAINED force slices and same-state rotation-only comparison against the
   legacy law, using a scalar offline inverse for the legacy tanh allocation.
   Preserve both the naive wheel-sum rotation error and the compensated result.
2. Steady-cornering solutions and 0.1s prediction/fidelity checks, then short
   (2s) revised-model racing windows with zero, injected (60ms), and measured
   complete preparation/tracker latency. Physics continues during latency.
   A separate injected 250ms preparation over 200ms release demonstrates skipped
   deadlines; it is a chronology diagnostic and may report expected planner misses.
3. Only after ordinary short windows pass, one representative full lap with
   geometric reference and one with enriched reference, same 5Hz controller.
   **Post-stop clarification (no thresholds changed):** a resumed matched
   comparison must fix one common physical initial state; bounded nominal-start
   smokes are not a matched-state quality comparison. No resumed case was run.
   Retain a 10Hz historical-frequency comparison. Then one bounded disturbance
   (0.04m, -0.02rad) and one controlled ±10% stiffness mismatch window.

Unanticipated solver/model failures, fallback, packet invalidity/exhaustion,
negative center clearance, corridor slack >1e-5m or utilization >1+1e-9 stop
the affected experimental branch; retain its data and do not tune/rerun for a
favorable outcome. Hardware and external moving experiments are excluded.
Timing is descriptive; an observed deadline miss is recorded, never a strict
wall-clock unit-test failure. Preparation includes reference, prediction, solve,
validation and gains; report tracker work separately.

Reference enrichment uses fixed Planning body-vx and fixed path. Evaluate
quasi-steady reconstruction first; use transition reconstruction only if needed.
Require physical feasibility, steering rate <=1rad/s, periodic value/derivative
seams and >=30% reduction in dynamics-defect RMS normalized by
[1m/s²,1m/s²,5rad/s²,1rad/s,1m/s,1m/s]. For adoption also require at least 10%
improvement in lap lateral RMS, prediction RMS or solver iteration mean without
>10% degradation in the other two; otherwise retain the simpler reference.
No alteration of line/speed to meet these criteria is allowed. An infeasible
reference is reported, not silently made feasible.

Retain the terminal schedule unless the theory/source audit and controlled
evidence establish a reason to replace it. No invariant-set/stability claim.
N8, 0.1s, four RK4 substeps, IPOPT options, weights and 100Hz TVLQR stay fixed.
External feedback/application remains 50Hz; these internal AsyncRunner
experiments are 100Hz tracker chronology, not external endpoint qualification.

## Resources and evidence

Fresh sequential Accelerate SINGLE processes, no concurrent measurement/test/
rendering, >=1GiB free, <=180s per short case, <=600s per lap, <=512MiB output.
Retain raw state/control/packet/event data, configuration/source hashes, actual
thread observations, CPU/wall/RSS and complete logs. No repeated timing samples
to remove tails. Existing historical results are indexed, not rerun.
Independent review and exact-revision formal regression remain required before
any scientific freeze. See WORK.md for the actual reached gates and exceptions.
