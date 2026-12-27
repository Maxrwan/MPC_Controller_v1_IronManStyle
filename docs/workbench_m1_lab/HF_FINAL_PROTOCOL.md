# HF-FINAL · Prospective campaign protocol

This protocol binds the accepted base
`f83f96fcc667e6ca4dccfd45bef342b12a44f5b9`, frozen APEX Control 1.0.1,
the historical gamma-1 Planning profile and track, and the qualified
Mode A native experiment seam. Use the HF-W3 canonical reset from zero
progress, reference rolling speed and yaw, and initial neutral native
hold. Keep HF-W3's logical availability schedule, estimator cadence,
exact steering latches, receipt authorization, and original frozen
continuity vector including the 1.0 rad/s yaw bound. The new observations
read from the active session and record both the latest admitted sample
and exact-time simulated truth against the packet at each stitch.
Accept only a successful exact-binding qualification on a reviewed clean
execution revision. [Frozen Experiment C protocol](HF_W3_PROTOCOL.md)

| Order | Treatment | Simulated endpoint | Worker-wall cap |
| --- | --- | --- | ---: |
| 1 | C2-OPEN | 3.000 s | 225 s |
| 2 | C2-FINAL | 3.000 s | 225 s |
| 3 | C2-FINAL | First crossing of 41.1 m unwrapped progress, up to 20 s | 600 s |
| 4 | C2-FINAL | First crossing of one full track length, up to 90 s | 1,200 s |
| 5 | C1 V2 paired control, after completing Stage 4 | Same full-lap endpoint, up to 90 s | 1,200 s |

The representative section uses the unchanged reset and includes the
long straight approach, right hairpin at approximately 21.05–27.74 m,
acceleration transition and left medium corner at approximately
31.79–41.04 m, ending on the next transition. Gamma-1 reference-time
quadrature to 41.1 m is about 17.62 s. The actual progression controls the
outcome, with no extension beyond 20 s. At a spatial crossing the runner
retains the native step's actual time and state and computes crossing time
by the HF-W3 linear progress interpolation. Historical Task007B gamma-1
laps predate M1. The accepted frozen M1 and later Workbench race records
use gamma-2. No exact paired frozen gamma-1 bicycle lap was located at
admission. Run the additional matched bicycle only if Stage 4 succeeds.

Use the HF-W3 controller, native, force-realization, domain and numerical
gates. For every stage require speed ≥1.0 m/s, clearance ≥0.08 m, absolute
lateral error ≤0.25 m, and absolute wrapped heading error ≤0.35 rad.
Clearance uses the existing Frenet center-point metric
`min(left_width - e_y, right_width + e_y)`. The terminal native state
also must satisfy these limits. Record speed error without imposing a
new speed-error threshold. Require authentic applications, activation of
plan 2 and subsequent valid renewal, and successful optimizer inspection
throughout. Record any physical tire-budget consumption and saturation.
The existing body-force realization tolerance is 1 µN. The force map
must meet it within modeled wheel-force budgets. A rejected force,
invalid state, authority stop, coverage loss, missed endpoint or expired
wall budget fails the stage.

Use one sequential campaign and a fresh output directory. Acquire the
Workbench lease, reserve each attempt durably before spawning, and
write raw evidence during execution. Allocate the smaller of each stage
ceiling and the remaining 3,000 aggregate worker-wall seconds. Stop
after the first failed attempt, with no retries or further stages.
C2-SPOOL is the retained HF-W3 failure and has no new reservation.
Compression runs after the worker. Retain partial evidence on failure.

Report RMS with the event-time integration convention, peaks on retained
samples including the terminal state, and raw discrepancies where a
stop censors coverage. Compare to original C1 and C2-SPOOL on common
time and progress support. For stages that share a plant and origin,
use common support when making comparative claims. Keep the two
utilization definitions visible. Use the HF-W3-R1 rotation and yaw
moment signs to account for four-wheel snapshots. Record actual native
corrections relative to nominal commands, solver status/iterations and
preparation timings, plant-interval timing, actual latch-preflight timing
and force inversion evaluation counts. The pinned adapter exposes
combined interval integration/inversion/projection wall time and a
separate zero-duration preflight call. It has no exclusive internal
inversion timer. Wall costs and modeled logical delay are separate.

A passing section or lap provides evidence at this synthetic parameter
point and reference. The campaign includes no hardware, actuator-lag
validation, 3.5 kg experiment, adaptive integration or controller retuning.
