# Version-specific F1TENTH actuator adapter

Scope: conventional Python f1tenth/f1tenth_gym at exact4fdb9c7e6fb7c701290f4dc18377d07c1681724f.
Official source and file hashes live in upstream_source.json. Root MIT and per-file BSD-style notices
are retained byte-for-byte in the vendored source. This is not a JAX implementation or the modified
Phase11F.4 target. The latter remains unqualified until its actual source/configuration is supplied.

## Configuration and status

`GymProfile.from_message` consumes the complete explicit upstream-reference profile; it validates
version/hash/conventions, all parameters, physics timestep, integrator, queue size and declared cap.
Direct construction is validated too. It has no hidden target defaults. Parameter provenance is owned
in the immutable profile and identity. The example is CONFIRMED_UPSTREAM_REFERENCE_ONLY_NOT_TARGET.
A supplied target dictionary must be separately reviewed; editing this example cannot confirm a target.

Status meanings: EXACT_NATIVE_ENDPOINT preserves the original compatible adapter. UPSTREAM_CANDIDATE_
CONVERSION is diagnostic algebra. UPSTREAM_SOURCE_VERIFIED_CONVERSION additionally requires exact
source hashes and matching isolated function-characterization evidence. Actual-target verification is
not available here. INCOMPATIBLE_TRANSLATED_INPUT_HISTORY always prevents this candidate from
calling an endpoint or producing native_latched. No mapping is automatically selected from message names.

## Scalar speed and body-longitudinal force convention

APEX native input is delta [rad], a_cmd=Fx_total/m [m/s²], with dvx/dt=a_cmd+r*vy. It is not speed and
must not be divided by mass again. In the pinned high-speed source, state is [X,Y,delta,v,psi,r,beta],
with vx=v*cos(beta), vy=v*sin(beta). Public observations instead report linear_vels_x=v and
linear_vels_y=0; they do not expose true body vy, beta, actual steering or the actuator queue.

From the high-speed source beta_dot=b0+b1*a_scalar. The adapter computes these coefficients from
that exact normalized tire/load-transfer law and the supplied current scalar speed, beta, yaw rate,
actual road-wheel angle and endpoint parameters. Then:

```text
native_equivalent(a) = a*cos(beta) - v*sin(beta)*(b0+b1*a+r)
D = cos(beta) - v*sin(beta)*b1
scalar_acceleration_desired = (a_cmd + v*sin(beta)*(b0+r)) / D
```

The adapter rejects low-speed/reverse/nonforward states and numerically singular D. It does not
assume beta_dot=0, scalar speed=vx or actual steering=target. Source gravity9.81 is retained as the
upstream equation constant. No controller/plant prediction parameters are changed. The relation is
instantaneous at the supplied prestate. It does not establish an exact held physical input over an
integration interval, especially with changing steering and RK4-stage constraints.

The required actuator observation has original time/event, clock/sample/frame/origin identity,
scalar speed, beta, yaw rate, physical steering, provenance and role=actuator_conversion_only. These
quantities must have declared sources/future physical counterparts. Ideal beta/state used for source
characterization must never silently enter Control or Localization. The default public Gym observation
is insufficient; missing channels are rejected, not filled from guessed fields or implicit truth.

## Analytical PID inversion and constraints

For current forward speed, K_accel=10*a_max/v_max for desired positive scalar acceleration;
K_brake=10*a_max/(-v_min) otherwise. Compute v_target=v+a_desired/K, then explicitly account for
configured velocity limits/external cap, re-evaluate the actual PID branch and apply the source
acceleration constraints. Positive acceleration above v_switch is capped at a_max*v_switch/v; source
speed-bound outward acceleration and absolute braking constraints remain. Requested and bounded
speed targets, raw/constrained scalar input and every saturation are separate fields. Zero acceleration
maps to unchanged speed. Reverse/rest PID is characterized but its inverse is unsupported here.

The defaults imply4.755/s and19.02/s, derived from the profile rather than hardcoded. Naive
v_target=v+a_cmd*dt would yield only0.023775m/s² for desired0.5 at dt0.01 with defaultforwardPID;
it is not the inverse. A1m/s cap would remove a positive acceleration at current1m/s. Reference speed
is not that cap. The adapter never silently removes, changes or adopts an external cap.

## Steering and update order

Native angle targets pass through the explicit physical target bounds; any modification is reported.
The APEX command rate1rad/s remains enforced by Control; the adapter does not apply another rate
law. The plant's own physical sv limits remain independent. The pinned PID uses fixed sv_max magnitude
outside strict abs(target-actual)>1e-4. A two-entry queue precedes PID. Empty queue emits zero for two
updates, then the oldest target. RaceCar.reset empties it; F110Env.reset performs one zero-action
step, leaving time=h and queue[0]. Wrapper clock/reset behavior must be inspected separately.

PID runs once at the prestate; raw acceleration/steering rate are held for that call, while constraints
are reevaluated at RK4 stages. Steering constraints suppress outward rate at a limit and do not clip
final angle. Discrete overshoot/oscillation remains visible: an actuator-only10ms source fixture with
actual0.384rad and repeated0.4rad target alternates0.416/0.384rad. No noncausal delay compensation,
steering teleportation, TVLQR redesign or plant tuning is introduced.

## Application boundary

`preview` returns a versioned candidate Gym action and predictions, never a Control command or ACK.
`apply` returns INCOMPATIBLE_TRANSLATED_INPUT_HISTORY, command=None and zero endpoint calls.
`translated_application_record` records actual accepted targets separately, with target-modification,
physical observations and provenance, but is explicitly ineligible for native input history. Coordinator
submission inhibits with GYM_TRANSLATED_INPUT_HISTORY_NOT_AUTHORIZED and preserves prior input.
The existing exact-native-latch validation is unchanged. See APPLICATION_HISTORY_PROPOSAL.md.

Retrospective a_equiv=(vx_end-vx_start-integral(r*vy dt))/duration uses recorded boundaries, exact interval
identity and declared trapezoidal reconstruction. It is not measured tire force or an instantaneous
command known at interval start. A historical50ms average is never relabeled a100Hz latch.
