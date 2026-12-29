# Data recording and offline SID export

Each Lite process creates one append-only JSON Lines file at the path
given with `--log`. The [quick start](QUICK_START.md) uses
`$HOME/apex-lite-run/logs/`. Choose any writable directory.
Create the parent first. The file must not already exist. Close normally
to flush the buffered stream. A process kill, power loss, disk or input
failure can leave a truncated file or an incomplete tail. Never append a
second run to that file. Keep the original with the approved config,
reference or SID input and any independently measured actuator data.

## Interpreting events

Every record is one JSON object on its own line with an `event` string.
Fields ending in `_ns` are integer nanoseconds on the ROS clock. Wall
intervals in configuration use seconds. `received_ns` is Lite's arrival
timestamp. A message's original `stamp_ns` remains separate. All other
quantities use SI units. Nonfinite values received for recording become
JSON `null`. A null observation is unavailable. Rows appear in process/write
order and can refer to distinct instants or sensor clocks mapped into ROS
time by their respective publishers.

| `event` | Additional fields | Meaning and provenance |
| --- | --- | --- |
| `configuration` | `config`, `period_s`, `config_sha256`, `module_sha256`, `operator_authorized`, `source` | Full config object, fixed release period (0.01 s), hashes of exact config and Python modules including the copied bridge decoder, explicit CLI authorization flag, and command-source class name. `PurePursuit` also records `reference`, `reference_sha256`, `closed`. `Sequence` records the complete `sid` object. `Manual` records `manual_ttl_s` in seconds. |
| `state_estimate` | `received_ns`, `valid`, `schema_version`, `sequence_id`, `stamp_ns`, `stamp_us`, `publish_us`, `valid_for_ms`, `track_id`, `track_hash`, `frame`, `mode`, `flags` | Validated Perception message identity and status. The estimator's original state time and publish time in µs are `stamp_us` and `publish_us`. `stamp_ns` comes from the original ROS header. `mode` is an enum and `flags` a bitmask. |
| same `state_estimate` row | `x_m`, `y_m`, `psi_rad`, `s_abs_m`, `vx_mps`, `vy_mps`, `r_radps`, `e_y_m`, `e_psi_rad`, `s_track_m`, `lap`, `ax_mps2`, `ay_mps2`, `std_xy_m`, `std_psi_rad`, `std_vx_mps`, `std_vy_mps`, `std_r_radps`, `std_e_y_m`, `std_e_psi_rad` | Estimated CG pose in the map, unwrapped progress, CG forward/lateral velocity and yaw rate, Frenet errors, wrapped station and integer lap, body-frame acceleration fields, then one-sigma spreads for the advertised fields. Their units follow the suffixes. CG lateral velocity can be kinematic, see the Perception flags. |
| `actuator_status` | `received_ns`, `schema`, `producer`, `clock`, `profile_sha256`, `stamp_ns`, `valid_until_ns`, `ready`, `estop_clear`, `expiry_ready` | Original bridge status record plus receipt time. Times describe this status and its exclusive expiry, and the booleans are bridge claims. A false readiness status can be logged without ever enabling command output. |
| `acknowledged_native` | `received_ns`, `producer`, `epoch`, `sequence`, `stamp_ns`, `valid_until_ns`, `clock`, `source`, `selection_stamp_ns`, `delta_rad`, `a_cmd_mps2` | Accepted ESP native latch. The firmware epoch/sequence identify ordered output reports and `stamp_ns` is the output timestamp. Standalone source can be `EXTERNAL` and lack command correlation (`selection_stamp_ns: null`). Lite validates the wire schema and `confirmed_latched: true` before logging the flattened report. The two values are acknowledged native commands at a PWM-write event. |
| `wheel_sample` | `stamp_ns`, `frame`, `speed_mps`, `steering_target_rad` | Optional bridge `/vehicle/measured` sample. Speed is wheel-derived, positive forward. The steering member is the commanded angle reported by the bridge, with left-positive convention. |
| `imu_sample` | `stamp_ns`, `frame`, `gyro_radps`, `acceleration_mps2` | Optional original bridge IMU sample, two numeric arrays in x/y/z order. Gyro uses rad/s, accelerometer uses m/s². The orientation and covariance members are outside the Lite log. |
| `armed` | `stamp_ns`, `latch_stamp_ns` | Lite entered active mode. The second value points to the neutral latch used to acquire the active command anchor. |
| `requested` | `stamp_ns`, `state_stamp_ns`, `phase`, `command` | Requested steering `command.delta` (rad) and native effort `command.a_cmd` (m/s²) before software limits. The command stamp is the ROS header time for that proposal. The state stamp is the validated input state time. Phase is `arm_hold` or `active`. |
| `limited` | Same members as `requested` | Values after magnitude, slew and binary32 limits and before transport. A failed publication can leave requested and limited rows with no transmitted row. |
| `transmitted` | Same members as `requested` | Values from a successful local ROS `publish()` call on `/pre_drive`. This event establishes a local publication, with no guarantee of bridge receipt. Compare with the bridge's separate native latch. |
| `invalid_observation` | `stream`, `received_ns`, `reason`, `raw` | `stream` identifies `feedback`, `status` or `latch`. The reason is a validation error. Raw is a subset of the estimator row as received, or the original embedded JSON string. |
| `missed_deadline` | `stamp_ns`, `skipped` | ROS time and count of skipped scheduler periods when an overrun is detected. A pre-transmit deadline failure can appear only as a termination reason. |
| `termination` | `reason`, `disarm_requested`, `service_reply` | Terminal event and whether Lite requested `/esp/disarm`. Reply is `null`, an object with boolean `success` and string `message`, or an `error` string if the service call failed. It acknowledges only the software service. No timestamp is added to this event. |

