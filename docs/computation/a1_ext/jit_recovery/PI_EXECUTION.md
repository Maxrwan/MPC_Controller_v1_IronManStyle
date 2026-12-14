# Optional C-JIT on the consolidated Raspberry Pi benchmark

The selected benchmark starts with A/B/C. The optional C-JIT stage covers the
three G2G10 fixtures whose mathematical graph passed local parity. The CE5
graph remains covered by the accepted A/B/C matrix. Solver-only V1/V2
comparison remains part of the original benchmark.

Use Linux ARM64 on an identified Raspberry Pi. Create the Python 3.12.14
environment from the existing hash-locked dependency file. The accepted A/B/C
benchmark uses the binary wheels. The optional stage also needs the system
C compiler, linker and development headers. On Raspberry Pi OS or Debian,
install `build-essential` for native GCC and binutils and confirm `cc` targets
`aarch64-linux-gnu`. Keep at least 8 GiB free for dispatch and the 1 GiB monitored
floor throughout. Use the separate Primary authorization for this exact Git
revision and Pi manifest before running either command.

```sh
git clone https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git MPC_A1_Pi
cd MPC_A1_Pi
git fetch origin --tags
git switch --create codex/lightweight-handoff-prediction '<Primary-accepted-delivery-SHA>'
python3.12 -m venv .venv_a1pi
.venv_a1pi/bin/python -m pip install --require-hashes --only-binary=:all: \
  -r docs/computation/a1_pi/requirements.lock
export APEX_PYTHON="$PWD/.venv_a1pi/bin/python"
uname -m
cc --version
cc -dumpmachine
git rev-parse HEAD
sha256sum docs/computation/a1_ext/pi_manifest.json
```

Use [the A/B/C authorization template](pi_authorization.template.json) for an
A/B/C run. Use [the optional authorization template](pi_authorization_with_jit.template.json)
when Primary also authorizes the native stage. The additional `native_jit` block
must match the reviewed manifest. Keep the ordinary mode and count fields
identical to the command. The placeholder templates require an actual Primary
authorization and have status `PREPARED_NOT_AUTHORIZED`.

```sh
tools/a1_ext.sh all --authorization /absolute/path/primary-pi-abc.json \
  --output "$PWD/results/computational_a1_ext/pi_consolidated01" \
  --repetitions 100 --warmups 3 --solve-repetitions 3

tools/a1_ext.sh all --include-jit --authorization /absolute/path/primary-pi-abc-jit.json \
  --output "$PWD/results/computational_a1_ext/pi_consolidated_jit01" \
  --repetitions 100 --warmups 3 --solve-repetitions 3
```

Choose one of these commands for the planned measurement. For a smaller
solution-generation comparison there is also `complete --include-jit` with a
matching authorization mode. Use a fresh output identity for each authorized run.

The launcher saves the accepted A/B/C result first. The optional worker then
builds G2G10 once with `-O2 -fno-fast-math -ffp-contract=off -fPIC` and the
CasADi shell importer's required shared-library link options. It checks the
compiled objective, constraints and derivatives against the symbolic IPOPT
oracles before timing. Compiler and linker share a 300-second watchdog inside
a 360-second setup allowance. The subsequent timing stage has its own
180-second cap. The preconstructed backend stays in that process for all
optional timings. Compiler or JIT failure is surfaced in the optional
disposition and leaves the ordinary result available.

Return the whole output directory and its sibling supervisor and worker logs.
For the optional stage include `native_jit/native_build.json`,
`native_jit/result.json`, `native_jit/complete_samples.json`, the original
per-fixture journals, `complete_latency_traces.json` and any compile failure
or partial artifacts. The compiler receipt and native build inventory bind
compiler options, software versions, platform, architecture, the serialized
graph hash and generated files. The local Mac library is retained evidence.
The target stage builds its own Linux ARM64 library.

Ordinary component mode details and the transfer format are in the
[accepted benchmark instructions](../final_readiness/PI_EXECUTION.md).
