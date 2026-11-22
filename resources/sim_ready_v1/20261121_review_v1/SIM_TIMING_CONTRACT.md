# Physics-step, truth and Control time contract

**Status: VERIFIED for existing source contracts/prior offline evidence; BLOCKED for live W1 exact-time feedback.**21 November 2026. No timestamp, rate, clock or freshness contract is changed or approved here.

## Exact sources

- `apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/{gym_bridge,step_truth,truth_ros}.py`; `launch/humble_simulator.launch.py` in the same package.
- `runs/mpc_phase5/engine_sources/{f110_env,base_classes,dynamic_models}.py` (copies of the earlier inspected engine, not newly executed physics).
- `tools/mpc_handoff/{core,ros_consumer,protocol,transport}.py`; `tools/mpc_sidecar/contracts.py`; `tools/mpc_contract/{core,experiments,fixtures}.py`.
- `docs/mpc_phase5/STEP_TRUTH_V2_CONTRACT.md`; `docs/mpc_phase6/STATE_HANDOFF_V1_CONTRACT.md`; `docs/MPC_PHASE{5_TRUTH_PUBLICATION,6_STATE_HANDOFF,7B3_TIMING_AND_INTERFACE}_REPORT.md`; `docs/MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md`.
-W1 WORK snapshot`external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/{records,validation,session}.py` and`docs/pre_sid/preintegration/LOCAL_INTERFACE.md`.

## Source timing and sample ownership

Fresh read-only archive hashes of the stopped Humble engine's `f110_env.py`, `base_classes.py`, `dynamic_models.py` and `laser_models.py` match the preserved Phase 5 sources: [current_engine_source_observations.json](current_engine_source_observations.json). This verifies source bytes, not current live state, parameter memory or actual delivered step timing. Host bridge source is inspected statically; no currently running bridge or activated diagnostic is claimed.

| Layer | Existing contract | Meaning/limit |
|---|---|---|
| Physics |10 ms bridge timer; engine nominal timestep0.01s | Timer opportunities are not guaranteed wall execution times. Bridge steps only under its command-latched conditions; a stopped/uncommanded vehicle does not prove physics is advancing |
| Engine step | Original `env.step([[steering_target,speed_target]])` once | Full engine return includes collision processing. A failed step has unknown advancement; diagnostic code never retries it |
| Capture | After that return, same owner thread; immutable seven-state copy and consistency checks | `TruthCapture.completed` verifies exactly one nominal increment from reset baseline and equality with returned observation |
| Ordinary ROS scan/odom | Separate default4 ms publication timer | Publication can repeat existing observation; current node ROS stamp is not engine integration-valid time |
| Optional truth |20 ms timer (**50Hz**), best-effort/volatile/depth1 | Latest completed immutable snapshot only; skips nominal physics steps, can repeat a snapshot. Consumer rejects duplicate/backward step IDs; publication does not cause another step |
| TCP/state | Latest-only sender and one receiver connection, default`mpc:8766` | Input-only; no actuator reply. Raw truth cap8192 bytes; framed packet cap16384 bytes including LF |
| W1 target |10 Hz full preparation,100 Hz tracking | Existing Session owns lifecycle but does not implement scheduling or detached preparation concurrency |

Truth is startup-disabled (`step_truth:=false` / read-only `enable_step_truth=false`). Current containers are stopped. These rates are source configuration and intended opportunities, **not measured current delivered rates**. Prior simulator timing report remains unresolved; it records expired publication intervals and host-vCPU attribution uncertainty. Do not infer that dependency isolation fixed scheduling.

## Exact clock fields and chronology

Raw schema`apex.simulator.step_truth/2` retains:

