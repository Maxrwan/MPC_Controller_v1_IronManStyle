# Prospective corrective Hybrid moving verification

The [original plan and verdict](PLAN.md) remain in force for the original failed exposure. This replacement asks whether the conditioned handoff can work on a conservative synthetic corridor. Run it once, after focused Engineering Review. Preserve journals and stop the campaign at the first failure. Run the front-stiffness mismatch and delayed-packet case only if the matched case passes. The original stock comparison remains the ordinary dynamic baseline. No gain search, retries or deployment claims follow this run.

## Fixed setup

Reuse frozen M1 graph, weights, gains, optimizer settings, G2G10 track and path geometry, the exact-native owner/plant chronology, and the independent NumPy V2 plant. Both modes use one test-local reference wrapper with the same path geometry and a synthetic reference motion. No source asset is modified. The reference retains the G2G10 estimator track identity. Its separate speed-overlay identity is `8c1cdac78a6fec6f8d78a165fa05da3f158ba9056d21af2191009e2da527a643`, computed over the exact parent path and track digests, knots, interpolation and effort convention in [the runner](corrective.py).

Use the near-straight G2G10 segment beginning at 4.5 m and finish at the first event at or beyond 16 m, with a 9 s hard cap. Start rolling at 1.35 m/s with the existing neutral native latch. Reference-speed knots in (m, m/s) are (4.0, 2.05), (6.6, 2.05), (9.0, 1.05), (10.8, 1.05), (13.0, 2.05), linked by zero-end-slope cubic smoothstep with constant speed beyond the outer knots. Reference effort is the speed slope times zero-sideslip Frenet progress rate. This is the consistent longitudinal force-per-mass target for that nominal reference assumption. Both branches retain their original feedback laws, and neither is given a plant disturbance or forced mode transition.

The 2.05 and 1.05 m/s plateaus bracket entry 1.60 m/s and exit 1.35 m/s with room for the original 0.150 s dwell and 143 ms first-solve visibility. Nominal plateaus and gentle ramps are intended to cause acceleration, braking and acceleration before the hairpin. Lite has a 2.05 m/s target cap, 2.50 m/s eligibility ceiling and 4.0–18.5 m admitted progress coverage, with its original lateral, heading, demand, lookahead, gain and stopping screen. The geometry is low curvature around the anticipated switches and permits the 0.70 m lookahead beyond the terminal event. These choices are prospective fixture assumptions, including the reachability of the actual closed loop.

`transition_effort=None` explicitly makes the additional first-command effort continuity check diagnostic-only in this synthetic configuration. There is no substitute threshold. Preserve native effort bounds of −3 to +2 m/s², predicted and applied command feasibility, and all steering and command gates. M1 still uses its normal nominal effort and tracker correction. No longitudinal blend, switch-specific clipping or optimization constraint is introduced.

| Order | Exposure | Required perturbation |
| --- | --- | --- |
| 1 | Corrective matched | Matched V2 model and nominal visibility. |
| 2 | Corrective mismatch late | Independent plant front cornering stiffness multiplied by 0.95. Delay the first solved Lite-origin preparation to 20 ms past its original stitch. The pending result must remain unactivated, with valid Lite application observed after its late receipt. No other plant or scheduler perturbation. |

## Required checks and diagnosis

Use the original 0.02 rad first-step steering gate, ±0.40 rad box, 1 rad/s elapsed-latch slew, six activation-continuity bounds, minimum 0.050 s packet reserve, maximum 35 ms applied-opportunity gap, original 0.50 s switch wait limit plus the original 0.70 s allowance for the first deliberately delayed passage, and original selection, expiry, estimator age and generation checks. Require peak reference errors at most 0.22 m lateral, 0.35 rad heading and 3.10 m/s speed, sampled center clearance at least 0.15 m, and combined utilization at most 1 plus the existing numerical tolerance. These are the original experimental gates. Replace only the deliberately disabled handoff longitudinal-step criterion and the geometry-specific terminal station. Retain original ≥0.50 s final dynamic dwell and at least one renewal after the third handoff. Require applied Lite → dynamic → Lite → dynamic, exactly one of each ordered transition, with first application by the original 15 ms handoff deadline.

Keep the event journals for samples, solver releases and completions, activation, authority and exact application receipts, native effort and measured transient behavior. Record original prior, nominal and desired requests where defined, first reachable assessment, proposal, final applied pair and signed step. Quantify steering and effort differences without assigning physical tolerances to the observed longitudinal step. Measured owner and preparation wall times remain descriptive; logical visibility drives the event schedule. If a natural gate fails, stop and retain the complete or partial journal. A passed synthetic case supports feasibility on this corridor only.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=src \
  python -m tools.hybrid.corrective /path/to/new/hybrid-corrective
```
