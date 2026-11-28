# Workbench planner-frequency sandbox

Status: **WORK_COMPLETE_PENDING_REVIEW**. Software experimentation only; no frequency is adopted or scientifically qualified.

The starting source is `cbd2ae11a2f19cc0a26d0a8c613ae959c0f7b79f` on `codex/workbench-v2-ui`.
This isolated checkout uses `codex/workbench-frequency-study`. The accepted checkout, historical
runs/access policy, frozen science `48adbdf64d492592d15e23c917aca71fa58aa8a5` and SIM-READY-V1
remain separate and unchanged. [Primary scope](PRIMARY_WORK.md) overrides the attached proposal's
pending Pi-investigation dependency for this bounded interface implementation.

## Launch and experiment

Double-click `Launch_APEX_Frequency_Study.command` in this checkout. It reuses the installed
Workbench environment and opens **http://127.0.0.1:8504**. Keep Terminal open; Control-C stops
its owned server. The accepted V2 launcher in the original checkout still uses port 8503.

1. **Configure:** select 10, 5, 4 or 3 Hz and a computational latency profile. Existing eight cost
   multipliers, fixed disturbance and finite 5/10/20 s or Full Lap modes remain available.
2. **Run:** check the frequency/profile and limits, then explicitly press Run experiment.
   This sandbox records experimental WORK authority, not an independent review or accepted release.
3. **Replay / Analyze:** reopen the captured run. Solver & events shows native release/completion/
   handoff times, nominal Hz, actual preparation Hz, accepted trajectory Hz and busy/urgent events.
4. **Compare:** select two completed runs. Matching conditions with exactly one frequency, latency
   or weight treatment form an unqualified controlled comparison candidate. Multiple treatments,
   mismatched sources/coverage, failures or recovery remain illustrative.

Results and versioned drafts live in `results/apex_workbench_frequency_study/`, never in the
accepted V2 run directory. No automatic run, retry, sweep or background campaign is enabled.
The shared execution lease is the original accepted Workbench's lease, preventing concurrent
accepted/experimental scientific workers. Original per-worker limits, host gates, source isolation,
cancellation and artifact publication/validation are reused. Full Lap still checks RAM and disk
once per launch, each >1,610,612,736 bytes; host sufficiency is not guaranteed.

The local source-bound WORK record is prepared as part of delivery. Editing producers invalidates
execution; it requires a new explicit source-bound assignment/reviewable record. Do not copy the
accepted access policy into this sandbox or manually reset historical counters.

## Latency profiles

**A — Controlled Workbench:** retains the original 35/55/45/25 ms recurring preparation availability
pattern and 5 ms codriver availability. Startup preparation remains before simulated launch.
Actual host solve/preparation durations are retained separately; simulated availability never implies
that this Mac or a Pi met a computational deadline.

**B — Pi5 representative:** three source-bound observation windows are preloaded from the user's
retained Pi5 capture: straight (8 recurring timings), high curvature (7) and curvature transition (8).
Select the observation window. **Repeat observed sequence for this finite experiment** explicitly
extends that short sequence cyclically into the original finite 8,001-entry timing budget. This is a
synthetic reuse of measured observations, not a measured full-lap delay distribution. Uncheck it for
strict finite replay; exhaustion is then a genuine retained failure. Details: [Pi input audit](PI_INPUTS.md).

All 66 recorded vendored source hashes match frozen science; the retained producer worker hash
matches the inspected `prepare_wall_s` wrapper. No Pi performance investigation or new measurement
was executed here. IPOPT-only times and summary statistics are not accepted as complete preparation.

A package uses these exact fields:

| Field | Meaning |
|---|---|
| `schema` | `apex-pi5-preparation-replay/1` for numeric arrays; `apex-pi5-preparation-replay/2` for original plan rows |
| `capture_id`, `source_name` | Capture identity and original filename |
| `hardware` | `Raspberry Pi 5` (declared capture attribution) |
| `measurement`, `units` | `complete_preparation_wall`, `s` |
| `source_json_utf8`, `source_sha256` | Exact original UTF-8 JSON and its byte hash |
| `values_pointer` | RFC 6901 pointer to the original ordered array; empty string selects the JSON root |
| `skip_startup_entries` | Explicit leading startup entries excluded; first remaining sample is recurring launch 1 |

Version 2 additionally retains `duration_field=prepare_wall_s`, an explicit boolean `repeat_observed`
and source/configuration/producer `provenance`. Startup flags and contiguous plan IDs enforce original
row order; no recurring row is silently dropped.

Use `python -m tools.apex_workbench.frequency.latency --help` to package an original trace without
editing it. Upload the resulting package on Configure. Package/source size is bounded at 256 KiB.
There is no averaging, sorting or missing-value padding. Cyclic extension is explicitly selected
and captured, and never presented as new measurements. A recurring preparation
consumes one sample, including urgent launches; a busy missed release consumes none. Replay exhaustion
retains the canonical `diagnostic_trace_exhausted` failure. Codriver availability remains controlled
5 ms, so this is planner-delay replay, not a complete Pi platform replay.

Byte/source binding preserves the provided artifact; it does not authenticate hardware, thermal,
load or capture provenance. The supplied host log records Pi5 hardware; its bytes and configurations are
hash-retained by the input audit. Launch-order correlation is preserved within each observed cycle,
not across synthetic cycle boundaries, wall-clock phase or a new frequency's measured delay
distribution. Replaying a trace at another release rate does not establish
latency independence from load, release frequency, delay estimation or controller state.

## Fixed science and clocks

Only `AsyncConfig.planner_dt = 1 / frequency_hz` and the selected DiagnosticTiming replay are composed.
NMPC prediction dt remains 0.1 s, N=8/0.8 s; vehicle/tire, RK4/substeps, objective/constraints, solver,
warm start, delay estimation, packet authority and 100 Hz TVLQR are unchanged. Urgent planning remains
enabled; actual preparations can exceed nominal release Hz.

The canonical event scheduler includes exact floating `k * (1 / frequency_hz)` release boundaries in its
next-event minimum. At 3 Hz, 1/3 and 2/3 s are separate events between 10 ms tracker ticks. Plant steps
remain at most 5 ms, with shorter steps at those boundaries. No frequency is rounded and telemetry
is not interpolated. Existing metrics are native-sample-weighted; off-grid events add samples, so they
are not a common time-grid or continuous-time RMS. Report nominal Hz separately from recurring launch
count / observed simulated duration and accepted handoff count / duration. Startup is excluded and
urgent launches/misses are shown separately.

## Deferred scientific study

No genuine NMPC experiment or Pi investigation is executed by this implementation task. Controlled
optimizer-free scheduler checks establish software chronology, not racing viability. The separate
Pi performance interpretation and matched screening results are still needed before recommending a frequency, Path A/B or hardware plan.
Use the existing accepted baseline constraints and report raw failures/partial coverage. Do not invent
new feasibility/stability thresholds. Repeated laps, robustness grids, return maps/Floquet work,
consequential controller changes and promotion into Performance/SIM-READY require separately reviewed
contracts and the established WORK → Engineering Review → Verification gates.
