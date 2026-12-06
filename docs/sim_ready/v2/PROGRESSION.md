# Optional Simulation Progression and Reference Selection

The required first functional benchmark retains the unchanged constant1m/s Levine reference.
This is an experimental selection, not a module restriction or actuator cap. The adapter accepts
compliant spatially varying body-longitudinal velocity samples using the same scientific controller,
configuration and API. No optional level delays the primary package or authorizes extra campaigns.
Simulation may propose progression after preceding requirements are satisfied.

| Level | Reference and scope | Required observations / gates |
| --- | --- | --- |
| 1 - Functional integration | Constant1m/s; intended asynchronous NMPC/TVLQR, genuine100Hz feedback and application | Existing source, runtime, authority, physical, startup, validity and evidence requirements |
| 2 - Variable-velocity tracking | Externally supplied conservative physically feasible spatial vx profile; unchanged controller/API | Explicit acceleration, braking, vx tracking, requested/latched/realized longitudinal input, speed-controller/saturation/cap observations |
| 3 - Representative racing | Higher-speed reference agreed with Planning and physical simulation limits | Combined tire demand, steering rate, tracking, clearance; separate independent readiness and execution authorization |

Reference velocity is a tracking objective. Physical speed limits, external integration caps and
actuator saturation are separately declared plant/owner properties. Do not add a1m/s actuator cap
because the reference is1m/s. No vehicle/controller retuning or additional mandatory full lap follows
from this progression. Dynamic feasibility is supplied by the external reference owner and physical
validation; passing the adapter format/preview check does not establish it.

## Supply an alternative file

1. Prepare a complete UTF-8 JSON file conforming to `schemas/sim_ready/v2/reference.json`.
   Keep supplied geometry, canonical station, supplied curvature and authoritative corridor semantics.
   Set each `vx_ref_mps` to the externally supplied body-longitudinal profile, within the selected
   forward domain[0.5,6]m/s. Do not convert scalar speed silently. Use explicit `a_ref_mps2=0` for
   this selected V1 geometric reference; it is the force/mass reference target, not d(vx_ref)/dt.
2. Assign a new immutable reference_id/version, track_id=levine, frame_id=map, provenance,
   periodic or finite coverage and activation. Do not change the API or control configuration.
   Finite files include both endpoints; periodic files exclude the exact Levine endpoint.
3. Validate the unchanged file at intended start/progress locations without numerical optimization:

```sh
VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=source/scripts:source/src \
  python3 source/scripts/sim_ready/v2/validate_reference.py \
  --input /absolute/planning/reference-v2.json --progress 0 \
  --report /absolute/new-reference-validation.json
```

This checks identities, fields, forward/corridor/Frenet domain, sampling/coverage and the actual N8
native preview. It preserves the velocity file. Repeat format/preview inspection at relevant finite
coverage locations if needed; this is not a controller numerical campaign. Retain file SHA256 and
canonical content SHA256, which intentionally differ when whitespace/serialization differs.

4. Select the file explicitly before initialize:

```python
import json
reference = json.load(open('/absolute/planning/reference-v2.json', encoding='utf-8'))
result = control.load_reference(reference)  # or client.call('load_reference', reference)
assert result['status'] == 'REFERENCE_LOADED', result
```

For an initialized session, first stop/inhibit through the external owner, call reset, reload the new
reference and reestablish authentic valid startup/input/preposition/enablement. Live replacement
returns REFERENCE_REPLACEMENT_REQUIRES_RESET. No automatic strategic selection is implemented.

## Subsequent Simulation evidence requirements

Require exact engine repository/commit and source hashes, actual vehicle parameters with units and
origin/frame definitions, native runtime/container/dependency identities, reproducible launch commands
and configuration, estimator/reference identities, integration method/timestep/substeps and actuator
speed/PID/cap/saturation semantics. The run manifest must identify them; unknown values are explicit.
Keep original physical integration histories (timestamps, pre/post states, actually held input) and
original application histories (requested, latched, physical actuator observations, saturation/delay).
Derived CSVs/plots cannot replace those originals. Preserve failed/partial runs and termination/owner
no-more-steps confirmation. Level2 acceleration/braking must distinguish requested Fx/m from the realized/reconstructed
longitudinal effect, and Fx/m from dvx/dt itself. The selected model has Fx/m=dvx/dt-r*vy;
interval reconstructions state their physical interval and method.

## Recorded visual replay

Generate a replay only from authentic recorded plant states after execution, without rerunning physics:

```sh
MPLCONFIGDIR=/tmp/apex-v2-mpl python3 source/scripts/sim_ready/v2/replay.py \
  /absolute/run/directory --output /absolute/new-plant-replay.gif --fps 20 --max-frames 1200
```

The GIF uses recorded truth.csv station/lateral positions and recorded velocity/time, overlaying the
immutable reference in canonical Frenet coordinates. It downsamples actual rows without inventing
world pose or extrapolating. Its adjacent JSON records input/time/frame selection. Scripted packets
or fake-state sessions are rejected as replay sources. A genuine synthetic-plant replay remains
synthetic; it is not Gym/ROS or physical vehicle evidence. For long runs select an explicitly bounded
recorded segment or supply a separately reviewed world-pose renderer using original frame identities.
