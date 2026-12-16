# Evidence and resource reconciliation

## Historical scopes

Keep the original 3,000 s ledger immutable. Each row carries the previous
subtotal forward once. All numbers in seconds. Failure charges remain included.

| Source | Cumulative |
|---|---:|
| [Architecture closure](../architecture_closure/VERIFICATION.md), including reserve watchdog | 1609.937264 |
| [Symbolic follow-up](../architecture_closure/asap_followup/VERIFICATION.md) | 1720.096523 |
| [Time-aware study](../architecture_closure/asap_followup/steering_time/REPORT.md) | 1879.435058 |
| [Pre-Pi 1](../architecture_closure/prepi_assignment1/EVIDENCE.json), +112.008536 and 60 allowance | 2051.443593 |
| [Pre-Pi 2](../architecture_closure/prepi_assignment2/VERIFICATION.json), no campaign dispatch | 2051.443593 |
| [ASAP-S](../architecture_closure/asap_s/VERIFICATION.md), including two load stops | 2137.327892 |
| [Tracking recovery](../architecture_closure/tracking_recovery/ledger.json), seven workers | 2405.702313 |
| [Stress](../architecture_closure/preview_stress/manifest.json), including two partials | 2517.924219 |

Separate historical installation-only charge 1286.656127 s for ASAP-R stays
outside this ledger. Earlier qualification stages embedded in closure are not
additional debits. No Pi campaign time is attributed here.

[Pi v2 package branch](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/4e93c366789fa8d527ba93145550f5c737caefd5/docs/computation/pi_v2)
postdates this base. Its local_checks.tar.gz transfer.log records 62.408767 s
for the extracted profile and replay pair together. Do not sum their internal
timers again. The separate focused.log records 62.55 s for 81 software tests
(the local verified-suite.log is a copy). The host refusal and synthetic
workflow stand-ins add no controller trials. The original development profile,
0.85 s lap probes, .78 s live probes and parity checks lack an enclosing
worker-wall receipt. Local apex-piv2/results has smoke.py dated Dec 15
23:31:20, profile outputs through 23:31:52, lap through 23:32:49,
live through 23:33:27 and parity through 23:35:15. Reserve 240 s for this
235 s span with rounding and idle gaps included. This is a bookkeeping
estimate, not an instrumented bound or evidence of no unlogged work.

For visibility, carrying both timed additions and that provision against
the old ceiling gives 2882.883 s (117.117 s arithmetic difference).
Do not infer precisely available time, spend that difference, backdate the
checks or debit them to CR-NIQ. No old ledger was edited.

## Evidence reuse

The [earlier A-JIT](../architecture_closure/REPORT.md) at constant 150 ms
and Preview at cycling delay cannot isolate architecture. Their nominal and
23.118 m disturbed laps are descriptive. Each own disturbance had its own
control. The 1.380 vs .800 s recovery observations concern a different phase
from E and D. The rejected original ASAP, S1/S2 and altered-weight variants
diagnose reversal mechanisms only. The 210 ms late Preview stress at 4.247 s
is a correctly rejected, censored racing failure with .667 s left. It is
outside the admissible irregular schedule, with no paired A failure inferred.

The accepted [Preview lap](../architecture_closure/tracking_recovery/REPORT.md)
and [early and irregular screens](../architecture_closure/preview_stress/REPORT.md)
are matched here by initial state, V2 plant, G2G10, nominal authority, logical
delay sequence by ordinal and tracker/application clocks. Their raw histories,
summaries, configurations, journals and reconciliation records are bound by original
member hashes. E and D have the same pre-event state within each method.
N, E and I require only the missing A member. The remaining five pairs
use new closed loops. No archived states drive a new controller.

## New CR-NIQ allocation

