# APEX Lite standalone commissioning handoff

The version 0.1.0 recipient package supersedes the distribution instructions
below. Start at the [package README](../../packaging/apex_lite/README.md)
and [release handoff](../../packaging/apex_lite/HANDOFF.md). This document
retains the accepted software implementation record.

**VERIFIED_AWAITING_PRIMARY_ACCEPTANCE for software.** Physical commissioning
requires genuine E-stop readiness and approval of the embedded longitudinal
mapping, physical envelope and configuration listed below. No hardware or
live ROS transport was exercised.

## Source revisions

| Source | Revision | Applicability |
| --- | --- | --- |
| Control frozen primary APEX | `11ee315b0653213df494230d1fab8b28829b5550` | Branch base, authoritative controller dynamics and reusable simulator, geometry and wire helpers. |
| Control departmental handoff | `dc7dab9ed5161d861269c12b28b0bda1ad02ad01` | Prior native command and estimator interface evidence. |
| Supervisor | `8213d7f9d60356da070836eecc95cb2fa8a25942` | Reference for cross-department message provenance. The earlier launch audit is retained in commit `ed0c1d3`. |
| Perception and ESP bridge | `917fe1ee0825c7b73b8e37257d357b04d040368e` | Current actual StateEstimate publisher, car bringup and standalone ROS-to-ESP implementation. |
| Planning | `b70b2e96fdd2b6f2b0bc1b8f7b7e1983c1ef6ba9` | Owner message source. Lite reads the earlier Task 007A compatible local CSV representation. |
| Workbench SID | `4ced26de43ff9df9bddebe8d11a2c97120e968fa` | Waveform definitions and offline observation importer. |

## Runtime behavior

Choose one independent command source. Each uses the same 100 Hz synchronous
loop and writes directly to the bridge's existing command topic. The host lock
prevents concurrent Lite processes. Graph checks reject a second ROS command
publisher and require one `esp_bridge` subscription plus the disarm service.
Launch in a dedicated ROS domain on the designated Control host with a single
trusted command publisher. ROS graph discovery does not provide a distributed
security or access-control guarantee.

The operator explicitly authorizes motion at invocation. Given a fresh valid
stationary estimate and actuator interlock, Lite sends neutral to satisfy the
bridge's pre-arm command prerequisite and waits for the operator's separate
`/esp/arm` request. It requires fresh armed status and a neutral native latch.
Autonomous Lite aligns steering using the confirmed command value, requests
bounded forward force per mass and transitions at the configured forward
speed. The entire align-and-launch interval is bounded independently of the
arming wait. The bridge keeps its own stationary wheel dwell and firmware
arming rules.

Pure Pursuit uses the rear-axle position and a fixed distance along the sampled
rear-axle reference to select its target. The steering law uses the actual
Euclidean distance and relative heading to that target. A target behind the
rear axle terminates the run. Closed references wrap only lookup and complete
one circuit measured from initial unwrapped progress. Finite references stop
proposing at the terminal station. Task 007A CSVs need their original
`s_track_m,x_ref_m,y_ref_m,psi_ref_rad` columns with map coordinates, CG
positions and heading, and the repeated seam row for closed paths. Approve
the track ID/hash/frame, exact CSV SHA-256 and closure together in the Lite
configuration. No Planning process is required for this local reference.

The authoritative body-frame dynamics use
`dv_x/dt = F_x/m + r*v_y`. Lite sends
`a_cmd = Kp*(v_ref-v_x) - r*v_y` as native force per mass through
`AckermannDrive.acceleration`. Startup, SID and manual inputs are already
native values. The bridge forwards the numerical value through SET within its
transport bounds. Its software ESP simulator integrates this number as a speed
derivative. That model does not establish how a physical drive realizes force
per mass. [Control equations](../../src/apex/models/vehicle/dynamic_bicycle.py)
[Bridge command link](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/apex_esp_bridge/apex_esp_bridge/command_link.py)

| Interface | Type and meaning |
| --- | --- |
| `/state_estimate` | `apex_msgs/StateEstimate`, schema `apex-state-estimate/1.2`. Original stamp, sequence, track identity, CG pose, body-frame velocity, yaw rate, flags and original validity up to 50 ms. Lite requires fresh OK state and rejects critical faults. |
| `/pre_drive` | `ackermann_msgs/AckermannDriveStamped`. Steering in rad, left positive, native acceleration field in m/s². Speed, steering velocity and jerk default to zero. |
| `/embedded/actuator_status` | `std_msgs/String`, `apex.embedded.actuator-status/1`. Matching producer, profile digest, ROS clock and original validity, with genuine interlock and independent expiry readiness. |
| `/embedded/native_latch` | `std_msgs/String`, `apex.embedded.native-latch/1`. Bridge's PWM-write command acknowledgement. Standalone reports use `EXTERNAL` and may have null command correlation. |
| `/vehicle/measured`, `/imu/data` | Bridge wheel-speed observation and steering **target**, plus calibrated-axis IMU samples. Logging uses original sample stamps. There is no physical steering observation on this bridge. |
| `/esp/arm`, `/esp/disarm` | Existing bridge `std_srvs/Trigger` services. Operator arms. Lite withdraws publication and requests disarm at termination. A response is service evidence, not measured standstill. |

Loss of required feedback, a bad state, an actuator inhibition, communication
loss, missed deadline or operator exit ends commanding. A final zero command
is not sent as a stopping action. The bridge owns braking and disarm and has
its own silence path. The independent physical stop remains with Embedded
and the operator.

