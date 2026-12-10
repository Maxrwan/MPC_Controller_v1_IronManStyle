# PRIMARY APEX — Pi 5 computational results review

**28 November 2026 — WORK_COMPLETE_PENDING_REVIEW**

**Decision requested:** recognize the submitted Pi 5 run as bounded evidence that
the frozen controller executes, while retaining **10 Hz full planner preparation
as unmet in these observations**. Keep the current scientific source/configuration
frozen and authorize a separately scoped performance investigation before choosing
an optimization or a different planner rate. This packet proposes next work; it
does not authorize or perform that work.

The three 2-second synthetic windows completed without solver failure, tracker miss,
fallback or rejected handoff. However, all **23 recurring preparations exceeded
100 ms**: mean **206.1 ms**, p95 **245.3 ms**, maximum **252.1 ms**. IPOPT alone
averaged **72.0 ms** and stayed below 100 ms in those recurring calls. The asynchronous
runner continued tracking while skipping **35 of 57 nominal planner release
opportunities (61.4%)**. `COMPLETE` means the requested simulation ended; it does
not mean the nominal planner rate was achieved.

![Observed Pi 5 compute distributions and preparation phases](pi5_compute_summary.png)

## Evidence and identity

Input directory, preserved without edits:
`/Users/marwansaber/Grad_proj/The_Project_PREP/pi5_results/`.

| Submitted run | Purpose | Disposition |
|---|---|---|
| `run-20261128T193702Z-zJNUb2` | Startup self-check | COMPLETE; one genuine solve and one tracker update; no closed-loop motion |
| `run-20261128T193742Z-hOs9LP` | One repetition of three 2 s windows | COMPLETE; full 6 s of synthetic motion in total |

The self-check is retained separately and excluded from all closed-loop timing
populations below. There was one closed-loop repetition, not a repeated campaign.

- Submitted host: Raspberry Pi 5 Model B Rev 1.1, four Cortex-A76 CPUs, aarch64;
  Debian 13.7 host with `6.18.60+rpt-rpi-2712` kernel. The container reports Debian
  12 Bookworm/glibc 2.36. Governor: **ondemand** on all four CPUs. Recorded CPU
  frequency limits were 1500–2400 MHz; actual frequency during the run was not sampled.
- Python 3.12.14; CasADi 3.8.1; NumPy 2.5.3; SciPy 1.18.1; pandas 3.0.6;
  PyYAML 6.0.3; psutil 7.2.2; threadpoolctl 3.7.0.
- Package delivery: `2a6597410309a187ddbfd1ce393dcc09af71a7bb`.
  Both runs' **81 recorded file hashes match that exact Git commit**, including
  all 66 frozen source/configuration/lock members. Every worker's 57 imported APEX
  module hashes match the frozen inventory. Scenarios and resolved vehicle,
  NMPC, TVLQR, solver and Planning configurations also match.
- Frozen scientific source: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
  Producer reference: `e577f2c00bde2092f6bd1bd403b72aa9ca10713a`.
  Architecture A; N=8, dt=0.1 s, RK4×4; gamma-2 Planning reference; combined-grip
  dynamic model; TVLQR at 100 Hz; original options and warm start; one requested
  numerical thread. No injected actuator, sensor, network or ROS latency.
- Pi image configuration digest:
  `sha256:cc975412979a3bac1555f22d6c3df7410d67c3e3f209f399b21ca5c4cd5869f0`.
  The saved transfer archive binds it to the Docker Desktop OCI index
  `sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3`.
  These are different digest types for the delivered image; they are not evidence
  that the Pi used a different image. See [identity binding](image_identity_binding.json).

These are audited submitted artifacts with Pi-specific hardware/kernel/telemetry
records. This review did not connect to or inspect the live board.

## Timing results

All entries below are **milliseconds**. Quantiles use linear interpolation of
empirical samples. Startup and recurring populations are separate; p99 from only
23 recurring preparations does not establish a stable tail or WCET.

| Population | n | Mean | Median | p95 | p99 | Maximum | Over nominal period |
|---|---:|---:|---:|---:|---:|---:|---:|
| Recurring IPOPT | 23 | 72.007 | 69.404 | 90.303 | 95.217 | 96.572 | 0/23 over 100 ms |
| Recurring full preparation | 23 | 206.083 | 210.620 | 245.297 | 250.740 | 252.114 | **23/23 over 100 ms** |
| Startup IPOPT | 3 | 104.661 | 91.275 | 134.203 | 138.019 | 138.973 | 1/3 over 100 ms |
| Startup full preparation | 3 | 149.981 | 137.604 | 178.122 | 181.724 | 182.624 | 3/3 over 100 ms |
| TVLQR update | 600 | 0.117 | 0.116 | 0.128 | 0.133 | 0.151 | 0/600 over 10 ms |
| Command validation, applied requests | 600 | 2.586 | 2.646 | 2.688 | 2.769 | 2.934 | 0/600 over 10 ms |
| Total validated/applied tracker request | 600 | 2.713 | 2.772 | 2.821 | 2.887 | 3.075 | 0/600 over 10 ms |

