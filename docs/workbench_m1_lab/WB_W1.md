# WB-W1 unified engineering laboratory

WB-W1 starts from the accepted HF-FINAL revision
`ea4fc20959bd6164758cce299b19c3bc73e02ed6`. The frozen APEX Control 1.0.1
wheel, equations, Mode A plant factories, integration settings and original
research journals provide the scientific baseline. User experiments are
synthetic **SCRATCH** runs. Save a finished run to mark it **RETAINED**.

## Launch on macOS ARM64

Use `./Launch_APEX_Workbench_M1.command` from the WB-W1 checkout, then open
[the local Workbench](http://127.0.0.1:8531). Follow the
[existing one-time Python 3.12.14 and frozen-wheel setup](README.md) if this
checkout has no `.wb-m1` environment.

Live C2 plants require the optional APEX-patched SlipX 0.3.0 wheel. Use the
[existing pinned build](README.md#hf-w1-slipx-headless-plant) once, then install
its wheel into the same environment.

```sh
uv pip install --python .wb-m1/bin/python --no-deps /absolute/path/to/build/wheels/slipx-*.whl
uv pip install --python .wb-m1/bin/python 'pyyaml==6.0.5' 'jsonschema==4.26.0'
./Launch_APEX_Workbench_M1.command
```

The V2 simulator and archived journal inspection work without live SlipX.
The launcher reuses the installed environment on every launch.

## Simulation

1. Choose **Simulation**, then select the plant and Planning reference.
   **HF-FINAL matched gamma-1** is the shared reference for the paired V2 and
   C2 configurations. V2 also supports the original frozen M1 reference.
   C2-FINAL is the qualified higher-fidelity synthetic preset. C2-OPEN
   isolates the differential change. C2-SPOOL is the historical locked AWD
   stress case that stopped on activation.
2. Edit **Simulated plant parameters** independently of the controller. In
   **Experimental** controller mode, select **Controller-only variation** to
   edit the V2 prediction parameters and use **Experimental weights** to
   adjust the objective or TVLQR design scales. WB-M3 timing and observation
   treatments remain available. V2 also supports direct plant-state kicks.
   Edits are applied when a new worker starts.
3. Use the reference default initial state or supply all six canonical SI
   values. Set the simulated duration. **Start paused** lets you step from
   the beginning. **Restore selected plant preset** clears that plant's
   overrides. **Save scenario JSON** downloads a configuration with a
   checksum. **Reopen scenario** verifies and loads it. A retained local run
   can also reopen its original configuration.
4. **Start scratch experiment** dispatches an isolated worker with a
   deterministic reset. **Pause worker** stops at a scheduler boundary.
   **Single simulation step** permits one boundary iteration, including the
   events due there and plant advancement to the next boundary. **Resume
   worker** continues the same instance. The wall timeout continues during
   a pause. **Stop worker** preserves the recorded prefix.
5. The display can follow the latest available state or play the available
   prefix at simulated-time pace. Change the rate in the viewer. Its
   transport, native sample slider and same-timestamp event buttons read
   retained history. They do not call the optimizer or advance the plant.
6. Use **Inspect event in panels** to send the selected event to the dynamics
   panel. Click a prediction node to inspect its retained controller
   telemetry. Enable supplementary capture before dispatch for post-solve
   objective and constraint quantities and detailed tracker readbacks.

Wheel contact layout on the map is schematic. Body-frame force arrows scale
together within the selected sample. The four tire-frame ellipses use the
recorded force limits for the individual contacts. V2 uses axle-level
utilization and diagnostics. SlipX shows native wheel-level utilization, the
accepted requested versus realized body force, and yaw balance via the
verified HF-FINAL moment decomposition.

## Read retained experiments

Use **Archived experiments** for the two HF-FINAL full laps, the original
C2-SPOOL activation failure and the C2-OPEN corrective smoke. The original
C2-OPEN terminal serializer failure and retrospective scientific decision
remain visible. The archive reader checks source identity and reads recorded
data without launching a worker. The first load of the full SlipX lap reads
all three ordered parts and may take longer than the short recordings.

Choose **Compare runs** for the paired HF-FINAL laps or two local recordings
with the same reference. Inspect paths and signals over common time or
unwrapped progress. Each utilization uses its plant's own definition. The
paired study shows one simulated comparison. The retained evidence and its
limits are documented in the [HF-FINAL closure](HF_FINAL_CLOSURE.md).

**M1 histories** still opens the original startup and activation records.
**System Identification** opens the existing offline WB-SID workflow. The
[headless Mode B harness](README.md#hf-w1-slipx-headless-plant) characterizes
the stock actuator dynamics. It has its own input semantics. Interactive
closed-loop Mode B and SIRL evaluation are deferred.

## Integration audit

| Reused directly | Adapted for WB-W1 |
| --- | --- |
| Frozen M1 composition, independent V2 plant, SlipX force realization and scheduler hooks | Plant selection, independent variant parameters, execution validation and telemetry tap |
| WB-M1 viewer and native transport, WB-M2 microscope, WB-M3 treatment and timing editors, WB-SID | Gamma-1 track projection, scenario snapshots, wheel readback, replay cursor and comparison |
| HF-FINAL journals, evidence identities and verified yaw accounting | Read-only archive catalog, browser replay, plant-specific force panels and paired comparison |

The original worker remains the entry point for its historical source-bound
studies. WB-W1 runs a separate worker that uses the same native scheduler and
controller interfaces. This keeps the frozen wheel and research source
bindings auditable and permits the UI to evolve independently.
