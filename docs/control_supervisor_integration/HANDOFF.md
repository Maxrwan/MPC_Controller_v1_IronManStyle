# Control diagnostics and Supervisor integration handoff

> Use the [standstill launch handoff](../standstill_launch/HANDOFF.md) for
> the current departmental patch sequence. Physical integration uses
> 100 Hz original estimation, tracking and eligible nominal proposals.
> Supervisor forwarding stays callback-driven, with the separate 50 Hz
> watchdog and state publication.

> For the Backup integration, use the
> [cumulative Supervisor patch and shared-profile handoff](../backup_control_shared/HANDOFF.md).
> The patch in this directory remains the accepted nominal-only evidence.

**Engineering Review PASS · Verification VERIFIED_AWAITING_ACCEPTANCE**

This assignment implements and verifies the software boundary. The selected
Milestone 1 controller will receive the runtime port after Primary accepts
this delivery and selects the computational architecture. A live ROS
transport and physical acceptance remain separate.

## Diagnostic coverage audit

| Existing source | Already recorded | Gap addressed or retained |
| --- | --- | --- |
| `TrajectoryPlanner.prepare`, controller diagnostics and the original optimizer journals | Source/predicted state, preceding input, solve status and iterations, objective components, raw/restored admission, slacks, request/decision, prediction/solve/gain timings | Preparation is projected separately from active readiness. Full solver decisions and constraint-oracle analysis remain offline. |
| `TrajectoryTracker.update` | Original reference, nominal command, wrapped tracking error, feedback corrections, desired command and limited output, timing | The adapter consumes the original outputs. Report amplitude and rate flags when the incumbent exposes them. Historical summaries did not retain all intermediate saturation stages, so absence is kept explicit. |
| Retained A-JIT/ASAP journals and raw histories | Release, completion and handoff, active and remaining authority, candidate identity, requested and logical applied commands, synthetic plant state and grip, failure code and observed error | Separate original optimization from ready/activated status; characterize synthetic application as simulation. Retained records do not imply Embedded acknowledgement. |
| `DynamicBicycleV2` diagnostics and existing follow-up analysis | Tire forces, slip, combined grip and yaw moment when already computed | The engineering projection accepts available model-derived channels. No model re-evaluation is added to the tracker. |
| Perception and external actuators | Pinned Perception message defines canonical state, frame, timestamps, validity and health. Current numerical histories have no physical actuator observations. | Admit source data and report missing provenance. The Embedded latch stream must provide native input, including while Backup drives. |

The architecture PDF dated 7 December 2026 has SHA-256
`e7459d0d451fb83e63676c1af986fb667a44f11374a2c958c11b41247870a2d9`.
Its written `/drive` output was reconciled with the reviewed Supervisor
source and the agreed naming correction. The source already publishes
`/pre_drive`, uses seven states, worst-state precedence and the existing
department flags. In the source it republished reduced commands at 50 Hz
with fresh stamps, used receive-time command age, and accepted Backup
without equivalent value checks. The patch preserves original commands,
enforces health and Backup checks, adds callback forwarding, and keeps the
watchdog and state-publication rate. The provisional crash, spin and stall
flag assignments remain unchanged.

[Wire and timing contract](CONTRACT.md) · [Supervisor patch](supervisor-641a5e1.patch)

## Team handoff

- **Mohamed** Review the patch against
  `641a5e13df5bbee9491f107593ec309a43b7488b`. Apply with
  `git apply --check /path/to/supervisor-641a5e1.patch` and
  `git apply /path/to/supervisor-641a5e1.patch` in that checkout.
  Confirm source and command timestamp pairing, ROS queue behavior and
  timer/watchdog latency with the deployed executors. The supported
  integration setting for `stop_by` is `supervisor`.
- **Fatma** Preserve direct original state-estimate timestamps, validity,
  track/hash and canonical Frenet channels. Confirm shared clock and DDS
  settings with Mohamed. Provide the actual estimator-to-Control timing
  and confirm departmental fault-bit assignments with Supervisor.
- **Fayrouz** Continue to own the Backup driver and status. Supply the
  original command header and confirm the steering/longitudinal transport
  convention with Embedded. Backup remains selectable while nominal
  Control keeps computing.
- **Embedded** Agree on command translation, brake semantics, source
  correlation and expiries. Determine whether exact, timestamped native
  latch observations are available for **both** drivers. Confirm external
  low-speed launch ownership, independent ESP32 expiry and hardware ESTOP.
- **Planning** Retain the existing LIMITED reference response, T6/T7 and
  recovery path interfaces.

## Minimal Milestone 1 port

1. Instantiate the adapter with the chosen architecture's existing controller,
   track/frame identity, valid forward speed, command bounds and trusted
   native-latch source. Use the selected runtime's own sample and input-history
   requirements, including its handling of gaps.
2. Feed original estimator and acknowledged native history into that runtime.
   Capture its already admitted proposal, current active packet timestamp and
   readiness. Attach the adapter at the existing proposal boundary.
3. Connect the optional ROS port and drain engineering telemetry outside
   the command deadline. Agree on Embedded translation, startup and
   acknowledgement before any physical enablement. Verify transport timing
   without changing either candidate's math or control policies.

No new numerical race data are needed for this port. The exact health and
acknowledgement transport must be agreed before claiming nominal re-entry.
