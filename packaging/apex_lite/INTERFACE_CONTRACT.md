# APEX Lite external interface contract

This contract describes the accepted standalone runtime at
`453c1a469973e2e2b672f93215a279977082c437` and the Perception and ESP bridge
owner source at `917fe1ee0825c7b73b8e37257d357b04d040368e`. All three command
sources run directly on the same ROS 2 interface. The ROS topic and service
names below are absolute. Rates are source nominal rates. Vehicle timing
and delivery still need measurement on the target.

## Inputs at a glance

| Input | Owner | ROS interface | Use |
| --- | --- | --- | --- |
| State estimate | Perception | `/state_estimate`, `apex_msgs/msg/StateEstimate` | Required by every source, including stationary setup. |
| Actuator status with E-stop readiness | Embedded, through `esp_bridge` | `/embedded/actuator_status`, `std_msgs/msg/String` | Required for pre-arm and active operation. |
| Native output latch | Embedded, through `esp_bridge` | `/embedded/native_latch`, `std_msgs/msg/String` | Required when entering active operation and while commanding. Its absence while disarmed is expected. |
| Wheel speed and steering target | Embedded, through `esp_bridge` | `/vehicle/measured`, `ackermann_msgs/msg/AckermannDriveStamped` | Optional to Lite for logging. Perception and the bridge itself use wheel feedback independently. |
| IMU | Embedded, through `esp_bridge` | `/imu/data`, `sensor_msgs/msg/Imu` | Optional to Lite for logging. Required by the external state pipeline. |
| Command endpoint | Embedded, node `esp_bridge` | Subscriber to `/pre_drive` plus server `/esp/disarm` | Required by Lite's ROS graph checks. |
| Operator arm | Operator to Embedded | `/esp/arm`, `std_srvs/srv/Trigger` | Operator calls this after the permitted neutral stream is present. Lite observes resulting readiness and latch. |
| Local vehicle and track config | Control and vehicle owners | JSON file from `--config` | Required by every source. |
| Local path | Control and track owner | Task 007A-compatible CSV | Required by autonomous only. No online reference feed. |
| Experiment request | Operator and Control | SID JSON file or manual terminal lines | SID or manual respectively. All three sources additionally require invocation with `--authorize-motion`. |

Use one trusted ROS domain with a common clock. The Lite node name is
`apex_lite`. Its five subscriptions use queue depth 10. The Lite output and
the bridge's command subscription use depth 1. Check actual endpoint QoS
with `ros2 topic info --verbose` if the graph exists but messages do not flow.
The runtime requires exactly one publisher on the command topic including
its own, and exactly one subscriber named `esp_bridge`. Discovery and the
host-local process lock do not authenticate other hosts.

### Clock and frame conventions

Linux hosts use the Pi's synchronized wall-clock ROS time for vehicle
operation. External source timestamps mean estimate time, sensor sample
time or embedded output-write time as specified below. A standard
`std_msgs/msg/Header` has `stamp.sec` (int32), `stamp.nanosec` (uint32,
0 through 999,999,999) and `frame_id` (string). ROS nanoseconds in JSON are
integer `sec * 10^9 + nanosec`. Freshness windows are inclusive at the
source timestamp and exclusive at expiry. Lite uses monotonic time for
local scheduling, arming wait, experiment elapsed time and slew.

The map frame is the track-fixed world frame named by Perception, normally
`map`. The body axes are x forward, y left and z up. Yaw and yaw rate
increase counterclockwise around +z. State pose and velocity refer to the
vehicle centre of gravity (CG). Steering is positive left at the equivalent
front road wheel. Bridge IMU and wheel messages use the configured sensor
frame, by default `est/base_link`.

## State estimate

