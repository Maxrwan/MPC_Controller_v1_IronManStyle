# APEX Lite configuration reference

The accepted controller reads one JSON configuration for each run. The
[software example](configs/apex_lite/example.json) and its accompanying
[straight CSV](configs/apex_lite/straight_example.csv) are synthetic. The
controller refuses live publication with `qualification: "software_example"`.
The [physical template](configs/apex_lite/physical.template.json) is deliberately
incomplete. Work on your own copy. The responsible departments must approve
the values and release the configuration before it can bear
`commissioning_approved`.

```sh
mkdir -p "$HOME/apex-lite-run"
cp -n configs/apex_lite/physical.template.json "$HOME/apex-lite-run/approved.json"
```

The tables below describe the actual acceptance checks and distinguish them
from engineering limits. An accepted number within a protocol range may
still be unsuitable for the vehicle or site. The JSON has a single top-level
object. Dimensions use SI units, and numeric tuning and limits are JSON
numbers. There are no implicit controller tuning defaults.

## Shared configuration

Each field in this table is mandatory for autonomous, SID and manual runs.

| Key | Type and accepted range | Source and classification | Effect if incorrect |
| --- | --- | --- | --- |
| `qualification` | String. `software_example` or `commissioning_approved`. Live publication requires the latter. | Control approval for the particular vehicle, track and command envelope. The shipped examples have software-only provenance. | An unapproved value prevents ROS publication. The string cannot establish physical readiness. |
| `track_id` | Nonempty string, exact match to the estimator. | Perception's selected track dataset. The example uses synthetic identity. | State feedback is invalid for all command sources. |
| `track_hash` | Nonempty string in Lite, exact match to the estimator. The pinned Perception publisher specifies a 16-hex-character identity. | Perception's digest of the loaded track, copied from accepted track metadata and confirmed on the topic. | State feedback is invalid. Reusing a hash for a different geometry invalidates the track binding. |
| `frame` | Nonempty string, exact match to `header.frame_id`. Pinned Perception uses `map`. | Perception and the reference owner. This string also becomes the outgoing drive header frame. | A mismatch rejects feedback. A falsely matched frame can put the controller's target in the wrong location. |
| `bridge_producer` | Nonempty string, exact match to status and latch `producer`. The documented bridge configuration uses `apex_esp_bridge`. | Embedded bridge `latch_producer` deployment setting. | Bridge status or latch fails validation. |
| `bridge_profile_sha256` | String of 64 lower-case hexadecimal characters, exact match to bridge status. | SHA-256 of the approved vehicle profile, supplied by Embedded with its bridge setting. The all-zero example is a fixture value. | Status is rejected. Equality by itself does not establish that the profile or E-stop source is approved. |
| `limits` | Object with all four fields defined below. | A common approved envelope for each selected experiment. | Invalid limits reject startup. Bad but syntactically valid limits can misrepresent actual actuation. |

### Command envelope

The example values `0.25`, `1.5`, `-0.6`, and `0.7` are synthetic,
in the order shown below. Set values for the approved vehicle and measured use
case. In particular, do not derive the physical steering rate or braking
capacity from wire limits.

| `limits` key | Meaning and software bound | Establish from | Consequence of incorrect value |
| --- | --- | --- | --- |
| `steering_rad` | Absolute equivalent front road-wheel angle, rad. `0 < value ≤ 0.3316`. | Calibrated effective front steering angles on both sides with an approved symmetric envelope. | An overly low limit can make curvature infeasible. An overly high physical envelope risks steering saturation or overload. |
| `steering_rate_radps` | Positive finite limit on equivalent front road-wheel command slew, rad/s. | Characterize actuator/controller rate under representative operating conditions. | A low value can delay startup alignment and tracking. A high value can demand faster steering than the actuator can realize. |
| `min_a_cmd_mps2` | Lower bound on native body-longitudinal force per mass, m/s². `-3 ≤ value < 0`. | Embedded's approved force or validated native-to-drive mapping in the braking direction. | Overstates or understates the permitted braking effort. The independent stop remains with Embedded. |
| `max_a_cmd_mps2` | Upper native force-per-mass bound, m/s². `0 < value ≤ 3`. | Embedded's approved forward longitudinal envelope and the site's experiment limits. | An excessive approved value increases command effort. Too little can prevent motion initiation. |

