# Shared vehicle and supervised Backup contract

> The [standstill launch contract](../standstill_launch/CONTRACT.md) gives
> the revised profile digest and physical rates. The digest and patch
> interfaces below identify the earlier verified Backup delivery.

The authoritative software fixture is
[apex_shared_synthetic_v1.json](../../configs/vehicles/apex_shared_synthetic_v1.json).
Its profile ID is `apex-physics-v2-synthetic/1`. Its SHA-256 is
`9da4bcb4bbbb40f4248eeee6ec3898d53c54b387eb7cc4f2b1afc1e97e47bd95`.
This identity is a configuration binding for synthetic integration.
Physical APEX identification remains separate.

## Parameter and configuration ownership

| Scope | Shared values and source | Consumption and ownership |
| --- | --- | --- |
| Inertial model | 2.0 kg, 0.025 kg m², CG height 0.04 m | Physics V2 accepted synthetic configuration. Control verifies the incumbent parameters. SID owns eventual identified values. |
| Planar geometry and coordinates | 0.30 m wheelbase, CG to each axle 0.15 m. Body x forward, y left, yaw CCW. Progress remains unwrapped. | Control preserves canonical six-state ordering. Backup uses the same wheelbase in pure pursuit and the forward clearance arc. Planning, Perception and Simulation consume the profile fields. |
| Body and sensor geometry | Physical width, length and LiDAR extrinsics are unresolved. Backup uses the pinned upstream 0.30 m width and 0.275 m rear-axle-to-LiDAR offset **only as synthetic fixture geometry**. | Mechanical and Perception must provide registered dimensions, transforms and frames. No physical sensor origin, body height or footprint was inferred from the fixture. |
| Tire assumptions | 45 N/rad cornering stiffness per axle, µ = 1.0, Pacejka shape 1.3 per axle, 0.0001 demand margin and normal-load-proportional body-x allocation | Physics V2 synthetic parameters and allocation. Tire characterization, resistance and actuator dynamics remain unidentified. Backup's geometric speed references do not replace the nominal tire model. |
| Shared synthetic actuator envelope | ±0.40 rad, 1.0 rad/s, force/mass in [−3.0, +2.0] m/s² | Backup reads the envelope and Supervisor rejects conflicting YAML. Control checks both accepted nominal implementations. Embedded owns translation and the final application check. |
| Nominal operating envelope | 0.5–6.0 m/s, eight 0.1 s prediction steps, four RK4 substeps per step, 100 Hz tracker. ASAP-R retains 80% nominal tire utilization and 90% nominal steering, rate and longitudinal allowances. | The nominal validator compares existing representations. Frozen controller settings, objective, discretization and TVLQR remain in their approved sources. |
| Backup operating envelope | Reference speed ≤2.0 m/s, force/mass in [−2.0, +0.75] m/s², curvature speed allowance 2.0 m/s². The node can brake from a higher forward speed inside the shared synthetic speed domain. | Backup synthetic settings. Existing gap, fit, stop distance, turning/lookahead and clearance tuning retain their separate ownership. |
| Backup gain and freshness | One synthetic (K_p=1.5 {
m s^{-1}}), scan 0.20 s, measured speed 0.10 s, proposed hold ≤0.10 s | Backup-specific configuration, with no measured gain claim. These are lease bounds for software verification. |
| Planning and supervision | Existing planning margins, LIMITED behavior, 50 Hz watchdog, 30/100 ms nominal provisional silence limits and the existing Backup silence and return gates | Planning and Supervisor retain ownership. The profile does not override their tuning or departmental policy. |

The JSON carries the exact immutable source hashes used for its physical
and nominal sections. Downstream consumers read the same JSON path and pin
its digest. `vehicle_profile.verify_nominal_profile` compares the loaded
incumbent, tracker, and any reserved NLP against that profile. It constructs
no controllers and changes no frozen values. Standalone ROS consumers import
the stdlib-only profile, native-latch and diagnostic modules from the
pinned Control `src` directory. Planning and Simulation can read `physical`,
`sensor_geometry` and `tire` directly. Perception and Embedded use the same
frame/geometry and native units where identified. An eventual SID-qualified
profile needs a new identity, digest and an explicit release of the
synthetic-only loader gate, with the same configuration boundary.

## Native longitudinal feedback and stop behavior

Both controllers speak `[delta_rad, a_cmd_mps2]`, equivalent front road-wheel
angle and longitudinal tire force divided by mass. In the accepted Physics
V2 plant, (dot v_x = F_x/m + r v_y). The Backup law requests
(a_mathrm{req}=K_p(v_mathrm{ref}-v_mathrm{wheel})) and clips it to
[−2.0, +0.75] m/s². It uses proportional feedback and avoids inventing
unmeasured lateral-coupling compensation. Curvature and forward-obstacle
speed references retain Fayrouz's formulas. The forward arc check uses the
actual rate-compatible steering proposal.