**Producer and cadence.** Perception's `state_estimate` publishes schema
`apex-state-estimate/1.2` from its EKF odometry, normally one estimate per
IMU-driven EKF sample (nominally 100 Hz with the pinned bridge). See the
[pinned message definition](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/apex_msgs/msg/StateEstimate.msg)
and [publisher](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/state_estimation/state_estimation/state_estimate_node.py).

| Field | Type | Meaning and units |
| --- | --- | --- |
| `header` | `std_msgs/msg/Header` | Time of the fused estimate, originally the newest fused IMU sample. Frame is the track map. |
| `schema_version` | string | Exact value `apex-state-estimate/1.2` for Lite. |
| `sequence_id` | uint32 | Publisher counter, increments modulo 2³². |
| `stamp_us`, `publish_us` | uint64 each | Estimate and publication time in integer ROS microseconds. `stamp_us = floor(header.stamp_ns / 1000)`. |
| `track_id`, `track_hash` | string each | Perception track name and its 16-hex-character geometry identity. Copy exact publisher values into approved configuration. |
| `x_m`, `y_m` | float64 each | CG world position in map axes [m]. |
| `psi_rad` | float64 | Heading of body +x relative to map +x [rad], CCW positive, wrapped by Perception to `(-π, π]`. |
| `vx_mps`, `vy_mps` | float64 each | CG velocity components in body axes [m/s], forward and left positive respectively. |
| `r_radps` | float64 | CG yaw rate about +z [rad/s], CCW positive, estimator gyro bias removed. |
| `s_abs_m` | float64 | Continuous centreline progress [m], with unwrapped station and lap. It can be negative just before the initial seam. |
| `e_y_m`, `e_psi_rad` | float64 each | Logged signed lateral displacement from centreline to CG [m], left positive, and signed heading error from local tangent [rad], CCW positive. |
| `s_track_m`, `lap` | float64, int32 | Logged station within one track length `[0,L)` [m] and signed lap, with `s_abs_m = lap * L + s_track_m`. |
| `ax_mps2`, `ay_mps2` | float64 each | Wire slots for body-frame CG acceleration [m/s²]. The pinned publisher fills both with **0.0 placeholders**. Lite logs them verbatim. Use the IMU event for a sensor observation. |
| `std_xy_m`, `std_psi_rad` | float64 each | Logged one-sigma major-axis position uncertainty [m] and yaw uncertainty [rad]. |
| `std_vx_mps`, `std_vy_mps`, `std_r_radps` | float64 each | Logged one-sigma velocity and yaw-rate uncertainties [m/s, m/s, rad/s]. |
| `std_e_y_m`, `std_e_psi_rad` | float64 each | Logged one-sigma cross-track and heading errors [m, rad]. |
| `mode` | uint8 | `INIT=0`, `OK=1`, `DEGRADED=2`, `LOST=3`. Only `OK` is permitted. |
| `flags` | uint16 | Bit mask below. |
| `valid_for_ms` | uint16 | Producer validity duration after `header.stamp` [ms]. Lite accepts 1–50 ms only. |

| Flag value | Name | Effect |
| --- | --- | --- |
| 1 | LiDAR stale | Logged. The producer may also change mode. |
| 2, 4 | IMU stale, wheel stale | Rejected. |
| 8, 16, 32 | Wheel slip, kinematic `vy`, correction step | Logged. Kinematic `vy` is still the controller input and is identified as modeled in the log. |
| 64, 128, 256, 512 | Off track, filter reset, projection reseeded, near-singular Frenet projection | Rejected. |
| 1024, 2048 | Map mismatch, estimator lag | Rejected. |
| 4096, 8192, 16384 | Crash, spin, stall | Rejected. |
| 32768 | Unassigned | Rejected. |

**Admission.** Lite requires finite `x_m,y_m,psi_rad,s_abs_m,vx_mps,vy_mps,r_radps`,
exact track ID, hash and frame match, positive advancing source time and an advancing sequence, and
`stamp_us <= publish_us <= now_us`. Identical cached duplicates are ignored
without extending freshness. Conflicting or regressed input is invalid. An
active run ends on invalid or expired data. Before activation it waits for
valid data up to `--ready-timeout`. Entry requires `abs(vx_mps) < 0.05` and
the separate bridge wheel standstill criteria. Perception must be
initialized and localized on the correct site before any arming step.

