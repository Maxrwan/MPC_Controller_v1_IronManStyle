# SIRL-W1 delivery

**WORK_COMPLETE_PENDING_REVIEW — implementation delivered; numerical progression stopped at
the predefined Stage B mismatch-headroom gate. Learning viability is NOT ESTABLISHED.**

Branch: `codex/sirl-w1`. Accepted controller source:
`48adbdf64d492592d15e23c917aca71fa58aa8a5`. Exact numerical producer:
`a9c84655ee2d8325a3fbf0e9d734ff02274e0f52`. The containing delivery adds reporting corrections,
focused checks and retained evidence; its SHA/URL is supplied in the final GitHub handoff.
No accepted branch, Workbench producer, controller/model/solver formulation, safety implementation
or supplied Simulation file was changed. Preexisting untracked `exports/` remains untouched.

## Implementation and identities

The additive `experiments/sirl/` package implements the approved periodic cubic B-spline basis,
derivatives/extrema, regularized increment solve, bounded coefficient backtracking, native spatial
alignment, strict reference regeneration/admission, nominal/plant separation, isolated real-controller
worker, immutable-target metrics, lineage/rollback and staged command line. The existing N8,
0.1 s prediction step/RK4x4, original costs/solver settings, lambda_s=0 and 100 Hz TVLQR remain.

The conservative gamma-1 package is a separate scenario. Exact SHA256 values:

| Constituent | SHA256 |
|---|---|
| Original target CSV | `f1c582bb0667ae7aa8393c66eb0b811ad45ae9cdd9e496634f7c06015fdd27c4` |
| Original manifest | `a809397d3c9f89a588bf4ef1f054197ade4820222d22d91550145fb619e688ee` |
| Original validation | `224d7d3d10609ba0c6b35df54b3eadda7d70099e87ed0aebd745db0f7c585bb3` |
| Track source | `5f4d1734d7fec7de56d346e8f90bf272a3de9c05ac42f76cd49004e7f9183e55` |

M=310, h=0.49923695137842006 m; 1548 evaluation stations; gain=0.25; eta=0.01;
lambda=1.546338965693871e-5. The measured weighted-design condition is 4.304632410707637,
rank 310. Zero weights reproduce the original package bytes. Nonzero-package software checks
verify consistent geometry, refreshed validation metadata and exactly unchanged speed-spline
knots/coefficients. All curve/derivative/curvature restrictions remain those approved in P0.

Installed numerical versions match the accepted profile's recorded versions: NumPy 2.5.3,
SciPy 1.18.1, CasADi 3.8.1, pandas 3.0.6, psutil 7.2.2 and threadpoolctl 3.7.0. The existing
environment was reused without installation. This is not independent native-binary/timing
equivalence certification. Supported Accelerate SINGLE was configured before numerical imports;
all prepare observations reported one native process thread. Empty threadpoolctl inventories
do not establish absence of native backends.

## Focused software evidence

Before any NMPC execution, Stage A attempt 3 passed **83 tests, 1 deliberately deselected** in
47.17 s, with `casadi.nlpsol` construction denied. The selected contracts cover basis periodicity,
partition, derivatives/order, rank/conditioning, normal equations/sign, ideal convergence,
negative-sensitivity divergence/unreachable residual, continuous bounds, circle offset geometry,
serialization/speed invariance, parameter separation, invalid/reversed/incomplete native evidence,
lineage/rollback/source escape, and existing latency/chronology behavior.

Initial attempts are preserved: attempt 1 exposed an incorrect expected cubic conditioning bound
and namespace audit failure; attempt 2 exposed working-checkout namespace injection in legacy
tests. The guard now resolves scientific modules explicitly through pinned runtime paths and fixes
namespace search paths. The mathematical expected bound was corrected before numerical work.
The one excluded legacy test intentionally imports the working checkout's offline generator;
the changed geometry-generation path is tested directly. No frozen test/assertion was changed.

Post-pilot metrics tests cover actual command-latch rate intervals and rejection of apparent
commanded-reference improvement without immutable-target improvement. Final Stage A attempt 5:
**85 passed, 1 deselected, 48.16 s**, optimizer construction denied. Stage A attempt 4's separate
85-pass result is retained, not summed. Ruff lint/format and changed-file whitespace checks pass.
Broad regression, independent Engineering Review and formal Verification are not claimed.

## Actual bounded pilot

Every trial used the full valid track/reference and actual accepted NMPC/TVLQR, reset at original
target s=8 m, with analysis over 18–31 m and required exit beyond 35 m. All reached s>51 m in
18 simulated seconds. Approximately 10 m approach and 20 m observed exit beyond the scored
section were retained. These are section pilots, not completed laps.

Physical availability was the existing controlled planner pattern 35/55/45/25 ms with 5 ms
codriver latency. Host computation was measured separately. Physics continued with applied held
commands during modeled computation latency; original predictor/staleness/release rules remain.

