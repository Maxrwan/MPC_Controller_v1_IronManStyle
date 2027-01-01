# Prospective extended independent Hybrid verification

One staged campaign. Match A before B and match both before C on the same reviewed source and reference identities. Stop on the first consequential gate failure. Preserve originals and resolve only small demonstrated implementation defects under Primary's correction rules. No performance tuning, ROS or physical execution.

## Versioned input and bound clocks

The experimental reference definition in [extended.py](extended.py) has its own canonical SHA-256, verified under the recorded controller revision. Full frozen M1 hash and graph admission precedes binding the overlay. The graph uses numerical preview reference values and is identical to frozen M1. The immutable overlay replaces speed and consistent acceleration feedforward only, for both Lite and M1. It retains the G2G10 path and track geometry, asset identities, models, tires, weights and gain design. Periodic speed interpolation is cubic smoothstep with zero slopes at the knots. About 2.05 m/s on faster sections and 1.05 m/s in two curved sections bracket the unchanged synthetic 1.60/1.35 m/s entry/exit thresholds. Down/up ramps of 4–5 m provide margin for acceleration, braking and the 150 ms dwell. The two Lite target windows are s=32–35 m and 48–54 m, where retained G2G10 geometry is curved at more than 0.10 m⁻¹. The sector windows are verification observations. Only ordinary speed/eligibility and command gates control the selection. The sharp hairpin around s=20–25 m remains under dynamic authority.

Exact-native state/command machinery runs with the same 10 ms sample grid, 5 ms simulated application, event clipped plant, immutable original stitches and original 143/164/136/167/152/146/161/138 ms recurring visibility. Cold starts use 143 ms visibility except B's first candidate, held until 20 ms after its signed stitch. Plant advances while the worker result is logically unavailable. Real wall time remains diagnostic. One process/worker at a time; retain source and runtime identity. Reuse the original stock dynamic-only parity because stock and the uninterrupted Hybrid dynamic path are unaffected by private retirement behavior.

| Stage | Endpoint | Model and perturbations |
| --- | --- | --- |
| A | 4.5→65 m, at most 45 s | Matched independent NumPy Physics V2 |
| B | Same endpoint and coverage | Same plant family with 5% front axle stiffness reduction and the deliberately late genuine first shadow solve |
| C | 4.5 m to 4.5 m plus one period, at most 100 s | Same matched plant/profile, exactly one uninterrupted lap with seam crossing |

## Gates

Preserve original effort magnitude [−3,+2] m/s², steering box ±0.40 rad, steering step ≤0.02 rad and slew ≤1 rad/s. Additionally preserve the existing per-transition steering assessment, absolute state consistency vector, packet feasibility and reserve ≥0.050 s, applied gap ≤35 ms, applied source-state age 5 ms and first-switch application ≤15 ms. Retain threshold-to-switch delay ≤0.50 s, except B's first deliberately delayed passage ≤0.70 s. Enforce original controller/source identity, exclusive application, truthful reference identity, original lease, and stale-result exclusion. Continue the explicit synthetic opt-out from the additional longitudinal handoff-step gate, recording commanded and applied steps with the other authority evidence.

Maintain whole-window peak tracking errors ≤0.22 m / 0.35 rad / 3.10 m/s, sampled center clearance ≥0.15 m and combined axle utilization ≤1 plus original roundoff. Require Lite→M1→Lite→M1→Lite→M1 with authentic sparse transitions followed by application and no hidden mode selection. Require ≥0.50 s each dynamic episode plus an ordinary renewal; count at least 2 m observed station span in each specified Lite section with authentic Lite held authority, vx ≤1.35 and path curvature ≥0.10 m⁻¹. These exposure requirements demonstrate genuine cornering below the exit threshold and ordinary post-return operation rather than score performance. B must preserve Lite application after rejecting the intentionally late first solve. C must reach the full unwrapped period endpoint. Retain censored opportunities and the immediate state/timing context on prospective failure. Distinguish a post-stitch overdue readiness failure from plant feasibility and actual execution time.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=src \
  python -m tools.hybrid.extended A /path/to/new/campaign
# After each gate passes, use B and then C against the same directory and revision.
```