[Complete StateEstimate example](examples/messages/state_estimate.json)

## Actuator status and genuine E-stop

**Transport.** `std_msgs/msg/String.data` holds one JSON object of schema
`apex.embedded.actuator-status/1`. The pinned bridge emits status when the
command endpoint is enabled, the configured profile digest is nonempty and
an eligible firmware output frame arrives. The source describes 20 Hz and
rate-limits at 45 ms. Measure the actual cadence, especially before arming.
There is no separate E-stop topic in Lite.

| JSON field | Type | Meaning |
| --- | --- | --- |
| `schema` | string | Exact actuator-status schema above. |
| `producer` | string | Approved bridge ID, matches Lite `bridge_producer` and bridge `latch_producer`. |
| `clock` | string | Literal `ros`. |
| `profile_sha256` | string | Approved vehicle profile digest, matches Lite config and bridge `vehicle_profile_sha256`. It identifies the matching profile and does not grant authority. |
| `stamp_ns` | integer | ROS time of underlying firmware output write [ns]. |
| `valid_until_ns` | integer | Exclusive expiry [ns], 150 ms after the write on the pinned bridge. |
| `ready` | boolean | Bridge is armed, eligible outputs were written, required wheel data is fresh and no disqualifying output fault is present. Expected false before the arm service. |
| `estop_clear` | boolean | Required genuine evidence of the approved physical E-stop system permitting motion. The stock pin only reports a test-data convention and has no genuine input for it. |
| `expiry_ready` | boolean | Pinned bridge says fresh diagnostics indicate a compatible firmware profile with expiry support. Physical expiry still needs testing by Embedded. |

Lite checks producer, digest, clock, exact boolean types, strictly current
timestamps and a validity interval at most 150 ms. Fresh status with
`estop_clear: true` and `expiry_ready: true` is required even for neutral
publication. Active commands additionally require `ready: true`. Status
loss, expiry, regression, conflict or an interlock becoming false ends
active commanding and leads to a disarm request when available.

The pinned bridge drives `estop_clear` solely from its explicitly
test-oriented parameter and defaults to false. The pinned arm service does
not independently validate that boolean. Embedded must provide and verify
genuine wired E-stop readiness at this interface, an independent stop path
and appropriate arming protection before any physical motion. Observe status
with `ros2 topic echo /embedded/actuator_status --once`. A boolean alone
cannot establish that a physical interlock is actually wired.

[Actuator-status payload example](examples/messages/actuator_status.json) ·
[Pinned bridge node](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/apex_esp_bridge/apex_esp_bridge/bridge_node.py)

## Native latch

**Transport.** `std_msgs/msg/String.data` holds JSON schema
`apex.embedded.native-latch/1`. Source is the ESP output report (profile 12
output frame `0x15`) after the firmware reports PWM outputs written while
armed. Nominal cadence is 100 Hz. No latch publication is expected when
disarmed or if there is no eligible output-write report.

| JSON field | Type | Meaning |
| --- | --- | --- |
| `schema` | string | Exact latch schema above. |
| `producer`, `clock` | string each | Configured bridge name and literal `ros`. |
| `epoch` | string | Nonempty output boot identity, formatted as lower-case hexadecimal by the bridge. |
| `sequence` | integer | Output report counter. Nonnegative. May advance by more than one if reports were dropped. |
| `stamp_ns`, `valid_until_ns` | integer each | Source output-write time and exclusive expiry in ROS nanoseconds. Pinned delta is 80 ms. |
| `source` | string | `EXTERNAL` for standalone operation. The legacy wire schema also accepts `NOMINAL`, `BACKUP` and `SUPERVISOR`. |
| `selection_stamp_ns` | integer or null | Optional legacy correlation to an original command stamp. Standalone reports null. If present it is no later than the latch time [ns]. |
| `delta_rad`, `a_cmd_mps2` | number each | Finite steering [rad, left positive] and longitudinal channel [m/s²] that firmware reports holding. |
| `confirmed_latched` | boolean | Required literal true. |