Full preparation includes state prediction, controller work and TVLQR gain/packet
preparation. It is the relevant planner population, not IPOPT alone. The scheduler
uses the native preparation duration; the table uses the outer complete-call
duration. Their recurring means differ by only 0.143 ms, and both populations
exceed 100 ms in all 23 observations.

| Starting region | s (m) | Recurring solves | Recurring preparation mean / p95 (ms) | Planner busy misses | Accepted handoffs | Pending at end |
|---|---:|---:|---:|---:|---:|---:|
| Straight | 13.246872 | 8 | 214.439 / 249.928 | 12 | 7 | 1 |
| High curvature | 23.844370 | 7 | 203.596 / 230.335 | 12 | 7 | 0 |
| Curvature transition | 24.094310 | 8 | 199.904 / 226.960 | 11 | 7 | 1 |

Labels describe the **starting region**, not a claim that the whole moving window
remains in that region. All three have 200 tracker updates and 200 applied requests.
There are 26 measured optimizations including three cold startups; 23 are warm.
Of 57 nominal recurring opportunities, 22 released a plan and 35 found the planner
busy. One additional urgent release followed a straight-window trigger while busy.
There were 21 accepted recurring handoffs, an observed count of 3.5 per synthetic
second; this is not a guaranteed sustainable planner frequency.

Two successful computations remain in timing statistics but have no simulated
readiness/handoff before the window ends:

| Window / plan | Release time (s) | Scheduled readiness (s) | Disposition at t=2 s |
|---|---:|---:|---|
| Straight / 8 | 1.951974 | 2.197705 | Pending; urgent release; not accepted in-window |
| Curvature transition / 8 | 1.900000 | 2.128800 | Pending; not accepted in-window |

Both calls physically returned to the serial benchmark worker and have genuine
compute measurements. They are **not timed-out solvers or failed simulations**;
only their synthetic scheduling/application outcomes are censored at the window end.

## Where the preparation time goes

The existing timers support the following **serial, non-overlapping recurring mean
decomposition**. Preview is part of controller work; it is not added again as a
separate whole-controller duration. IPOPT adapter time includes its validation.

| Phase | Mean (ms) | Share of full preparation |
|---|---:|---:|
| State/application prediction | 89.633 | 43.5% |
| IPOPT adapter | 72.366 | 35.1% |
| Geometry/reference preview | 23.692 | 11.5% |
| TVLQR gains and attachment | 18.989 | 9.2% |
| Other preparation | 1.402 | 0.7% |
| **Total** | **206.083** | **100%** |

The recorded predictor advances the release state through the estimated preparation
delay in at-most-5 ms steps while sampling geometry and following the active packet.
Longer estimated delays therefore entail more prediction work. That source mechanism
is consistent with the large measured prediction cost; this packet does not establish
the cost of each inner operation or causally attribute it to a particular BLAS kernel.

The table indicates that optimizing only one phase is unlikely to close the budget:
even an ideal removal of all recorded prediction cost leaves an additive mean of
116.45 ms; ideal removal of the entire IPOPT adapter leaves 133.72 ms. These are
arithmetic bounds from current samples, not forecasts after an implementation change.
Measured mean preparation would need a reduction exceeding 51% to fall below 100 ms,
with additional attention to tails and timing margin.

## Solver, tracking and resource observations

- All 26 closed-loop solver calls reported success, accepted controller output and
  prepared packets. IPOPT iterations ranged from 8 to 22. Maximum recorded primal
  infeasibility was `5.775e-8`; maximum corridor slack was `9.092e-11 m`, below the
  recorded `1e-6 m` evaluation threshold. This is retained solver/short-window
  evidence, not formal scientific acceptance.
- No recorded CG boundary-violation sample, fallback, tracker miss or rejected handoff.
  Minimum recorded trajectory reserve was 0.414 s. In the straight-start window,
  maximum sampled tracker errors were 0.0768 m lateral and 0.1491 rad heading, with
  one urgent trigger while the planner was busy. Nothing here proves continuous
  swept-body clearance or recovery under unseen delays.