## Future physical launch order

These commands describe the setup after the prerequisites are cleared and
physical operation is separately authorized.

1. Source ROS Humble and the pinned Perception workspace. Start its LiDAR,
   deskew, static frames, map server, map filter, AMCL, lifecycle activator
   and merged `state_pipeline` with the existing car launch. Supply the real
   map YAML, matched track ID and confirmed initial CG pose.

   ```sh
   ros2 launch apex_bringup car.launch.py lidar:=true localization:=true esp:=false \
     map:="$MAP_YAML" track:="$TRACK_ID" x0:="$X0" y0:="$Y0" yaw0:="$YAW0"
   ```

2. Start one command-enabled bridge with the approved actuator-status
   implementation, profile 12 firmware and real IMU/port configuration.
   Use the same approved profile digest and producer in both configurations.
   Start with the bridge disarmed. Its IMU/wheel inputs feed the estimator
   pipeline from step 1.

   ```sh
   ros2 run apex_esp_bridge esp_bridge --ros-args \
     -p enable_commands:=true -p command_topic:=/pre_drive -p frame_id:=est/base_link \
     -p port:="$ESP_PORT" -p imu_axes:="$IMU_AXES" \
     -p latch_producer:=apex_esp_bridge -p vehicle_profile_sha256:="$PROFILE_SHA256"
   ```

3. Source that same ROS environment in the Control terminal. With the
   standalone package or Lite checkout as the current directory, use
   `export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"`. Substitute an
   approved configuration and new log path, and run **one** source below.
   The packaged example is software-only and rejected by live launch.
   When the neutral command is present and genuine readiness is confirmed,
   the operator calls `ros2 service call /esp/arm std_srvs/srv/Trigger '{}'`
   in a second terminal. Ctrl-C requests normal termination in all three
   programs. Manual also accepts a line containing `quit`.

   ```sh
   python3 -m apex.lite.autonomous --config approved.json --log autonomous.jsonl \
     --ready-timeout 20 --authorize-motion reference.csv
   python3 -m apex.lite.sid --config approved.json --log sid.jsonl \
     --ready-timeout 20 --authorize-motion approved_sequence.json
   python3 -m apex.lite.manual --config approved.json --log manual.jsonl \
     --ready-timeout 20 --authorize-motion --ttl 1
   ```

Add `--closed` for an approved closed reference and set `reference_closed`
accordingly. SID takes explicit timestamped native command pairs with a
finite duration, or an explicit duration and amplitudes with one of
`straight`, `steady`, `step`, `doublet`, `sinusoidal`, `progressive` or
`combined`. The first timestamp is zero and each interval holds until the
next command or termination. Manual reads interactive lines of
`steering_rad a_cmd_mps2`. Its validity starts at receipt and is bounded by
`--ttl` (maximum 2 s). An expired or closed input ends the run and requires
a fresh arm to resume.

This selection starts Lite in place of the complete nominal Control process,
with only the measurement pipeline and Embedded bridge. When returning to
the primary controller, terminate Lite and have the operator and Embedded
confirm disarm before starting the normal primary stack.

## Logging and SID conversion

The JSONL log carries configuration and file/module identities, Perception
states, raw wheel and IMU observations, separate requested, limited and
transmitted events, readiness, latches, faults and termination. The Lite
transmitted event means ROS publication to the bridge. ESP acknowledgement
means a reported native output target. Physical steering and native tire
force are unavailable in those reports.

`python3 -m apex.lite.export_sid --help` describes the offline converter.
Supply an independently calibrated and aligned CSV with exact
`timestamp,delta,a_cmd` columns, original integer ROS nanoseconds, and
measured/applied holds at both window endpoints and every transition. Declare
the calibration provenance and a straight CG chart. Use a rolling segment
with a valid initial stamp and complete CG initial state. The current
Workbench importer requires at least 0.5 m/s at the start of the selected
window. A stationary SID launch may be logged in full and cannot be passed
as a complete stationary-start Workbench fit. Supply separate training and
validation recordings. The default Perception sideslip model flags initial
`vy` as kinematic. In that case the converter requires an independently
calibrated signed CG initial value via `--initial-vy-mps` and records its
provenance. Ongoing kinematic `vy` stays blank. The converter does not source
applied inputs from commands, latches or wheel velocity.

## Remaining physical prerequisites

- The pinned bridge sets `estop_clear` solely from its documented
  test override. Embedded must supply genuine E-stop status and the
  independent physical stop before any ground operation. Lite requires
  this field and does not provide an override. The owner still needs to
  verify profile 12 arming, expiry, brake and disarm on the target.
- Embedded must confirm the native force-per-mass interpretation and its
  sign/translation through the physical drive, including negative commands
  and final stopping behavior. Bridge binary bounds alone are protocol
  bounds. Approve measured physical steering magnitude and rate, longitudinal
  limits, startup threshold/effort, and testing envelope.
- Perception's axle weighing gives wheelbase 0.2570 m and CG-to-rear-axle
  0.1248 m for its documented loaded setup. Confirm that loading and
  calibrated road-wheel steering, speed and sensor mounting on the actual car.
  Synthetic configuration values are separate. Physical tire force and
  real-time cadence remain unidentified or unverified here.
- Verify live ROS QoS, common clock, matched track, localization health,
  actuation expiry and measured stop behavior in a separately authorized
  commissioning activity.

[Prospective test criteria](VERIFICATION_PLAN.md) · [Software verification evidence](VERIFICATION.md)
