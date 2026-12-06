# Translated-endpoint input-history decision - blocked portion

The exact-native mode remains correct for genuinely compatible endpoints and for the independent
NumPy plant. The public upstream Gym action is a steering target plus speed target, not an exact
native pair. Delayed physical steering and the scalar acceleration/body-Fx/m distinction prevent a
truthful same-event exact-native ACK. The current adapter therefore issues no command and no endpoint
call. Upstream characterization does not resolve this scientific/authority boundary.

A native request, accepted target, post-buffer target, raw PID output, constrained input, actual physical
steering and completed-interval body-equivalent effect are distinct. Copying the requested pair into
native_latched would falsify the actual preceding input used by the original predictor/tracker and
warm-start context. A past interval average is causal only after its endpoint; it cannot become a known
instantaneous start-of-interval input. The historical50ms reconstruction cannot be reused as a100Hz latch.

## Smallest decision requested from Primary

Choose whether a separately specified translated-endpoint mode is scientifically acceptable, retaining
exact mode unchanged. A proposal must define the meaning/time of preceding input consumed by delay
prediction, trajectory preparation and tracker application checks, plus actual steering-state dynamics
and scalar/body acceleration observation uncertainty. It must preserve one command/clock owner,
proposal/application identities, rejection behavior, packet authority and original timestamps.

Candidate policies requiring review include an explicitly time-indexed realized-input history, or a
separately justified actuator-state/prediction interface. Accepted target alone is not realized native
input. Instantaneous equivalent input computed from a known engine law is a model-derived observation,
not measured held tire force. End-of-interval angle plus average acceleration mixes temporal meanings
unless a new contract explicitly defines and validates it. No such policy is selected or implemented.

Required prior evidence: actual modified target source/parameters/observations and update order,
known-input straight/corner/steering/saturation tests, interval reconstruction errors and timestep
sensitivity; demonstrated effects on future-handoff prediction and application staleness. Predeclare
physical acceptance thresholds from the approved operating envelope, sensor uncertainty and numerical
fidelity. No arbitrary tolerances, planner/tracker retuning or supervisory fallback may hide mismatch.

This blocker stops only translated Control application/history integration. It does not block the
completed source-verified conversion, truthful diagnostics, exact-native local smoke or package delivery.
