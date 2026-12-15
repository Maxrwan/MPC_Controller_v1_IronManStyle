# Pi results readback and architecture decision

Use comparative package delivery `02e032d78bd918bbd406cc3ce72308a81a2bb85a`,
runner `7a42a93b77c607cc3c2d0c38bfd6c677e313d3d8`, and campaign
`apex-pi5-compare-20261215-r01`. The frozen plan binds one 12 s window per
method per condition, shared graph for A-JIT and reserve graph for time-aware ASAP-R-JIT.
The plan SHA-256 is `ba1f663cf1fd167790f16db5861456eac6970296dc43fa7b65fc3ad02aae3d30`.
The shipped archive is `e11a0cc53152d590b470ff716fac43dfabed89475b84d7f442671c1d62b65ebb`.
The historical A-JIT-only executable and archive have their own authorization and results scope.
Current evidence covers packaging and local eligibility. The tracked authorization request has no
confirmed departmental signatures or execution authority. [Frozen target plan](../computation/architecture_closure/prepi_assignment2/TARGET_PLAN.json) ·
[Package Verification](../computation/architecture_closure/prepi_assignment2/VERIFICATION.json) ·
[Primary request](../computation/architecture_closure/prepi_assignment2/AUTHORIZATION_REQUEST.json)

## Intake and independent readback

1. **Authenticate and index.** Preserve the returned archive and `archived.json`.
   Verify the archive SHA-256 and each `result_files.json` member size/hash; check duplicates,
   missing/foreign files and safe paths before reading. Bind `campaign.json` to the campaign,
   plan, source, runtime and separate grant digest. Obtain the approved grant and signatures
   to verify the digest and conditions. Index setup, each method's build and both load/parity
   workers, and each replay leaf, with original `claim.json`, process receipts, logs, hardware
   samples, exceptions and any preserved partials. A runnable package or success exit alone
   provides no target acceptance evidence for the other graph.
2. **Validate the environment and conditions.** From the preflight, campaign and worker evidence,
   confirm Raspberry Pi 5, native Linux ARM64, pinned Python 3.12.14 and dependency versions,
   actual supported single numerical thread, compiler/toolchain and source/trace identities.
   Check the one-use temporary grant, resource exclusion, initial 8 GiB free storage, sustained
   ≥1 GiB available RAM and free disk, ≤1 GiB campaign workspace, and stop/monitoring evidence
   at the 5 s observation cadence. Interpret temperature ≥80 °C, present/new undervoltage and
   sustained ≥15 s throttling using the original guard's sampled flags. Disclose gaps and
   preexisting historical flags. Check recorded frequencies, CPU/memory/load and condition changes
   rather than inferring them from an idle label. Idle excludes conflicting workloads per the
   launcher. Departmental must match each approved process name/argument signature and stable
   PID/start identity across its windows. Record co-load evidence and qualify claims to this
   observed workload. A campaign-wide invalidity or stop affects only the phases it invalidates
   and leaves other independently valid evidence available. [Preflight and workload code](../../experiments/a1_closure/prepi_target.py) ·
   [Hardware guard](../../experiments/a1_closure/prepi_guard.py)
3. **Decide native installation and fresh loads per graph.** Require the one scoped build,
   successful compile, link and serialization, matching normalized generated C fingerprints,
   `-O2` for shared and `-O1` for reserve with `-fno-fast-math -ffp-contract=off`, and
   linked-artifact seal matching manifest/ABI, dependencies, graph/options, inputs/outputs
   and native hashes. Keep build worker/compile watchdog outcomes separate (5,520/5,400 s).
   Both fresh load workers (120 s cap each) must show the linked library and compiler-blocked
   load and applicable parity receipts. Confirm shared graph oracle/request checks and reserve
   startup/exact/fractional row parity under the full and limited repeat selections, including
   admission and gains. Preserve compilation time, load and first backend time in separate columns.
   A failed build prevents load; a failed load prevents replay eligibility for that graph. A
   temporary qualified build is evidence by receipt after archive cleanup, not a production install.
   [Install and seal](../../experiments/a1_closure/prepi_build.py) ·
   [Persistent loader](../../experiments/a1_closure/persistent.py) ·
   [Reserve parity](../../experiments/a1_closure/prepi_parity.py)
4. **Reconcile every replay leaf.** Use `replay.json`, worker `result.json`, `failure.json`
   if present, `timing_checkpoint.jsonl`, workloads and resource receipts. Establish observed
   span and progress, startup, recurring releases, visible replies, admitted results, commits,
   activations, tracker events and applications. Verify monotonic ordering and plan ID joins;
   no causally unavailable state or future timing enters a release. Each window uses its own
   source-bound 1,200-observation trace from the same synthetic starting condition. Confirm a
   completed window reaches beyond both previous failure sites (~23.10 and 25.09 m). Reconcile the
   full observer record rather than assuming startup or a committed packet became active. Physical
   domains are evaluated against retained observations and proposals. The replay does not propagate
   physical state from the new commands. [Replay code](../../experiments/a1_closure/target_replay.py)

