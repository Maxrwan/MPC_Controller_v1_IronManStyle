# PI5-LOAD-01 — continuous departmental compute load

**WORK_COMPLETE_PENDING_REVIEW.** This is integration-support load, not an onboard
real-time execution model, optimization result, scientific qualification or physical
Safety claim. The actual 30-minute Pi test belongs to the Perception team.

## Transfer and launch

Use the separately supplied **PI5-LOAD-01-v1 source package** and
**`apex-pi-compute-pi5-load-01-v1-arm64.tar.gz`** image archive. Extract the package
into a new folder, preserving the original benchmark folder and image.
On 64-bit Raspberry Pi OS with Docker working for the invoking user:

```sh
docker load -i apex-pi-compute-pi5-load-01-v1-arm64.tar.gz
cd pi5-load-01-v1
./run.sh --duration 1800 --summary-only
```

No build is required on the Pi. The image tag is
**`apex-pi-compute:pi5-load-01-v1`**; v0 remains `apex-pi-compute:v0`.
The launcher compares its package identity with a label baked into the image.
Changed host code with an old image fails closed; editing local Python files does
not update a container. Keep each versioned source package with its matching image.

Build, if necessary, using `./build-load.sh`. It checks the original v0 image ID
against the delivered config/index digests and builds a new load image. If v0 is
absent, it may restore the unchanged original archive from
`results/apex-pi-compute-v0-arm64.tar.gz`; it never rebuilds or overwrites v0.
An unexpected existing v0 identity causes a stop. Do not build through an unchecked
base-image substitution.

## Duration and workload semantics

`--duration` is **elapsed monotonic wall-clock seconds**, between 1 and 1800.
It starts in the container supervisor when launching the numerical worker and
**includes that worker's numerical imports/setup**. Docker startup and the small
package-admission check precede this interval. Requested, actual and worker elapsed
wall times are recorded. Simulation time is reported separately.

The workload is **continuously saturated, serial, window-based offline computation**:
cycle the original straight, high-curvature and transition reference starts, each
for at most 2 simulated driving seconds. There is no pacing sleep in the worker.
The frozen asynchronous runner still uses measured computational availability,
holds plant inputs during preparation, advances physics at steps no larger than
5 ms and retains the original nominal **10 Hz NMPC / 100 Hz TVLQR** scheduling.
Busy releases can be skipped. This does not demonstrate real-time 10 Hz planning.
The proposed 5 Hz candidate is not selected or implemented.

One worker constructs the solver, symbolic prediction, gain builder and runner
once. Each window resets primal warm-start state, controller/fallback history,
tracker previous command, trajectory buffer, rolling delay and urgent-replan state.
Within a window the original warm start remains active. Each new reference window
has a fresh primal startup; the numerical backend itself remains constructed.
These resets are deliberate synthetic restarts, not continuous laps or physical IO.

The original `benchmark.py`, worker, runtime, Dockerfile, source manifest, scenario
definitions and numerical sources remain unchanged. `run.sh` dispatches to load
mode only when `--duration` is supplied. Without it, the original benchmark still
uses the original v0 image and behavior. SIM-READY-V1 is preserved on its separate
pinned branch; this load mode does not invoke its driver, consumed tests or endpoints.

## Stop and collect

Press **Ctrl+C** for a controlled stop. From another terminal, use the run's own CID:

```sh
docker kill --signal=SIGINT CONTAINER_NAME_PRINTED_BY_LAUNCHER
```

Replace the placeholder with the **specific current run's** printed container name
(also identified by its `container.cid`). Stop only this load container;
the Perception team's workload is separate. Avoid `docker kill` without a signal,
power removal or deleting results while running.

The numerical worker checks stop/deadline boundaries before controller, tracker and
plant work. An in-flight native call can finish during a **5 s grace interval**;
the supervisor then kills a stalled worker and marks the run incomplete. A separate
**120 s heartbeat watchdog** handles hangs before the duration expires. Actual
duration can therefore exceed the request by the bounded shutdown grace/polling.
Normal expiry is COMPLETE/exit 0, clean interruption INTERRUPTED/exit 130, and faults,
watchdog or forced kill FAILED_OR_INCOMPLETE/exit 2. No automatic retries occur.

Collect the entire printed `results/load-*` folder after it stops. `summary.json`
is the primary result. `worker_summary.json` retains the latest compact checkpoint;
`heartbeat.json`, `worker_tail.log`, `host.txt`, `host-telemetry.json`,
`resolved_configuration.json`, and the CID support reconciliation. A leftover
`RUNNING` marker means supervisor interruption; do not reinterpret it as completion.

## Bounded evidence and overhead

- Native state/control/packet lists are limited to one unchanged 2-s window and
  discarded afterward. They are not retained across the wall-clock load duration.
- Means, sums, counts, maxima and period-exceedance counts are exact aggregates of
  observed calls. Quantiles use **nearest-rank logarithmic histograms** with 2048
  fixed counters, a 1 ns floor and 2%-wide buckets. p50/p95/p99 contain an approximate
  geometric midpoint plus bucket bounds. They are not exact order statistics;
  underflow/overflow/missing counters are explicit. Histogram bins are retained.
- Retain the first eight and last eight bounded failure diagnostics and the last
  eight compact window outcomes. A JSON report has a 4 MiB ceiling; atomic replacement
  can briefly retain two copies. Worker stdout retains only a 16 KiB tail.
- Worker aggregate checkpoints occur at most about every 10 s, heartbeat about every
  second, and supervisor summaries about every 5 s. A forced kill can lose the current
  call and up to 10 s of aggregate updates; the preceding checkpoint is preserved.
- External process CPU/RSS/thread and readable sysfs temperature/frequency sampling
  is nominally 1 Hz; retain a 120-sample ring and cumulative ranges. Host
  `vcgencmd get_throttled` is sampled every 5 s if available. Missing readings mean
  unknown. These are sampled observations, not instantaneous CPU/memory/WCET peaks.
- Preparation, IPOPT adapter, pure actual-tracker update, matched command validation,
  plant-step, other plant diagnostics, setup, window resets and checkpoint CPU/wall
  timings have separate scopes. Nested metrics overlap: do not add IPOPT to total
  preparation or validated-request CPU to its tracker/validation components.
  Window-loop time includes all controller, simulation and bookkeeping work.
  Checkpoint overhead is measured; remaining probe overhead is not perfectly isolated.
- Accepted buffer insertions are counted online. Planner busy misses, rejected
  handoffs and native applied-request totals cover **finalized windows**. The last
  interrupted partial window is explicitly censored for those native outcomes;
  its measured calls and advanced simulation duration remain in online aggregates.
- Failure/fallback stops the run and retains diagnostics; it is not silently replaced
  by another favorable scenario. No perception workload is launched or attributed
  by this package, and no spare CPU capacity is inferred from it.

See `PI5_LOAD_01_WORK.md` for the executed focused software checks, artifact hashes,
delivery identity and limits. No 30-minute numerical experiment is part of those checks.
