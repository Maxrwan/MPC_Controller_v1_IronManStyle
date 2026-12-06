# Later actual-plant actuator characterization - not executed

Use only after actual source/runtime/configuration, safe valid startup, endpoint/motion owner and
termination conditions are independently admitted. No actual Gym/ROS driving campaign is authorized
by this package. The current222-check result is deterministic upstream-function characterization,
not an actual-plant performance certificate.

Before dispatch record an immutable case file: exact source/hash/parameters/caps, state/physical
origin, integrator/h, clock identity, known input sequence and dwell times, allowed coverage and
resources, stop conditions, sensor/observation provenance and quantitative gates approved by owners.
Physical thresholds must come from the chosen envelope, accuracy and numerical evidence; they are
PENDING here. Do not invent convenient tolerances or relax them after observing a failure.

| Case | Input sequence / comparison | Required quantitative outputs |
| --- | --- | --- |
| A - straight longitudinal | Fixed low steering; admitted positive, zero and braking requests at declared valid speeds, including near cap | Scalar acceleration and body-equivalent bias/RMS/peak versus intended; raw/constrained input, cap/saturation frequency and timing |
| B - gentle corner | Known low-curvature steering plus positive/negative longitudinal inputs; preserve beta/r and actual angle | Instantaneous scalar/body relation, original vx/vy/r trajectories, interval reconstruction discrepancy and tire-demand sources if actually exposed |
| C - steering | Positive/negative steps, small/deadband changes, unchanged repeated targets, reversal and bounds | Target/post-buffer/physical angle error RMS/peak, first-response and settling/oscillation observations, rate constraints and reset phase |
| D - constraints/delay | Known speed/acceleration/steering saturation and cap cases; explicit endpoint accepts/rejects | Saturation duration/frequency, requested versus accepted target, raw/constrained input, dropped/rejected/duplicate disposition and application chronology |
| E - timestep | Same bounded input/state segment at h and h/2 where required | All six canonical state/pose/actuator differences; predeclared fidelity gate and no change to the controller integrator |

Record actual application intervals and original physical pre/post states plus actually held targets
at every substep. Bias=mean(realized-intended), RMS=sqrt(mean(error²)), peak=max(abs(error)) use
explicit units/populations. Separate instantaneous source-model prediction, measured actuator state
and retrospective interval average. Delay measures the declared accepted-target time to a documented
physical response threshold, whose sensor resolution/noise basis is established before execution.

Preserve failures/partial histories and owner no-more-steps confirmation. Do not automatically retry.
Do not infer measured tire forces from controller diagnostics. Use matched truth/estimated feedback
only after the separate integration gates; this procedure introduces no additional full-lap requirement.
