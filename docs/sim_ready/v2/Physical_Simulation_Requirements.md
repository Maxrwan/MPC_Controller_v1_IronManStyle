# Physical Simulation Environment Requirements

SIM_READY_V2 | Scientific integration boundary | 6 December 2026

## Mandatory physical consistency

The simulator represents an autonomous vehicle with a declared physical origin and coherent
geometry, dynamics, actuation, sensing and time. It may differ from the controller model.
Keep the existing Gym/ROS environment and accepted synchronous baseline intact. Add the APEX
adapter as a separately selected control client; do not retune the plant to improve its result.

## Vehicle geometry and frames

Declare mass [kg], yaw inertia [kg m²], wheelbase/axle offsets/CG height [m], footprint and origin.
State whether Gym pose is CG, rear axle or another point. Define map, odometry, body, IMU, LiDAR,
wheel and footprint frames and their transforms. Translate poses, velocities, angular rates and
accelerations consistently between physical points. A sensor acceleration measured off-CG is not
CG acceleration without its rotational terms. Canonical APEX vx/vy are body velocities at CG.
Keep world heading and centerline relative heading distinct; keep absolute progress unwrapped.
Report map resolution, track geometry, boundary convention and footprint collision meaning.

## Implemented plant and actuator equations

Provide the actual source revision and equations, tire assumptions, load transfer, longitudinal
actuation, steering dynamics and low-speed branch. Declare parameter values and provenance;
unknown values must be marked unknown. Model mismatch is permitted when identified. There is
no requirement to duplicate the APEX internal plant model or its RK4 implementation.

Expose the actual command boundary. Distinguish steering angle target, actual road-wheel angle,
steering rate, acceleration/force request, target speed and actual input latch. Declare native units,
internal PID/speed-controller equations, saturation/rate limits, delays, thresholds and external caps.
Characterize a short known-input straight sequence and cornering sequence before closed-loop
attribution: record request, latch, physical steering, realized longitudinal effect and timing.
For the V1 force convention, a_cmd=dvx/dt-r*vy; a scalar speed derivative has a different meaning.
Do not fabricate an exact applied native pair from an integrated target speed. The current exact
latch contract rejects endpoints that cannot report the required boundary observation.

## Numerics and clock

Declare actual physics integrator, timestep and substeps. Preserve current physics fidelity; the
100 Hz interface does not prescribe a 10 ms physics integrator or the NMPC internal step.
Where applicable, compare one bounded known-input segment at h and h/2 with identical initial
state and command sequence; report all six state differences and physically relevant pose/actuator
observations. Define tolerance before dispatch and retain failures. This numerical comparison
qualifies plant integration only and does not establish controller robustness or real-time execution.

Simulation owns authoritative logical time. At each10ms event, publish an authentic estimate,
call Control, apply/report the eligible native command and advance physics to the next event.
Internal preparation has prescribed100ms availability; vehicle physics evolves across that logical
interval under the active trajectory. Host compute duration is separately observed. No wall real-time
requirement is imposed. Acquisition time, publication time, validity time and event/arrival time must
be independently defined. Never restamp old estimates or use future state in controller feedback.

## Sensor realism and estimation

Declare IMU, wheel, LiDAR and localization rates, noise, bias, latency and idealizations. IMU
specific force includes its frame, gravity and physical origin convention. Wheel measurements
state whether slip/quantization is represented. A rotating LiDAR emulator must have physically
meaningful acquisition times; disclose ideal instantaneous scans. Do not manufacture inconsistent
per-ray times or apply deskew to artificial distortion without disclosure. Initial work does not
require photorealism, complex suspension or unnecessary sensor detail.

The estimator may propagate at100Hz using slower sensor updates; its output must be a genuine
estimate with original validity timestamp, sequence, frame, track, health and optional uncertainty.
Do not silently mark missing/degraded localization healthy. Declare all ideal simulator quantities
consumed by estimation, safety and actuation. Independent truth is recorded only for evaluation.
A truth-feedback test must be explicitly labeled and isolated; normal feedback must not silently
fall back to simulator truth. Run matched truth and estimated feedback only after prerequisites.