In the scalar synthetic hold fixture (v_{k+1}=v_k+Delta t,a_k), a
nonnegative reference, force clipping and (K_pDelta tle 0.15) keep
nonnegative speed nonnegative. A zero reference with positive measured
speed requests negative force. At zero speed against a zero reference
the law requests zero force. A blocked gap, reverse speed measurement,
unusable sensor, lost confirmed native steering, or expired interval
inhibits the proposal. `STOPPED` with a reason reports this inhibition.
Physical standstill, active braking and the absence of reverse motion
under actual coupled dynamics require separate evidence and application
controls. Forward-only recovery leaves repositioning and launch
authorization outside the Backup.

## Streams, original timestamps and authority

| Interface | Policy |
| --- | --- |
| `/scan_a1` (or configured synthetic `/scan`) | `sensor_msgs/LaserScan` with explicit frame. Original first-ray acquisition stamp bounds age. Reject incompatible frame, malformed metadata, future scan, or stale observations. |
| `/vehicle/measured` | Dedicated `AckermannDriveStamped` measurement topic. Original stamp, configured frame and finite signed wheel speed within the synthetic physical envelope. No estimator mode or nominal command is used as speed feedback. Physical use requires an acknowledged encoder calibration, freshness, clock and slip policy. |
| `/apex/backup/drive` | Original `AckermannDriveStamped` proposal with steering and native force/mass in `drive.acceleration` under the existing APEX adapter convention. `drive.speed` remains zero and carries no longitudinal command. |
| `/apex/backup/status` | Same String transport with versioned `apex.backup.status/1` JSON. Carries profile ID/digest, controller/session/sequence, status and reason, source scan/speed stamps, native-latch stamp, validity flags and matching original command stamp/frame. `DRIVING` and `CREEPING` are eligibility with a lease. `STOPPED` is explicit inhibition with no command. Plain legacy status text cannot authorize Backup. |
| `/drive_proposed`, `/control/status` | Existing nominal command, readiness, active authority and lease semantics. |
| `/pre_drive`, `/supervisor/selection` | Supervisor alone copies an original eligible proposal. The selection record keeps its original stamp/frame, source and validated deadline. It does not assert application. The existing state and watchdog timer stay at 50 Hz. |
| `/embedded/native_latch` | Existing exact native acknowledgement contract, including while Backup drives. The command selected on either source must be associated by original selection stamp. Topic identity is trusted deployment provenance, not cryptographic device authentication. |
| `/drive` | Embedded translation and actual application only. No controller publishes directly. Independent hardware ESTOP and command expiry remain required. |

All clocks are the agreed ROS timebase and stamps are integer nanoseconds.
A Backup proposal expires at the earliest of the scan limit, speed limit,
confirmed native-latch validity and the proposal hold cap. A fresh status
or receipt cannot renew the original lease. Supervisor independently
checks compatible profile, pairing, bounds, sensor deadlines and steering.
Localization LOST is a selection input for the Supervisor. It is not an
activation trigger inside Backup.
[ROS LaserScan timestamp and frame convention](https://github.com/ros2/common_interfaces/blob/humble/sensor_msgs/msg/LaserScan.msg) ·
[Ackermann fields](https://github.com/ros-drivers/ackermann_msgs/blob/ros2/msg/AckermannDrive.msg)

## Common steering at takeover

Backup clips pure-pursuit steering against the shared amplitude and
(delta_mathrm{latched}pm1.0(t-!t_mathrm{latched})) envelope. The
float32 angle is rounded inside that envelope before publication. For a
controller change, the Supervisor checks compatibility with the latest
fresh native latch. When changing from Nominal or Backup, the latch must
identify the previously forwarded source and original selection. A
missing or incompatible first Backup command results in independent
SAFE_STOP. Nominal re-entry retains its readiness dwell and waits until
the steering check passes at the transition. An instantaneous steering
check does not replace sustained readiness. An already forwarded sample
does not get sent again.

The selection-time proof assumes no unobserved intervening application.
Embedded must independently enforce expiry and the per-application
steering rate against its actual preceding latch, including delayed or
pending commands across source changes. It must report that exact
latched native pair. SAFE_STOP uses confirmed steering when available
and retains independent longitudinal brake generation. The physical
safe hold and brake action remain Embedded responsibilities. Selection
metadata, translated commands, actual latches and physical measurements
are different records.

Optional Backup telemetry uses the existing bounded queue. It preserves
original speed/scan identity, reference, speed error, requested and
limited native force, steering request and rate limiting, status/reason,
and the profile digest. Consumers perform serialization and analysis
outside the proposal deadline. The Supervisor's selection record remains
the source for selected-command evidence.
