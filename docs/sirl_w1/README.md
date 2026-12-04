# SIRL-W1 — isolated basis-function reference-learning experiment

Synthetic research only. This composition imports the actual accepted controller from
`48adbdf64d492592d15e23c917aca71fa58aa8a5`, exported through Git into the separate ignored
runtime. The existing controller, models, configuration, Workbench and integration sources
are not modified. Gamma-1 is an explicitly different conservative reference scenario,
not a replacement Performance Synthetic v1 profile. All quantities use SI units.

## Independent commands

From this checkout, using the existing configured macOS ARM64 environment:

```sh
VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -B -m experiments.sirl.run --stage software
VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -B -m experiments.sirl.run --stage campaign
```

The software gate denies `casadi.nlpsol` construction. A changed experiment producer invalidates
the gate. All failed software attempts are preserved. The numerical command requires process
inventory permission, refuses measurement guards/competing workers, and dispatches fresh serial
workers with supported Accelerate SINGLE controls. Native thread counts, CPU, RSS, host timing
and pool information are observations; environment variables alone are not the evidence.
This macOS bootstrap is not a portable backend-control implementation.

`--output PATH` selects the artifact directory; it does not reset the shared two-hour W1
numerical ledger at `results/sirl_w1_execution_budget.json`. A completed/stopped campaign cannot
restart automatically in its output directory. Neither a new directory nor this example grants
authority to repeat a scientific stop. The current W1 authorization governs numerical use;
independent frozen-reference validation and Workbench integration require subsequent review.

`--config learner.json` supplies fields of `LearningConfig` (gain, eta, basis/evaluation spacing,
correction/increment and derivative restrictions). Restrictions cannot exceed W1 bounds. A new
basis/configuration starts at zero weights; coefficient transfer is absent. Gain may be reduced
only with pilot support before protocol freeze. `--max-stiffness-reduction 0.05|0.10|0.15` limits
the existing sequential pilot range; the campaign stops at the smallest useful discrepancy.
No weights, controller costs or physical parameters are automatically tuned.

## Mathematics and reconstruction

`c(s)=sum_i w_i phi_i(s)` uses uniform periodic cardinal cubic B-splines, four overlapping
supports and dimensionless partition-of-unity normalization. Coefficients are metres. The
154.76345492731022 m track gives M=310, h=0.49923695137842006 m, approximately 2 m supports;
the independent evaluation grid has 1548 stations. Cubic bases are not ideally bandlimited.
Narrow errors outside their representable space remain residuals. Rank/conditioning are recorded.

For W=I/N, solve `(Phi.T W Phi + lambda I) dw = -gain Phi.T W e`, with `e=actual-original`,
gain=0.25 and `lambda=eta*trace(Phi.T W Phi)/M`, eta=0.01. Use a Cholesky factor and solves,
not an inverse. This fits a desired reference increment; it is not an identified closed-loop
gradient. Increment regularization differs from shrinkage of accumulated weights. No Gaussian
filter, pointwise learner, online SID, velocity learning or actuator correction is present.

Backtracking scales the complete coefficient increment. Exact spline extrema enforce 0.05 m
correction, 0.01 m reconstructed/weight increments, slope 0.05 and second derivative 0.10 /m.
Geometry admission limits curvature change to 0.10 /m and uses the unchanged strict Planning
loader plus delivered-channel checks. These are experimental restrictions, not identified limits.

Zero weights copy the original package byte for byte. Nonzero references reconstruct world
position from centerline plus left-normal offset and derive heading/curvature from the same
periodic cubic geometry construction used by the accepted interface. Original station and speed
CSV fields are preserved literally. The loaded speed spline's knots and coefficients must match
exactly. The accepted preview regenerates geometric steering/yaw feedforward; vy_ref=0 and absent
a_ref=0 retain their existing pseudo-reference semantics. No dynamic equilibrium is invented.

Native integration segments and actual held commands remain authoritative. Alignment requires
finite continuous increasing progress, full bracketing support, at most 0.10 m/20 ms gaps, and
no reversal, sorting, padding or extrapolation. Full-lap scoring excludes the partial launch
crossing and uses L through 2L. Actual lap-seam mismatch is measured, never blended.

## Stages and disposition

Stage A covers mathematics, actual Planning serialization, source isolation, parameter
composition, rollback and existing zero/injected/measured-latency chronology contracts without
NMPC execution. A legacy offline-generator test that explicitly imports the working checkout is
not selected; the changed geometry generator is covered directly by the new tests.

