# APEX Lite commissioning handoff

**BLOCKED_PENDING_DEPARTMENTAL_INTERFACE_DECISION**

Source discovery and interface checks are complete. The current Supervisor
cannot grant Lite the requested standstill authority through the nominal
Control interface. Implementation and Lite verification are pending the decisions
below. The branch contains this audit and the Codex handoff entry.

## Pinned sources

| Source | Revision | Role |
| --- | --- | --- |
| Control `codex/m1-consolidation` and `apex-control-m1-v1.0.1` | `11ee315b0653213df494230d1fab8b28829b5550` | Isolated branch base. It preserves the frozen primary controller and includes the Supervisor-facing port and shared vehicle profile. |
| Control `codex/control-supervisor-integration` | `dc7dab9ed5161d861269c12b28b0bda1ad02ad01` | Departmental handoff for the shared profile, nominal wire contract and the bounded Backup launch. Its code and handoff were compared with the frozen base and live Supervisor. |
| Supervisor `main` | `8213d7f9d60356da070836eecc95cb2fa8a25942` | Current authority for command admission, selection, startup and watchdog behavior. Includes changes since the prior handoff. |
| Planning `T7_obstacle_avoidance` | `b70b2e96fdd2b6f2b0bc1b8f7b7e1983c1ef6ba9` | Owner branch named by Supervisor for the ROS message interfaces. |
| Workbench `codex/workbench-m1-lab` | `4ced26de43ff9df9bddebe8d11a2c97120e968fa` | Source of the offline SID maneuver shapes and observation import contract. |

