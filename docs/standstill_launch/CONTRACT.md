# Standstill launch contract

The Supervisor retains the original seven states and owns selection on
`/pre_drive`. A launch grant is a bounded subphase inside STANDBY.
Ordinary STANDBY requests zero. The `enable_standstill_launch` parameter
defaults to false, and each launch requires a fresh explicit
`/supervisor/start` request. Rearm returns to ordinary STANDBY.

## Authorization and takeover

The Supervisor accepts the start only while STANDBY and requires all of the
following. Freshness and safety checks continue while the grant is active.

- Fresh original localization on the agreed clock and track, OK estimator
  mode, finite canonical state and original planar pose. Fresh Planning
  status must agree on track hash and frame, have T6 and T7 OK and be
  within the existing 0.20 m lateral and 0.30 rad heading alignment gates.
- A compatible, fresh ordinary Backup status and proposal paired by
  original stamp and frame. Backup requires LiDAR clearance and an
  independent signed wheel-speed observation. Start requires both forward
  speed observations to be within the existing standstill threshold
  (0.05 m/s) and a fresh confirmed native latch with zero longitudinal
  input from Embedded, associated with `EXTERNAL` or `SUPERVISOR`.
- A fresh Embedded actuator-readiness record, an observed released kill
  switch, and clear perception, Planning and safety checks.

Backup selects the lower of its usual obstacle-aware speed reference and
the launch cap. It retains the same gap steering, proportional longitudinal
feedback and proposal limits. The Supervisor forwards only an eligible
Backup proposal with the exact active grant ID and an original stamp at
or after issue. Selection expiry is bounded by the grant and by the
original Backup, localization, Planning, actuator and native-latch
deadlines. Backup must respond within 250 ms. Until it responds, the
Supervisor continues to select zero.

Nominal can establish ordinary trajectory authority as soon as its existing
domain and admission checks allow. Nominal unavailability below 0.5 m/s
does not prevent launch. Nominal takes over once both speed observations
reach its domain, valid incumbent readiness and ordinary health gates
hold for the existing one-second clean dwell, and the incoming steering is
compatible with the fresh confirmed application for the last selected
Backup proposal. The Control port consumes original state and actual
native input throughout. The steering check covers this transition at
selection time. Physical application and closed-loop smoothness require
commissioning evidence.

The grant ends on nominal takeover, when a launch prerequisite fails, or
when it reaches its time or observed-travel limit. The travel accumulator
sums planar distances between consecutive original localization samples
from grant issue. Conflicting or regressing samples invalidate launch.
Expiry, a blocked gap, or lost input validity invokes the existing
SAFE_STOP path. The kill switch keeps ESTOP priority. Embedded must apply
expiry and physical actuator limits independently. Travel observed before
cutoff excludes inter-sample travel and the subsequent stop distance.

## Shared synthetic settings

[apex_shared_synthetic_v1.json](../../configs/vehicles/apex_shared_synthetic_v1.json)
keeps its profile identity `apex-physics-v2-synthetic/1`. The new profile
SHA-256 is `40a75496b1f112cca0c5ef07575c0eb680e47d552edcdc581c9dc81e9996793a`.
Use the new digest in both patches and with Embedded's actuator status.

| Setting | Synthetic value |
| --- | --- |
| Launch speed reference cap | 0.8 m/s |
| Grant duration and observed travel caps | 4.0 s and 2.5 m |
| Time to first matching Backup proposal | 0.25 s |
| Maximum Embedded readiness lease | 0.20 s |
| Existing Backup proportional gain and effort bounds | 1.5 s⁻¹ and −2.0 to +0.75 m/s² native force per mass |

The reference leaves 0.3 m/s above the incumbent minimum while staying below
the ordinary Backup cap. The limits allow the existing dwell in the
controlled scalar fixture, which reached 0.5 m/s at 0.75 s and handed over
at 1.76 s and 0.852 m. The bounds are software integration values for the
synthetic profile. Launch authority and stop distance on the physical
vehicle depend on identified actuation, geometry, surfaces and
transport timing.

## Transport

| Endpoint | Owner and meaning |
| --- | --- |
| `/supervisor/start` | Supervisor `std_srvs/Trigger`. Authorized operator requests one launch. |
| `/supervisor/startup` | Supervisor `std_msgs/String` with JSON `apex.supervisor.startup/1`. Fields are `launch_id`, `issued_ns`, `expires_ns`, `profile_sha256`, `active` and `reason`. Revocation uses the same grant identity and interval with `active=false`. |
| `/embedded/actuator_status` | Embedded `std_msgs/String` with JSON `apex.embedded.actuator-status/1`. Required fields are `producer`, `clock`, `profile_sha256`, `stamp_ns`, `valid_until_ns`, and Boolean `ready`, `estop_clear`, `expiry_ready`. The producer and clock match the native-latch stream configuration. All three Booleans must be true. |
| `/apex/backup/drive`, `/apex/backup/status` | Original Backup command and `apex.backup.status/1` pairing. Added health fields `launch_id`, `speed_mps` and `reference_speed_mps` report grant, independent speed and reference. Ordinary recovery uses a null grant ID and the existing gap-derived speed. |
| `/pre_drive`, `/supervisor/selection` | Original selected proposal and companion record. During launch the selection state stays `STANDBY`, driver is `backup`, and the record carries `launch_id` and the bounded lease. Selection remains distinct from physical application. Embedded publishes `/drive` and acknowledges actual native latches separately. |

Use restricted ROS access to the operator service and authoritative producer
topics on the commissioned system. Confirm original clocks, frame,
sequence, status, lease delivery and stale-pending command behavior together.

## Physical integration rates

| Path | Rate or scheduling |
| --- | --- |
| Original physical `/state_estimate` publication | 100 Hz |
| Selected Control TVLQR tracking using original estimates | 100 Hz |
| Eligible physical nominal proposals on `/drive_proposed` | 100 Hz |
| Supervisor forwarding to `/pre_drive` | Existing callback-driven selection of original eligible proposals |
| Supervisor periodic watchdog and `/supervisor/state` | 50 Hz |

Port the selected controller to consume each authentic estimate directly.
A Supervisor watchdog or state-publication tick is independent of the
Control estimate subscription. The historical 50 Hz estimator-feedback
contract applies to the simulation fixture and retains its own timing and
frozen settings.