Stage B starts the actual controller at original-target station 8 m, scores 18–31 m and requires
exit beyond 35 m in an 18 s run. The approximately 10 m approach exceeds nominal local preview
travel and permits settling; actual coverage remains a gate. A nominal pilot precedes 5%, 10%,
at most 15% plant-only front-stiffness reductions. Stop at sufficient headroom, or report its
absence. Predictor, TVLQR, controller backup and runner backup retain nominal parameters.
The runner backup is composed explicitly in the experiment because stock AsyncRunner derives
its backup parameters from its plant. Any fallback disqualifies the trial.

Useful pilot error requires RMS >=2 mm and >=1 mm above nominal, then repeatability below one
fifth of mismatch RMS and basis-fit residual below 30% of RMS. The signed-direction diagnostic
uses the same regularized projection on fully observed compact supports only; unobserved regions
are not filled. It is not retained learning. Paired probes are equal/opposite and bounded by
5 mm before the usual admission checks. Favorable local response does not identify G or prove
global convergence. Execution throughput must admit a projected six-trial minimum before laps.

Before Stage C, freeze settings, discrepancy, pilot evidence and criteria. Run one matched and
two comparable mismatched complete-lap trials. Target three learning updates; extend to five
only if further improvement remains justified. Six is the hard authorization ceiling, not a target.
An unacceptable candidate retains its parent; the runner conservatively stops rather than
repeating an identical deterministic rejection or changing frozen settings.

Hard health gates include missing coverage/slack, model-domain failure, boundary violation,
slack >1e-6 m, solver/preparation failure, fallback, chronology/handoff rejection and planner or
codriver misses. Host codriver deadline exceedance is retained separately from physical misses.
Primary metrics use immutable-target spatial RMS, peak and P95. Proposed retention requires
improvement >max(0.1 mm,2*repeatability), peak/P95 deterioration <=5%, clearance loss <=5 mm,
and steering/error-variation activity increase <=10%. Additional near-saturation >10 ms is rejected.
Host preparation/tracker P95 deterioration >25% blocks promotion for review, not CI timing proof.
Final viability requires >=20% RMS reduction and >max(0.5 mm,3*repeatability).

Per-trial ceilings: 900 s wall, 720 s CPU, 768 MiB sampled RSS, 256 MiB output. Aggregate numerical
wall is <=7200 s across directories, <=23 attempts and <=4 GiB output; retain a 1 GiB disk floor.
The simulated full-trial ceiling is 160 s, terminating earlier at two native crossings. Resource,
source, geometry, headroom, response or coverage failures stop progression. No separate timing,
frequency, mismatch-family or hyperparameter campaign is included.

## Future Workbench contract

`request.json`, `composition.json`, `reference_admission.json`, `native.json.gz`, `spatial.npz`,
`measurement.json`, `report.json`, `execution.json` and immutable history/proposal records provide
the minimal interface. Native and derived data are distinct. Lifecycle/evidence failures and
scientific rejection remain distinct. Missing diagnostics are not zero.

Consumers must retain source/config/target/package identities; basis family, degree, length,
knots/origin/order/normalization, trainable weights and units; individual contributions and total
correction; gain/regularization/limits; actual original/commanded/realized trajectories; and
recorded iteration outcomes/rejection reasons. A basis change resets weights to zero. No old
weights are reinterpreted. UI stepping dispatches one real Python worker and pauses between
completed trials. No browser-side controller approximation or frontend implementation is included.

Raw ignored artifacts are local evidence, not an independently durable off-host archive. The
delivery report distinguishes software completion, scientific viability and unexecuted gates.

The W1 delivery also includes a hash-indexed retained-evidence archive with all four pilot native
records. See [WORK.md](WORK.md) for its exact contents and the stopped scientific outcome.
Original per-trial reports are historical: use `audit_report.json` for corrected steering-rate
activity based on actual application intervals. Original RSS labelled `peak_rss_bytes` was an
end-of-run reading; the audit exposes the supervisor's actual sampled peak separately. Future
workers use the OS process high-water value. These corrections do not change target errors,
pilot eligibility or the headroom stop. Reconciliation denies optimization and physical stepping.

Nonzero generated reference packages refresh their validation sidecar; zero-weight packages
remain exact copies. This post-pilot correction affects no executed pilot (all weights were zero).
