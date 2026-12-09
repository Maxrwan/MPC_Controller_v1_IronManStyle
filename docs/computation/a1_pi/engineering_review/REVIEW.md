# Independent Engineering Review — PASS

Reviewed candidate: `5211673cf2d1533bcef0c6ff1f3d56e7b14e2ea3`, branch
`codex/lightweight-handoff-prediction`, expected GitHub origin. The initial checkout
was clean. **No consequential blocker was found for this bounded experimental
implementation and benchmark preparation.** This is an independent Engineering
Review disposition, not formal Verification, Primary acceptance, predictor
adoption, Pi execution permission, or comparative/operational qualification.

The reviewer did not implement this candidate. Source remained read-only. Review
outputs are confined to this directory; no commit, scientific rerun, forecast
campaign, Pi work, nine-case comparison, or hardware action was performed.
Focused software checks did exercise actual preparation and predictor functions
with the numerical optimizer and plant calls forbidden.

## Solve-start authority and input chronology

PASS. `handoff.py:174-177` checks the supplied state against the timestamped
authoritative source and invokes the unchanged planner at zero prediction
duration. `CurrentState.predict` (`handoff.py:162-165`) returns owned copies of
that state and `tracker.previous`; no forward state propagation or pending-input
preview occurs. `AsyncRunner.release` first sets `tracker.previous` to the
actually applied command (`src/apex/simulation/asynchronous.py:364-397`). The
unchanged solve, optimizer admission, nominal packet construction and full
TVLQR gain construction remain in `trajectory/planner.py:53-90`.

All four retained backend requests start from their recorded solve-start state.
The three recurring requests use the correct preceding applied command. A new
zero-delay codriver request at the same timestamp is still pending when release
starts: it latches only on the next runner iteration (`asynchronous.py:440-449`,
`642-662`). The original audit's `application_time <= release_time` assumption
incorrectly selected that later latch. Its failed assertion, original audit
source and phase-correct resolution are preserved in
`audit_retained_attempt01.json` and `audit_retained_attempt01_source.py`.
No implementation correction was needed.

`ObservedPlant` delegates the original physical step exactly once and publishes
its result (`handoff.py:101-104`). The retained state history advances during
each imposed preparation delay while the prior active plan remains in command.
This is the existing synthetic perfect-state assumption; estimator or physical
integration is not supplied.

## Progress clipping, lap identity and channel alignment

PASS. `align_progress` requires valid, available, noncommitted packets, gains,
strictly increasing nominal **absolute** progress, a usable solution interval and
at least 50 ms remaining horizon (`handoff.py:25-49`). It makes no modulo-lap
selection. A provider must honor the canonical unwrapped `s_abs` contract;
wrapped-only data are not a substitute for that authority.

The unique enclosing segment determines a fraction and original nominal time.
The existing packet interpolant/trim supplies the suffix; timestamps and gain
times receive the same translation (`handoff.py:42-56`). States are not reset to
measured values, and no predictor, propagation, reoptimization or gain rebuild
is hidden in alignment. Full-horizon gains are generated before clipping.

Independent scalar arithmetic reconciled both recorded suffixes at every state,
control, curvature and gain node, including fractional first states, control/gain
zero-order hold, translated timestamps and all six handoff errors. All 65 raw
codriver reference/input rows sample the correct active suffix. The fractional
first state is the existing interpolant, not a newly integrated exact flow or a
fresh linearization; no stronger claim is made.

## Continuity, feasibility, freshness and fallback

PASS. The pending proxy resolves when the unchanged runner samples the candidate,
before the unchanged six-component continuity envelope, physical-model/domain
diagnostics and buffer admission (`handoff.py:128-148`;
`asynchronous.py:303-345`). The buffer receives an ordinary immutable packet.
Original packet age and reserve checks remain conservative; the alignment does
not refresh planner sample age or waive exhaustion. Invalid/stale/future
authority, ambiguous/reversing/outside progress, missing gains and fixed
commitments fail closed.

Scientific wrappers retain optimizer/admission/slack, tire/corridor, rejected
handoff and unexpected fallback stops (`synthetic.py:101-130`, `162-180`). The
original release schedule, actuator processing, rate limits, busy/missed
deadlines and old-trajectory command authority remain unchanged.

## Preparation cost boundaries

PASS. `measure_preparation` restores matched retained context/seed outside timing,
then executes the selected actual predictor/current-state path and the real
`MPCController.compute_control` to the injected `solver.solve(request)` boundary
(`preparation.py:137-175`). There is no optimizer invocation or physical step.
A uses production `ActuationPredictor`; B is previous A1 Candidate C and includes
both required capture/copy layers (`preparation.py:119-133`). Detailed profiling
is a separate pass. Setup, warm-ups, timer overhead and failed samples remain
visible; tail quantiles require their stated sample counts.

