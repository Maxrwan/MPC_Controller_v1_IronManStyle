# APEX Control Integration Contract

SIM_READY_V2 | API 2.0.0 | 6 December 2026

## Ownership and selected source

Control owns nominal predictive control, reference admission, the fixed logical coordinator,
Architecture A delay prediction, optimized packets, TVLQR gains and trajectory authority.
Simulation owns its clock, actual physics, authentic feedback, command endpoint, physical startup
and stopping. Planning or another external owner selects the reference. Safety and mission decisions
remain external. A Control inhibition revokes nominal output; it is not braking or physical stopping.

The integration base is `840df0c0d31173791c7f22ded70e2763ef8dcf34`; frozen scientific source is
`48adbdf64d492592d15e23c917aca71fa58aa8a5`. No Physics V2, Efficiency, SIRL or Safety candidate
is promoted. The original combined-grip synthetic vehicle, N=8, dt=0.1 s, 0.8 s horizon, four RK4
substeps, objective, terminal penalty, solver options, warm starts, delay predictor, gain equations,
continuity and reserve checks remain selected. The only authorized scientific-boundary correction is
initial-progress optimizer-output admission described below; equations/weights/options are unchanged.
Effective identities are recorded in the manifest.

## Units, coordinates and commands

Named canonical state is `[vx, vy, r, e_psi, s_abs, e_y]` in m/s, m/s, rad/s, rad, m and m.
These are vehicle-CG body velocities and yaw rate, centerline Frenet relative heading, unwrapped
centerline progress and left-positive lateral error. Track identity is Levine; frame is map.
`e_y = -sin(psi_ref)*(X-X_ref)+cos(psi_ref)*(Y-Y_ref)`, `e_psi=wrap(psi-psi_ref)`.
The reference heading is the centerline heading for canonical state conversion, not the racing line.

Native `u=[delta,a_cmd]` means equivalent front road-wheel angle in rad and total longitudinal
force divided by mass in m/s². Positive steering turns left. `Fx_total=m*a_cmd` and
`dvx/dt=a_cmd+r*vy`. Do not divide a_cmd by mass or interpret it as target speed.
The selected synthetic limits are delta +/-0.4 rad, steering rate 1 rad/s, a_cmd [-3,+2] m/s²,
forward vx [0.5,6] m/s. These are controller validity limits, not identified APEX physical values.
The frozen vehicle configuration supplies mass 2 kg, Iz 0.025 kg m², wheelbase 0.30 m,
lf=lr=0.15 m, CG height 0.04 m, axle stiffness 45 N/rad and synthetic mu=1.

## Public entry points and lifecycle

Use `runtime.open_control(root, site, revision=..., source_manifest_sha=..., output=...,
configuration=...)` inside the admitted numerical process. It returns `(control,evidence,admission)`.
The low-level scientific interfaces remain available; external integration uses these methods:

| Method | Inputs | Result and order |
| --- | --- | --- |
| identity | none | JSON module/configuration/session/reference identities |
| load_reference | reference object | REFERENCE_LOADED or REJECTED; before initialize |
| initialize | initial feedback, actual native held pair | Performs genuine startup preparation/admission; returns STARTUP_PREPOSITION_REQUIRED with checked native pair |
| report_application | exact observed application report | Records startup preposition or moving application; after moving application internally releases eligible NMPC |
| enable | none | ENABLED only after startup application; external owner must separately permit motion |
| step | authentic feedback object | At each 10 ms event, processes completion/handoff, tracks and validates; VALID_NOMINAL carries one eligible command |
| diagnostics | none | JSON execution snapshot, active/pending plan, reference and urgent demand |
| record_truth | independent evaluation object | TRUTH_RECORDED or REJECTED; never changes feedback or authority |
| withdraw_reference | exact reference ID | Immediately inhibits and revokes authority |
| inhibit | external reason | INHIBITED, no command; external system owns stopping |
| close | reason | CLOSED; pending and active authority discarded |
| reset | none | Finalizes old evidence epoch, creates fresh epoch; reload reference and initialize again |

