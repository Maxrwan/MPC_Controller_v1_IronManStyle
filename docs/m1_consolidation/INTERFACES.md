# Departmental interfaces and runtime authority

The Control session is the single mutable owner of its reference binding, warm seed, pending preparation token, committed nominal timeline, active packet, accepted estimate and native-input histories, and nominal command eligibility. Transport decodes into that ownership boundary; it must never create an independent scheduler, buffer or history. A serialized optimizer worker borrows an owned request and returns an owned result under the session token. It owns no command or timeline authority. Supervisor owns driver selection, including Backup/stop and operator rearm. Embedded owns translation, actual application, watchdog/kill at the actuator boundary and native-latch acknowledgement. Perception, Planning and Embedded are the source owners of estimates, reference and native latch respectively.

```mermaid
flowchart LR
  P["Perception · original estimates 100 Hz"] --> C
  P --> S
  R["Planning · pinned geometry, reference and health"] --> C
  R --> S
  subgraph Control
    C["Session · validity, timeline, active plan, history"]
    C -->|"immutable request"| W["Single worker · NMPC admission and gains"]
    W -->|"prepared result"| C
    C -->|"active state, gain, acknowledged input"| T["TVLQR and 200 ms preview · 100 Hz"]
    T --> C
  end
  C -->|"eligible proposal and Control lease"| S["Supervisor · callbacks and independent 50 Hz watchdog"]
  B["Backup · gap, LiDAR, signed wheel speed"] --> S
  S -->|"selected command and lease"| E["Embedded · translate, enforce, latch"]
  E -->|"confirmed native latch"| C
  E -->|"confirmed native latch"| S
  E --> A["Physical actuator or explicit synthetic endpoint"]
  C -.-> D["Bounded asynchronous engineering telemetry"]
```

```mermaid
sequenceDiagram
  participant C as Control session
  participant W as Preparation worker
  participant S as Supervisor
  participant E as Embedded endpoint
  C->>W: Release with immutable future stitch and nominal predecessor
  Note over C,E: Existing eligible packet tracks while preparation proceeds
  W-->>C: Completed, admitted result and gains
  C->>C: Validate chronology and commit suffix before deadline
  C->>W: Next release after successful commit
  C->>C: At stitch, independently check activation
  C->>S: Original eligible proposal plus matching status lease
  S->>E: Callback-driven selection of one authorized source
  E->>E: Revalidate and enforce elapsed limits at application
  E-->>C: Original native acknowledgement
  E-->>S: Original native acknowledgement
```

## Transport, identity and leases

The authoritative detailed contracts are [Control/Supervisor](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/dc7dab9ed5161d861269c12b28b0bda1ad02ad01/docs/control_supervisor_integration/CONTRACT.md), [Backup](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/dc7dab9ed5161d861269c12b28b0bda1ad02ad01/docs/backup_control_shared/CONTRACT.md) and [Standstill](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/dc7dab9ed5161d861269c12b28b0bda1ad02ad01/docs/standstill_launch/CONTRACT.md).