Startup's neutral drive request is zero steer and zero native effort. The
active envelope is applied in all three modes. See [controller details](CONTROLLER.md)
for quantization and slew, and the [interface contract](INTERFACE_CONTRACT.md)
for the distinction between wire bounds and physical actuation.

## Autonomous configuration

Required for autonomous only. SID and manual do not read the reference or the
`autonomous` tuning object. The reference file is a positional CLI argument.
Its original bytes determine the SHA-256. Use the approved file once prepared.

```sh
sha256sum "$HOME/apex-lite-run/reference.csv"
```

| Key | Type, units and software bound | Physical source or approval | Consequence of incorrect value |
| --- | --- | --- | --- |
| `reference_sha256` | String exactly equal to the lower-case SHA-256 of the selected CSV. | Control and track owner sign off the exact local reference bytes together with the track ID, hash and frame. The example hash is for the synthetic straight. | Changing line endings, editing or selecting a different CSV rejects launch. Approving the wrong route can direct motion to the wrong place. |
| `reference_closed` | JSON boolean. `true` must be paired with `--closed`, `false` with omission of that option. | The approved track/reference geometry and experiment endpoint. Synthetic straight uses `false`. | A CLI mismatch fails before ROS. Incorrect classification can invalidate path completion or the periodic seam. |
| `autonomous.wheelbase_m` | Positive finite wheelbase (L), m. | Pinned Perception measured 0.2570 m for its documented car. Confirm the commissioning vehicle and loading. Example 0.30 m is synthetic. | Steering geometry scales with wheelbase, changing the resulting curvature request. |
| `autonomous.cg_to_rear_m` | Positive finite longitudinal CG-to-rear-axle offset (l_r<L), m. | Pinned Perception measured 0.1248 m on the car with the battery in its tray. Confirm the actual mounting, mass distribution and CG-state reference. Example 0.15 m is synthetic. | Shifts both the inferred rear axle and the steering target. A wrong sign or origin can materially alter tracking. |
| `autonomous.lookahead_m` | Positive finite arc length along the rear-axle reference, m. For closed paths, less than half the sampled rear-path length. | Tune with Control for curvature, reference sampling and speed inside the approved envelope. Example 0.45 m is synthetic. | Short settings can make steering aggressive. Long settings can cut curves or return a target outside the intended corridor. |
| `autonomous.kp_per_s` | Positive finite proportional gain, s⁻¹. | Control tuning with the physical plant and known bridge mapping. Example 2.5 s⁻¹ is synthetic. | Too high can drive saturation or oscillation. Too low can give sluggish response or persistent speed error. |
| `autonomous.speed_mps` | Positive finite body-forward speed reference, m/s, at least `startup_speed_mps`. | Control and commissioning owner approve per geometry, surface and stop envelope. Example 1 m/s is synthetic. | Can make the intended path or stopping envelope infeasible. It is a setpoint, with no independent runtime speed cap imposed by that key. |
| `autonomous.startup_a_cmd_mps2` | Positive finite native effort, m/s², at most `limits.max_a_cmd_mps2`. | Bound using measured breakaway behavior, bridge semantics and stop envelope. Example 0.50 m/s² is synthetic. | Too low may prevent launch. Too high can increase the initial motion transient. |
| `autonomous.startup_speed_mps` | Positive finite transition speed, m/s, at most `speed_mps`. | Control's approved startup plan with calibrated estimator speed. Example 0.20 m/s is synthetic. | Too low can transition before meaningful motion. Too high can keep the run in the fixed-effort phase until timeout. |
| `autonomous.startup_timeout_s` | Positive finite wall-time interval, s, from active admission through alignment and fixed-effort launch. | Control approves sufficient time for steering and motion detection within the experiment. Example 2 s is synthetic. | Short values can end a valid start. Long values can prolong failed alignment or fixed-effort launch attempts. |
| `autonomous.alignment_rad` | Positive finite tolerance against the latched steering command, strictly below `limits.steering_rad`. | Control and Embedded approve based on reported command precision, steering calibration and expected rate. Example 0.015 rad is synthetic. | Excessive tolerance can accept substantial initial command error. Too little may prevent launch. This tolerance concerns the latched target. |