Use the [interface contract](INTERFACE_CONTRACT.md) for exact field definitions,
frames, timestamps and Perception health flags. Actual applied road-wheel
angle and actual body-longitudinal tire force are absent from the Lite log.
The pinned Perception publisher currently emits `ax_mps2` and `ay_mps2`
with placeholder zeros. Treat those fields as unavailable, and use the
separate IMU stream with its own calibration and frame provenance.
Treat a native latch, wheel speed and IMU signal as distinct evidence, each
with its own location, time and calibration. The bridge raises and drops
actuator status independently of any post-run physical observation.

### Inspect a log without ROS

```sh
python3 - "$HOME/apex-lite-run/logs/sid-01.jsonl" <<'PY'
from collections import Counter
import json
import sys

counts = Counter()
with open(sys.argv[1], encoding="utf-8") as stream:
    for line in stream:
        row = json.loads(line)
        counts[row["event"]] += 1
        if row["event"] in {"configuration", "termination"}:
            print(json.dumps(row, indent=2))
print(counts)
PY
```

The small extract below is from the **retained software evidence**. Rows
represent separate test cases, not samples from one log. No physical
actuator or state trace is available for redistribution in this package.

| Test evidence | Retained value |
| --- | --- |
| Standalone software bridge probe | Explicit operator arm, nonzero target 0.1 rad and 0.5 m/s². Reported latch source `EXTERNAL`, selection correlation null, and modeled watchdog disarm on command silence. |
| Straight synthetic simulation | First crossing of 0.20 m/s at 0.400 s. Completion 4.875 s at 4.00326 m. Settled speed error at most 0.03197 m/s. |
| Offset-start circle simulation | First crossing of 0.20 m/s at 0.560 s. Completion 19.850 s. Settled cross-track error at most 0.00102 m. |

See [software verification](VERIFICATION.md) for acceptance tolerances,
the rest of the retained summary and the test environment.

## Convert for separate Workbench SID analysis

Only convert records with independently calibrated applied-input evidence.
Obtain the signed equivalent front road-wheel angle in rad and net tire
body-x force divided by vehicle mass in m/s². Supply them on the original
ROS clock as an independent CSV whose header is exactly
`timestamp,delta,a_cmd`. Each timestamp is an original integer nanosecond
value. Provide observations at both selected bounds and at every input
transition, with known right-continuous held values between observations.
A numerical reconstruction based on transmitted commands or latch reports
is not an applied-input CSV. The converter assumes the holds that the
calibration evidence attests and does not identify them.

Select a positive window no longer than 10 s in a straight CG Frenet chart.
The first stamp must correspond to an actual valid `state_estimate`. Its
six estimation channels must be finite, `vx` within 0.5–6 m/s, and
`s_abs` within 0–900 m for the retained Workbench loader. Stationary SID
starts can be recorded in full, but conversion needs a qualifying rolling
window. If Perception flags the initial `vy` as kinematic (bit 4, mask 16), supply
an independently calibrated, signed CG lateral velocity at that original
stamp via `--initial-vy-mps`, or leave the dataset unconverted. Ongoing
kinematic `vy` remains empty. The converter preserves original timestamps,
leaves unavailable observed values blank, and rejects duplicate states,
non-increasing applied-input timestamps, input gaps over 100 ms, or more than
4,001 output rows.

List valid candidate initial stamps from the original record:

```sh
python3 - "$HOME/apex-lite-run/logs/sid-01.jsonl" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as stream:
    for line in stream:
        row = json.loads(line)
        if row["event"] == "state_estimate" and row["valid"] and 0.5 <= row["vx_mps"] <= 6:
            print(row["stamp_ns"], row["vx_mps"], row["flags"])
PY
```

Set your export window to original stamps shared with the calibrated CSV.
The following prompts take measured provenance and exact integer timestamps:

```sh
printf 'Start ROS stamp (ns): '; read -r START_NS
printf 'End ROS stamp (ns): '; read -r STOP_NS
printf 'Calibration and hold evidence identifier: '; read -r CALIBRATION
./bin/apex-lite-export-sid "$HOME/apex-lite-run/logs/sid-01.jsonl" \
  "$HOME/apex-lite-run/calibrated_inputs.csv" "$HOME/apex-lite-run/training-01" \
  --start-ns "$START_NS" --stop-ns "$STOP_NS" --maneuver sid-01 \
  --role training --calibration "$CALIBRATION" --straight-cg-chart
```

For a kinematic initial state, add `--initial-vy-mps` followed by the
independent measured value and describe that calibration in the evidence.
The output directory must be new. It contains `observations.csv`
and `metadata.json`, schema `apex.sid.observations/1`. At Workbench commit
`4ced26de43ff9df9bddebe8d11a2c97120e968fa`, use the SID observation CSV and
metadata JSON upload pair for each whole maneuver, with separate approved
training and held-out validation runs. Supply validation exports with
`--role validation` and separate output directories. The Workbench loader
requires distinct applied histories or initialization and sufficient
nonmissing observations for each fitted channel. Workbench is an outside
offline consumer. It is not required to install or operate Lite.
