# Field procedure for the first physical approximation

This procedure is for a separately released test session. The Control, Embedded, Perception and site owners approve the exact vehicle, instruments, conditions and bounds before the operator enables motion. Use the verified Lite 0.1.0 archive and the [recipient deployment procedure](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/0bbac41e9067ca12ceb60d812c8e1e123c312321/packaging/apex_lite/DEPLOYMENT.md).

## Equipment

- Level scales with a tare/check reference, tape or calipers, axle marks, loaded battery and payload, tire and floor/grade record. Prepare the [direct measurement sheet](PARAMETERS.md#direct-measurement-sheet).
- Independent equivalent road-wheel angle instrumentation or calibrated optical targets on both front wheels, ground-referenced speed/pose, calibrated IMU and common timing event. For dynamic SID, add independent signed CG lateral velocity and a defensible net tire body-x force measurement or reconstruction. Record raw channels and calibrations.
- Tested independent stop and trained stop operator, cleared site and stopping area, target Pi/ROS/bridge and sufficient storage. Document loaded steering limits and physical standstill confirmation.

## Prioritized departmental checklist

All physical availability and deployment claims below are **unverified**. The contract and gaps are source-confirmed. Survey with propulsion isolated can start independently.

| Priority and owner | Required capability and establishment | Depends on it and what can proceed |
| --- | --- | --- |
| 1. Mechanical | Laden mass [kg], corner/axle loads [N], wheelbase, CG offsets, footprint and wheel sweep [m]. Repeat readings with the commissioned payload, tires and battery, record closure and uncertainty. | Survey immediately. Geometry/clearance for Lite tracking and primary, mass/axle split for V2. Passive and bench instrumentation can proceed in parallel. |
| 1. Embedded + site safety | Genuine E-stop, independent stop, arm/disarm, expiry/watchdog and safe stop behavior. Correlate hardware state and exclusive ROS expiry [ns] on the actual deployed tuple. The pinned bridge readiness field uses a test override. | Passive with propulsion inhibited can proceed. Every active Lite command mode and integrated movement require genuine readiness and its own release. |
| 1. Embedded | Functional left-positive road-wheel steering, measured angle [rad], loaded rate [rad/s], delay [s], neutral, deadband and reversal. Demonstrate signed native effort [m/s²], drive/coast/brake realization and verified standstill under approved conditions. | Independent safe bench checks can proceed on a restrained/inhibited setup under bench approval. Movement and tracking require bounded realization and stop evidence. Dynamic SID needs achieved steering and realized tire force. |
| 1. Perception | Matching `apex-state-estimate/1.2`, map/track ID/hash and signed CG velocity [m/s], yaw [rad], rate [rad/s]. Check `OK`/freshness and compare to independent displacement or pose and calibrated gyro. Measure mount offsets. | Read-only graph and stationary capture first. Initial manual movement needs reliable signed (v_x) and accepted state. Tracking needs reliable pose/heading. Dynamic SID also needs independent lateral observations and full initial CG state. |
| 2. Embedded + Perception | ROS time alignment, original estimator stamps, native latch epoch/sequence/output-write time, calibrated sensor time map, measured latency/jitter, and target deadline/lease checks. Inspect QoS, publishers and degraded/invalid paths. | Passive bag can establish availability first. Lite active requires fresh status/state/latch. A command-conditioned timing check can use a latch, physical SID requires independently observed input chronology. |
| 2. Control + test operator | Approve standstill/rolling/stop corridor, independent speed/displacement limits, exposure, run IDs and roles, signed amplitudes and dwell. Build config against the actual firmware/profile. | Bench/survey can proceed. Active procedures use the approved site limits. SID is open-loop and Lite's speed setpoint does not enforce a physical speed ceiling. |
| 3. Planning/track owner + Control | Surveyed CG reference with exact frame/identity/bytes, curvature and clearance, stop point and chosen speed plan. | Passive, manual and SID can proceed without a reference CSV. Lite tracking and primary integrated operation require approved references. |
| 3. Control + Embedded + Perception | Actual equivalent steer and net tire body-x force divided by mass [rad, m/s²], aligned calibrated histories with timing uncertainty and coverage, independent (v_y,r) and (v_x). Validate one pilot import before collecting more. | Straight characterization and Lite tracking can be reviewed separately. Physical V2 identification is blocked until these observations support the model. |
| 4. Supervisor/Backup + Planning + Control | Integrated startup authority, safety/recovery, exact schema and proposal lease, separately qualified matched physical assets and target admission. | Primary deployment only. Phase 0 found incompatible deployed estimate schemas and missing enforcement of the original proposal lease. Standalone Lite uses its own readiness path. |

## Execution order

1. **Survey and passive capture.** With propulsion inhibited, perform the laden survey and the recipient guide's measurement-only launch, `enable_commands:=false`. Check `/state_estimate`, `/imu/data` and `/vehicle/measured` for content, stamps and sign. A bag records sources without a Lite command process:

   ```sh
   ros2 bag record -o "$HOME/apex-lite-run/passive-01" \
     /state_estimate /vehicle/measured /imu/data /diagnostics
   ```

   Add independently instrumented streams according to the approved topic/time map. Close the recorder normally and copy the whole bag directory.
2. **Stationary/bench steering, then straight rolling gates.** Validate signed zero, left/right angle and response under bench approval. Under ground-motion release, repeat one bounded straight protocol with initial neutral, low forward effort, neutral coast, signed brake, and independent stop confirmation. Compare speed/distance to external truth, verify neutral behavior and record expiry/stop response under the approved stop protocol. Hold out a complete straight repeat. Inspect the first run before repeating.
3. **Lateral SID only when the straight gates and instrumentation support it.** Preassign two short training runs at distinct supported rolling speeds and one separate sign/speed or shape validation run at an intended condition. Give each timestamped sequence its own standstill launch, modest rolling effort, bounded opposite steer lobes, and terminating brake/stop. Use the doublet shape or its signed timestamped pairs. Named steering-only shapes request zero effort and do not establish rolling speed from standstill. Reuse one of the training runs as the import pilot. Avoid collecting the rest until timing, full propagation and response signal levels are credible. Optional combined validation needs a separate disposition if the intended envelope demands it.
4. **Lite tracking check after straight stop and geometry/reference gates.** Restrict initial tracking to the qualified signed command, curvature, speed, clearance and stop envelope. The first Lite approximation can be reviewed while the dynamic route remains open.

## Lite launch and data recovery

Verify archive and payload checksums, then work from the extracted package with the approved ROS environment sourced. Confirm a disarmed vehicle and reviewed pre-arm graph. Use the recipient guide's command-capable bridge procedure with the Embedded-approved implementation. The process accepts only the sole Lite publisher and the `esp_bridge` subscriber on `/pre_drive`. The inherited physical template and example maneuver require site-specific review.

For each straight or lateral SID run, use a distinct approved sequence file and unique ID. The sequence is a JSON object with `duration_s` and ordered `commands` rows `[time_s, delta_rad, a_cmd_mps2]`, first at zero and last before duration. Choose signs and timing from the approved plan. Sampling is nominally 100 Hz after active admission. The limits constrain requests and can change the waveform. Refer to the recipient [SID guide](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/0bbac41e9067ca12ceb60d812c8e1e123c312321/packaging/apex_lite/SID_GUIDE.md) for named shapes and interactive TTL semantics.

```sh
RUN="$HOME/apex-lite-run"
mkdir -p "$RUN/logs"
printf 'Approved SID run ID: '; read -r ID
./bin/apex-lite-sid --config "$RUN/approved.json" \
  --log "$RUN/logs/$ID.jsonl" --ready-timeout 20 \
  --authorize-motion "$RUN/$ID.sequence.json"
```

For a separate manual exposure use the interactive terminal form. Choose the TTL prospectively with the operator. Each line is one signed pair in rad and m/s².

```sh
printf 'Approved manual run ID: '; read -r ID
printf 'Approved manual TTL (s): '; read -r TTL
./bin/apex-lite-manual --config "$RUN/approved.json" \
  --log "$RUN/logs/$ID.jsonl" --ready-timeout 20 --authorize-motion --ttl "$TTL"
```

For a separate admitted path check use the exact matching reference, adding `--closed` only for an approved closed reference.

```sh
printf 'Approved tracking run ID: '; read -r ID
./bin/apex-lite-autonomous --config "$RUN/approved.json" \
  --log "$RUN/logs/$ID.jsonl" --ready-timeout 20 \
  --authorize-motion "$RUN/reference.csv"
```

Run only one source at a time. Once its current neutral pre-arm stream and genuine readiness are confirmed, the authorized operator uses `ros2 service call /esp/arm std_srvs/srv/Trigger '{}'` from a separate shell. SID and autonomous can start immediately after admission. Stop per the site procedure on wrong sign, lost readiness or localization, unexpected effort/steer, timing fault, approach to the approved speed/distance/clearance limit, loss of stop observability, or onset of unexpected slip. Use the independent physical stop for unsafe or unresponsive behavior. Close with Ctrl-C or manual `quit`, confirm physical standstill and disarm before approaching, and follow the approved disarm procedure if the software request fails. A neutral or disarm acknowledgement is command evidence.

Copy the append-only JSONL, independent sensor traces, supplemental bag, exact config/sequence/reference, release and firmware identities, calibration, stop observations and role assignment to a per-run directory. Compute a SHA-256 manifest of the originals and work from derived copies. Preserve failed prefixes, invalid events and incomplete tails. Check `configuration`, `termination`, required-feed health, missed deadlines, and the order/continuity of the native latch. A missing termination or broken chronology is reason to quarantine the run until a reviewer resolves it. [Recording field definitions](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/0bbac41e9067ca12ceb60d812c8e1e123c312321/packaging/apex_lite/DATA_RECORDING.md).
