# A1 — VERIFIED_AWAITING_ACCEPTANCE

Independent Engineering Review PASS and focused formal Verification cover exact
result revision `04c8fb60ea94af939bf98391f3099854a3f512b5`, executed source
`8c293fc793a0c215f41a8b8147a8fa22a2bf9d24` and all retained evidence. See the
[Verification report](campaign_20261208/verification/REPORT.md) and
[independent review](campaign_20261208/independent_review/REVIEW.md).

The authorized one-shot campaign is consumed: five scientific/completion passes,
one retained G2G10-B continuity stop, 9249 paired forecasts. Neither lightweight
strategy qualifies under the full prospective policy. See the
[comparative report](campaign_20261208/results/REPORT.md),
[retained evidence](campaign_20261208/results/manifest.json) and
[consumption record](campaign_20261208/EXECUTION_CONSUMED.json).
No case or forecast was repeated for review/Verification. Stop for Primary
acceptance; no retry, production adoption or further task is authorized. The
original protocol/proposal and producer reports remain preserved as reviewed;
their stage labels are historical, with authority and readiness recorded separately.

---

Historical af86589 WORK handoff follows. Its no-execution statements describe that
pre-authorization stage.

# A1 lightweight handoff prediction

**A1_WORK_READY_FOR_NUMERICAL_AUTHORIZATION** — implementation and non-driving
WORK checks only. No A1 closed-loop experiment or computational benchmark ran.
The numerical [proposal](PROTOCOL.md) requires Primary approval before dispatch.

The isolated branch is `codex/lightweight-handoff-prediction`, based on acceptance
checkpoint `b8d3324fd0135022ab5cc4ea2ad8aba5432061b0`. Its inherited scientific
implementation is exactly accepted V2 executable
`2d8697ed5ccb0decc8ec02979328808ae48e1c74`, independently reviewed at
`6014c1b147c2b318fa23445df9d9bb49be8d775f` and formally verified at
`3ded3eee2ed7ae9ce6eaaa7690b020178291326a`. The annotated `physics-refinement-v2`
tag marks the separate acceptance checkpoint, not a different executable. See
[acceptance](../../physics_refinement_v2/acceptance_20261207/README.md) and
[source identities](source_identity.json). All 467 accepted scientific bindings
remain unchanged. Historical V1, negative evidence and CACHE/P4 remain preserved.
SIM_READY_V2/Gym integration remains on its independent branch.

## Candidates and causal contract

Implementation: [predictors.py](../../../experiments/a1/predictors.py).
State order is `[vx, vy, r, e_psi, s_abs, e_y]`, SI units. At release `t`, the
causal delay estimate is `d`; the intended target is `t+d`.

| Method | State forecast | Preceding-input forecast |
|---|---|---|
| A | Original nonlinear `ActuationPredictor.predict`, unchanged arithmetic and legacy API | Original A output, unchanged |
| B | Release-active packet sampled at `t+d` | Separate recovered constrained input preview |
| C | Same nominal target plus actual-minus-nominal release error in all six channels | Same preview using C's own estimated state |

C wraps the release heading error, adds it to the nominal target heading, then
wraps the result. B also wraps its returned heading. Original packet interpolation
unwraps heading and interpolates all six states; controls and stored gains use
zero-order hold. No coordinate, state, nominal time or packet node is redefined.

The B/C input preview starts with the physically applied command and last actual
application timestamp, replays only an already-known pending request at its known
due time, and skips busy feedback ticks. Later idle ticks use existing TVLQR,
stored nominal/gains, the candidate's estimated state, existing request limits and
the elapsed-application steering clamp. Unknown future feedback latency is assumed
zero, as in the historical lightweight study; this is an estimate, not knowledge
of future commands. Already-due applications precede return at the target; new
target-tick feedback does not. State sampling does not establish actuator input.

A is deliberately not converted to committed-prefix prediction. It receives the
actual release-time `tracker.previous` separately, exactly as the accepted API
does. The current AsyncRunner resets that value to its applied command before
release. The adapter nevertheless preserves the actual value instead of assuming
that equality in every caller. The identity check also covers a distinct previous
request to detect accidental resetting. A ignores pending-prefix replay through
its original API. These differences are retained baseline behavior.