## Metrics and censoring

Build one row per method/condition. Include observed duration/progress, environment validity,
build/two load outcomes, startup, counts of releases/visible/committed/activated, processing
times, governing deadline and reserves, tracker/application gaps, first failed gate, pending
counts and censor reason. For completions, report sample count, median, p95, p99 and maximum
with a stated quantile method. Keep startup and cold load separate. Use the same replay-relative
monotonic clock for `t_visible−t_release`, `t_commit−t_release` and
`t_activation−t_nominal_start`. Use solver, prediction, raw/restored admission, gain, IPC/visibility
and stitch stages for diagnosis while preserving their actual timing populations. Include
`t_application−t_due`, sample-to-application age and reserve at activation, tracker/applications
and termination where the evidence permits. Tracker and application misses are separate from
planner deadlines. `missed_tracker` can encode a range; reconcile actual tick slots and use the
full event record where available. No commit latency is imputed from a solver duration.

- **A-JIT.** Use fixed 0.200 s slots and separate urgent or concurrent skip evidence. The
  `missed_periodic_release_slots` producer field counts recorded occupied observations, and can
  omit additional skipped fixed indices across an overrun. Read against the known wall schedule
  and recorded release/skip history, and mark any unrecoverable classification unresolved.
  Negative nominal-start slack indicates late readiness relative to the forecast start. As in
  the runner, independently check trimmed activation, continuity, ≥0.050 s candidate horizon
  and retained active coverage. A negative slack observation alone does not apply ASAP's
  strict stitch rule. Count expired or rejected authority and any no-tracking interval separately.
- **ASAP-R-JIT.** Rebuild the lead from the median of up to five prior successful commit
  durations, with first 0.150 s estimate, 0.300 s estimator cap and +0.040 s lead margin.
  Check observed commit against immutable `t_stitch` and its recorded slack, and check the
  deadline-stop IDs even when the worker never returns a solver result. Confirm preceding
  nominal knot/row-bound provenance, future authority only at the stitch/servicing instant,
  valid six-channel handoff and ≥0.050 s candidate reserve, positive active reserve and no
  publication after a missed stitch. Completion-driven inter-release spacing and frequency
  describe this runtime independently of A-JIT fixed slots. [Causal wall-clock scheduler](../../experiments/a1_closure/prepi_timing.py)
- **Incomplete or censored.** A valid 12 s window can end with right-censored in-flight work
  or committed/unactivated packets. Record a lower time bound for in-flight jobs if a release timestamp is actually retained,
  distinguish it from a genuinely missed deadline, and never add an assumed completion or an
  extra application at the window edge. A guard, worker fault or violated scientific gate is
  an observed stop with censored subsequent work; omitted later phases are undispatched.
  Reconcile checkpoints with full records by plan ID when both exist. Use checkpoints as a
  confirmed prefix if final replay is missing. Separate integrity-invalid, incomplete and
  complete windows, and disclose unlogged observations. Report rates with explicit denominators
  and exposure; temporary startup, blocked load and undispatched windows do not enter recurring
  timing quantiles.
- **Comparison.** Compare idle to departmental within method first, keeping traffic, clocks
  and observed coverage visible. Cross-method summaries may compare exposure and common progress
  descriptively. The two traces and release populations differ. A single window per cell cannot
  establish repeatability, a statistical tail bound or WCET. Report deadline/authority outcomes
  even if throughput looks favorable.

## Candidate disposition and Primary decisions

Report each architecture as target-environment invalid or incomplete, blocked at native
install/load, replay completed with observed timing/authority qualification concerns, or
eligible for timing-informed closed-loop review. Preserve the actual package disposition in
parallel. For review eligibility require valid native build and both loads, valid complete
replays under both approved conditions, no failed hard authority/physical-domain gate, measured
reserve and usable causal timing from both conditions. Escalate observed fixed-slot, tracker
or application misses for explicit disposition against the reviewed candidate and timing budget.
A single surviving architecture remains a candidate pending the same review. If campaign
coverage cannot support a disposition, Primary decides whether a new authorization is warranted.

Before selection, bind the wall-clock observations, gaps and method-specific scheduling to
a prospective candidate-level closed-loop protocol. Use causal finite timing traces and explicit
repeat/censoring policy. Distinguish replayed target observations from deterministic injection and
stress beyond measured coverage. Confirm plant motion during preparation, staleness and skipped
deadlines, and evaluate nominal and disturbance margins with exact acknowledged application.
Reuse qualified integrated equivalents where provenance permits. A local time advantage or a
completed Pi replay alone cannot select an architecture or qualify live ROS, Embedded, long-run
hardware timing or physical driving. Primary owns target grant and workloads, timing-informed
execution and acceptance criteria, architecture and operating profile selection, consolidation
authorization, SIRL enablement, SID/physical commissioning and final Milestone 1 acceptance.
[Consolidation plan](../computation/architecture_closure/CONSOLIDATION.md) ·
[Integrated verification matrix](SYNTHETIC_VERIFICATION.md)
