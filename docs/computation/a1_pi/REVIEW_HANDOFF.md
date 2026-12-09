# A1-Pi — WORK_COMPLETE_PENDING_ENGINEERING_REVIEW

Primary [authorization](PRIMARY_AUTHORIZATION.txt) is implemented on
`codex/lightweight-handoff-prediction`. Initial implementation is
`cd4961fad949dce072cdc73f3064105f8b388b5f`; the exact source used for the actual
minimal C smoke is `d5b0992597ce6b1444c7b86c298270a89119c1fd`. The final delivery
adds driver/reporting software checks, retained evidence/documents and a post-run
supervisor-disposition adapter. Controller/benchmark computation and C handoff
modules are unchanged from the smoke source. The delivery SHA is supplied separately.

Use [README](README.md) for the single Pi launcher and exact setup, configuration
semantics, comparator decision and measurement boundaries. Use
[WORK_RECORD](WORK_RECORD.json), [source manifest](source_manifest.json) and
[evidence manifest](evidence/manifest.json) for machine-readable identities.
All 467 scientific bindings and all eight original A1 executable files remain
unchanged. No operational default, frozen tag, previous evidence, SIM_READY_V2 or
hardware integration changed.

## Completed authorized work

- A uses the exact production legacy predictor. B is previous A1 Candidate C,
  selected for completion/continuity and overall behavior with all adoption
  failures explicit. New C uses actual solve-start state/input, then unique forward
  absolute-progress clipping and consistent suffix/gain retiming at eligibility.
- Actual controller preparation executes up to its solver boundary, without any
  optimizer or plant call. Required B captures stay inside timing. Optional
  operation profiles, nonpredictor/other overhead, warm-ups, cold setup, tail
  sample rules, gains and post-solve clipping costs remain distinct.
- Separate target solve mode uses actual backend clocks with matched geometric
  cases/settings, legacy/V2 formulations, raw outcomes and own-formulation
  successive warm seeds. Failed seeds explicitly censor dependent warm attempts.
- Fresh native SINGLE, actual thread readback, source/disk/workload guards,
  bounded resources and exclusive output identities surround the launcher.
- The nine-case short-segment comparison is prepared and disabled pending Primary
  acceptance. No old campaign or broader comparison was run. No Pi benchmark,
  hardware experiment or computational winner is claimed.

## Checks and retained failures

Initial focused selection: **62 passed, 1 deliberately deselected** (an existing
solver-driving tracker test). Seven new/affected checks passed, including four C
chronology cases: zero, injected, measured, and a skipped fixed deadline while
busy. Those use actual V2 straight-line physics with an exact solver-free feasible
trajectory fixture, not optimized scientific racing evidence. Three final
preparation checks passed. Startup evidence integration and solve-driver
serialization each have a final single-test pass. These selections overlap; do
not add their counts as distinct tests. Logs, tested hashes and native/preflight
records are retained under `checks/` and in the archive.

A final single-test pass checks the post-run evidence-path adapter. The reused
generic resource supervisor looks under a `worker/` subdirectory, while A1-Pi
writes smoke evidence under `evidence/`. Its generic `scientific_pass=False` and
unavailable-in-flight fields are preserved and explicitly scoped as resource-wrapper
metadata. The actual nested raw reconciliation/status and smoke result establish
the task disposition. The retained-data overlay reconciles this for the executed
run; future launcher exits include the same task-specific disposition. No smoke
rerun or scientific source change was needed.

Two host launcher checks reached the actual preparation boundary for A/B/C with
zero solver calls. The final one captures the full source manifest in its
invocation. This is host software readiness, not ARM64 execution or Pi timing.

The first minimal-smoke identity stopped during evidence-directory setup at
`cd4961f`, before any optimizer invocation or plant step. Its 8.607 s setup cost,
traceback, claim and supervisor remain. A focused directory-initialization fix and
test preceded a distinct actual execution identity. No scientific outcome was
retried. A later solve-driver software fixture initially omitted `config.dt`;
the fixture was corrected, its failure retained and only that check repeated.
The first reporting attempt stopped on the unresolved fixture result; its partial
exports and source/log also remain in `checks/reporting_attempt01/`.

## Actual minimal C smoke

One 0.65 s run, 5 Hz planner, 100 Hz TVLQR, unchanged V2 plant/NLP, 60 ms imposed
complete-preparation delay and zero tracker delay. Host computation does not
advance synthetic time. Four preparations include gated startup and one packet
still pending at termination. Two recurring handoffs were accepted at 0.26 s and
0.46 s; no rejection, fallback or planner/tracker miss occurred.

Progress alignment clipped 0.0599094 s and 0.0597997 s, retaining 0.740091 s and
0.740200 s. All six handoff errors and raw histories remain. Lateral handoff RMS
was 0.0008072 m, heading RMS 0.0017032 rad; zero progress error follows the
alignment definition and is not a prediction-accuracy result. Maximum applied
steering rate was 1 rad/s; minimum recorded center clearance 0.432982 m, minimum
reserve 0.545 s and maximum recorded tire utilization 0.167817. Three existing
saturation/rate-clamp observations remain. These short local observations do not
establish comparative performance, robustness, real-time behavior or physical
safety.

[Derived active suffixes](evidence/derived_active_suffixes.json) reconstruct the
exact original trim/translation from recorded mappings and reconcile every
handoff component. They are explicitly derived, not additional observations.
Original nominal packet timestamps remain untouched in the raw evidence. **Old
time-trimming accepted-packet readers must not blindly analyze C**: they need the
recorded original-time-to-active-suffix mapping. No historical reader was changed.

## Review targets and remaining boundaries

Inspect actual source and evidence rather than relying on this producer summary:
current-state/input chronology; progress uniqueness and absolute lap identity;
unchanged nominal dynamics; fractional-node interpolation and gain/control ZOH;
full-horizon gains before clipping; stale-state/remaining-horizon/continuity/model
and authority enforcement; warm seeds; cost boundaries; raw failed backend
serialization; prospective comparison gate and exact source/fixture binding.

The Pi modes have been source checked and host boundaries exercised. Actual Linux
ARM64/Pi execution, thermal variability and computational benefit remain unknown.
The current benchmarks measure components; a later measured-delay comparison
requires genuine complete per-release preparation/codriver traces, including
gains. The trace schema/parser is ready, but such traces are not fabricated from
component quantiles or supplied by this delivery.

Conservative cumulative accounting (including all new software/launcher/smoke
work in the shared pool) is **854.906/1200 s** shared and **1899.414/5700 s** total.
Aggregate upper bound **2,641,292,277/3,221,225,472 bytes** deliberately includes
all shared historical Git objects and a 32 MiB closeout/cache reserve. Free disk
at export was 10,456,440,832 bytes. The raw Pi-work root stayed below its 64 MiB
guard; no unrelated evidence was removed.

Scoped WORK checks and source/artifact reconciliation are complete. This is not
an independent Engineering Review PASS or formal Verification of A1-Pi. Stop for
Primary Engineering Review. No production adoption, broader execution, research
merge, actuator access or physical deployment follows automatically.