| Field | Domain / interpretation |
|---|---|
|`instance_id`, `session_id`, `step_id`| New instance per diagnostic lifetime, new session before reset; local completed bridge-step ID since reset baseline. Capture failure can consume an ID; never infer a successful sample from the ID alone |
|`sample.physics_elapsed_s`| Actual engine nominal simulation time after return, epoch-local; not ROS or Unix time |
|`sample.nominal_step_s`| Exactly0.01; endpoint clock increment checked against engine baseline |
|`sample.step_start_monotonic_ns`| Guest wall-monotonic time before full original step |
|`sample.step_return_monotonic_ns`| Guest wall-monotonic time after return |
|`sample.capture_monotonic_ns`, `capture_epoch_ns`| State-copy/validation completion observations, monotonic and Unix epoch; not replacements for physics validity time |
|`publication.monotonic_ns`, `epoch_ns`| Sampled before serialization; future queue/send costs remain part of age |
|`publication.age_from_step_start_ns`, `max_age_ns`| Valid sample age, exactly publication−step_start; max50,000,000ns |
|`publication.clock_id`|`linux-boot:<guest boot UUID>`; boot identity alone is insufficient for arbitrary namespace comparison |

The parser enforces`step_start ≤ step_return ≤ capture ≤ publication` and valid age≤50 ms. Canonical schema`apex.mpc.canonical_state/1` preserves the entire truth object, source/session/step, progress epoch and reference identity, and adds **`received_monotonic_ns`, `received_epoch_ns`, `converted_monotonic_ns`**. The first two are original Humble consumer receipt; the third is valid conversion completion, or an invalid-event marker. They are never overwritten with receiver/current time.

Phase 6 wire`apex.mpc.handoff/1` adds sender UUID, connection UUID and wire sequence under HMAC; it does not create a physics timestamp. Receiver observation/use times are supplied locally to`ReceiverGate.accept/current(now_ns)` and recorded in its diagnostics. Keep those receiver/optimization observations distinct from the canonical packet's original receipt field.

Before any cross-container monotonic subtraction, Phase 6 requires identical **guest boot UUID + time-namespace link + timens_offsets SHA-256**. The Humble shim also checks the enrolled source process PID domain. Host macOS monotonic time is not compared to guest time. Previous fixture runs verified matching domains for those processes only; a new live process requires fresh enrollment/domain verification. Source/GID/instance/reference mismatch or unverifiable domain rejects.

`absolute_physics_ros_stamp_known=false` remains explicit. Do not compute absolute physical validity from a ROS header, guest epoch, receipt time, `step_id*0.01`, or a presumed real-time factor. The engine reset may itself step while setting its initial state; `finish_reset` records actual`engine.current_time` as baseline. Future event mapping must bind that actual baseline, source session and step increment. No affine host/guest/simulation map was qualified.

## Existing freshness/reset rules

Valid raw age≤50 ms is rechecked at conversion, send, receiver accept/current use. Expiry/disconnection/invalidation clears cached authority; invalid packets withhold numerical state. Exact source increments may skip physics steps within the existing≤0.05 nominal-second continuity bound; no missing laps are guessed. Source session transition resets projection/progress epoch; retired sessions reject. A new instance/GID needs enrollment; a TCP reconnect is not permission to rebase an unexplained source jump.

Canonical vector is`[vx,vy,r,e_psi,s_abs,e_y]` from the **same captured step**. Low-speed validity is not dynamic model eligibility. Freshness, numeric feasibility and exact same-instant availability are three separate checks.

Raw `state7` order is `[x_m,y_m,steering_rad,speed_mps,heading_rad,yaw_rate_radps,beta_rad]`, indices0–6. Map axes and heading are right-handed/CCW; model body x is forward and y left. For endpoint `abs(speed)>=0.5`, truth decodes `vx=speed*cos(beta)`, `vy=speed*sin(beta)`, preserving signed reverse speed. Below that threshold the engine's kinematic pose equations ignore retained beta: export `[vx,vy]=[speed,0]` with `dynamic_body_velocity_valid=false`. Reverse dynamic validity is not forward MPC eligibility. Yaw rate remains the integrated engine state, not a newly differentiated physical measurement. Projection uses installed centerline tangent/curvature; `e_y` left positive, `e_psi=wrap(heading−centerline_tangent)`, progress unwrapped. No beta, dynamic lateral velocity, physical CG health or absolute physics/ROS stamp is fabricated.

## The50 Hz/100 Hz mismatch

Illustrative aligned **virtual simulation-time fixture**, not a measured running simulator timeline. Times are offsets from an arbitrary known sample event; no reset-origin mapping is assumed:

