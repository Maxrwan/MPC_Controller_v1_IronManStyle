# Quick start

## 1. Verify and open the archive

Place the archive and its `.sha256` file in the same directory. In Bash:

```bash
archive=APEX-Lite-0.1.0-Commissioning.tar.gz
sha256sum -c "$archive.sha256"
tar -xzf "$archive"
cd APEX-Lite-0.1.0
sha256sum -c PAYLOAD.sha256
cat RELEASE.json
```

On macOS, use `shasum -a 256 -c` in place of `sha256sum -c`.
Stop if a checksum fails. These checks detect transfer corruption. Obtain the
archive and checksum from the expected sender.

## 2. Inspect commands without ROS or motion

Use Python 3.10 or newer. These launchers with `--help` and the preview
never create a ROS node or publish a message.

```bash
./bin/apex-lite-autonomous --help
./bin/apex-lite-sid --help
./bin/apex-lite-manual --help
./bin/apex-lite-export-sid --help
./bin/apex-lite-preview --config configs/apex_lite/example.json \
  --reference configs/apex_lite/straight_example.csv \
  --sequence configs/apex_lite/sid_example.json --delta 0.05 --a-cmd 0.20
cat examples/messages/pre_drive.json
```

The preview applies the accepted limit and packing functions for one
10 ms sample, then prints the would-be Ackermann message as JSON. It does
not run the controller or predict vehicle motion.

## 3. Install and check measurements

Follow [Deployment](DEPLOYMENT.md) to prepare the Pi, build the pinned
Perception overlay, install Lite into its own workspace, connect the
approved sensors, and run the **measurement-only** bridge and localization.
Use the read-only commands there to confirm graph endpoints, the exact
Perception schema, timestamps, frame and track, and ESP USB/measurement
communication. Measurement-only operation has no command-enabled bridge or
arm request.

Prepare the owner-supplied configuration in `$HOME/apex-lite-run` using
[Configuration](CONFIGURATION.md). Never promote the synthetic example.
Store the approved reference or sequence in that run directory under the
filenames below, or substitute the approved filenames explicitly.

## 4. Select a source only after physical authorization

Complete the [commissioning checklist](COMMISSIONING_CHECKLIST.md) and the
command-capable bridge and readiness steps in [Deployment](DEPLOYMENT.md).
Use a sourced Humble and Perception environment. From the archive root,
choose **one** command below. A timestamped log pathname must not already
exist. The CLI's authorization flag and the subsequent operator arm service
are distinct steps. Start with the bridge disarmed.

```bash
run="$HOME/apex-lite-run"
mkdir -p "$run/logs"
log="$run/logs/$(date -u +%Y%m%dT%H%M%SZ)-autonomous.jsonl"
./bin/apex-lite-autonomous --config "$run/approved.json" --log "$log" \
  --ready-timeout 30 --authorize-motion "$run/reference.csv"
```

For SID, substitute this invocation:

```bash
run="$HOME/apex-lite-run"
log="$run/logs/$(date -u +%Y%m%dT%H%M%SZ)-sid.jsonl"
./bin/apex-lite-sid --config "$run/approved.json" --log "$log" \
  --ready-timeout 30 --authorize-motion "$run/sequence.json"
```

For manual input, use an interactive terminal:

```bash
run="$HOME/apex-lite-run"
log="$run/logs/$(date -u +%Y%m%dT%H%M%SZ)-manual.jsonl"
./bin/apex-lite-manual --config "$run/approved.json" --log "$log" \
  --ready-timeout 30 --authorize-motion --ttl 1.0
```

Add `--closed` for a closed autonomous reference only when approved
`reference_closed` is true. The installed equivalents are
`ros2 run apex_lite autonomous`, `ros2 run apex_lite sid` and
`ros2 run apex_lite manual`, with the same arguments.

After verifying readiness and the neutral hold as described in Deployment,
the authorized operator calls the existing `/esp/arm` service from a second
terminal. Autonomous and SID may start as soon as Lite admits the armed
state. For manual, enter commands only after successful arm and readiness.
See [SID and manual operation](SID_GUIDE.md) for the command syntax and
validity period. Keep the physical stop operator ready throughout.

## 5. Stop and retrieve data

Press Ctrl-C in Lite, or enter `quit` in manual mode. Lite stops publishing
and requests the bridge's disarm service when applicable. The operator
confirms actual standstill and disarm independently before approaching,
restarting or changing sources. An acknowledgement does not establish a
physical stop.

Read the selected `$log` file after termination. Its final event should be
`termination` on a handled exit. See [Data recording](DATA_RECORDING.md) for
inspection, provenance and the offline SID converter. If anything differs
from the procedure, see [Troubleshooting](TROUBLESHOOTING.md).
