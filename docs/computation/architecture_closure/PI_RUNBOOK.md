# Architecture Closure Pi 5 qualification

This package contains a relocated, sparse Git checkout, the exact eligible
architectures and their recorded state replays. The source is pinned in
`RELEASE.json`. The compact checkout has all source and scientific bindings
needed for this assignment. Preserve its Git metadata and leave it on the
provided branch. It has no configured remote.

The local race used synthetic availability and application timing. Target
replay samples retained states causally from the same synthetic plant evidence.
Replayed commands have no effect on those states and are never sent to a
device. The package measures computation and packet chronology. A separate
timing-informed closed-loop decision and Primary acceptance govern any later
integration or operation.

## Prepare

Use the Pi 5 with native ARM64 Linux and Fatma's pinned Python 3.12.14 numerical
environment. Use the existing shell, Git, tar, sha256sum and GNU core utilities.
The linked solver installation also requires a native C compiler and linker
available via `cc`, supporting the pinned strict flags. Record the actual
compiler version. Use the hash-pinned ARM64 wheels if the existing environment
needs reinstatement. Keep the Python environment outside the sparse checkout.

```sh
cd APEX_ARCHITECTURE_CLOSURE_PI
sha256sum -c SHA256SUMS
cd repository
git status --porcelain
git rev-parse HEAD
git fsck --full --no-reflogs
test "$(uname -m)" = aarch64
tr -d '\\000' </proc/device-tree/model
export APEX_PY=/absolute/path/to/fatmas/python3.12
"$APEX_PY" --version
cc --version
df -h .
export PYTHONPATH="$PWD:$PWD/src:$PWD/scripts"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 BLIS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
"$APEX_PY" -B -m experiments.a1_closure.target --help
```

If needed, set up an isolated environment with the preserved approved wheel
directory and the included lock file. Use the verified Python executable above
for source inspection and dispatch.

```sh
"$APEX_PY" -m pip install --require-hashes --only-binary=:all: --no-index \\
  --find-links /absolute/path/to/verified/arm64-wheels \\
  -r docs/computation/a1_pi/requirements.lock
```

## Dispatch in order after separate authorization

Primary must return a matching authorization JSON for each mode. The included
requests identify the exact source, plan digest, executions and resource
bounds. The departmental grant must also identify its actual expected process
IDs and names. Record representative tasks, input, rate and observed start and
end. Keep the same thermal and power configuration across idle and concurrent
measurements. Start one phase at a time and retain its outcome even on failure.

```sh
"$APEX_PY" -B -m experiments.a1_closure.target install \\
  --authorization /absolute/path/to/primary-install.json
"$APEX_PY" -B -m experiments.a1_closure.target idle \\
  --authorization /absolute/path/to/primary-idle.json
"$APEX_PY" -B -m experiments.a1_closure.target departmental \\
  --authorization /absolute/path/to/primary-departmental.json
```

Installation compiles once per distinct graph using `-O2 -fno-fast-math
-ffp-contract=off`, then uses two fresh processes for loading and parity.
The replay runs the estimator, preparation and tracker concurrently, with one
in-flight optimization and actual wall time. A missed deadline or authority
failure ends the affected case. The case ledger includes all stopped or skipped
cases and does not retry them. Record target code generation, build, load and
first-invocation times separately from recurring latency.

## Return results to Primary

Return the full result directory with receipts, logs, input binding, hardware
observations, planner preparation and solver timing, tracker applications,
continuity and authority actions, and any missing processes or diagnostics.
Include the department's workload record separately.

```sh
tar -czf ../APEX_ARCHITECTURE_CLOSURE_PI_RESULTS.tar.gz \\
  -C results architecture_closure_pi01
sha256sum ../APEX_ARCHITECTURE_CLOSURE_PI_RESULTS.tar.gz
```