The historical `scripts/task007dp/candidates.py` constructs the old tire model.
The bounded compatibility correction is explicit `SymbolicBicycleV2` injection;
the old file is unchanged. B/C evaluate existing V2 domain/load/demand functions
for validity, without integrating dynamics. They do not claim a jointly exact
state/input nonlinear flow or stability. Invalid estimates reject without state
repair. Packet absence, exhaustion, unavailable gains, parameter mismatch,
out-of-domain outputs and extrapolation fail closed. Existing downstream full
NLP admission, physical and packet gates remain authoritative.

## Experimental integration seam

No production selection hook, controller default or accepted source file changed.
The existing planner predictor and release observer permit explicit installation:

```python
candidate = Candidate(method, controller.problem.model, track)
adapter = PlannerAdapter(candidate)
planner.predictor = adapter

def observe_release(context):
    adapter.bind(context, tracker.previous)
    # Evidence serialization is separate from controller computation.

# Pass observe_release as AsyncRunner's release_observer.
# Keep committed_prefix_prediction=False and all accepted authority policies.
```

Each binding owns a detached packet and state/input snapshot. One preparation
consumes one binding, including failed attempts. The adapter checks it agrees
with the actual planner request. Its wall/CPU timers cover binding and prediction,
including failed prediction attempts. The release capture made by AsyncRunner
before the callback must also be charged in future complete preparation costs;
the adapter timers alone are not that complete cost. No solver-completion value
or future history is accepted by the predictor interface. There is no campaign
dispatcher or authorization token in this implementation.

## Checks and applicability

[Focused checks](../../../tests/unit/test_a1_prediction.py): **30 passed** with
fresh-process Accelerate SINGLE readback and cross-worktree/process preflight.
They cover all-six interpolation/correction, wrapped headings, input preview,
busy/due/target ordering, exact A identity, snapshot nonmutation, single-use
binding, failed-attempt timing and rejection boundaries. Autouse guards forbid
IPOPT solve, reference preprocessing, plant stepping and AsyncRunner execution.
The small A identity probes evaluate only the existing symbolic predictor.
Protocol fixtures are not asserted to be physically exact optimized trajectories.

The first attempted preflight failed on sandbox `psutil` process inventory before
numerical imports/tests. The second obtained read-only inventory access, passed
preflight and ran all 30 checks. Both attempts and the exact bootstrap are retained
in [software_checks](software_checks/); hashes/applicability are in
[validation.json](validation.json). No timing or driving claim follows from pytest
duration. The old V2 regression/physics evidence remains inherited under the
accepted source manifest; it is not reported as newly executed A1 verification.
Full independent review/formal acceptance of A1 has not occurred.

## Historical evidence and expected savings

The [Task007D-P study](../../TASK007D_LIGHTWEIGHT_PREDICTION_STUDY.md) retained
190 contexts/950 forecasts and exact A/P2 reproduction on 380 outputs. P0/P1a/P1b
saved roughly 2.8–3.1 ms per median complete forecast against A, but lost accuracy;
none was adopted. A1 B/C recover P0/P1a, without P1b recurrence. The
[D5 causal review](../../TASK007D_D5_CAUSAL_REVIEW.md) retains the approximately
12.65 cm clearance loss and small, systematic late-release error regressions.
Those unfavorable observations motivate complete populations and explicit
near-zero rules; they do not justify silently repairing A.

The historical Pi preparation review is pinned by blob/revision/hash in
source_identity.json (`exports/pi_compute_benchmark_v0/reviews/pi5_20261128/PRIMARY_REVIEW.md`
on the separate Pi branch). Its 23 recurring calls averaged 206.083 ms complete
preparation, with 89.633 ms state/application prediction (43.5%). Even eliminating
that entire phase would leave approximately 116.45 ms. This is a historical
different-source/device observation, not a V2 benchmark or 10 Hz guarantee.

A1 savings are unmeasured. Input preview, snapshots and validity checks still
cost time; new predicted states can increase solver work or change accepted
trajectories. Faster prediction alone cannot establish lower complete preparation
cost, acceptable closed-loop tracking, real-time feasibility or physical safety.
No production choice, adaptive policy, hardware action or integration merge is made.