| Front-stiffness reduction | Plant Cf, N/rad | Target RMS, mm | Peak, mm | Error-pattern contrast against nominal, mm RMS | Simulated s / solve-loop wall s |
|---|---:|---:|---:|---:|---:|
| 0% | 45.00 | 16.5654 | 46.8919 | 0 | 0.56819 |
| 5% | 42.75 | 16.3590 | 46.1608 | 0.43996 | 0.56673 |
| 10% | 40.50 | 16.1445 | 45.3629 | 0.92607 | 0.56802 |
| 15% | 38.25 | 15.9222 | 44.5702 | 1.46656 | 0.56791 |

The smallest useful discrepancy was sought in the approved order. None met the declared
requirement of >=2 mm RMS AND >=1 mm RMS increase over nominal. Thus all three bounded
levels were needed before the prescribed stop. The 15% trial has a visible 1.47 mm RMS change
in its error pattern, but its total RMS is 0.643 mm LOWER than nominal. This distinction matters:
the result fails this specific headroom definition; it does not establish that reference learning
cannot improve tracking or that the plant discrepancy has no effect.

No repeated mismatch trial, signed response probe, protocol freeze, full-lap baseline, learning
candidate or frozen-reference validation followed. Numerical repeatability was not estimated.
The basis-fit residual diagnostic was 0.337–0.353 mm RMS on the observed section; it does not
identify the closed-loop reachable space. All tested weights were zero. The original reference
remains retained, with zero retained/rejected learning iterations; the pilot gate is the recorded
rejection of progression, not a fictitious failed learning iteration.

Across the four eligible trials: **720 successful genuine preparations, 14,400 native states,
7,200 actual applications and 14,400 physics segments**. Zero solver/preparation failures,
planner/codriver misses, host codriver deadline exceedances, fallback activations, boundary
violations or chronology/handoff defects. Maximum corridor slack was approximately 9.092e-11 m;
minimum vehicle-center clearance >=0.3260 m. Applied finite-increment steering rate <=1 rad/s
within roundoff. Peak combined utilization <=0.376 front /0.302 rear; no >=0.98 utilization
duration. These are synthetic diagnostics, not swept-body or physical safety qualification.

Solve-loop throughput was approximately 0.567–0.568 simulated s per wall s; solve-loop CPU was
31.44–31.57 s per 18 s trial. Total supervisor-charged numerical wall was **191.045906 s of
7200 s**, including worker bootstrap/finalization. Maximum sampled worker RSS was 216,203,264
bytes. Resource limits were not enlarged. No numerical trial was repeated.

## Reporting corrections and reconciliation

The first producer calculated steering-rate activity from 5 ms held-command physics samples,
which double-counted a 10 ms application interval. The final metric uses actual latch timestamps
and preceding actually applied commands, including the gated initial pair. The original reports
remain unchanged; `audit_report.json` contains the corrected values. Peaks are 1 rad/s; RMS rates
are 0.37255–0.37548 rad/s. The original `peak_rss_bytes` worker field was end-of-run RSS;
use `monitored_peak_rss_bytes` for these runs. Future workers record OS high-water RSS correctly.

Same-agent retained-data reconciliation passed for all four trials with optimization and physical
stepping explicitly denied. It matched numerical producer hashes to exact commit a9c8465,
checked source/parameter separation, reconstructed every segment's held pair from actual
application history, and reproduced spatial arrays and target metrics exactly. Eligibility and
the stop outcome are unchanged. This is a scoped audit, not independent Verification.

A final nonzero-package validation-sidecar correction is software-tested. It does not affect any
executed pilot, because all four used exact copied zero-weight packages. The corrected analysis
and original numerical evidence remain applicable without rerunning the controller.

## Delivery, remaining gates and next decision

[Machine summary](results_summary.json) contains configuration/fixture identities and pilot values.
`evidence.json` indexes the compressed retained-evidence archive. It contains all four complete
native records, actual requests/compositions, source checks, original and corrected reports,
spatial arrays, execution/resource observations, all software-attempt logs, original campaign
outcome, explicit empty learning lineage and plots. The Git-recoverable accepted runtime is
represented by its manifest; source bytes need not be duplicated. Local originals remain under
`results/sirl_w1/`; shared budget remains `results/sirl_w1_execution_budget.json`.

Run instructions and the minimal future Workbench contract are in [README.md](README.md).
The full-lap/learning orchestrator is implemented but not exercised end-to-end, so numerical
candidate retention and learned-reference feasibility are not established by this delivery.
No independent frozen-reference validation or Workbench integration was authorized in W1.

**Recommendation:** defer Workbench integration. Primary should review the headroom definition
and pilot evidence before authorizing further numerical work. Do not silently relax the existing
criterion, introduce another discrepancy or restart the campaign. No physical deployment,
real-time performance, global convergence or learning-success claim follows.
