# SID and manual operation

Read the [deployment steps](DEPLOYMENT.md) before connecting or arming. Both
modes use the same Perception state, Embedded status and latch, operator
authorization and command limits as autonomous mode. They need the configured
track ID, hash and frame for state acceptance. They do not load a reference
CSV. Start from a stationary car with a disarmed bridge and the required
feedback. Lite checks estimated forward speed before arm. Embedded checks
its own wheel-speed dwell and physical readiness. After the neutral-latch
handshake, an operator-authorized SID sequence can start immediately. Set
an initial neutral hold in the sequence if the approved experiment calls
for an observation period.

## Choose one SID file format

All pairs use signed equivalent front road-wheel angle in radians, positive
left, and signed **native** total body-longitudinal force per mass in m/s².
The values are already native. An additional $r v_y$ correction would change
the requested test input. [Controller and command meaning](CONTROLLER.md)

**Timestamped commands.** Copy the structure of
[the software fixture](configs/apex_lite/sid_example.json) when defining an
approved schedule. The example below shows how stronger and weaker requests
can be held on consecutive intervals. Its values are illustrative inputs,
not approved vehicle values.

```json
{
  "duration_s": 2.0,
  "commands": [
    [0.0, 0.0, 0.0],
    [0.1, 0.0, 0.45],
    [0.8, 0.08, 0.12],
    [1.1, -0.08, 0.0],
    [1.4, 0.0, -0.40]
  ]
}
```

Each row is `[time_s, steering_rad, a_cmd_mps2]` with finite values.
The first time is exactly zero. Times must increase strictly and the last
row must precede the finite positive `duration_s`. Times are relative
to active admission, measured with a monotonic clock. At each 100 Hz release
Lite selects the latest row at or before the elapsed time. The request holds
until the next row or the terminal duration. Events finer than the 10 ms
release spacing may be skipped since the schedule is sampled rather than
replayed as an independent timer for every row.

**Named waveform.** Use one of the seven recognized names with finite positive
`duration_s`, explicit signed `steering_rad` ($D$), and explicit finite
nonnegative `a_cmd_mps2` ($A$). Provide both amplitudes even if the chosen
waveform ignores one. Do not provide `commands` together with `shape`.

```json
{
  "duration_s": 2.0,
  "shape": "doublet",
  "steering_rad": 0.08,
  "a_cmd_mps2": 0.0
}
```

Write $p=t/T$ for elapsed time divided by duration, with $0\le p<1$.
Define $P(p)$ as 0 before 0.15, $+A$ for $0.15\le p<0.52$, $-A$ for
$0.52\le p<0.90$, and 0 thereafter.

| Name | Requested steering (rad) | Requested native effort (m/s²) |
| --- | --- | --- |
| `straight` | 0 | $P(p)$ |
| `steady` | $D$ | 0 |
| `step` | 0 for $p<0.25$, $D$ from 0.25 | 0 |
| `doublet` | $D$ for $0.18\le p<0.44$, $-D$ for $0.44\le p<0.73$, otherwise 0 | 0 |
| `sinusoidal` | $D\sin(4\pi p)$ | 0 |
| `progressive` | $D p\sin(4\pi p)$ | 0 |
| `combined` | $D\sin(3\pi p)$ | $P(p)$ |

These mathematical profiles define **requests**. Lite's configured magnitude
and steering slew limits apply before transmission, so measured behavior
can differ from the intended magnitude, step timing or waveform slope.
Choose duration and amplitudes with the approved physical envelope in mind.
Steering-only waveforms request zero native longitudinal effort. They
supply no separate launch pulse or speed control, and the bridge decides
how a zero effort request is realized. There is no onboard SID estimator.

## Start and finish a SID run

1. Place the approved shared configuration at
   `$HOME/apex-lite-run/approved.json` and an approved SID file at
   `$HOME/apex-lite-run/approved_sequence.json`. Create the per-run log
   directory and choose a filename that has never been used.
2. After the [deployment readiness checks](DEPLOYMENT.md), start the one
   selected command source using the package wrapper from the extracted root.
   The 20 s wait below is an example for an operator-managed arming window.

   ```sh
   mkdir -p "$HOME/apex-lite-run/logs"
   ./bin/apex-lite-sid --config "$HOME/apex-lite-run/approved.json" \
     --log "$HOME/apex-lite-run/logs/sid-01.jsonl" --ready-timeout 20 \
     --authorize-motion "$HOME/apex-lite-run/approved_sequence.json"
   ```

3. Follow the separate bridge arming step in the [quick start](QUICK_START.md).
   Duration is counted from active admission after arm. SID ends at $t\ge T$,
   on Ctrl-C, or on an invalid/stale required input, communication or
   timing fault. Follow the independent stop/standstill procedure in
   [deployment](DEPLOYMENT.md). It applies to normal completion too.
4. Retrieve the chosen JSONL file. Check the termination event, required input
   continuity, limited versus transmitted pairs, and Embedded latch provenance.
   [Data recording and export](DATA_RECORDING.md)

## Start, command and finish a manual run

Use an interactive terminal for the manual source. Complete the common
preflight with all other command publishers stopped. Launch with a new log
path and an approved manual validity duration. The 1 s example below is a
software CLI setting to be adapted to the approved operator procedure.

```sh
mkdir -p "$HOME/apex-lite-run/logs"
./bin/apex-lite-manual --config "$HOME/apex-lite-run/approved.json" \
  --log "$HOME/apex-lite-run/logs/manual-01.jsonl" --ready-timeout 20 \
  --authorize-motion --ttl 1
```

After arm and active admission, type a single line in the form
`steering_rad a_cmd_mps2` and press Enter. For format training, the text
`0.02 0.10` denotes positive-left steer and positive native effort.
Choose the actual values from the approved experiment. Before active
admission, command lines are discarded. While waiting for the first command
after admission, manual requests neutral and waits up to
`--ready-timeout` again.

The last successfully received line is eligible only until `--ttl`
seconds after its accepted receipt. Lite sends it at the nominal 100 Hz
cadence within limits while it remains valid. A new individually typed line
can replace it before expiry. Paste batches and piped input are outside the
interactive interface. Expiry ends the manual run and starts the withdrawal
and disarm path. Enter `quit` or use Ctrl-C for operator termination.
Closed input, invalid numbers, backlog, communication or readiness loss,
and timing faults can end the run. Do not assume a neutral command or the
absence of further commands is proof of physical stopping.

The manual JSONL file records the same command and feedback events as SID,
with `manual_ttl_s` in the configuration record. The config, input pair and
timestamp information in the log are for analysis. Restart requires a fresh
operator launch and bridge arm.
