# A1-EXT — WORK_COMPLETE_PENDING_REVIEW

No continuity variant met the prospective selection threshold. Retain **A/B/C** for the consolidated Pi benchmark; no heldout, retuning, duplicate D, Pi execution or adoption.

The twelve fixed 0.65 s segments completed their original gates: 84 genuine optimizer calls were admitted, 60 recurring handoffs accepted, and all raw histories reconciled. Each case retained its final pending packet; no post-termination handoff or truth was inferred. These short, deterministic development-machine comparisons do not establish operational suitability.

## Exact identities

- Numerical screen: `625009831a9abd1f4dbfdc19507eda7ee4802070`.
- Retained-analysis correction and prepared target launcher: `e26dbc3cc000d7047be27134b70d1dae78684e70`.
- Accepted predecessor: implementation `5211673cf2d1533bcef0c6ff1f3d56e7b14e2ea3`, Verification `ddba668076656de56d70a39b80121091a47697ab`.
- Frozen sources, protected tags, all 467 science bindings and all 8 original A1 bindings are unchanged. The historical 29-file Pi seal remains preserved:28 files unchanged and only the authorized recorder delta.
- Exact admitted CE5 cache SHA256: `c069ccf05e2c54a1f5b428f1430653d573ae4b8b7c7ea084776fa9051706fff8`. G2G10 uses its unchanged geometric advisory reference.

## Mechanism and conditions

The [audit](AUDIT.md) distinguishes existing input increments/previous-command anchoring and warm-start guesses from inter-trajectory cost. [MATH.md](MATH.md) specifies one shared objective wrapper: unchanged decisions/constraints plus localized soft state/input costs, wrapped heading, zero progress penalty, accepted Q/R scaling and E/F/G=(.1,0)/(0,.1)/(.1,.1). Both disabled return the exact C problem. Old targets are causal original-time samples; actual progress-clipped time and its mismatch to anticipated handoff are retained. No explicit forward prediction or future measured state is added.

The retained-context origins are ordinary straight (old release 24) and strongest retained braking (old release 36), selected from the existing A-only fixtures. All six configurations share each exact six-channel initial state, original gated startup, zero preceding command, vehicle/plant/reference and unchanged gates. This is a fresh segment, not a continuation of the historical applied-input history. Timing is fixed: planner 100 ms, TVLQR 10 ms, plant at most 5 ms, planner availability 60 ms, tracker application 5 ms. Actual host computation is measured separately.

## Local comparison

Jump values are RMS in the accepted objective normalization, pooled from all five recurring handoffs per case. Lateral tracking RMS is metres against the unchanged geometric reference. All 84 attempts, including startup and final pending solutions, enter solver/ready means.

| Context / variant | State jump | Input jump | Desired jump | Applied jump | Lateral RMS [m] | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|
| straight / A | 0.0164115 | 0.18006 | 0.178909 | 0.201983 | 0.00309386 | 12.57 |
| straight / B | 0.015539 | 0.180387 | 0.179114 | 0.202291 | 0.00307139 | 12.57 |
| straight / C | 0.0132758 | 0.150435 | 0.153274 | 0.153204 | 0.0032507 | 12.86 |
| straight / E | 0.0131756 | 0.150233 | 0.153047 | 0.152978 | 0.00325456 | 12.86 |
| straight / F | 0.0130822 | 0.14655 | 0.149335 | 0.149268 | 0.00325205 | 13 |
| straight / G | 0.0129823 | 0.14636 | 0.149121 | 0.149053 | 0.00325591 | 13 |
| braking / A | 0.60399 | 0.323681 | 0.389007 | 0.28605 | 0.0443608 | 12.14 |
| braking / B | 0.394831 | 0.191691 | 0.223403 | 0.295183 | 0.0444213 | 12.14 |
| braking / C | 0.466323 | 0.253028 | 0.20932 | 0.165156 | 0.0443668 | 11.71 |
| braking / E | 0.469912 | 0.256755 | 0.212186 | 0.17 | 0.044585 | 11.57 |
| braking / F | 0.466231 | 0.248227 | 0.203347 | 0.158515 | 0.044404 | 11.71 |
| braking / G | 0.469791 | 0.251773 | 0.206028 | 0.163108 | 0.0446188 | 11.57 |

The prospective rule required at least 20% pooled state- or input-jump improvement, with at most 10% degradation in every other specified metric and complete unchanged gates. Zero/missing handling was fixed before execution. All E/F/G quality comparisons passed; none met the benefit threshold:

| Variant | Pooled state improvement | Pooled input improvement | Selected |
|---|---:|---:|---|
| E | -0.7684% | -1.0557% | No |
| F | 0.0208% | 2.0757% | No |
| G | -0.7414% | 1.0689% | No |

No additional heldout was useful under that predefined conditional rule. The weights were not changed. This is a limited negative result for the one localized setting; it does not reject every continuity penalty or the full published ASAP-MPC methodology.

## Computation, constraints and command effects

Times below are descriptive **development-machine means in milliseconds**, with 7 attempts per row. Predictor includes B's required capture costs and assigns zero forward prediction to C/E/F/G. Common preparation covers preview, terminal/warm preparation and parameter update. Continuity binding is separate. Backend time excludes serialization; ready is one joint span, not a component-quantile sum. Actual clipping is later and is excluded from ready. Small in-memory binding diagnostics remain conservatively charged.