[Archive](workers.tar.gz) · [222 member hashes](manifest.json). Thirteen
supervised fresh controller trials charged 362.295728291 s of 600.
No smoke controller trials, retries or partial workers. Minimum monitored
disk free 37,699,956,736 bytes. Native SINGLE, memory and compiler checks
were active. Protocol b3fcb8da8b348001e99733b53f385a11b4b75c09 preceded
trial revision 16b5eb5aaa33cbb39850b1b8d4c9cf469879ab49. Original Darwin
manifest 01e59bc3750bed46838610e8063618404de5b5094ccbcf109b8b014fb42a8c0a
and the 88/123/386 graph were verified by the existing load-only path.

For offline reconstruction in a fresh checkout, extract workers.tar.gz to
results/cr_niq. Extract lap from tracking_recovery/screens_and_laps.tar.gz
as results/retained/NP, and stress_complete/early and stress_complete/irregular
from preview_stress/screens.tar.gz as results/retained/EP and results/retained/IP.
Include each retained summary.json with its original passed field.
Use the locked Python environment with PYTHONPATH=.:scripts:src. Run modules
experiments.cr_niq.report NEFBIDMH, experiments.cr_niq.audit,
experiments.cr_niq.local and experiments.cr_niq.plots via python -m.
Do not dispatch run.py. The matrix records canonical state vectors, planning
triples in lateral, heading, longitudinal order, and recovery triples in lateral,
heading, yaw-rate order. Differences are Preview minus A. Positive signed
comparison margin is favorable. Transfer gain in M affects executed steering
only. Raw delta records the latch, raw tire samples use that latch and the
matrix recomputes actual use with the 0.95 gain. Slew uses elapsed latch time.
Common energy uses scales [.5,.5,1,.1,.75,.1] in canonical SI order.

## Independent Engineering Review and focused Verification

**VERIFIED_AWAITING_ACCEPTANCE** on ecde84cfaa763648e308ebe429c236396e75c0b8.
WORK 2be768cd209e428f4c9f08dd6be8cdae30a6f2dc was pushed and confirmed
on GitHub. Independent read-only Engineering Review supported the scientific
disposition and identified a retained summary schema mismatch in the offline
instructions. The corrected reader uses passed for historical results and
complete for new results, binds historical summary hashes, cross-checks
termination and checks sample cadence, impulses and handoff headroom.
Independent re-review passed on ecde84c. No controller or trial changed.

- [WORK](work-tests.log) ran python -m pytest -q on test_cr_niq,
  test_a1_closure_asap, test_a1_closure_asap_s, test_a1_closure_steering_time,
  test_preview_stress and test_tracking_recovery under tests/unit. All 34 passed
  on the contents committed as 16b5eb5. The 24 tests from the three unchanged
  a1_closure files carry forward with identical dependencies, interpreter
  and assertions. No new controller model, native build or target qualification.
- [Verification](verification.log) used a fresh Git export of ecde84c and
  fresh archive extractions. All 10 tests in test_cr_niq, test_preview_stress
  and test_tracking_recovery passed. All 467 frozen file hashes, both tag
  objects, the worker archive SHA and 222 member hashes matched. Ruff and
  Git whitespace checks passed. No campaign repeats or full unrelated regression.
- The matrix, checks, local JSON and both PNGs regenerated byte for byte.
  Checkpoint deltas and completion records reconciled. Readback checked
  1,046 original requests and admissions including raw and restored constraint
  checks, and 17,826 latches including Preview reconstruction against committed
  packets. Maximum recorded slack was below 9.1e-11 m. No fallback, rejection
  or tracker miss occurred. A busy skips remain recorded. These are finite
  software and synthetic evidence checks. Acceptance remains with Primary.

The 362.296 supervised worker seconds count all new controller trials.
For a broader cost cross-check, WORK tests reported 28.04 s. Separate elapsed
times for core readback, complete readback, plots, packaging, audit and
local comparison were 26.86, 41.16, 16.28, 3.03, 13.14 and 1.69 s.
Verification tests and the four offline modules took 63.88 s together.
Including those ancillary readings once gives about 556.38 s. No claim is
made that this sum measures uninstrumented editing or interactive inspection.
