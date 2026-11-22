# Proposed nominal-only numerical episode termination

**Status: PROPOSED; REQUIRES APPROVAL from Control, Simulation and Safety. BLOCKED for actual simulator/physical stop enforcement.**21 November 2026. This procedure neither implements a step owner nor prescribes braking, coasting, zero steering or another physical safe-stop command.

## Exact source paths and verified semantics

W1 WORK source:`external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/{session,records,validation}.py`; its`docs/pre_sid/preintegration/{LOCAL_INTERFACE,WORK}.md`. Existing design baseline:`docs/MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md`, section7. Gym step/watchdog source:`apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/gym_bridge.py`. Preserved runtime issue:`docs/SIMULATOR_TIMING_RESOLUTION.md`. See[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) for hashes.

| Existing W1 status/operation | Verified source meaning | Proposed episode interpretation |
|---|---|---|
|`VALID_NOMINAL`,stage proposal|Only status allowed to carry finite two-vector; proposal/source packet/sample/session IDs|May proceed to actual-event application check, not proof of application/physical permission|
|`VALID_NOMINAL`,stage application_checked|Single-use application check succeeded; steering may be elapsed-time clamped|Eligible only for approved exact checked-pair model latch; still not an endpoint ack|
|`ACCEPTED`|Replacement offered/accepted into buffer; no command|Not a tracking command. Continue only through fresh eligible propose/check path|
|`REJECTED`|Replacement/failed preparation outcome; no command|Older unexpired nominal can remain usable. Don't terminate solely on every replacement rejection|
|`NOT_READY`|Future nominal start/no waiting packet; reset event can also journal this status|No new command. Continue only if another valid nominal trajectory is actually available|
|`INHIBITED`|Session failure path latches inhibited; reasons and command=None; bad feedback/identity/evidence can cause it|Latch episode termination; do not fabricate zero/brake/previous command as new nominal|
|`OBSERVED_BY_CALLER`|One-use caller assertion after checked record; no command/physical acknowledgement|Bookkeeping, not new authority or proof of a vehicle endpoint|
|`CLOSED` / close|Clears pending/waiting/issued authority and makes future checks fail; no actuator/plant action|Lifecycle housekeeping after owner revocation; close alone cannot end simulation physics|
|Reset|New Session/fresh components; old authority invalidated; returns Session ID, not nominal command|New startup/episode approval required; no automatic recovery transition|

`PREPARED` is a preparation journal status, not a drive command. Some failed preparations yield a packet=None/rejection and may leave previous authority usable; boundary exceptions may instead return INHIBITED and latch failure. The orchestrator must inspect actual returned status and active eligibility, not flatten every preparation failure into the same event. Frozen W1 owns these semantics; no algorithm or admission change is proposed here.

## Scope and proposed episode states

Scope is an **independent numerical model** with separately owned input and integration-event scheduling. Episode states are external orchestration labels, not new W1 Output values:

```text
PRELAUNCH → NOMINAL → TERMINATING → ENDED
              fault ────────↑
No automatic recovery/restart within the same episode.
```

PRELAUNCH requires approved source/environment/admission, reference/model/clock identity, valid initial state and actual input seed, startup nominal authority, independent model application/ack journal and evidence/resource budgets. Startup solver/setup cost must be recorded separately; no runtime is made instantaneous by moving its timestamps. Missing approvals keep the episode unreleased.

NOMINAL means each due decision/application uses current eligible feedback, original source authority, known applied history and the approved application gate. During preparation, the model/world continues under its actual held input and available nominal tracking; it is not paused to conceal solver latency. Worker busy/timeout/replacement rejection is reported as a miss while old authority remains eligible. **When no eligible nominal remains, the nominal-only episode ends.** There is no implicit baseline fallback/hold-as-qualified-recovery result.

## Proposed termination triggers

Latch TERMINATING on INHIBITED; invalid/unverifiable current source/reference/clock/session; exhausted/expired nominal authority; unknown or conflicting required application history; model-domain exit or collision condition as specified by the owners; evidence/journal/resource failure; or requested scheduled episode completion. Record scheduled completion separately from faults. A rejected/not-yet-ready replacement with still-valid old authority is not itself global no-nominal failure.