A current neutral latch at or after Lite's first neutral publication anchors
entry, with absolute magnitude at most `1e-6` in each channel. Freshness is
limited to 80 ms and producer and clock must match. Identical duplicates are
ignored. A regressed or conflicting timestamp is invalid. An active run
ends if the latch is invalid, expires, changes boot epoch or regresses in
sequence (modulo 2³²). Latch feedback also checks steering command alignment
during autonomous startup. A latch confirms the firmware-reported command at
its output boundary. It supplies neither measured wheel angle nor measured
force or acceleration. Null correlation means a Lite publication cannot be
paired reliably to a particular latch by stamp alone.

[Native latch payload example](examples/messages/native_latch.json) ·
[Pinned latch encoder](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/apex_esp_bridge/apex_esp_bridge/latch.py)

## Optional sensor observations

These topics do not independently gate Lite activation. The separate
estimation and bridge firmware paths do enforce their own sensor health.
Bridge stamps refer to when sensors were sampled, mapped to ROS time. The
pinned bridge drops unusable samples and can publish below nominal rate.

| Topic | Field names and types | Meaning |
| --- | --- | --- |
| `/vehicle/measured` | `header` (`Header`), `drive` (`ackermann_msgs/msg/AckermannDrive`) | Nominal 100 Hz. Lite logs `drive.speed` (float32, wheel-derived speed [m/s], positive forward) and `drive.steering_angle` (float32, commanded equivalent steering [rad], left positive). The angle is the steering target. `steering_angle_velocity`, `acceleration`, `jerk` (float32 each) are unused defaults. |
| `/imu/data` | `header` (`Header`), `angular_velocity.{x,y,z}` and `linear_acceleration.{x,y,z}` (float64 components) | Nominal 100 Hz. Bridge maps board axes to body x-forward/y-left/z-up. Angular velocity [rad/s] and accelerometer readings [m/s²] are at the IMU sensor. Accelerometer readings include the gravity response at the sensor. |
| `/imu/data` | `orientation.{x,y,z,w}` (float64 quaternion components), `orientation_covariance`, `angular_velocity_covariance`, `linear_acceleration_covariance` (fixed arrays of nine float64 each) | Orientation is unavailable and indicated by covariance element zero = -1. Bridge assigns diagonal uncertainty defaults to angular velocity and acceleration. Lite logs only the two vectors and their header. |

[Wheel example](examples/messages/vehicle_measured.json) ·
[IMU example](examples/messages/imu.json)

## Local reference and operator interfaces

Autonomous consumes a UTF-8 CSV with finite numeric columns
`s_track_m,x_ref_m,y_ref_m,psi_ref_rad`. Station is increasing centreline
progress [m]. The x/y fields are reference CG coordinates [m], and heading [rad] is
relative to map +x and CCW positive. Columns must correspond to the literal
track geometry and world frame used by Perception. The file has no
timestamps and no external publication rate. It is preloaded and validated
before ROS publication. A closed file begins at station zero and repeats
the seam endpoint. An open file must contain the initial estimated station
before its end. The config binds exact file SHA-256 and closure. See
[configuration and reference examples](configs/apex_lite/).

The operator supplies a config path, a new JSONL log path and a positive
finite `--ready-timeout` in local monotonic seconds. SID supplies a local
command JSON matching its finite duration, strictly ordered timestamp rows
or explicitly parameterized profile. Manual supplies two finite numbers per
line on an interactive terminal and a positive `--ttl` up to 2 s. TTY lines
received before activation are discarded. Missing, invalid, backlogged or
expired manual input ends the run according to the manual policy. See
[SID and manual operation](SID_GUIDE.md) for exact syntax and ordering.