Startup occurs with the external motion gate closed. The returned startup pair must actually be
latched and reported with observed prelaunch wall duration. It is a synthetic preposition convention,
not a qualified physical steering/braking maneuver. No automatic low-speed startup controller exists.
The actual initial held input must be independently supplied; it is never inferred from a solve.

A boundary failure inhibits the epoch and returns explicit reasons. Only VALID_NOMINAL and the
separately identified STARTUP_PREPOSITION_REQUIRED contain a native output. Missing application
reports block the next step. Closure/inhibition is terminal until reset. Reset uses new components and
session; old tickets/reports cannot reauthorize it. Up to eight epochs and 32 immutable reference IDs
per run are supported; start a fresh externally managed run after those limits.

## Feedback admission

`schemas/sim_ready/v2/feedback.json` defines exact fields. All six named channels are required.
`schema="apex.control/2"`, sample_id starts at 0 and increments once each 10 ms. valid_time,
event_time and arrival_time are original logical seconds and must coincide in this deterministic
mode. Clock, map-frame and Levine track identities must match configuration. Transport wall delay
is separate from simulation time. Never restamp old samples. Health must explicitly equal
`{"valid":true,"status":"healthy"}`; unknown/degraded/missing health is rejected. Optional
uncertainty declares nonnegative channel standard deviations and provenance; it does not override health.

Future, stale, missing, duplicate public step, reordered, conflicting, nonfinite, boolean-valued,
wrong-clock and wrong-frame feedback are rejected. Multiple internal operations reuse the same
sample at one event; they do not manufacture new measurements. Estimator propagation between
sensor updates is allowed when the estimator provides an authentic 100 Hz estimate with its
original validity identity. The old 50 Hz held-feedback facade remains separately selectable.

## Reference domain and versioning

`schemas/sim_ready/v2/reference.json` describes a sampled Frenet reference over the same installed
centerline and authoritative corridor. Required samples are canonical station, lateral offset,
relative heading, supplied curvature, desired body-longitudinal vx and explicit zero force/mass
reference. SI, left-positive coordinates, linear interpolation of unwrapped heading and the selected
zero-sideslip geometric reference meaning are explicit. Sample spacing is at most 0.0501 m.
The native preview keeps vy_ref=0, r_ref=vx_ref*kappa_ref and delta_ff=atan(wheelbase*kappa_ref).
These are the existing geometric preview, not proof of dynamic force balance or feasibility.

Constant1m/s is the initial required functional benchmark, not an actuator cap or module limit.
Compliant spatially varying body-longitudinal velocity samples use the same API/configuration.
Optional variable-velocity and representative-racing levels require external feasibility/readiness
and separate execution authorization as stated in PROGRESSION.md; no new campaign is implied.

Periodic references identify exactly the Levine period 62.77379646790066 m with endpoint excluded.
Finite references include both endpoints and never wrap or extrapolate. Required nominal preview
and original optimized states must remain covered; insufficient coverage inhibits with an explicit
reason. Supplied velocity and curvature are never regenerated. Scalar speed, arbitrary Cartesian,
time-parameterized, reverse or discontinuous references and extra dynamic reference channels are
unsupported. Existing authoritative corridor, forward/Frenet-domain and initial-alignment checks apply.

A reference has immutable identity/content SHA256, track/frame, provenance, coverage and valid_from/
valid_until. The exact message is retained. Its identity is bound to every preparation and original
packet. External references never obtain optimized-packet authority directly.

Bounded replacement policy: before initialization, another valid reference may be loaded. Once a
session is initialized, any replacement returns REFERENCE_REPLACEMENT_REQUIRES_RESET without
altering active/pending authority. Reset, externally establish valid startup and load the selected new
reference. Reusing an ID with changed content is rejected; use a new version ID. Invalid replacements
retain the current reference. Expiration or withdrawal inhibits immediately; previous trajectories
cannot authorize further commands. In-flight solves are never mutated.