## Proposed numerical end procedure

1. The event owner records the **first recognized** trigger: episode/session/source/progress/worker generation, triggering operation/status/reasons, current simulation event/time and guest wall/domain, last verified feedback/sample, active/original plan authority, actual held input and last application/ack IDs. Do not backdate detection to make a deadline appear met.
2. Latch TERMINATING so no new nominal preparation release/proposal/application is authorized under that episode. Retire worker requests/generation and mark late results unusable before they can attach. A success status arriving late cannot reopen ended authority.
3. Disposition every pending application according to an **explicitly owner-approved same-time event order**. If an application already occurred, preserve that actual event; do not retroactively revoke it. If still pending when termination is recognized, invoke the agreed cancellation policy and record success/failure/unknown. No stronger cancellation/revocation protocol is assumed to exist today.
4. Independent **model integration owner** revokes the episode's next-step permission and acknowledges the final completed step/time, whether any integration is already in progress, actual last latched/held pair and pending application dispositions. End before the **next unapproved model application/integration event**. An already-processed step remains in evidence; no erasure/rollback or extra “stop step” is invented.
5. Close Session/owned workers under approved bounded cleanup policy; reject new/late input for ended generation. This is cleanup, not braking. Log worker/descendant exit or cleanup failure without fabricating a complete run.
6. Preserve ordered partial history, first cause, final actual state/time/input, coverage/misses, trigger and owner-end acknowledgement, any unresolved dispositions and output checksums/final index. Enter ENDED only with confirmed model-step/application cessation; otherwise report **termination enforcement unconfirmed**, preserve failure evidence and do not claim a complete demonstration.

Journal/output/worker/cleanup limits and exact same-time ordering remain decisions to freeze before any experiment. Evidence writes must not silently block the tracking loop or overwrite required acceptance records. If final index/logging fails, report incomplete evidence, not nominal success.

## Why this does not define a physical stop

GymBridge owns independent timers. Ceasing a publisher, closing a socket, calling Session.close or killing a worker does not stop its physics loop. Existing watchdog may force **target speed/steering zero after timeout**; that is observable implementation behavior, **not a physical braking guarantee or the proposed scientific episode-termination enforcement**. It may also create additional model evolution after nominal loss. No stop distance, force, coast law, neutral command or actuator fail-safe is specified/approved here.

Future simulator nominal-only execution needs a reviewed episode/step owner that can acknowledge end and prove no subsequent episode step/application, plus an independently approved physical safety behavior if relevant. No such enforcement API is implemented in this handoff. The selected dynamic model's0.5 m/s lower domain and unchanged0.30 m/s command cap remain unresolved; stopping cannot be simulated by forcing invalid low-speed states into that model.

## Simulation will provide / current limits

Simulation provides exact current Gym step/watchdog semantics, proposed model-owner event/end record, original recorded timing failures and source/reset contracts. It will implement a model-owned end acknowledgement only in a later approved scope. Current sources do not provide a qualified W1 model application/episode-end endpoint, physics-clock mapping or physical stop guarantee.

## Control and Safety decisions

Control must confirm status-to-lifecycle interpretation, original-versus-new active authority, worker/pending-command disposition, source/reset and prior-applied-input policy. Simulation must define integration owner, step boundary and actual no-more-steps acknowledgement. Safety must approve nominal-only fault/unknown-disposition policy, same-time cancellation, evidence/resource faults and the separate future vehicle safe-stop requirements. No proposal is treated as approved merely by appearing in Phase 7B.4.

## Eventually required tests

First stdlib fake-event-owner tests: replacement rejection with valid old nominal, expiry/no-nominal, inhibited/current-state faults, exact same-time fault/application orders, pending-check consumption, ack failure/conflict, generation/reset/late completion rejection, journal/resource/cleanup failures, no step/application after confirmed end, and honest unconfirmed-end outcomes. After separate source/admission/experiment permission, new bounded independent moving-model numerical cases with actual chronology. No current W1 G0/G1/smoke rerun, ROS activation, simulator restart or vehicle command.