## Command output and services

Lite's only ROS publication is `/pre_drive`, type
`ackermann_msgs/msg/AckermannDriveStamped`. It is common to all sources.

| Field | Type | Meaning |
| --- | --- | --- |
| `header.stamp.sec` / `header.stamp.nanosec` | int32 / uint32 | Increasing ROS publish-decision timestamp. The bridge owns expiry using receipt time. |
| `header.frame_id` | string | Configured state/map frame identity, typically `map`. Drive quantities are vehicle-relative. The bridge forwards those components directly. |
| `drive.steering_angle` | float32 | Equivalent front road-wheel angle `delta` [rad]. Positive commands left at the equivalent road wheel. |
| `drive.acceleration` | float32 | Native `a_cmd = F_x/m` [m/s²] for total body-longitudinal force, positive forward. Contract-specific use of the generic Ackermann field. |
| `drive.steering_angle_velocity`, `drive.speed`, `drive.jerk` | float32 each | Fixed zero defaults. Pinned bridge reads only `steering_angle` and `acceleration`. Stopping belongs to the disarm and watchdog paths. |

Lite targets 100 Hz, with configured steering magnitude at most 0.3316 rad,
positive finite slew in rad/s, and pointwise longitudinal envelope satisfying
`-3 ≤ min_a_cmd_mps2 < 0 < max_a_cmd_mps2 ≤ 3`. The actual approved physical
limits may need to be lower. Bias, steering gear and force response belong to
Embedded mapping. Lite applies a conservative steering slew bound using the
smaller of 10 ms and elapsed monotonic publication time, then quantizes into
the admissible float32 interval. No longitudinal slew is configured. Authority
requires explicit operator launch authorization, one command source, valid
and current required inputs and separate bridge arming. The bridge uses
monotonic receipt age, its own safety conditions and firmware expiry, not
the ROS header as a command TTL. DDS publication confirms submission only.

During pre-arm Lite sends neutral only with fresh state at standstill and
verified status interlocks. The bridge waits for the operator `/esp/arm`
service. Pre-armed or moving startup is rejected. The bridge's separate
stationarity test is wheel speed below 0.05 m/s for 0.5 s with fresh wheel
feedback. Its arm check also expects a recent nonpositive longitudinal
command, correct firmware/output state and no previous active authority.
After accepted arming and a fresh neutral latch Lite may publish its active
source commands. A deadline miss or critical input/endpoint loss ends
commanding. At completion or operator exit Lite withdraws publication and
requests `/esp/disarm` if it sent a neutral stream and the service remains
available. There is no final zero-command stop.

Both services use `std_srvs/srv/Trigger`, empty request `{}` and response
`success` (bool) plus `message` (string). The operator alone calls arm. Disarm is one terminal request by Lite, or an operator
request to the bridge. Lite waits up to 0.3 s for a service reply when it
requests disarm. A response such as `braking, then disarmed` is a software
decision. Verify standstill independently. Bridge command loss after
150 ms can initiate its own brake, including a `-3.0` transport value,
independently of Lite's narrower request bounds. Profile 12 has a separate
100 ms command expiry in the documented protocol. Verify arm, watchdog,
link loss, physical stopping and disarm on the approved setup later.

[Active command example](examples/messages/pre_drive.json) ·
[Empty service request](examples/messages/trigger_request.json) ·
[Arm reply](examples/messages/arm_response.json) ·
[Disarm reply](examples/messages/disarm_response.json)

## Native effort and Embedded realization