Full-horizon TVLQR gains and clipping are separate post-solve costs, measured on
retained solutions (`benchmark.py:98-136`). The component benchmark is not a
complete per-release latency trace. A later measured-delay replay requires actual
source-bound complete preparation including gains; no component-quantile sum or
Pi timing is fabricated. The six fixtures exactly match retained A-source
contexts, preceding warm seeds, original packets and later handoff observations.
Their A-only first-lap feature selection does not filter on B/C outcomes.

## Matched V1/V2 solve comparison

PASS within the documented formulation comparison. The common geometric
gamma-2 cases use the same state/preceding input, physical registry, reference,
N=8, dt=0.1 s, RK4=4, cost scales, margins and IPOPT options. Explicit V2 versus
legacy smooth combined grip necessarily changes force rotation/allocation and
domain rows; this is not an exact historical V1 replay (`preparation.py:36-63`).
The exclusive backend clock excludes request/answer evidence conversion
(`benchmark.py:168-181`). First call, cold restarts, preceding-state seed solves
and each formulation's own successive warm solves are separate. A failed seed
leaves a dependent warm case explicitly unrun (`benchmark.py:229-249`). Returned
unsuccessful answers retain float64 bits and diagnostics.

**Nonblocking evidence limitation:** when the backend raises `RuntimeError`,
`BackendClock` records elapsed time, error and `answer=None`, then rethrows before
serializing `request`. README's broad raw answer/request guarantee therefore
applies to returned answers, including unsuccessful ones, and does not fully
cover raised exceptions. The NaN-return fixture does not test this exception
branch. This does not affect the four returned smoke answers or clock exclusion.
A future authorized recorder correction can serialize the unchanged request
after stopping both clocks on the exception path, then rethrow; it must retain
the original failure and add a focused raising-backend check. Candidate source
was not edited for this review.

## Source preservation, tests and retained evidence

PASS. All **467** frozen scientific bindings, **29** A1-Pi source/fixture bindings,
the exact **eight** original A1 execution bindings and both protected tag objects
and targets match. `src`, `scripts`, `configs`, operational defaults and
`tests/conftest.py` are unchanged from the prior A1 base. The established Pi
wheel lock matches its retained source revision byte for byte. The authoritative
eight-file A1 inventory includes `experiments/__init__.py`; an initial seven-file
glob assumption and its resolution are preserved in
`audit_applicability_attempt01.json`.

One fresh current-revision optimizer-free selection passed: **30 passed, 4
deselected** in 21.28 s pytest time, 23.940384417 s worker wall. The four excluded
cases are the physical chronology fixtures. Their earlier `software02` test
module hash exactly matches immutable `cd4961f`; the test body/decorators and
autouse guard match current AST, relevant handoff/fixture hashes match, production
dependencies are unchanged, and current versus retained numerical versions agree.
Their zero/injected/measured/skipped-deadline passes are reused as controlled
software evidence. No new physical reproduction was performed. Earlier overlapping
62/7/3 selections remain preserved and are not summed or represented as a fresh
broad regression. Formal Verification remains separate.

The initial fresh-check attempt stopped during mandatory process inventory with
sandbox `sysctl` EPERM, before numerical imports or pytest. Its setup receipt is
preserved. Narrowly authorized execution then passed fresh preflight and actual
native SINGLE: Accelerate readback=1, observed process threads=1, and checked
thread pools. Full command, installed versions, imported source hashes, log and
elapsed time are in `audit_current_result.json`.

The actual smoke source is `d5b0992597ce6b1444c7b86c298270a89119c1fd`; its embedded
source manifest matches that immutable revision. Only CLI task-disposition
reporting and added tests/documents differ in the reviewed descendant. The setup
failure at `cd4961f` occurred before solver invocation or plant motion and remains
retained. The successful smoke's 24 journal records reconcile 130 states,
65 controls, four preparations, two handoffs and all final checkpoints. It lasts
0.65 s with a pending final packet and maximum recorded tire utilization about
0.168. It establishes limited mechanics only. Progress error is zero by alignment
definition and is not predictor accuracy.

The original generic supervisor `scientific_pass=False` is preserved. The
post-return adapter correctly binds the actual nested task evidence; the retained
overlay identifies the original exit by SHA-256 and preserves every original
field. Raw histories, original packet times, failures and partial/reporting
attempts are retained. Historical wall-time-only packet readers cannot analyze
C without its explicit original-to-active-suffix mapping.

## Disposition and remaining boundaries

**PASS for independent Engineering Review.** No consequential correction is
required before the separately authorized focused Verification gate. Carry the
raised-backend request-capture limitation explicitly. Configuration B remains an
unadopted comparator supported by the prior two-point evidence; C remains
experimental. Pi/ARM64 execution, comparative benefit, broad C robustness,
operational adoption, real-time qualification and physical safety are unproven.
The prepared nine-case contract remains disabled pending Primary acceptance.

See `receipt.json`, `audit_identity.json`, `audit_retained_result.json` and
`audit_applicability.json` for exact identities, applicability and measured review
resource accounting. All reviewer worker processes exited. Stop at this review
disposition.
