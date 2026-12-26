# HF-W2 prospective protocol

Primary accepted HF-W1 at `6899b5fe31c66c5f1eaa66881b475904711aac74`
and authorized the gated HF-W2 A1/A2 comparison, including reference regeneration.
The approved parameter substitutions are in
[Experiment A](../../configs/planning/hf_w2/experiment_a.json).

## Prerequisites

1. Bind the historical gamma-1 track and reference by SHA-256. In a fresh
   output package, call the original Task 007A geometry and cyclic speed solver
   and retain Task 007B gamma=1 semantics. Document each parameter entering
   generation, validation or controller composition. No lower-speed bypass.
2. Pass strict Planning validation, sample world/Frenet round trips at 65
   progress locations and across the lap seam, and enforce 1 µm progress and
   lateral error and 1 µrad heading error on those checks. At 0.320 m
   wheelbase require nominal geometric steering travel ≤0.4 rad and rate
   ≤1 rad/s. This is geometric screening. Check the common rolling initial
   state and zero native input against both physical force models without
   advancing time. Reconcile nominal SlipX and V2 static loads, axle stiffness
   and equal longitudinal/lateral nominal grip.
3. Inspect the frozen M1 prediction, TVLQR and terminal-design paths. At
   the actual starting speed and across the regenerated speed envelope, check
   the continuous low-slip lateral/yaw modes and the real automatic
   differentiation of the frozen RK4 maps. Use forward rolling, zero
   steer/force and zero slip as a controlled local probe. At the beginning
   of the reference this input is the proposed startup hold. A continuously
   decaying mode with discrete magnitude >1+1e-8 at an admitted operating speed
   fails the corresponding frozen map. Use a symmetric yaw perturbation of
   1e-7 rad/s at the startup speed to verify the discrete multiplier without
   differentiating any independent implementation. Compare the actual
   reference-derived initial condition through one held 100 ms prediction
   interval at 25, 12.5, 6.25 and 1 ms. For TVLQR compare its 5 ms RK4 internal
   steps to a 2.5 ms half step and to the continuous small-signal modal
   exponential. A >0.05 absolute multiplier error per 10 ms update between
   the frozen discretization and the continuous local mode flags a material
   damping error even for a stable mode. This is a prospective engineering
   accuracy screen for the local mode, separate from the stability gate.
   Confirm that the original terminal-design methodology remains evaluable.
   No optimizer, actuator loop or successful instantiation can override a
   failed numerical prerequisite.

## Conditional execution, after independent Engineering Review

If all prerequisites pass, implement an isolated A1 V2 and A2 SlipX Mode A
pair with one common imported frozen controller algorithm and physical
configuration. The experimental predictor, terminal schedule and TVLQR
are rebuilt through existing classes. Apply steering as the sampled native
value at each authorized event and hold it until the next application.
Confirm the previous-steering increment from the actual latch times,
the force preflight, receipt timestamp and per-stage force tracking.
Keep HF-W1 and stock Mode B available. Use the regenerated reference and
the same canonical rolling initial state for both plants. Initialize SlipX
hidden slip angles geometrically, zero initial longitudinal slip and use the
reference electrical reset state, while Mode A bypasses electrical effects.

Run one 3 s rolling smoke per plant with the same logical startup/recurring
availability sequence, 100 Hz feedback, 5 ms application delay and at-most
5 ms physical events. Use the M1 nominal logical availability policy and
keep measured host cost in separate fields. Both smokes must complete,
activate their first packet, retain continuous usable published authority after
startup, terminate without solver/admission failure or unsupported plant
events, and stay inside canonical native limits, track margin and stage
force tolerance. Apply the existing M1 stitch-continuity bounds. Require
peak absolute tracking errors ≤0.25 m laterally and ≤0.35 rad in heading
during the smoke. A half-lane-scale departure or high heading error defeats
a matched-line comparison. Preserve censored attempts and all adverse outcomes.

Only if both smokes pass, run one uninterrupted lap per plant. Each lap has a
90 s simulated ceiling. Across all four attempts enforce an aggregate 900
worker-wall-second budget. Reserve each attempt in the ledger before launch.
Keep solver/admission, authority, saturation, inverse failure and model-domain
outcomes distinct. Compare errors, velocity, force, constraints, handoffs
and costs on overlapping time/progress. Record predicted node errors and
coordinate/velocity traces for common horizons. Keep axle-equivalent grip
and maximum individual-wheel grip as separately named quantities. Stop on
a failed prerequisite, a consequential execution failure or completion.