The authoritative dynamic-bicycle convention is
`u = [delta, a_cmd]`, `a_cmd = F_x/m`. In the planar rotation of body-frame
velocity, the body-x component of inertial CG acceleration is
`d(v_x)/dt - r*v_y`. Applying Newton's law under that model yields
`d(v_x)/dt = a_cmd + r*v_y`. To realize a desired body velocity derivative
of `Kp*(v_ref-v_x)`, autonomous tracking requests:

```text
a_cmd = Kp*(v_ref-v_x) - r*v_y
```

This term removes the coordinate rotation contribution once. For example,
`r=0.4 rad/s` and `v_y=0.1 m/s` give a positive `0.04 m/s²` coupling.
Autonomous launch directly requests configured native effort once aligned.
Pre-arm and the alignment stage use zero native effort. SID and manual
directly request native effort and are never automatically compensated
again. [Pinned authoritative dynamics](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/11ee315b0653213df494230d1fab8b28829b5550/src/apex/models/vehicle/dynamic_bicycle.py)

| Quantity | Engineering meaning |
| --- | --- |
| Native effort `F_x/m` [m/s²] | Requested total force component in body +x divided by mass. |
| `d(v_x)/dt` [m/s²] | Time derivative of the body-frame forward velocity component. It includes `r*v_y` under the adopted model. |
| Scalar acceleration | Specify the scalar before comparing, for example `d(||v||)/dt` is the speed-magnitude derivative. It can differ from both the body-X inertial acceleration and `d(v_x)/dt`. |
| Target speed [m/s] | Desired velocity level used internally by the autonomous proportional regulator. |
| Throttle percentage and PWM | A percentage is a drive-interface demand. PWM is the hardware output waveform. Any mapping to force, brake or angle is a separate calibrated actuator behavior. |
| Measured response | Independent wheel/ground speed, calibrated force or acceleration, or sensed wheel angle with units, frame, time and provenance. Establish physical realization using these independent measurements. |

**Boundary to verify.** The pinned bridge copies the two numerical fields,
clips to approximately ±0.331613 rad and ±3 m/s², and passes the values as
two float32 fields in the profile-12 ESP `SET` frame. USB transport is
921600 baud in the pinned bridge. The frame carries a firmware-clock
100 ms validity field, and the bridge uses a fixed drive intent that does
not select reverse for negative effort. The bridge implements no conversion
from force per mass to speed, throttle or PWM. In its **software test
model** the longitudinal field is integrated as a speed derivative. Bridge
source documentation also describes zero as holding speed. If deployed
firmware interprets the channel as a velocity derivative or directly
integrates it to a speed target, numerically forwarding the native request
drops the needed body-coordinate relation at nonzero `r*v_y`. The intended
force, speed response and braking behavior are then unverified. No
approved physical translation is established by this delivery. The
software probe verified command forwarding, arming, output reporting and
modeled watchdog disarm only.
[Pinned command link](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/apex_esp_bridge/apex_esp_bridge/command_link.py) ·
[Pinned ESP software model](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/apex_esp_bridge/test/esp_model.py)

**Embedded action for handover.** Identify the approved firmware build and
physical transfer functions for equivalent road-wheel angle and body-X
force per mass. Confirm the meaning of both float32 SET fields, signed
force and brake response, zero behavior, limits and saturation. Document
and qualify any required translation at the Embedded boundary. Supply
genuine hardware E-stop readiness on the specified actuator-status
interface and demonstrate expiry, independent stop, arming protections
and disarm with measured results before physical commissioning.

## Acquisition output

Each run writes a new JSON Lines file at exactly `--log PATH`. It includes
configuration and hashes, source estimate and sensor timestamps, requested
and limited commands, ROS publication, firmware-reported native latch,
actuator status and software termination. Requested ≠ limited ≠ published
≠ latched ≠ measured physical response. A wheel speed observation is usable as
its own measured channel. The reported steering target and native effort
from the bridge stay command evidence. Logs are written to the requested file.
See the [SID and data guide](SID_GUIDE.md).
