# WB-W1 scoped verification

**VERIFIED_AWAITING_ACCEPTANCE** for the synthetic laboratory on macOS ARM64.
Independent Engineering Review cleared the execution source
`7d35b1a6402e54ad1a6df33523d7ed47202b8849` for bounded smokes and
passed the display follow-up `2a0f565c81a8ec08d65774bebd605f96a8db9857`.
The follow-up changed display code only. Native execution, dispatch, replay
ingestion, plant and controller settings, and bound sources were checked for
identity. The frozen wheel, V2 renderer, legacy worker, historical source
policies, simulation models and HF campaign journals match `ea4fc20`.

## Numerical consumption

Two sequential browser-launched closed-loop attempts, both completed. Each
ran 2.000 simulated seconds against matched gamma-1 with frozen APEX Control
1.0.1 and the original logical timing. No retry, full lap, retuning or target
execution. Worker wall time includes startup, recorded diagnostic work and
the V2 pause.

| Scratch run | Simulated time | Worker wall | States | Activations | Exact-native applications |
| --- | ---: | ---: | ---: | ---: | ---: |
| `20261228-185349-42602e9d` V2 | 2.000 s | 31.039 s | 423 | 13 | 178 |
| `20261228-185448-924652ac` C2-FINAL | 2.000 s | 25.465 s | 423 | 13 | 178 |
| Total | 4.000 s | 56.504 s | 846 | 26 | 356 |

Both runs were saved as retained under `results/workbench-m1-lab/`. The V2
worker reached a paused scheduler boundary at 0 s, advanced one boundary to
5 ms, and then resumed without reconstructing the session. The latest
processed state and reached-boundary receipt carry their respective times.

The C2-FINAL run used the pinned patched SlipX native extension
`75b41da0956d582bdf648596b304d961055e3a8f9414fbe400e482a40d44d39e`.
Every wheel sample matched a native state time and its requested body
longitudinal force equaled mass times the held command. The maximum residual
between requested and achieved body force was 0.998778 μN. Reconstructed
yaw moment matched the native moment within 1.25 × 10⁻¹⁶ N·m, reconstructed
yaw acceleration within 4.89 × 10⁻¹⁵ rad/s², and the sum of the plotted
body-frame longitudinal force components within 1.12 × 10⁻¹⁶ N.
The largest recorded native versus recomputed optimizer objective
difference was 1.39 × 10⁻¹⁷ across 14 preparations. Both runs logged 389
same-time native-state and active-trajectory sample pairs.

Journal SHA-256:

- V2 `fda65c9af42369dcef405b6987c90612181e8054ef38988c3070e82b2db0c66e`
- C2-FINAL `8c039b51710eea979bfa46e51e35042328960dbbb18425e4d55071415cab10ad`

## Application and software checks

- The standard launcher opened the unified Workbench in Chrome. Both
  workers reached the configured duration and were retained through the UI.
  Read-only seek reached the C2-FINAL 2.000 s endpoint. Wheel force,
  individual tire ellipse, load transfer, yaw and post-solve objective
  panels displayed recorded values. The final display build rendered
  recorded native speed and same-event active trajectory samples together.
- Reopening the retained C2-FINAL configuration selected its original plant,
  reference and supplementary diagnostics. An invalid −2 kg mass disabled
  Start and surfaced the source domain error. Preset reset restored 2 kg and
  re-enabled Start.
- Chrome showed the historical C2-SPOOL plan 2 rejection at 0.302461482 s
  and the original C2-OPEN 3.000 s terminal disposition. The retained paired
  laps showed the published 59.4511938 s SlipX and 59.4514453 s V2 crossings,
  separate peak wheel and axle metrics, and common physical progress through
  154.763455 m. Playback ran from retained data.
- Focused optimizer-free checks passed. At the execution revision, 35
  Python cases covered configuration independence, dependency and
  domain failures, Mode A telemetry, scenario round trips, replay,
  WB-M2/M3, offline SID and HF-FINAL interfaces. At the final display
  revision, 13 Python cases passed for all four archives, source-bound
  import, common support, scenario and microscope compatibility. These
  selections overlap by seven cases. Two Node checks passed for replay
  ordering and transport. Changed Python checked with Ruff excluding
  the legacy E501 line-length category. Git whitespace and preservation
  checks passed.
- Chrome loaded catalog archives and replayed their terminal events.
  The automated Chrome file chooser lacked local-file access, so uploaded
  archive and scenario ingress were exercised by checksum and
  deserialization tests. Included archives and retained-scenario reopen
  were exercised directly in Chrome.

The first full-lap archive read may take tens of seconds. Live SlipX uses
the gamma-1 reference and freezes changes at the next experiment start.
The Mode A steering box and slew contract are fixed. Direct state kicks
remain available on V2. Interactive closed-loop stock Mode B and SIRL
experiments remain deferred. The outlined wheel contact layout is schematic
and provides no physical clearance claim.
