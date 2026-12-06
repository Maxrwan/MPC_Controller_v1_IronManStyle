# AI Implementation Context - APEX SIM_READY_V2

Give this document plus both authoritative contracts and the machine schemas to the Simulation
team's AI development tool. Verify every generated adaptation against those contracts and actual
engine source before execution. AI-generated code is not acceptance evidence.

## What Control already implements

The callable module owns startup numerical preparation, the original N8/0.1s/0.8s NMPC, predictor,
warm starts, TVLQR gain generation, packet authority/buffer,100Hz tracking, command validation,
fixed100ms preparation availability, nominal10Hz releases, urgent/busy handling, reference admission,
application history and standardized evidence. Use the admitted factory or AF_UNIX service.
Do not reconstruct these operations in ROS, build a second scheduler or substitute synchronous
N20 first-command MPC. Do not replace the solver, retune weights/tolerances, change physics or
prediction discretization, regenerate Planning geometry/speed, or insert supervisory fallback.
A source/runtime admission failure is an incompatibility to report, not a check to remove.

## What Simulation implements

Connect the authoritative clock and authentic100Hz localization to the stdlib bridge. Map estimator
CG body velocities and centerline Frenet state using declared frames/track identity. Connect a
characterized real actuator boundary, independently observe application disposition, advance the
actual plant and retain independent truth and physical actuator observations. Keep ROS3.10 isolated
from native numerical Python3.12. Preserve the team's accepted functional baseline as a separate mode.
External owners establish valid startup/input, motion permission, safety policy, stopping and cleanup.

## Exact lifecycle and complete example

`examples/sim_ready/v2/scripted_session.py` is executable and demonstrates the complete public
lifecycle. Its packets/state are scripted and it does not qualify physics. `messages/session.json`
contains literal valid configuration, reference, initial feedback, initial held input, prelaunch report,
enablement, moving feedback and application report examples. Session/proposal/application IDs
must come from the live output; never copy a literal example ID into production reports.

1. Admit the exact source/runtime. Create a fresh mandatory evidence directory.
2. Load a valid periodic or finite Frenet reference. It receives no optimized authority.
3. With motion gated, initialize authentic sample0/time0 and actual held native input.
4. Actually latch the checked startup pair; report exact native latch with observed prelaunch time.
5. External owner permits the valid initial condition and explicitly enables Control.
6. At t=k*0.01: authentic sample -> eligible completion/waiting handoff -> TVLQR/check -> output.
7. Actually latch the output, report matching session/endpoint/IDs/time/pair, then advance physics.
   Control releases eligible NMPC after the report. New recurring results remain private until t+0.1.
8. On any nonnominal status/disconnect, revoke bridge enablement and invoke external stopping policy.
9. Close Control, confirm no more physics/applications, finalize evidence and produce offline plots.

The same reference identity binds preparation and original packet. A live replacement is rejected
with REFERENCE_REPLACEMENT_REQUIRES_RESET; reset and reestablish startup for the new reference.
Withdrawal/expiration revokes authority immediately. No finite wrapping or preview extension exists.
Rejected/failed preparation outcomes become visible only at declared availability; a usable older
packet may retain authority under the original rules and external reference. The API reports its
completion outcome; external mission/safety policy remains outside Control.

## Representative invalid messages

`messages/invalid_examples.json` gives literal cases with expected rejection categories.
Reject stale/restamped feedback, skipped IDs, unknown health, wrong frame/track, scalar speed,
missing curvature, expired/withdrawn references, insufficient finite coverage, arbitrary Cartesian
trajectory, application-ID replay, target-speed disposition and modified latch pair.
Never repair these by inventing curvature, making health healthy, substituting simulator truth,
relabeling speed as vx, fabricating a native applied pair or weakening the controller model domain.

## Scientific and physical limits

Canonical `[vx,vy,r,e_psi,s_abs,e_y]` stays SI and centerline Frenet. Native `[delta,a_cmd]` is front
road-wheel angle and Fx/m. `dvx/dt=a_cmd+r*vy`; actual target speed application remains unqualified. Dynamic
initialization requires forward valid speed; synthetic preposition is not a physical start maneuver.
Document plant equations, origin/frames, actuator dynamics/saturation/caps and sensor idealizations.
Truth-feedback validation is separately labeled; production estimation cannot silently consume truth.
ARM64 runtime qualification is not AMD64 qualification. Actual Gym engine/bridge implementation and
owner motion contract were not available. The supplied historical ZIP/PDF/AMD64 lock establish
context, not actual installed source or runtime admission.

## Diagnose and report incompatibility

Read identity()/diagnostics(), summary.json, events.jsonl, handoffs.jsonl and preparations.jsonl.
Distinguish localization error, Planning tracking, active nominal tracking, original prediction error
and actuator error using EVIDENCE_GUIDE.md. Retain originals and partial failures. A blocker report
includes exact source/runtime/reference hashes, first rejected message/operation/time, reason,
requested/latched/physical observations, clock chronology and owner stop confirmation. Do not retry
failed numerical experiments or change science to produce a favorable integration result.

See [optional reference/velocity progression and recorded replay](PROGRESSION.md). Constant1m/s
is the initial required benchmark; compliant spatially varying body-vx profiles use the same API.
Reference speed does not impose an actuator cap. Subsequent Simulation evidence must include
exact engine/source/vehicle/launch identities and original physics/application histories.


## Corrective/source ownership additions

The selected optimizer admits an owned copy only after raw/full feasibility, restores solely first
progress to the exact NLP input within existing tolerances and reevaluates. Do not generalize this
into state clamping, retuning or a different model. The replacement local2s run passed once; both
allowances are consumed. Retain original failure and replacement evidence as separate runs.

Use the explicit parameter ownership and compatibility registers. Never load the external ZIP's native
APEX tree or historical mapped YAML/options into Control. The corrected external reference differs
from the admitted reference; do not replace it automatically. Verify imported origins/profile identities.

The upstream Gym candidate is noncommanding. Its inverse speed law and instantaneous scalar/body
conversion are not a realized native latch. Do not fill native_latched with requested commands, select
an automatic fallback, change the predictor's preceding input, teleport steering or suppress actuator
lag. Record translated targets/observations in the versioned actuator stream. Missing target source or
application-history policy is an incompatibility to report using the checklist/proposal. Never treat
REPORTED_EXTERNAL or CONFIRMED_UPSTREAM assumptions as CONFIRMED_TARGET.
