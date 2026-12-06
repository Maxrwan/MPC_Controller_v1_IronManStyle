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

The smallest proposed extension for review is a separate **realized-history mode**. For each completed
physical interval I_k=[t_k,t_(k+1)], retain the original actuator/state observations and their times:

```text
u_equiv(t) = [delta_actual(t), dvx/dt - r(t)*vy(t)]
a_bar[k] = (vx(t_(k+1))-vx(t_k)-integral_I_k(r*vy dt)) / (t_(k+1)-t_k)
```

The first equation is an instantaneous dynamic equivalence only when the derivative, frames, origin
and actual engine law/observations justify it. The second follows by integrating the V1 body-vx
identity and is available only after t_(k+1). It must retain its interval and reconstruction error; it
cannot be relabeled as u(t_k). Under a candidate new predictor contract, completed history would be
replayed through dx/dt=f(x,u_equiv(t)) using timestamped observations, while future actuator response
would need a separately justified causal model. A last completed interval average alone does not
define that future response or a constant held input. Exact-native mode would continue unchanged.

Primary must specify and validate what replaces the single preceding pair in the NMPC first input
increment, warm-start context, steering-rate check and future-handoff predictor before this can be
implemented. Choosing those meanings here would change the scientific contract without authority.
Any actuator-specific internal observation must declare its estimator/actuator role and prospective
physical counterpart; ideal plant truth is not silently routed into normal Control feedback.

Required prior evidence: actual modified target source/parameters/observations and update order,
known-input straight/corner/steering/saturation tests, interval reconstruction errors and timestep
sensitivity; demonstrated effects on future-handoff prediction and application staleness. Predeclare
physical acceptance thresholds from the approved operating envelope, sensor uncertainty and numerical
fidelity. No arbitrary tolerances, planner/tracker retuning or supervisory fallback may hide mismatch.

This blocker stops only translated Control application/history integration. It does not block the
completed source-verified conversion, truthful diagnostics, exact-native local smoke or package delivery.