The CSV contains at least two finite rows with columns
`s_track_m,x_ref_m,y_ref_m,psi_ref_rad`. Progress starts at a nonnegative
station and strictly increases. Position is CG in the estimator's map frame,
and heading is body yaw in radians. Consecutive transformed rear-axle points
must be separated by more than $10^{-9}$ m. Closed references start at
station zero with the periodic endpoint repeated within 0.0001 m **after**
rear-axle transformation. The runtime never infers a physical reference from
the software example. The track owner supplies the validated map-relative
route, progress at each sample and completion choice.

## Launch and experimental parameters

| Input | Required for | Accepted form and effect |
| --- | --- | --- |
| `--config PATH` | All modes | Existing JSON file for the chosen vehicle and run. Lite records its exact digest. |
| `--log PATH` | All modes | New JSON Lines path with existing writable parent and sufficient disk space. Lite opens exclusively and will not overwrite. |
| `--ready-timeout SECONDS` | All modes | Positive finite wall-time count from first runtime tick for pre-arm checks and neutral-latch readiness. In manual mode the same value independently bounds the wait for an initial command after active admission. |
| `--authorize-motion` | All modes | Required explicit CLI flag. Bridge arming is a separate operator action with the real interlock intact. |
| Positional reference CSV and `--closed` | Autonomous | CSV path and periodic-mode flag, bound to the configuration as above. |
| Positional SID JSON | SID | File with positive finite `duration_s` and either timestamped commands or an explicit waveform, steering amplitude and nonnegative longitudinal amplitude, as described in the [SID guide](SID_GUIDE.md). |
| `--ttl SECONDS` | Manual | Finite $0 < t \le 2$ s since accepted receipt of each typed command. It is not a physical brake time. |
| Interactive command | Manual | Exactly two finite numbers, signed equivalent front steering in radians and signed native effort in m/s². Same limits as SID. |

ROS topics and service names, the 100 Hz scheduler, clock/freshness windows,
local lock, arming speed threshold and file-format schema are fixed by the
accepted implementation. The launcher does not forward ROS arguments to
`rclpy.init`. Configure the bridge and Perception as separate processes and
use environment-based ROS domain/middleware selection. No runtime tuning
key exists for direction signs, time limits in the bridge, hardware ports,
or the E-stop circuit. Set them under the owner procedures in
[deployment](DEPLOYMENT.md).

## Physical values still to resolve

| Parameter or capability | Owner and evidence needed | Blocks |
| --- | --- | --- |
| Genuine E-stop readiness and independent stop | Embedded and site safety owner. Demonstrate real interlock status and independent stop behavior using the approved setup. The pinned bridge's E-stop field is backed by a test override and does not provide the required genuine signal. | All modes |
| Native effort and braking realization | Embedded. Approve signed steering and native force-per-mass mapping through the actual drive. Confirm firmware profile 12, arm/disarm, local watchdog/expiry, and actual stop response on the target. | All modes |
| Vehicle envelope | Embedded and Control. Confirm calibrated steering angle/rate and signed native effort limits under the actual loading. Agree speed, area and permitted test envelope. | All modes |
| Common clocks and observability | Perception and Embedded. Confirm the source revision in use, matching topic schemas/IDs, fresh localization, signed/calibrated speed and IMU, timing, and consistent host ROS clocks. Confirm the target can service the control deadline. | All modes |
| Geometry and reference | Perception, track owner and Control. Confirm measured wheelbase/CG reference for the actual loading and approve the exact path, progress and stop location for the configured track. | Autonomous |
| Controller tuning | Control. Approve lookahead, gain, reference speed and startup settings using the planned experiment, conditions and measured envelope. | Autonomous |
| Maneuver settings | Control and commissioning owner. Approve waveform or schedule, signed magnitudes, duration and starting conditions. | SID |
| Operator command and TTL | Operator and Control. Agree input range, duration and loss-of-operator procedure before arming. | Manual |
| Applied-input instrumentation | Embedded and Control. Independent signed applied steering/native-effort observation and time alignment, if performing offline Workbench identification. | SID data conversion only |