## Exact logical event order

```text
Authentic feedback at t
    -> eligible completion / waiting packet handoff
    -> TVLQR on active valid trajectory
    -> checked native command exposed
    -> endpoint latches and reports actual disposition
    -> eligible nominal / urgent NMPC release
    -> private prepared result until declared availability
External physics advances through next 10 ms under prior authoritative execution
```

| Event | Required behavior |
| --- | --- |
| prelaunch t=0 | initialize; solve/admit startup plan0; actual preposition report; external enable |
| t=0 moving event | fresh original sample0 reused at same time; track/check/report; no recurring release |
| 0.01...0.09 s | distinct fresh samples and applications at each event; original urgent demand may release on a genuine event |
| t=0.10 s nominal release | feedback/handoff/tracker/application first; release plan using genuine current state and actual input |
| 0.11...0.19 s | plant continues under active trajectory; plan remains private despite host solve return |
| t=0.20 s | completion/handoff before tracker/application, then coincident nominal release |
| subsequent events | repeat 10 ms grid, nominal release every 100 ms; one pending preparation |

A recurring preparation is logically available at release+100 ms, independent of host duration.
Successful, failed and reference-domain-rejected outcomes remain private until that event.
The response preparation_completion field then reports ACCEPTED/REJECTED and reasons; an older
usable packet may retain its original authority. No nominal fallback command is invented.
Host synchronous execution may delay wall execution, but the simulated vehicle advances through all
intervening events under the active trajectory. Simulation owns physics advancement; never jump
straight to the new packet or freeze simulated vehicle motion over its logical preparation interval.
Busy nominal releases are recorded MISSED_RELEASE without queuing. Existing urgent demand is
retained/consumed by the existing policy; no adaptive release frequency or availability is introduced.
No host real-time qualification follows from this schedule.

## Application and actuator contract

`schemas/sim_ready/v2/application.json` requires session, configured endpoint, consecutive one-use
application ID, exact proposal ID, same logical application time, disposition="exact_native_latch"
and the observed native pair. Startup application ID1 uses proposal0; moving IDs continue from2.
Requested, checked, translated, latched, physical actuator state and interval-average effect are
separate observations. The optional physical observation object must state provenance and meaning.

`NativeLatchAdapter` supports endpoints that truly accept and observe front angle plus force/mass.
It does not fabricate actual steering state from a steering target or native acceleration from a
speed target. Target-speed/PID, steering-rate-only, speed-capped or delayed/asynchronous-latch
endpoints return ACTUATOR_ENDPOINT_INCOMPATIBLE until a characterized contract is reviewed.
Actual target Gym source/endpoint was unavailable here. The source-verified upstream preview below
is conditional and is never supplied as an exact-native application.

## Transport, errors and evidence

AF_UNIX uses one UTF-8 JSON object per line, at most 2 MiB, no NaN/Infinity or duplicate keys.
`request={schema,request_id,method,args}` uses consecutive IDs from1. Replies carry matching
schema/request_id and result. Only allowlisted public methods are dispatched. Use a private mode0700
socket directory; socket mode0600. One connection/session, bounded timeout/request count/wall time.
Malformed transport/EOF closes authority; the external owner must stop further physics/application.
The client/ROS bridge imports only Python3.10-compatible stdlib modules, never native numerical libraries.

Scientific output lives in a mandatory fresh directory. See EVIDENCE_GUIDE.md for file schemas,
original-time prediction errors, partial failure evidence and post-run plots. Source/runtime admission
is mandatory before numerical composition. The qualified available image is Linux ARM64 CPython3.12.14;
AMD64 remains blocked pending the actual owner environment and its independent qualification.


## Corrective optimizer admission and numerical disposition