- Whole closed-loop benchmark wall time: **110.630 s**, for 6 synthetic seconds;
  child process CPU: **110.310 s**, supervisor CPU: **1.561 s**. Each fresh process
  spent 21.0–21.4 s in composition/setup; each loop took 13.0–13.5 s, including
  7.6–8.0 s of separate plant-step work. These totals include offline simulation,
  initialization and recording. They are not an onboard controller deadline metric.
- Peak sampled worker RSS: **183.375 MiB** (192,282,624 bytes). This is worker RSS,
  not Docker-wide or whole-board memory, and sampling can miss short peaks.
- Main-run sampled temperature range: **45.2–53.45 °C**. Host snapshots were
  46.1 °C before and 52.1 °C afterward; both reported `throttled=0x0`. No nonzero
  flags are reported by those snapshots. Continuous throttling state and actual
  CPU frequency were not sampled; cooling, supply and competing workload were not
  documented. Do not assign the timing bottleneck to throttling or the governor.
- All sampled worker process thread counts were one, with at most one thread showing
  a CPU delta per sample. The two reported NumPy/SciPy OpenBLAS pools were configured
  for one thread, with reported targets `cortexa57` and `armv8`. Those target labels
  alone do not establish a dispatch defect or justify forcing a different backend.
- Separate startup self-check: 23.609 s wall; one startup preparation 183.139 ms,
  one TVLQR update 0.101 ms; peak RSS 180 MiB. It is not counted as another window.

## Proposed next course of action — for Primary decision

1. **Accept only the bounded hardware-compute finding.** Frozen APEX executes on the
   submitted Pi 5 environment and its tracker calls fit the observed 10 ms period.
   Keep nominal 10 Hz complete planner preparation marked unmet. No physical IO,
   deployment, formal Verification or Safety promotion follows from this finding.
2. **Preferred next authorization: a bounded performance investigation preserving
   controller mathematics.** Start from the retained decomposition and inspect
   repeated geometry/reference lookup, prediction propagation and gain preparation.
   Specify an allowlist, exact source/configuration identity, noninterference/parity
   checks, and a small predetermined Pi timing set before permitting implementation
   changes or profiling. Preserve unsuccessful cases and keep one thread initially.
3. **Make the planner-rate decision explicit.** If 10 Hz remains required, investigate
   the whole preparation path. If Primary prefers a slower planner or another compute
   architecture, authorize a separate specification and acceptance exercise covering
   reference tracking, trajectory freshness, reserve and missed releases. Do not
   silently lower the rate, shrink N, alter integration/model fidelity or disable gains.
4. **Strengthen hardware evidence before qualification.** A separately authorized,
   bounded repeat/thermal test should record cooling and power, actual CPU frequency,
   governor, competing load and continuous available throttling telemetry. Freeze the
   comparison protocol first; retain the present run. Pi 4 comparison, if requested,
   must use the same saved image/configuration and clearly separate workload effects
   caused by hardware-dependent measured scheduling. No Pi 4 result is available here.

**Requested Primary disposition:** approve the evidence with these limits and choose
the next bounded investigation or scheduling specification. No new optimization,
controller execution, hardware test, formal Verification or actuation was performed
while preparing this packet.

## Audit and handoff artifacts

- [Machine-readable review](review_record.json): exact statistics, counts, identities,
  pending cases, resources and audit outcomes.
- [Input manifest](input_manifest.json): SHA-256/size inventory of all **63 input files**;
  source bytes matched before/after analysis and archival.
- [Timing CSV](timing_distributions.csv): all distributions, by run/window/population;
  every JSON timing distribution and timing-summary CSV value was independently
  recomputed from raw records.
- [Analysis recipe](analyze.py), [plot recipe](plot.py), [image identity binding](image_identity_binding.json).
- Local complete raw archive and analysis logs:
  `exports/pi_compute_benchmark_v0/results/pi5_review_20261128_v1/delivery_derived/`.
  The source `pi5_results/` is unchanged; full raw results remain local and are not
  added to Git. Only this compact review packet, its recipes and the mandatory
  repository handoff are committed.

Reproduction from the repository root (a fresh output directory is required):

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
  exports/pi_compute_benchmark_v0/reviews/pi5_20261128/analyze.py \
  --input /Users/marwansaber/Grad_proj/The_Project_PREP/pi5_results \
  --output "$PWD/exports/pi_compute_benchmark_v0/results/pi5_review_reproduction" \
  --image-archive exports/pi_compute_benchmark_v0/results/apex-pi-compute-v0-arm64.tar.gz
```

The optional archive argument verifies image identity using the saved container
archive; it does not load or execute that image. Omit it only when that archive is
unavailable, and retain the resulting narrower audit scope.