| Context / variant | Predictor | Common prep | Continuity prep | Solver | Gains | Ready | Clip |
|---|---:|---:|---:|---:|---:|---:|---:|
| straight / A | 6.993 | 6.583 | 0 | 39.45 | 6.759 | 64.23 | n/a |
| straight / B | 6.631 | 6.588 | 0 | 38.02 | 6.458 | 62.05 | n/a |
| straight / C | 0 | 6.803 | 0 | 39.42 | 6.568 | 57.38 | 0.4183 |
| straight / E | 0 | 6.71 | 0.0737 | 39.55 | 6.45 | 57.28 | 0.4237 |
| straight / F | 0 | 6.721 | 0.07064 | 39.84 | 6.463 | 57.65 | 0.4127 |
| straight / G | 0 | 6.739 | 0.07061 | 40.23 | 6.548 | 58.15 | 0.4065 |
| braking / A | 7.502 | 7.184 | 0 | 37.83 | 6.555 | 63.52 | n/a |
| braking / B | 7.005 | 7.195 | 0 | 37.9 | 6.577 | 63.17 | n/a |
| braking / C | 0 | 7.339 | 0 | 36.42 | 6.485 | 54.77 | 0.416 |
| braking / E | 0 | 7.289 | 0.07262 | 36.41 | 6.504 | 54.86 | 0.4304 |
| braking / F | 0 | 7.336 | 0.07268 | 36.43 | 6.564 | 54.99 | 0.4156 |
| braking / G | 0 | 7.347 | 0.07305 | 36.37 | 6.493 | 54.86 | 0.4215 |

The fixed 60 ms logical delay is an experimental condition, not a claim that every host invocation finished in 60 ms. No p 95/p 99 claim is made from these small populations. Nested component spans are not additive. [RECORDER_CORRECTION.md](RECORDER_CORRECTION.md) distinguishes exclusive backend clocks from the preserved instrumented adapter/event solve-time fields.

All cases had five accepted recurring renewals, positive reserve, no fallback, rejection, planner miss, codriver miss or boundary violation. Minimum observed reserve across cases was 0.644187 s. Maximum utilization across cases was 0.888107. Maximum optimizer slack was 9.09153e-11 m. No acceptance limit was changed.

| Braking variant | Saturation or rate-clamp samples |
|---|---:|
| A | 36 |
| B | 34 |
| C | 39 |
| E | 39 |
| F | 40 |
| G | 39 |

Straight-context clamp count was zero for every variant. The sample count combines requested saturation/rate limiting; the native requested and applied commands remain retained. Nominal-input continuity is not corrected-command continuity. Handoff diagnostics separate nominal feedforward, changed state-reference error, and changed gain using the same physical state. Their residual was at most 4.77e-17. Actual first new-plan application jumps use native chronology and are recorded separately.

[retained_audit.json](retained_audit.json) includes all six individual nominal-state jump RMS values, both nominal/input/feedback/gain/desired/applied channels, all six tracking-error RMS channels, physical coverage and timing populations. The raw mapping retains the original new-packet nominal time, fractional node, absolute progress/lap identity, aligned suffix and old-plan timewarp; no historical time-only packet reinterpretation is used. Each segment covers only 0.65 s.

## Checks, failures and evidence

Focused checks: **54 passed** at the initial source snapshot; after the retained-analysis/target-gate correction, **22 passed,34 deselected**. The unchanged 34 A1-Pi passes are applicable and were reused. Initial development checks had 4 failures/10 passes (wrong evaluator interface and array assertion shape); corrected before the pinned numerical screen, with the original log retained.

The first retained-data analysis reached its 45 s guard (actual 44.0155 s, SIGTERM). It produced no final analysis. The correction loads the same immutable reference once instead of reconstructing it for every population. Recovery completed in 8.4124 s, reading only the retained histories. No optimizer call, plant evolution, weight change or segment rerun was used for recovery. Both analysis dispositions and source seals are preserved.

The WORK consistency audit checked every retained raw optimizer request/output, original float64 bits, restoration limited to first progress, admitted initial-state/previous-input parameters, feasibility bounds, full admission/domain records, all journals/reconciliation, common initial states and handoff decomposition. It found raw constraint violation at most 9.56817e-08 and zero raw variable-bound violation. It is not an independent Engineering Review or formal Verification.

The [evidence manifest](evidence/manifest.json) binds every archived raw/test/timeout/analysis/source-seal file. Archive SHA256: `29d08b23c811c022a864cb3e51b7bf33a26c9de492c71aa4a2a45bb5c06f638c`. No historical evidence was replaced. See [RESOURCE_LEDGER.md](RESOURCE_LEDGER.md) for inherited and EXT accounting.

## Prepared Pi delivery and stopping status

[pi_manifest.json](pi_manifest.json) selects only A/B/C and retains the matched V1/V2 formulation benchmark. [PI_EXECUTION.md](PI_EXECUTION.md) gives the single launcher, locked setup, preparation/solve/complete modes, prospective bounds and exact future authorization fields. Complete traces are genuine joint compute-only retained-context calls when executed; they cannot yet be claimed as online racing latency distributions or directly replayed without an approved context/partition policy. No Pi timings exist from this assignment.

Full [ASAP-MPC](https://arxiv.org/html/2402.06263v2) remains future research. Existing nominal-only B is not relabeled into a duplicate D; current Pi B remains the error-corrected comparator. No published-method implementation, alternative solver, command blending, feedback reserve or operational frequency change was added.

**Stop after WORK.** Independent Engineering Review and subsequent formal Verification/Primary acceptance remain required. Broad regression, hardware, Pi execution and operational adoption remain unperformed.
