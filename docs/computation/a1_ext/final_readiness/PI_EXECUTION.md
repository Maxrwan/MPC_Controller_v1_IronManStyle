# Final consolidated Raspberry Pi execution specification

For the later A1-JIT delivery, use its [Pi instructions](../jit_recovery/PI_EXECUTION.md)
and revision-specific authorization templates. The procedure below documents
the accepted A1-EXT revision and its A/B/C-only run.

Prepared for Primary acceptance and a separate target authorization. Do not run
on the Pi under this assignment. Selected configurations are **A/B/C**. C-JIT is
explicitly unavailable following the retained compile timeout; E/F/G are excluded
without retuning. No compiler is required for the selected wheel-based benchmark.

Use a fresh full clone on Linux ARM64, with Python3.12.14 already available:

```sh
git clone https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git MPC_A1_EXT_Pi
cd MPC_A1_EXT_Pi
git fetch origin --tags
APEX_ACCEPTED_SHA='<Primary-accepted-final-delivery-SHA>'
git switch --create codex/lightweight-handoff-prediction "$APEX_ACCEPTED_SHA"
python3.12 -m venv .venv_a1ext_pi
.venv_a1ext_pi/bin/python -m pip install --require-hashes --only-binary=:all: \
  -r docs/computation/a1_pi/requirements.lock
export APEX_PYTHON="$PWD/.venv_a1ext_pi/bin/python"
"$APEX_PYTHON" -V
git rev-parse HEAD
sha256sum docs/computation/a1_ext/pi_manifest.json
```

The existing nine-package lock is unchanged: CasADi3.8.1, NumPy2.5.3,
SciPy1.18.1, pandas3.0.6, psutil7.2.2, threadpoolctl3.7.0,
python-dateutil2.9.0.post0, PyYAML6.0.3 and six1.17.0. The launcher now rejects
Python/package version drift before dispatch. It keeps source/tag/fixture checks,
actual SINGLE observations, environment/hardware/governor/frequency/thermal
records, workload exclusion, fresh output identities and monitored resource guards.
The 4 GiB local-development amendment does not apply to the Pi: reserve8 GiB
before dispatch and maintain the1 GiB floor. Default consolidated limits remain
900 s and256 MiB of output. Do not rerun an unfavorable/consumed identity.

Only after separate Primary authorization, create the approved authorization file
from [authorization.template.json](authorization.template.json). It must bind:
`status=AUTHORIZED`, exact `source_revision`, exact `manifest_sha256`, `mode`,
selected `configurations`, exact bounded `counts`, and exact `resource_limits`.
An edited template alone confers no permission. Use the SHA printed above and
the Primary-accepted Git SHA; both are checked by the launcher.

One consolidated execution, avoiding duplicate component runs:

```sh
tools/a1_ext.sh all --authorization /absolute/path/primary-pi-authorization.json \
  --output "$PWD/results/computational_a1_ext/pi_consolidated01" \
  --repetitions 100 --warmups 3 --solve-repetitions 3
```

This includes preparation-only timings, one separate nested detailed profile per
fixture/configuration, the matched V1/V2 solver comparison, joint complete solution
generation, and common full-horizon TVLQR/clipping measurements. Maximum108 solver
calls (54 V1/V2 partitioned calls and54 A/B/C complete calls); no plant evolution.
First backend invocation is distinguished from later same-retained-seed calls.
Attempts that fail before calling the backend are labeled `no_backend_invocation`
and cannot consume the first-call label or inherit another fixture's cost.
Restore fixture and primal warm seed outside each measured call. Construction is
separate; required B capture costs enter the joint clock, evidence serialization
does not. Source-bound native execution is measured, not emulator/injected Pi timing.

For a separately authorized per-configuration or component-only run, the same
launcher supports the following examples. Do not execute them in addition to
`all` merely to repeat already collected populations. Adjust authorization mode,
configurations and counts to match exactly, with a fresh output directory:

```sh
tools/a1_ext.sh complete --configuration C --authorization /absolute/path/approved-C.json \
  --output "$PWD/results/computational_a1_ext/pi_C_complete01" \
  --repetitions 100 --warmups 3 --solve-repetitions 3
tools/a1_ext.sh preparation --configuration A --authorization /absolute/path/approved-A.json \
  --output "$PWD/results/computational_a1_ext/pi_A_preparation01"
tools/a1_ext.sh solve --authorization /absolute/path/approved-solver.json \
  --output "$PWD/results/computational_a1_ext/pi_solver01"
tools/a1_ext.sh gains --authorization /absolute/path/approved-gains.json \
  --output "$PWD/results/computational_a1_ext/pi_gains01"
tools/a1_ext.sh clipping --authorization /absolute/path/approved-clipping.json \
  --output "$PWD/results/computational_a1_ext/pi_clipping01"
tools/a1_ext.sh profile --configuration A --authorization /absolute/path/approved-profile.json \
  --output "$PWD/results/computational_a1_ext/pi_A_profile01" --repetitions 1 --warmups 1
```

`solve` is the common formulation-only V1/V2 contrast, independent of handoff
predictor; `gains`/`clipping` are common retained-operation populations measured
once per fixture. Complete A/B/C samples include their own real gain generation.
Profiles retain actual RK4/stage-domain calls, forecast duration, feedback, preview,
terminal/warm/packing/parameter spans. Their nested spans are not additive.
Environment snapshots are mode boundaries, not continuous thermal maxima.

Return the **entire output directory**, especially `SUMMARY.md`,
`benchmark_summary.json`, `invocation.json`, `exit.json`, sibling supervisor/log
files, `preparation_samples.jsonl`, `solve_samples.jsonl`,
`postprocessing_samples.jsonl`, `complete_samples.json`,
`complete_latency_traces.json`, and all nested execution journals/status files.
Preserve partial/failure output when the worker fails or the watchdog stops it.
For transfer, after the process has exited:

```sh
tar -czf pi_consolidated01.tar.gz -C results/computational_a1_ext \
  pi_consolidated01 pi_consolidated01.supervisor.json pi_consolidated01.worker.log
sha256sum pi_consolidated01.tar.gz > pi_consolidated01.tar.gz.sha256
```

Check storage for that transfer archive while preserving the free floor. Joint
traces contain genuine per-call required-computation spans, not sums of component
quantiles. They are retained-context compute-only sequences, with failures and
first/same-seed partitions. A later deterministic closed-loop replay must bind
exact source/hardware/context/partition chronology; no cycling or extrapolation.
Pi timing alone will not establish C adoption, physical safety, WCET or vehicle
integration readiness. Timing-informed closed-loop validation remains a later gate.

Optional JIT prerequisites, if separately revisited: native C compiler/linker
and development headers (GCC/build-essential or Clang), supported CasADi shell
importer and safe flags. Neither these tools nor a C-JIT run are required or
selected now. Do not transfer Mac compiled libraries to Linux ARM64.
