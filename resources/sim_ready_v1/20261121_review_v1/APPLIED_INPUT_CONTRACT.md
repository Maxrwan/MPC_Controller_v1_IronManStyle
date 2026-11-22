# Proposed independent numerical-model applied-input contract

**Status: PROPOSED; REQUIRES APPROVAL from Control/Simulation/Safety. Physical/Gym applied-input acknowledgement is BLOCKED.**21 November 2026. This is a documentation schema, not a new transport, implemented endpoint or command permission.

## Exact source/evidence paths

-Gym command handling:`apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/gym_bridge.py`, methods`drive_callback`, `drive_timer_callback`, `_apply_command_watchdog`; inspected engine copies`runs/mpc_phase5/engine_sources/{base_classes,dynamic_models,f110_env}.py`.
-Native command/state contract:`external/mpc_source/src/apex/state.py`; W1 WORK snapshot`external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/{records,session,validation}.py` and its`docs/pre_sid/preintegration/LOCAL_INTERFACE.md`.
-Existing no-application evidence:`docs/MPC_PHASE7A_SHADOW_RUNNER_REPORT.md`, `runs/mpc_docker_sidecar/output/phase7a/accepted-v1/integration/summary.json`, `tools/mpc_contract/shadow.py`, `docs/MPC_PHASE7B3_TIMING_AND_INTERFACE_REPORT.md`.
-Owner proposal baseline:`docs/MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md`, sections5–7. Hash ledger:[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md).

## What actually exists

W1 command order is **`[delta_rad,a_cmd_mps2]`**, with dynamic `a_cmd=Fx_total/m`, **not measured dvx/dt**. The tracker accepts an explicit actual preceding input. `propose` returns a `VALID_NOMINAL` command and a separate`requested` tuple from tracker desired diagnostics; those may differ because tracking uses its reviewed bounds/rate logic.

`check_application(proposal,current_feedback,now,applied,last_application)` verifies the issued proposal/session, original source trajectory authority at application time, current exact-instant feedback and preceding actual pair/time. It applies the existing elapsed-time steering clamp; therefore its returned command can differ from the proposal command. It consumes the proposal **once**, returning stage`application_checked`. The original packet may remain eligible even after a new active plan supersedes it; don't reject solely because its plan ID isn't newest. Expired original authority rejects.

`observe_applied(checked,current_feedback,now)` records **`OBSERVED_BY_CALLER`**, not independent physical acknowledgement. It validates the original checked record, stage, Session and one-use observation, and cannot run backward in operation time. A call succeeding is evidence that a caller asserted observation, not proof that any endpoint received/latches the values. Session itself never steps a plant or applies controls.

Gym instead receives `AckermannDriveStamped.drive.{steering_angle,speed}`; bridge passes **steering target + speed target** to the engine. Internal PID/steering dynamics determine acceleration and steering-rate inputs. Current seven-state truth contains actual steering state, signed speed, beta, yaw rate and pose, **no command/application ID, latched native Fx/m, steering target acknowledgement or RK4-substep applied-input history**. `/drive` recording shows published/requested values, not successful latch or physical delivery. TCP ACK means byte transport, not command application.

Phase 7A reports`applied_control_observed=false`, `vehicle_commands_published=false`; Phase 7B.3's shadow journal cannot produce applied records. Legacy native simulation application rows do not prove they passed W1's new application-check API (LOCAL_INTERFACE explicitly limits that evidence). No existing qualified external/Gym application endpoint was found.

## Proposed record: `apex.model.application_event/1`

Scope is **`independent_numeric_plant` only**, with producer/model/episode explicitly labelled. It is not simulator truth, a DDS/ROS message, an actuator wire format or a physical permission. Record each transition in an append-only bounded journal; do not mutate a proposal into an applied event.

| Field group | Required proposed fields/semantics |
|---|---|
| Schema/source |schema, scope, run_id, episode_id, plant_instance_id, plant/model/config hash, Control source revision/admission binding|
| Epochs/identity |source_instance_id, source_session_id, progress_epoch, control_session_id, worker_generation; reset retires all prior authority|
| Reference/track |track_hash,boundary_hash,map hashes, reference manifest/CSV/version binding; no name-only match|
| Event identifiers |monotonic event_sequence,event_id,application_request_id,plan_id,original_source_plan_id,proposal_id,checked_record_id; IDs scoped to episode/Session, not substituted for W1's local pending identity|
| Feedback binding |feedback sample ID,source step ID,original physics valid time,raw capture/receipt clocks,clock-domain binding and state digest; include the exact feedback used at propose/check/observe separately|
| Requested/nominal |`tracker_requested_pair` from W1 Output.requested; `proposed_pair` from original Output.command; proposal time and immutable digest|
| Checked |exact`checked_pair`, checked time/current sample, prior actually latched pair/time, original packet authority binding, check disposition; `checked_record_id` binds exact returned record|
| Latched |endpoint/model-reported`latched_pair`, actual latch simulation time,event/step and next-step coverage, endpoint ack ID, success/failure/unknown; **null until independent latch evidence exists**|
| Observed |independent model-owner observation of latch, ack receipt wall-monotonic/domain, observation operation time/sample, ledger digest; null while unobserved|
| Outcome |stage proposed/checked/latched/observed/rejected/failed/unknown/cancelled; reason, numerical/authority/input mismatch flags; observed-by-caller flag separate from independently observed latch|
| Clock domains |simulation_clock_id/epoch and integer event/step coordinate plus supplied W1 float time; wall-monotonic clocks labelled by verified domain. Unix observations separate; no raw cross-domain subtraction|

