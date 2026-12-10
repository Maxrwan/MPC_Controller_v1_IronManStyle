# Consolidated Pi benchmark — final instructions

The current instructions, authorization specification, compiler disposition and
required return files are in [final_readiness/PI_EXECUTION.md](final_readiness/PI_EXECUTION.md).
They supersede the earlier instructions below, which are retained as historical
preparation context. The original A1-EXT delivery remains immutable at ffe3174.

Selected configurations are A/B/C. C-JIT is deferred after the one bounded
compile timeout, with no parity solve or retry. The current target gate also
binds configuration/count selections and rejects pinned dependency drift.

---

# Earlier preparation instructions

No Pi run is authorized by A1-EXT. After Engineering Review, Verification and
Primary's separate Pi authorization, use the delivered branch/revision and
`pi_manifest.json`. No operational control or actuator connection is involved.

On an identified Raspberry Pi running Linux ARM64, clone the complete repository
with its protected tags, check out the exact subsequently accepted WORK SHA,
and use Python 3.12.14 with the existing locked dependencies. For example, from
that checkout:

```sh
git clone https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git MPC_A1_EXT_Pi
cd MPC_A1_EXT_Pi
git fetch origin --tags
APEX_ACCEPTED_SHA='<Primary-accepted-WORK-SHA>'
git switch --create codex/lightweight-handoff-prediction "$APEX_ACCEPTED_SHA"
python3.12 -m venv .venv_a1ext_pi
.venv_a1ext_pi/bin/python -m pip install --require-hashes --only-binary=:all: \
  -r docs/computation/a1_pi/requirements.lock
export APEX_PYTHON="$PWD/.venv_a1ext_pi/bin/python"
tools/a1_ext.sh all --authorization /absolute/path/primary-pi-authorization.json \
  --output "$PWD/results/computational_a1_ext/pi_consolidated01" \
  --repetitions 100 --warmups 3 --solve-repetitions 3
```

The authorization JSON must have status`AUTHORIZED`, `source_revision` equal to
`git rev-parse HEAD`, `manifest_sha256` equal to the SHA256 of `pi_manifest.json`,
`mode` equal to `all` for this consolidated command, and `resource_limits`
exactly equal to its proposed future limits. It must come
from the separate Primary authorization; changing a template is not permission.
The target allocation is separately prospective and never resets/debits the
consumed local screening ledger. The default consolidated run is one fresh
process with at most 900 s wall time,256 MiB output,1 GiB free floor and 8 GiB
dispatch reservation. Source/fixture gates, worktree/workload exclusion, actual
SINGLE observations, output identities, supervisor, native/thermal records and
all failure rows remain mandatory. Do not retry a failed output identity.

The same entry accepts `preparation`, `solve`, or `complete` for a separately
authorized component-only dispatch. Do not execute component modes again merely
because they are already present in the consolidated run. Preparation counts are
bounded 1..200 (default 100), warmups 1..5 (default 3), solve/complete repetitions 1..3
(default 3). Construction is outside timing; warmup is separated. First complete
invocations and later same-retained-seed invocations are reported separately.

Preparation uses actual A/B/C and selected continuity paths up to the solver
boundary, plus retained-solution full gains and progress clipping. Solver mode
retains the existing matched Physics V1/V2 G2G10 comparison and each formulation's
own cold/seed/successive-warm partitions. Complete mode runs actual preparation,
solver, admission and full TVLQR gains in one measured call with release-known
retained contexts. It restores each fixture/warm seed outside timing; no plant
is evolved. Required B capture costs are included; evidence-only conversion and
journaling are explicitly excluded and reported. Backend invocation clocks stop
before serialization on both return and raise paths. Tracker and actual/retained
clipping costs are separate runtime phases, not folded into solver duration.

`complete_latency_traces.json` holds ordered, context/source/hardware-bound joint
samples, including failures and first/same-seed partitions. They are genuine
computational calls, not an online racing latency population. They are marked
`replay_eligible=false` until an explicitly authorized deterministic replay binds
contexts, partitions and release chronology. Never sum independent component
quantiles, cycle samples, extrapolate, discard failures or fabricate tails.
The small complete-sample count cannot support p 95/p 99 claims.

Preserve `invocation.json`, supervisor/exit/log files, component journals,
complete invocation evidence and environment records. Review all failure counts
alongside success-conditional timing statistics. Available device identity,
temperature/throttling/governors/frequency and actual process/thread-pool counts
are sampled at mode boundaries, not continuous thermal maxima. An unidentified
ARM64 machine is not labeled as a Raspberry Pi measurement. These measurements
do not establish WCET, physical safety, real-time qualification or adoption.
