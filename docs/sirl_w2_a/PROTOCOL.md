# SIRL-W2-A prospective numerical protocol

Authority: Primary APEX SIRL-W2-A, 2026-12-06. Reviewed W2 delivery
`4b5d057c9c791a1d617eaeeeef64c5b6311f4571`; frozen scientific runtime
`48adbdf64d492592d15e23c917aca71fa58aa8a5`. This protocol is frozen before
controller dispatch in `results/sirl_w2_a/frozen_protocol.json`. Historical W1/W2
protocols, negative evidence, lateral algorithm and retained packages remain applicable.

The single authorized plant has mu 0.25, Cf=Cr=45 N/rad. Predictor, TVLQR and backup
composition remain nominal (mu 1.0), with the original gamma-1 target and accepted
controller configuration. Controlled planner delays repeat 35/55/45/25 ms; codriver
application delay is 5 ms. Physical propagation continues during those delays. Preserve
every measured host overrun; controlled offline eligibility grants no real-time qualification.

The accepted squared-speed learner remains unchanged: periodic cubic basis M310,
approximately 0.5 m knot spacing; nonnegative coefficient increments; gain 0.25,
regularization 0.01, maximum reconstructed squared-speed reduction 0.25 m²/s² per
update, utilization trigger 0.8. Lateral weights are frozen within each arm. Planning
bounds are +0.65/−0.85 m/s², lateral demand 1.90 m/s² and aggregate 1.962 m/s².
These are research assumptions. Continuous asymmetric restrictions, original/parent
speed ceilings, strict serialized-reference admission and rollback all remain required.

## Staged execution and independent arms

1. Run focused software checks with NMPC creation, vehicle stepping and simulator runs
   denied. Audit original archives and W1 ledger; statically admit original and retained
   lateral geometries. Freeze producer hashes, runtime manifest and protocol.
2. Execute one baseline health pilot per geometry: initial original-target station 8 m,
   score 18–31 m, require exit beyond 35 m within 18 s and adequate controller preview.
   These pilots cannot supply velocity-learning observations. Stop an affected geometry
   for plant-domain failure, invalid command, fallback, numerical or independent health
   failure. No clipping, rescue tuning, new scenario or automatic retry.
3. Measure throughput. Forecast a 160 s full run from the slowest healthy pilot with
   25% headroom. Before full dispatch require room for two baselines per healthy geometry
   and at least one candidate pair. Update the forecast with measured full-run cost.
4. Obtain two eligible complete full runs each for A (original reference, learning disabled)
   and B (retained W1 lateral-only reference). The first lap is approach; score the complete
   second lap on native-supported stations L through 2L. Same original-target initial
   protocol, controller, nominal model, plant, timing, geometry and reference per pair.
5. From A propose at most one C velocity-only update; independently, from B propose at
   most one D combined update with retained lateral weights fixed. Use only qualifying,
   repeatable complete-lap observations. An eligible no-op is a result. A no-op or rejection
   in one arm does not close the other eligible arm. Source/allocation/chronology authority
   failures stop shared progression. Require budget for two candidate runs before dispatch.
6. Retain only after two healthy reproducible candidate runs and paired acceptance below.
   Rejections retain the parent reference. No further update or learner retuning is authorized.
7. After both learning arms, where admission and remaining budget permit, run two uniform
   controls per retained targeted arm, branched from that geometry's baseline. Match predicted
   reference travel time by one constant speed factor (predicted penalty at most 5%). This is
   a nontrainable comparison, not a learned update; the learned 0.25 m²/s² increment cap does
   not define its speed factor. All original/parent ceilings and physical admission remain.
   Require health/nondegradation, error scatter ≤0.1 mm and utilization pair difference ≤0.03.
   Report realized lap times. Actual mismatch above 1% precludes matched-lap-time superiority.

## Prospective scoring

Keep the existing signal: repeatable same-sign target error greater than max(2 mm,
five times error scatter), realized speed within 5% of commanded, curved demand at least
0.5 m/s², utilization pair difference at most 0.03 and minimum pair utilization above 0.8.
Require error scatter ≤0.1 mm. Freeze the resulting baseline trigger mask before proposing
a candidate; evaluate candidate utilization P95 on that same region.

Use the smaller baseline RMS/P95 and larger candidate RMS/P95. First-update retention requires:

- Target-relative RMS improvement greater than max(0.1 mm, twice baseline error scatter).
- Fixed-region utilization P95 improvement greater than max(0.005, twice baseline P95 difference).
- Candidate error scatter ≤0.1 mm and utilization pair difference ≤0.03 within that region.
- Every existing physical, numerical, chronology, peak/P95 tracking, clearance, steering/activity
  and near-saturation gate. Retain +1 percentage point peak-utilization allowance and ≤5% actual
  lap-time penalty, evaluated against each repeated baseline.

The 10% RMS, 10% utilization and 25% trigger-count reductions are stronger descriptive targets,
not first-update retention gates. A favorable single update does not establish cumulative viability.
Speed ordering applies to commanded profiles; report realized velocity excursions separately.
Synthetic tire utilization is an experimental observation, not a physical measurement.
No physical estimator, ROS integration, online identification or partial-lap learning is added.

## Execution authority, allocation and stopping

The source-independent mathematical observation contract includes validated provenance,
eligibility and comparable configuration identities. The synthetic adapter and campaign retain
source, chronology, timing, command and coverage authority. The worker copies and strictly
reloads the admitted W2 package, binding it to both actual controller reference inputs; it
cannot regenerate the W1 fixed-speed package. Record original/commanded identities, separate
weights, actual composition and applied-command history. Reference admission and scientific
retention are separate dispositions.

The repository-shared W2 ledger is capped at 3,600 s aggregate wall and 14 dispatched attempts,
including production reference preparation. Per trial: 900 s wall, 720 s CPU, 768 MiB RSS,
256 MiB output; aggregate output 4 GiB and disk floor 1 GiB. No borrowing/reset. W1 remains
1,807.435470 s across 13 attempts, byte-identical. Software checks are excluded from numerical
allocation and explicitly labelled. Preserve active measurement leases; completed inactive
records and test fixtures remain on disk with checksum provenance. Numerical workers run
serially with measured native SINGLE behavior. Stop at `WORK_COMPLETE_PENDING_REVIEW`.

No Workbench integration, frozen controller/model change, physical deployment or independent
scientific Verification is authorized.