All pairs are two finite SI values with names/order **delta,a_cmd**. Never store a Gym speed target in `a_cmd`. Unavailable data is null plus reason, not zero. Each application request has at most one endpoint latch outcome. A complete applied history additionally needs a declared actual initial pair/time, held intervals and ordered coverage of every modeled integration interval; a list of optimizer outputs is not that history.

Numerical limits for byte count, journal capacity, pending requests, ack deadline and event-order rules must be finalized in the approved experiment manifest. Phase 7B.4 suggests one unresolved application for the first demo, but no unapproved numeric timeout becomes authoritative here. Required limits left undecided keep release blocked. Evidence exhaustion faults/terminates; it never silently drops history.

## Proposed application chronology

1. Before episode release, independent model owner records initialized **actual held input** and time. It may be a declared model-fixture seed; it must not be described as a measured Gym acceleration or inferred from the first optimization. Control must validate its domain and initialization assumptions.
2. At a tracking event, obtain exact current feedback and latest independently known actual pair/time. Call`propose`; log desired/requested, proposal and source packet separately. Shadow-only work stops at proposal and cannot enter the latch path.
3. Schedule one application request. At the actual modeled latch event, re-observe current feedback and call`check_application` using actual preceding latch history/time. A nominal proposal is not an application check. Capture any steering-clamp difference.
4. If checked valid, latch **exactly the checked pair** atomically through the independent numerical plant's input owner, or reject before latch. No undisclosed post-check clipping/conversion/delay. Log actual time/coverage; an endpoint failure or unknown disposition is not marked applied. Existing input holds only as defined by the running model until the agreed termination boundary; no safety claim follows.
5. Independent model owner emits an acknowledgement bound to that request/checked record and the actual latch. Receiver compares identity,pair,time,step and source/reference/model epoch. On a valid independent observation, call`observe_applied` once using **current feedback and nonbackdated operation time**, retaining the original actual latch time separately. Ack receipt may be later than latch, but a late receipt cannot make an expired current state valid.
6. Advance previous-applied context only from accepted actual latch evidence. Keep numerical warm-start solutions separate; successful preparation/handoff rejection does not imply application. If disposition is unknown, block new fabricated prior-input history and use the agreed termination route.

`check_application` already consumes a proposal; a failed endpoint cannot simply recheck the same proposal as unused. Control must approve atomicity or a new lifecycle if checks and latch can be separated. Exact duplicate external ack can be deduplicated before the one-use W1 observation call; conflicting duplicates fault. Old Session/source/progress generation, replay, future/backward time, mismatched pair or stale original authority rejects without modifying native mathematics. Same-time application/fault ordering must be explicit, not retroactively reinterpreted.

## What is genuinely observable?

| Source | Observable now / possible under proposed model contract | Not established |
|---|---|---|
| Offline shadow results |Proposed steering/Fx/m,prediction,status,time; unapplied flag|Actual model/Gym/physical application|
| Current truth `/2` |Same-step seven-state values, decoded velocities/branch flags,capture bracket/engine nominal time|Native applied force, targets, application IDs, actuator ack, physical CG calibration|
| Published `/drive` |Requested steering/speed and ROS publication stamp|Bridge receipt/latch event, PID force, actual physical actuation|
| Independent numerical input owner **proposed** |Exact latched native pair, simulation event/held interval and model state feedback|Physical or Gym truth; implementation/enforcement not yet provided|
| W1 observe_applied |Validated caller assertion tied to a checked record|Independent endpoint measurement by itself|

## Handoff responsibilities and tests

**Simulation provides:** existing Gym input/physics source contracts and honest truth limitations; a proposed separately owned numerical-model input ledger/endpoint. No production recorder is implemented in this handoff.

**Control must decide/supply:** previous-control initialization, source/request/check/ack authority, atomicity, history/hold interval policy, allowable ack delay, exact operation chronology, reset/recovery and endpoint mismatch behavior. Simulation owns actual model latch/step evidence. Safety must agree unknown-disposition and termination rules; future Gym/physical mapping also needs the actuator/Embedded owner.

**Unverified:** any new numerical latch endpoint/ack/enforcement, current physical force/CG/model equivalence, and model-only schema admission. The existing Phase 6 transport remains one-way state input; this proposal adds no return channel or actuator permissions.

**Eventually required tests:** stdlib fake-endpoint schema/identity/replay/reset negatives; shadow proposals cannot reach applied stages; exact checked-pair latch and differing requested/proposed/checked fields; single-use checks/observations; unknown/late/conflicting acknowledgements; held-input interval completeness and same-time faults. Only after separate approval, independent moving-model/W1 numerical cases. No live command test belongs to this package.