Before solving, retain the exact original NLP initial state, full parameters and guess. Preserve raw
optimizer x/g/objective and original statistics. Independently test raw shape/finite feasibility at the
unchanged constraint1e-6 and variable1e-8 tolerances. Only first progress coordinate may be restored
to the exact NLP initial progress within those tolerances; re-evaluate the complete copied decision
against identical parameters/equations/bounds, require exact initial-progress equality and keep strict
canonical/physical/packet checks. Use the admitted copy consistently for warm start, prediction,
packet and gains. Measured states, later nodes, controls and slacks are never clamped. The known
recurring initial state remains the original nonlinear prediction, never future truth.

The original7d25347 failed startup remains FAILED/consumed. A separately authorized replacement
on144e82b passed the complete2s local independent-NumPy-plant case:400physical5mssteps and200genuine
100Hz moving applications,20successful preparations,19accepted packets and onepending at stop.
This is local synthetic truth-feedback evidence, not actual localization/Gym/AMD64/physical readiness.
Both claims remain consumed and no further attempt is authorized. Full raw/admitted/NLP/physics/
application histories and independent readiness/post-run receipts are retained.

## Parameter ownership and upstream Gym candidate

The authoritative prediction profile remains synthetic m2kg/Iz0.025kgm²/L0.30m/Cf=Cr45N/rad/mu1,
N8/dt0.1/fourRK4substeps and the original solver options. Actual plant parameters are separate.
Upstream defaults and the historical analytical local-equivalence mapping are context, not substitution
authority. The supplied ZIP's historical native tree is isolated and never imported or benchmarked.
See corrective/PARAMETER_OWNERSHIP.md and the versioned machine registers for exact source identities.

The conventional upstream is pinned at4fdb9c7e6fb7c701290f4dc18377d07c1681724f. It accepts steering
and scalar-speed targets; its high-speed state is [X,Y,delta,v,psi,r,beta]. Public linear_vels_x=v,
linear_vels_y=0 are not the two canonical body velocities. The separately configured adapter derives:

```text
vx=v*cos(beta); vy=v*sin(beta); beta_dot=b0+b1*a_scalar
native_equivalent=a_scalar*cos(beta)-v*sin(beta)*(beta_dot+r)
a_scalar_desired=(a_cmd+v*sin(beta)*(b0+r))/(cos(beta)-v*sin(beta)*b1)
v_target=v+a_scalar_desired/Kp
```

Kp follows the actual forward acceleration/braking branch computed from admitted endpoint parameters.
Speed/acceleration saturation, the explicit external cap, actual steering and delayed target are logged
separately. Low-speed/reverse/unsafe inversions are rejected. Steering uses the unchanged native
rate validation plus independent plant rate/queue behavior; no double rate law or noncausal compensation.

UPSTREAM_CANDIDATE_CONVERSION and UPSTREAM_SOURCE_VERIFIED_CONVERSION are diagnostic statuses,
not actual-target qualification. Exact source hashes and matching isolated function evidence are required
for source-verified status. The current candidate is deliberately noncommanding: apply returns
INCOMPATIBLE_TRANSLATED_INPUT_HISTORY, command=None, no endpoint call and no native_latched.
Submitting its versioned report to Control inhibits with GYM_TRANSLATED_INPUT_HISTORY_NOT_AUTHORIZED.
The exact-native contract remains unchanged. A speed target cannot be fabricated into an exact pair.

A retrospective interval-average a_equiv=(delta_vx-integral(r*vy))/duration is a diagnostic with original
interval identity, not measured force or a known start-of-interval input. New actuator.jsonl and
apex.gym.* /1 schemas keep these observations separate from existing native columns. Primary must
review the smallest preceding-input policy proposal in corrective/APPLICATION_HISTORY_PROPOSAL.md
before any translated endpoint can command through Control. The actual modifiedCGengine, endpoint,
parameters and AMD64 runtime are still required; upstream behavior does not confirm those assumptions.
