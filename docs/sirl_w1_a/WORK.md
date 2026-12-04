# SIRL-W1-A — amended continuation, stopped at health gate

**WORK_COMPLETE_PENDING_REVIEW. The amended implementation and bounded execution are complete;
learning viability remains UNTESTED because the unchanged health gate prevented signed probes.**

Reviewed W1 delivery: `900290cc76f7aa5985b990cf07b832804bc56da3`.
Exact W1-A numerical producer: `11b1c676eeb1ea581c3277e2a127e9cdc35c203a`.
Accepted controller: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
Branch: `codex/sirl-w1`. The final documentation/evidence delivery SHA follows after push.

## Amendment and checks

The [prospective protocol](PROTOCOL.md) replaces the mismatch-RMS-increase requirement only for
the new W1-A execution record. It fixes plant front stiffness at 38.25 N/rad, nominal at 45 N/rad,
retains gamma-1 and the reviewed controller, and leaves the learning law, basis, gain,
regularization, velocity interpolant, candidate admission and independent health checks unchanged.
No additional mismatch search occurred. The original stopped W1 campaign/protocol and all indexed
evidence bytes were verified unchanged before and after execution. Its archive is not resealed.

Focused amendment tests: **14 passed, 0 failed, 0 skipped, 0.58 s**, with optimizer construction
denied. They cover the prospective gate, unchanged independent rejection requirements, signed
response resolution/health, fixed-discrepancy restriction, shared-budget preservation, orchestration
reuse and dependency drift. The reviewed 85-pass prerequisites are inherited for byte-identical
mathematical, worker, reconstruction, alignment, metrics and source-isolation leaves; counts are
separate. Ruff lint/format and whitespace checks pass. No broad or independent Verification.

## Actual execution and stop

The retained 15% baseline was reused after source/composition/dependency/target/basis checks.
Exactly one new 18 s baseline repeat ran, reset at s=8 m, scored over 18–31 m, with sufficient
recorded approach/exit. No other new numerical trial was dispatched.

| Observation | Retained 15% baseline | W1-A repeat |
|---|---:|---:|
| Target-relative spatial RMS | 15.922194773 mm | 15.922194773 mm |
| Peak target-relative error | 44.570220908 mm | 44.570220908 mm |
| Host codriver path exceedances | 0 | 1 |
| Modeled planner/codriver misses | 0 / 0 | 0 / 0 |
| Eligibility | PASS | FAIL — host codriver deadline |

The aligned spatial arrays, native states and actually applied input history are bit-identical.
Observed baseline scatter is **0 m RMS** under this controlled timing protocol. This descriptive
repeatability does not make the pair health-eligible for progression. Basis-fit residual remains
0.336979 mm RMS. The new trial completed 180 genuine successful preparations, 3600 native states,
1800 actual applications and3600 physics segments, with no solver failure, fallback, boundary
violation, handoff/chronology defect or modeled execution miss. Maximum corridor slack is
9.092e-11 m; minimum center clearance 0.327645 m; applied rate peak 1 rad/s. Native SINGLE and
one observed thread were retained.

At native t=13.3 s, the recorded **host codriver path wall duration was 19.929 ms**, exceeding
the unchanged 10 ms gate. Its process CPU duration was 2.347 ms; the tracker kernel accounted
for 0.208 ms and command validation for 19.660 ms wall. These are retained observations, not a
proven root-cause diagnosis. The event is outside the scored 18–31 m section but inside the
observed trial; the existing health rule applies to the whole trial and was not narrowed.

Modeled command-application latency remained 5 ms, with actual modeled application at 13.305 s;
there was no modeled codriver/actuator deadline miss. Host-path timing and modeled misses are
distinct. The reviewed eligibility rule nevertheless requires stopping on this host exceedance.
No retry was performed to seek a favorable timing sample and no threshold was changed.

Consequently: **signed probes NOT_RUN; nonzero proposed/admitted references NOT_RUN;
full-lap comparisons NOT_RUN; learning iterations0**. All 310 weights remain zero and the original
target/reference is retained. No full-lap or global-convergence inference is made.

## Resources and evidence

The new trial consumed 48.998109 s supervisor wall; solve-loop wall/CPU were 32.695247/32.264698 s
and throughput 0.550539 simulated s per solve-loop wall s. Worker peak RSS was204,488,704 bytes.
The shared ledger preserves 191.045906 s from W1, giving **240.044015 s total of 7200 s**, across
five total numerical attempts. Limits were not reset or increased; resources did not cause the stop.

Same-agent retained-data reconciliation passed with optimization and physical stepping denied.
It checks source identity, original-evidence hashes, shared-budget prefix, exact trajectory/input
repeatability and the single flagged event. This is not independent scientific Verification.

[Machine results](results_summary.json) and [evidence index](evidence.json) accompany a compact
archive containing the new complete native recording, requests/composition, health/resource
records, amendment/test records, reused baseline comparison arrays/metadata, explicit empty
learning lineage and plots. The original native baseline remains available in the unchanged W1
archive at reviewed `900290c`. Local artifacts are under `results/sirl_w1_a/`.

**Recommendation:** defer Workbench integration. Engineering Review must disposition this
unchanged health-gate stop before further numerical continuation. The SIRL learning question
remains unanswered; no successful or failed learning-direction claim is supported.