## References, environment and validity

Planning owns reference geometry and desired body-longitudinal velocity. Reference speed is distinct
from plant physical speed limit and any integration cap. A low-speed cap must not silently invalidate
commands assumed feasible by the controller. The selected dynamic domain is vx>=0.5m/s; the older
0.30m/s integration cap is incompatible. The original synthetic Levine state is a controlled offline
fixture, approximately0.669m from the supplied Gym spawn; it is not an approved physical spawn move.
Corridor and Frenet checks are not swept-footprint or obstacle-clearance certification. Retain all
Planning R1-R3 and footprint uncertainty observations rather than reporting geometric smoothness
as dynamic feasibility or physical permission.

## Startup, stopping and external readiness

The external system owns physically valid startup, actual initial held input, motion permission,
emergency authority and stopping. Do not initialize the racing controller at zero speed or invent an
APEX startup supervisor. Establish an independently approved state/input in the dynamic domain.
The startup preposition convention is unmodelled prelaunch; disclose its actual wall duration and
keep motion gated while satisfying it. Stop new Control events/physics after termination and retain
the owner's no-more-steps confirmation. Control close/inhibit itself produces no braking command.

Before actual Gym truth/estimated feedback or a conservative full lap, provide owner/environment
identities, source/runtime admission, actuator characterization, frame/origin/reference admission,
valid startup/initial input, motion/safety agreement, resource/time/coverage stop rules and independent
readiness. Do not retry a failed run or relax gates to make it pass. Absence of these artifacts blocks
external numerical execution while allowing standalone implementation delivery.

## Optional future fidelity

Further tire/suspension detail, identification, energy, opponents and tactics require separate scope.
Initial functional qualification needs coherent declared physics, not maximum visual fidelity.
Plant tire utilization may be plotted only when actual plant axle-force/capacity observations exist;
controller estimates cannot be relabeled measured physical utilization.

## Evidence identity and replay

Subsequent Simulation packages must include exact engine/source revision and file hashes, all actual
vehicle parameters, reproducible launch commands/configuration, and original physical substep and
application histories. Retain independent recorded plant states and provide a visual replay or the
reproducible replay procedure in PROGRESSION.md. A replay must not regenerate or replace physics.
Constant1m/s is the required first reference benchmark; it does not impose a1m/s actuator speed cap.
Optional progression preserves the controller and requires separate readiness/authorization.


## Parameter provenance and version-specific actuation

Keep frozen Control prediction parameters, actual plant values, upstream defaults, historical analytical
mapping and experiment/actuator settings separately owned. The supplied Phase7 mapping is not proof
of the deployed Gym equations; the later report's modifiedCGblend remains REPORTED_EXTERNAL until
actual source is supplied. C_Sf/C_Sr are normalized Gym coefficients, not APEX dimensional axle stiffness.
The compatibility register has zero actual-target confirmed entries. Supply the exact checklist package
before target qualification, including engine/parameter/runtime hashes and original physical histories.

The pinned source has high-speed scalar-speed/sideslip states, a piecewise proportional speed law,
a delayed steering target and fixed steering rate. Its public velocity fields cannot substitute missing
body vy/beta/actual angle. An instantaneous body/scalar conversion is source-characterized, but the
existing exact-native history cannot represent its delayed/varying actuator realization. The candidate
therefore does not command. Actual acceptance, post-buffer target, raw/constrained inputs, physical
angle and retrospective equivalent effect must remain distinct observations. See corrective/GYM_ACTUATOR_SPEC.md.

Later straight/corner/steering/saturation/timestep procedures require predeclared quantitative bias,
RMS/peak, delay, saturation and chronology gates justified by the actual envelope and measurement/
numerical accuracy. No physical performance tolerances are invented here. Source-function float64
identity checks and the local synthetic smoke do not authorize actual Gym movement or physical driving.