| Wire and owner | Required semantics |
|---|---|
| `/state_estimate`, Perception to Control and Supervisor, `apex_msgs/StateEstimate` `apex-state-estimate/1.1` | Use the original 100 Hz estimate with sequence, source header stamp and frame, `stamp_us`, `publish_us`, `valid_for_ms`, mode, flags, `track_id` and `track_hash`. Canonical six-channel CG state and SI units from [controller](CONTROLLER.md#vehicle-and-reference). Launch also needs original planar pose. Original header and microsecond stamp agree to microsecond precision. |
| Planning package and `/planning/status`, Planning | Supply track ID, frame, accepted geometry identity and reference digest, bound to Control and Perception; status includes original time and existing T6/T7 and alignment checks. Planning owns the line, velocity, geometry and LIMITED behavior. Fused obstacles and kill switch stay with their existing authorized producers and Supervisor precedence. |
| `/drive_proposed` and `/control/status`, Control to Supervisor | Original eligible 100 Hz `AckermannDriveStamped` plus `std_msgs/String` JSON `apex.control.status/1`. In APEX, angle carries rad and acceleration carries native $a=F_x/m$ in m/s². Health has `controller,session,sequence,stamp_ns,valid_until_ns,eligibility,nominal_ready,reasons,active_plan_id,remaining_s,preparation,handoff,feedback_valid,applied_history_valid`. VALID adds `command_stamp_ns,command_frame`. Internally bind exact estimate key, history start, latest latch identity and plan. |
| `/scan_a1` (or pinned synthetic `/scan`), LiDAR, and `/vehicle/measured`, Embedded sensing | `sensor_msgs/LaserScan` uses original first-ray stamp, scan metadata, configured source frame and scan-age lease. A dedicated `AckermannDriveStamped` carries independent signed wheel speed in m/s with original stamp/frame, agreed encoder calibration, speed validity and slip policy. |
| `/apex/backup/drive` and `/apex/backup/status`, Backup | Original comparable Ackermann command and paired `apex.backup.status/1` with original stamp and frame. Preserve scan, wheel-speed and command freshness, reason and readiness. Launch adds grant ID, actual signed speed and cap-limited reference speed in m/s. |
| `/pre_drive` and `/supervisor/selection`, Supervisor to Embedded | Preserve all original command fields and header on forwarding. Supervisor-originated brake/zero has its own stamp. Selection JSON `apex.supervisor.selection/1` carries `state,driver,selected_ns,original_stamp_ns,frame,valid_until_ns`, with Control/session for nominal and launch ID when relevant. This is selection evidence. |
| `/supervisor/state`, Supervisor | Existing String state publication and independent watchdog at 50 Hz. Forward newest eligible matched command once via callback. Keep bounded unmatched/matched slots and original-stamp ordering. Proposed ROS QoS is reliable, volatile and depth 10. Delivery can reorder individual topics and lose a usable pair. |
| `/drive` and `/embedded/native_latch`, Embedded | Embedded alone publishes the translated device command. Proposed native acknowledgement `apex.embedded.native-latch/1` carries `producer,epoch,sequence,stamp_ns,valid_until_ns,clock,source,selection_stamp_ns,delta_rad,a_cmd_mps2,confirmed_latched`. Confirm true only at the authenticated boundary, with original timestamp and exact native pair. Source is NOMINAL, BACKUP, SUPERVISOR or EXTERNAL, and selection stamp is nullable correlation. A later measured response has its own channels, clock and units. |
| `/supervisor/start`, `/supervisor/startup`, `/embedded/actuator_status` | Authorized Trigger request and `apex.supervisor.startup/1` with `launch_id,issued_ns,expires_ns,profile_sha256,active,reason`. Embedded supplies `apex.embedded.actuator-status/1` with `producer,clock,profile_sha256,stamp_ns,valid_until_ns,ready,estop_clear,expiry_ready`. Revocation reuses the grant identity. `/supervisor/rearm` is an authorized operator Trigger after STOPPED or ESTOP per existing interlocks. |

Use integer nanoseconds on the shared ROS clock except fields with explicit units. Bind source, clock, frame, sequence and epoch. Estimate, latch, proposal and selection intervals are half-open. The Control lease is the earliest of the proposal deadline, active packet end, estimate expiry and native-history expiry. Supervisor also checks its own source validity, receipt silence, bounds and current authority. It forwards no renewal of an original stamp or lease. Explicit Control inhibition revokes nominal authority on receipt. An older/replayed or future sample cannot create fresh authority. A DEGRADED estimate can support already-admitted LIMITED eligibility as permitted by the incumbent, with readiness false. INIT, LOST, off-track, invalid estimates, insufficient speed or required history gaps inhibit nominal.

Desired is unconstrained feedback output. A proposal is limited feedback with original provenance. Selection is a separate Supervisor decision. Translation is an Embedded conversion to its device command. An exact native acknowledgement is the applied input pointer for the model. A translated speed setpoint, recent request, selected command, inferred acceleration or interval average cannot stand in for native values. Evaluate required held intervals from the original history, including during Backup; a later sound contiguous span may reestablish eligibility once the old missing prefix is outside required coverage.

## Lifecycle and failure boundaries

| Event | Control and authority behavior |
|---|---|
| Startup and standstill | Bind profile, reference and verified native artifact, then await fresh in-domain estimate and actual input. Until eligible, report inhibition. Ordinary STANDBY requests zero. If explicitly enabled, Supervisor can grant bounded Backup launch on fresh aligned OK localization/Planning, independent signed wheel speed and LiDAR gap, genuine zero-longitudinal native latch, clear kill/obstacles and matching Embedded readiness. Backup uses the lesser of its ordinary gap/curvature/obstacle speed reference and launch cap with existing gap steering, proportional effort and slew-compatible bounds. Supervisor pairs original command with exact grant ID. Until that response it selects zero; failure, breach or expiry invokes SAFE_STOP with kill priority. |
| Healthy nominal | Track original estimates on their 100 Hz opportunities, with current valid packet and actual applied history. Work proceeds asynchronously. Do not pause motion or replay missed commands. Supervisor may select eligible nominal in NOMINAL or LIMITED with its existing health, precedence and speed rules. |
| Failed preparation or overdue candidate | Record explicit failure or rejected handoff. Reject the result and preserve original incumbent coverage and lease rules. The scientific benchmark stops on a failed/late required renewal even while the incumbent still has time. Existing Supervisor checks use current eligible readiness, expiry and observation health. A portable continued-racing retry/rebootstrap after the missed stitch has no accepted selected-controller policy. |
| Activation refusal or expiry | Block that activation; no invalid candidate, dependent suffix, superseded result or expired proposal can gain authority. At loss of valid coverage inhibit nominal with reason. Supervisor alone uses accepted RECOVERY routing and Backup validity. A missed/failed renewal is neither a fabricated fallback packet nor a command to prolong racing. |
| Backup and return to nominal | RECOVERY chooses eligible Backup, with matching original command, independent signed wheel speed, LiDAR and fresh steering history. Control can prepare in the background where its session remains eligible, consuming true Backup latches. Return uses existing department health, line/heading/speed gates, accepted readiness, clean dwell and steering compatibility to the acknowledged latch. For launch both speed observations reach the nominal domain before readiness/dwell can support takeover. Failed Backup availability routes to Supervisor SAFE_STOP under existing rules. |
| Stop, reset, rearm and shutdown | SAFE_STOP uses Supervisor-generated braking independently of Control, then STOPPED requires healthy observed standstill with original dwell. ESTOP has kill priority and Embedded retains independent expiry/kill. Control reset/close invalidates tokens, warm seed, histories owned by that epoch, timeline, active packet, proposal leases and pending eligibility. No late result from the old session can republish. Rearm returns Supervisor to ordinary STANDBY and requires fresh authentic observations and reestablished readiness; it does not issue a launch grant. |

C2 must specify exact asynchronous startup activation with in-motion state, the effect of any admitted but uncommitted worker result on the next primal seed, and atomic invalidation or safe inhibition for a refused suffix and all descendants. It must also bind stale-pending command cancellation/revalidation across handoff, lease decrease, reset and selected-source switch. The Pi fixture services due application before completion/activation and sometimes retains a pending command through fractional activation under its own clocks. Its simulated ordering leaves the ROS/Embedded pending-command handoff contract open. Until the corresponding contract is admitted, inhibit when authenticity, history, source or lease is unresolved. A physical port must establish clock synchronization and sampling ages, authorized publishers, queue joins, exact actuation and other Ackermann field meanings, Float32 boundary handling, independent expiry, brake and hardware kill effects. No extrapolation of the racing model below its valid speed is authorized.

## Simulation adapters

Reuse exact-native state/application schemas, deterministic event ordering and external adapter ownership from [SIM-READY-V2](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4d8b20612aeae8b7cad642028dcb76bee4b3c6b4/docs/sim_ready/v2/APEX_Control_Integration_Contract.md), including feedback, reference, proposal and one-use application acknowledgements. Bind the selected V2 controller through the adapter, as that package uses historical V1 science with a narrow numerical admission backport. Legacy V1 profile is genuine 50 Hz feedback and application with 100 Hz tracker calculation. V2 exact-native smoke uses 100 Hz genuine feedback/application. The Pi logical fixture uses 100 Hz tracker opportunities and a 5 ms application objective with separate simulated plant/event time. Physical estimates and eligible Control proposals are intended at 100 Hz with independent 50 Hz Supervisor watchdog. A Gym adapter with a steering-rate/speed or translated command contract and no independently exact native latch is noncommanding for selected Control. Keep plant integration, injected delay, measured worker latency and event time separately identifiable.