```text
nominal time (s)       0.00    0.01    0.02    0.03    0.04
physics endpoints       P       P       P       P       P
50 Hz latest export      S       -       S       -       S
100 Hz tracker check     T       T       T       T       T
sample available        .00     .00     .02     .02     .04
exact-instant?          yes     NO      yes     NO      yes

With10 ms logical delivery delay, sample.00 arrives at time.01:
check at.01 requires state valid at.01; available.00 is already stale
under W1 even if its guest wall age is only11 ms (<50 ms).
```

W1 `Feedback(sample_id,time,state,clock)` requires **`Feedback.time == now` exactly**, monotonic operation time, matching clock identity and non-replayed/non-conflicting sample identity. Relevant public decision/check operations include prepare, complete, offer_waiting, propose, check_application and observe_applied. Identical feedback may be reused at the identical instant; calling again later is not the same case. Stale/future/invalid authoritative feedback inhibits until explicit reset. Equality is not a50 ms tolerance.

Prior Phase 7B.3 stdlib-only tests:47 passes;140 preserved accepted Phase 6 packets. Their offline same-instant checks set virtual now to each record's nominal physics time; that did **not** prove the live simulator was still at that time on receipt. Cadence fixtures showed:

| Virtual condition | Pointwise exact checks /100 | First persistent failure |
|---|---:|---|
| Aligned50 Hz export/100 Hz tracker,zero logical delay |50|0.010s|
| Exact-event100 Hz source/tracker,zero logical delay |100|None in fixture|
| Either50 Hz or100 Hz source with one10 ms delivery tick |0|0.000s|
|50 Hz source with5 ms decision phase offset |0|0.005s|

Pointwise50/100 is an optimistic count ignoring latching: the first failure does not automatically heal on the next even tick. Publishing100 Hz alone does not solve transport/phase/current-time semantics. Restamping old state, discarding the original capture time, or equating wall-fresh with simulation-current would violate the contract.

## Proposed timing options requiring approval

**PROPOSED first numerical-model option:** exact-event feedback from the independent model at each actual decision/completion/application event, using the same captured simulation-time value for both state and operation. Model motion and held applied inputs continue while full NMPC preparation is unavailable; no pause/backdating to make preparation instantaneous. This option is logically consistent but no Linux/Levine/W1 numerical permission is granted.

**PROPOSED separate delayed-feedback option:** a Control-owned explicitly time-aware interface preserving raw valid time, receipt/current times, applied history, uncertainty/error/lag bounds and predicted-versus-observed state labels. Accepted predictorA for preparation is not automatically a delay-compensating state estimator. Model/uncertainty/numeric bounds and admission must be supplied; this option remains disabled/unapproved. Original strict validation and50 ms raw-age policy are not weakened.

Full blocking preparation also needs approved ownership/worker attachment: Session owner retains local token identity and tracker authority, worker owns full native preparation/warm start; completions carry actual availability, current feedback and original timeline. New state revision alone need not invalidate a same-epoch plan. A historical release-state audit record is distinct from fresh current feedback; Control must approve result applicability rules. No proposed worker API from Phase 7B.4 exists in frozen W1 today.

## Responsibilities and future tests

**Simulation provides:** source timeline, schema/field inventory, actual reset/step ownership, prior cadence/replay evidence and unchanged freshness bounds. It will later provide live clock pairs/step availability traces only under an approved observation scope.

**Unverified:** a live physics↔ROS↔guest-wall map, real100 Hz same-instant feedback, actual event order/availability while the VM is delayed, native worker continuity, and current source/receiver process-domain equality.

**Control must decide:** exact-event versus explicit delayed semantics, scheduling/event ownership, concurrent preparation/token/warm-start contract, current-feedback versus release-result freshness, deadlines/bounds and session/reset behavior. Simulation must agree step/application event order; Safety must agree failure/termination behavior.

**Eventually required tests:** new pure virtual chronology tests, duplicates/conflicts/reset/skips/reference/domain negatives and false-restamping rejection; later authorized native concurrency/current-feedback/actual-availability cases; finally separately approved stationary live clock/freshness observation. Existing47 tests and W1 consumed tests are evidence, not commands executed by this handoff.
