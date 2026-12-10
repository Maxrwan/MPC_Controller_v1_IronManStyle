# Historical Pi versus current local computation

The quoted means are different-source, different-workload observations. The
read-only [reconstruction](discrepancy.json) verifies all63 submitted Pi files
against the original Git-pinned input manifest. No controller was rerun.

| Population | n | Predictor [ms] | IPOPT [ms] | Complete [ms] | Mean forecast [ms] | Mean RK4 calls |
|---|---:|---:|---:|---:|---:|---:|
| Historical Pi recurring, three regions | 23 | 89.633 | 72.007 | 206.083 | 163.391 | 33.217 |
| Local straight, startup included | 7 | 6.993 | 39.450 | 64.227 | 45.286 | 9.143 |
| Local straight, recurring only | 6 | 8.158 | 36.735 | 62.284 | 52.833 | 10.667 |

Pi used measured complete-preparation latency and its rolling estimate; its
forecast therefore lengthened to roughly0.16 s on average. Local availability
was fixed at60 ms; after the initial17 ms estimate, forecasts used60 ms. Both
use the existing at-most5 ms predictor RK4 interval, split at100 Hz feedback
ticks. Counts are reconstructed from exact release times and estimates, without
evaluating dynamics. Each RK4 call has four derivative evaluations and five
stage-domain evaluations. The separate NMPC discretization remains N=8,
dt=0.1 s, RK4×4; it is not the predictor's5 ms loop.

The Pi population excludes three cold startups and the separate self-check. The
quoted local population includes one startup with no forward forecast; excluding
it raises the predictor mean to8.158 ms. It also lowers local solver/ready means
because that cold solve was slower. Both populations retain completed computations
whose later synthetic handoff was censored by termination.

Historical source was frozen Physics V1 `48adbdf...`; current is accepted V2
`2d8697e...`, with different tire/dynamic expressions and strengthened admission.
Both preserve the original predictor algorithm, horizon/discretization and
canonical units. Initial states, references/context distributions, feedback
latency and renewal timing also differ: three moving2 s Pi windows versus one
fresh gated0.65 s straight segment. This is not a matched platform speed test.

Historical Pi was a Pi5/Cortex-A76, Linux ARM64 container, ondemand governor;
the current host is Apple Silicon/macOS Accelerate SINGLE. Recorded Python and
numerical package versions match the pinned3.8.1 CasADi environment, but CPU,
native libraries, thermal/frequency behavior and model workloads do not. No
causal percentage is assigned to the platform alone.

Measurement boundaries matter. Pi206.083 ms is the outer complete-call clock;
its native inner planner mean is205.940 ms. Pi IPOPT adapter mean is72.366 ms
versus72.007 ms for the backend call. The current local raw event solver/ready
means are41.430/66.657 ms because evidence conversion/journaling enters those
instrumented spans; the explicit backend and required-computation clocks remove
that measured evidence overhead and give39.450/64.227 ms. Original fields remain
unaltered. Full preparation includes preview, terminal/warm/parameter work,
solver admission, full TVLQR gains and packet preparation. Construction is separate.

The final launcher restores one separate detailed profile per fixture/configuration:
real reference/geometry preview, terminal matrix, warm shifting, validation/packing,
parameter update, original predictor RK4/stage-domain calls, tire-domain/load
checks and predictor feedback. Profile RK4 call counts and forecast duration are
retained; nested spans are identified and must not be summed twice. Normal timing
samples do not enable these detailed wrappers. Genuine complete-call traces
remain measured jointly. No original RK4 predictor or NMPC RK4 optimization was
implemented. Target measurements are still necessary before judging C.
