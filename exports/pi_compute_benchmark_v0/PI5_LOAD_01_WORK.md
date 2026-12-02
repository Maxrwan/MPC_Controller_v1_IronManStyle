# PI5-LOAD-01 delivery — 2 December 2026

**WORK_COMPLETE_PENDING_REVIEW**

Starting revision `74fc2d7b381c27eece52de9005ece92133a600ab`, starting branch
`codex/pi-compute-benchmark-v0`; delivery branch `codex/pi-compute-load-test`.
The containing Git commit is the reviewed delivery candidate. This is bounded
implementation/software testing only; the Perception team owns the 30-minute Pi run.

## Delivered interface

```sh
./run.sh --duration 1800 --summary-only
```

[Transfer/start/stop/collection instructions](LOAD_TEST.md).
Image tag `apex-pi-compute:pi5-load-01-v1`; package version `PI5-LOAD-01-v1`.
The launcher checks the local `load_identity.json` SHA against the image's
`apex.load.identity` label. The container verifies all 84 declared package members
and all 66 original frozen members before admitting the worker. Image IDs/config
digests are collected in run evidence; matching tag text alone is insufficient.

The new supervisor measures requested duration in elapsed monotonic seconds,
including numerical worker initialization. The worker is continuously saturated,
serial and window-based, cycling the original three 2-s synthetic starts. It
constructs the numerical backend once, resets controller/schedule state between
windows and keeps the nominal 10 Hz NMPC / 100 Hz TVLQR configuration. There is no
5 Hz promotion, pacing claim, physical IO, actuation or ROS endpoint.

`benchmark.py`, `worker.py`, `runtime.py`, original Dockerfile, numerical dependencies,
scenario definitions and frozen vendor source are byte-identical to the starting
revision. Only a five-line duration dispatch is added ahead of the original launcher
body. Ordinary benchmark mode continues using the unchanged v0 image.

Protected SIM-READY-V1 ref remains `840df0c0d31173791c7f22ded70e2763ef8dcf34`;
main and Performance release remain `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
The load mode uses the Performance benchmark producer, not the separate SIM-READY
driver, held-feedback protocol, consumed evidence or endpoints.

## Evidence and resource policy

- Fixed 2048-bin 2%-width log histograms retain approximate quantile estimates and
  bucket bounds. Means, extrema, sums, valid-call counts and threshold counts are
  exact aggregates of measured samples, not certification values.
- Native histories live for one 2-s window only. Retained diagnostics are bounded
  first-eight/last-eight failure rings and last-eight window summaries; stdout has
  a 16 KiB tail. JSON reports have a 4 MiB ceiling and replace files atomically.
- A 1 Hz supervisor sampler retains 120 recent CPU/RSS/thread/available sysfs samples
  plus cumulative ranges. Read-only host throttling snapshots run every 5 s if the
  firmware utility is available. Missing observations remain unknown.
- Controller preparation, IPOPT adapter, TVLQR update, validation, plant steps,
  other diagnostics, window reset, composition/setup and checkpoint scopes are
  separate and documented, including nested/overlapping metrics. Whole-worker CPU
  also includes imports/admission and unisolated probe/bookkeeping overhead.
- Deadline/interruption is cooperative between calls, with 5 s native-call grace
  then forced termination. A 120 s no-heartbeat watchdog also stops hangs. Early
  interruption before the worker's first checkpoint is reported as interrupted
  with unavailable worker/component data rather than invented zero measurements.
- Failed preparations/exceptions/fallback requests stop the load and retain bounded
  diagnostics, with no automatic retry. A partial final window explicitly censors
  native busy-miss/applied-request outcome counts; online call and insert evidence
  remains available through the latest checkpoint. A hard kill can lose up to
  10 s of aggregate updates and the in-flight call.

## Focused checks actually performed

1. **18 optimizer-free focused tests passed in the final Linux ARM64 image.**
   `docker run ... --entrypoint python apex-pi-compute:pi5-load-01-v1
   -m unittest -v test_load`. Tests cover wall-duration parsing/expiry, summary-only
   behavior, quantile bounds, 50,000-sample bounded retention, reset/reuse across
   three controlled windows, failed/exceptional preparation and fallback reporting,
   signal interruption, forced watchdog termination, partial checkpoints, capped
   stdout, immutable-source admission and legacy/load launcher routing.
   A late failed exit after a COMPLETE worker report is explicitly retained as failure.
   Worker fixtures prohibit `casadi.nlpsol`; their values are protocol fixtures,
   not simulated vehicle dynamics or genuine controller performance observations.
2. **Eight original optimizer-free package tests passed**, a separate host invocation.
   The original genuine-constructor failure test was deliberately excluded because
   its optimizer construction is unnecessary to this interface change. No aggregate
   full-regression count or scientific acceptance claim is made.
3. Original numerical/runtime/configuration bytes and the legacy launcher's unchanged
   body were compared to the exact start revision; all 66 frozen inventory hashes
   and protected refs were checked. Ruff lint/format, shell syntax and scoped diff
   checks passed.
4. ARM64 image build/source admission passed using the exact original v0 base.
   No optimizer or workload is invoked during the new image build. The v0 image
   identity was checked and never rebuilt or overwritten.

Detailed logs are preserved locally under
`results/pi5_load_01_work/`, including successful and unsuccessful checks:

- `software-tests-1.log`, `software-tests-2.log`, `software-tests-final.log`:
  successful host fixture runs on successive implementation candidates.
- `legacy-tests.log`: eight original software checks.
- `arm64-software-tests.log`: first ARM64 run, one failed watchdog fixture check;
  TERM reached the cold fixture interpreter before its handler was installed.
  The fixture now ignores TERM before interpreter startup.
- `arm64-software-tests-final.log`: second ARM64 run, one failed interruption check;
  early initialization termination was classified incomplete. The supervisor now
  handles intentional pre-admission TERM interruption without claiming worker data.
- `arm64-software-tests-delivery.log`: successful intermediate 17-pass ARM64 invocation.
- `arm64-software-tests-completion-guard.log`: final 18-pass ARM64 invocation,
  including a failed-exit-after-complete-report fixture. Successful exit is required
  before the supervisor reports completion.
- `docker-build-1.log`: original archive absent at its former local path; no rebuild.
  `base-image-restore.log`: a transient Docker-daemon connection failure. The daemon
  subsequently exposed the pinned v0 image; its exact identity was checked before
  successful builds. Original owner archives and SIM-READY files remain untouched.
- `docker-build-2.log`, `docker-build-final.log`, `docker-build-delivery.log`:
  versioned-image builds and source admission.

The final artifact/image hashes, package contents and export check accompany the
transfer bundle. They are generated after this document, avoiding a document/image
self-hash cycle.

## Deferred and stopping boundary

No new genuine optimizer/plant benchmark, 30-minute numerical experiment, Pi access,
departmental perception workload, controller optimization, 5 Hz experiment, formal
scientific Verification, deployment qualification or physical Safety claim occurred.
Real 30-minute memory stability, thermal behavior, failure rates and simultaneous
Perception load effects remain for the team's explicitly owned Pi test.

**Stop at WORK_COMPLETE_PENDING_REVIEW.**