Control main was `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
The newer Levine SDK work at `8099a9c43e5d7a56c54901c695c956974fd167bb`
covers offline Simulation integration. The Supervisor port is unchanged
between that revision and the frozen M1 base. The original checkout was on
`codex/simple-controller` at `4d8b20612aeae8b7cad642028dcb76bee4b3c6b4`
with an untracked `exports/` directory. It was left in place.

## Decisions required before implementation

1. **Standstill authority.** In STANDBY, Supervisor selects zero or a
   grant-tagged Backup command. Even a fresh, paired, ready nominal proposal
   cannot drive in this state. The existing operator start service grants
   authority to Backup and requires its independent speed and LiDAR leases.
   Nominal entry additionally requires the existing 0.5 m/s threshold
   from both Perception and Backup's independent speed observation, clean
   dwell and steering compatibility. The speed threshold is a
   Supervisor gate even though Pure Pursuit can calculate steering at rest.
   Decide whether to authorize a scoped Supervisor contract change for Lite
   standstill authority, or narrow Lite to takeover after authorized Backup
   launch and revise the SID and manual standstill requirements accordingly.
   The current Control-only boundary precludes changing the selector or
   assigning Lite the Backup producer identity.
   [Supervisor start and selection callbacks](https://github.com/mohamedehab2901/apex_supervisor/blob/8213d7f9d60356da070836eecc95cb2fa8a25942/apex_supervisor/node.py#L194)
   [Supervisor state transition](https://github.com/mohamedehab2901/apex_supervisor/blob/8213d7f9d60356da070836eecc95cb2fa8a25942/apex_supervisor/state_machine.py#L64)

2. **Plan-free command eligibility.** Current `VALID` health needs a matching
   original stamp and frame, valid feedback, valid applied history, a
   nonnegative integer `active_plan_id` and positive finite `remaining_s`.
   The incumbent uses those plan fields for actual active packet identity and
   remaining coverage. Agree with Supervisor on how a synchronous source
   represents and revokes its command lease without inventing an MPC packet,
   and on who can grant that source motion. The nominal inbox accepts a
   different controller or session with a newer timestamp. Exclusivity
   therefore also requires one selected Control publisher at deployment.
   [Supervisor health and pairing](https://github.com/mohamedehab2901/apex_supervisor/blob/8213d7f9d60356da070836eecc95cb2fa8a25942/apex_supervisor/transport.py#L43)
   [Control nominal adapter](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/11ee315b0653213df494230d1fab8b28829b5550/src/apex/supervision/adapter.py#L250)

3. **Perception schema.** The current Supervisor full-chain fixture reports
   that Perception sends `apex-state-estimate/1.2` and deliberately simulates
   `/1.1` to pass the launch gate. The frozen Control adapter also pins
   `/1.1`. Confirm the deployed Perception source and agree on its supported
   original schema with Supervisor. Changing only Control's subscriber
   cannot make Supervisor admit the original `/1.2` message at launch.
   [Supervisor full-chain fixture](https://github.com/mohamedehab2901/apex_supervisor/blob/8213d7f9d60356da070836eecc95cb2fa8a25942/tools/full_chain.py#L17)
   [Supervisor launch localization validator](https://github.com/mohamedehab2901/apex_supervisor/blob/8213d7f9d60356da070836eecc95cb2fa8a25942/apex_supervisor/startup.py#L11)

## Integration findings for implementation

- State arrives on `/state_estimate` with its original stamp, validity
  window, sequence, flags and track/frame identity. The canonical Control
  geometry is CG referenced with unwrapped Frenet progress. Rear-axle Pure
  Pursuit requires the measured CG-to-rear-axle distance in addition to
  wheelbase and should use the original chart or original pose.
- Planning publishes `ReferenceTrajectory` on `/planning/global_reference`
  and `/planning/local_reference`, with separate `/planning/status`.
  The global reference is periodic and excludes a duplicated seam sample.
  A local reference is an unwrapped finite window on the track. End of a
  moving preview window is distinct from mission completion. The inspected
  reference message has no finite-mission completion marker. An explicitly
  invalid local reference cannot silently fall back to a global line that
  may omit an obstacle detour. Preserve Planning's LIMITED speed cap.
- Eligible Control proposals use paired `/drive_proposed` and
  `/control/status` at the published 100 Hz Control/Perception cadence.
  Supervisor forwards callback-driven and publishes state and runs its
  watchdog at 50 Hz. Supervisor owns `/pre_drive`; Embedded owns `/drive`.
  Selection, native latch and physical measurement are distinct. The
  existing command convention carries road-wheel steering in rad and the
  requested native longitudinal force divided by mass in
  `AckermannDrive.acceleration`. Embedded approval is still outstanding in
  the Supervisor contract. Confirm the physical interpretation, sign,
  expiry and braking before use. Zero acceleration can mean hold speed.
- Reuse the wire transport conventions, pure native-latch validation and
  lightweight telemetry in `src/apex/supervision/`. The incumbent
  `ControlAdapter` enforces its own active-plan and native-history rules.
  Reuse the kinematic plant and existing simulator for demonstration only,
  with the simulator's longitudinal derivative convention identified in
  the evidence. Record acceptance tolerances before running.
- Workbench SID's seven pure waveform definitions are reusable without its
  synthetic amplitudes, initial speeds, timing or actuator settings.
  Workbench import requires calibrated actual held steering and native
  longitudinal force per mass with aligned timestamps and an observed
  initial state. Complete recordings need declared calibration and separate
  training and validation maneuvers. Record raw provenance where physical
  channels are unavailable and withhold SID-fit conversion for those data.
- Physical prerequisites include identified wheelbase and CG offset,
  approved steering angle and slew limits, longitudinal command limits and
  signs, confirmed actuator readiness and expiry, independent stopping,
  time/frame synchronization and real sensor/application availability.
  The shared profile used in the software fixture is synthetic. The current
  shared-profile loader accepts only `synthetic_only` qualification, so the
  owners must agree on a compatible approved physical profile before
  commissioning.

## Interface checks

At the pinned Supervisor revision, **150 existing Supervisor tests passed**
with its ROS test doubles and the selected base's shared synthetic profile.
Three focused probes through the pinned code reproduced these outcomes.

| Probe | Observed result |
| --- | --- |
| Stock healthy launch fixture with schema string changed to `/1.2` | The actual start callback rejected it with `LAUNCH_LOCALIZATION_INVALID`. The same inputs with `/1.1` received the grant. |
| Valid nominal health/proposal pair during the resulting standstill launch | The actual node callbacks paired nominal input and continued forwarding Backup. |
| Otherwise valid nominal status with null active plan identity and coverage | The actual health parser rejected it with `Control health lacks valid authority or feedback`. |

Independent engineering review reconciled the pinned source, command
authority findings and interface probes. These were interface-level checks with simulated messages. ROS endpoints,
vehicle operation and Lite execution were outside this result. Selection
instructions and end-to-end Lite verification depend on the agreed authority
and wire semantics.
