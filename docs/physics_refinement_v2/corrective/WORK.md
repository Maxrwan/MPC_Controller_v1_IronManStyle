# PHYSICS-REFINEMENT-V2 corrective WORK

**WORK_COMPLETE_PENDING_REVIEW.** Primary accepts the mathematical direction of
88ddfe3483fdc5c8a5096c4c1f666f687ac318cc for continued scientific development.
The corrected implementation still requires independent Engineering Review;
replacement execution and scientific freeze are not authorized by this delivery.

Branch: `codex/physics-refinement-v2`. Reviewed base: `88ddfe3483fdc5c8a5096c4c1f666f687ac318cc`.
The containing delivery commit is the candidate; its exact SHA/URL is supplied in
the final handoff. `validation_record.json` binds the precommit source/configuration/
test/fixture hashes to the base. No circular self-hash or claimed independent review.

## Delivered correction

[Admission contract](ADMISSION_CONTRACT.md), implemented in
`src/apex/control/mpc/admission.py` and called by `MPCController`:

- Raw output must first pass the original full NLP/bounds policy (1e-6 constraints,
  1e-8 variables), finite/shape checks and known initial-parameter identity.
- Only the first optimized progress coordinate may be restored to the exact supplied
  NLP initial progress. Raw solver output is owned/preserved in diagnostics.
- The copied decision is independently re-evaluated against the same NLP/parameters/
  bounds, including the initial-state equality. The progress equality must be exactly 0.
- Canonical, packet and physical domains are checked without repairing any other
  state, control, slack or RK4 stage. Material/remaining invalidity rejects the result.
- Measured state, canonical validation, solver options/tolerances, launch at 0,
  vehicle equations, tire law, reference algorithm, predictor and feedback are unchanged.

“Known initial state” means the exact state supplied to the NLP: the startup
state, or the existing predictor's state for a recurring asynchronous preparation.
It is not replaced with a different release/application state or future truth.
The correction introduces no predictor redesign and does not modify physical state.

The retained failed packet's -5.447932501988259e-55 m coordinate is replayed through
admission, packet construction,100 Hz gain preparation, tracker updates and one 5 ms
NumPy regression step. This is a focused injected-solver regression, not a new
lap or replacement experimental attempt. The old run did not retain the full
solver/slack vector: the fixture explicitly uses recorded states/controls with
zero admissible slacks and does not claim to recover original missing slacks.
New admissions preserve the full numeric output before restoration.

## Focused correctness evidence

Fresh serialized numerical test processes use the existing Accelerate SINGLE API
bootstrap. No timing benchmark or wall-time acceptance assertion is performed.

| Record | Result / disposition |
|---|---|
| `admission-01.log` | 17 passed/1 failed: a test fixture incorrectly requested 0.5 m/s through the baseline reference API, whose domain is 1..3 m/s. Preserved; corrected the fixture's reference, not controller physics or domains |
| `admission-focused-02.log` | 71 passed: admission/preparation, NMPC, NLP snapshots and tracker; before final diagnostic/non-real-output checks |
| `focused-final.log` | 201 passed/1 upstream CasADi NumPy warning; preserved earlier focused run |
| `focused-final-02.log` | 203 passed/1 upstream warning after the final admission checks and complex/initial-parameter rejection cases |
| `execution-gate-final.log` | 4 passed after adding the direct-entry guard; overlaps the 203 selection. CLI and direct case entry fail before native bootstrap/output creation |
| `gui-test.log` | 1 headless Streamlit AppTest passed, selecting all five cases; run button disabled throughout and all numerical `apex` imports forbidden |

The 203 selection covers new admission/preparation tests, NMPC/solver validation,
NLP snapshots, TVLQR/packets, unchanged V2 mechanics/reference tests, latency,
asynchronous chronology, committed-prefix and fixed-handoff contracts. Counts
from overlapping commands are not added. Existing NMPC unit tests include static
solver correctness calls; no replacement racing worker/case was dispatched.
Broad formal regression and exact-revision acceptance remain deferred to review.

Final scoped lint/format, launcher syntax, JSON/link checks, preserved-science
hashes and evidence integrity are recorded in `validation_record.json`. The
raw/log archive and checksum accompany it. Existing V2 raw evidence/archives,
Simulation originals, Pi exports and historical V1 Workbench profiles are untouched.

## Prepared execution and GUI

[Remaining execution protocol](EXECUTION_PROTOCOL.md) keeps the predeclared gates
and adoption thresholds. G5/E5/G10/D5/M5 share one exact Planning-derived physical
initial state at 0, original previous command and source identity. No E5-specific
nominal initialization is used. The current worker's case entry is explicitly
blocked pending independent corrective review and Primary replacement authorization.
No replacement full lap, disturbance/mismatch window, gamma2 case or reference
regeneration was launched.

One unresolved operational detail is explicitly surfaced: the old adoption term
“prediction RMS” needs its scalar channel/horizon definition confirmed before
execution. The handoff recommends the existing accepted-packet step 4 e_y RMS
metric and retains the original 10%/10% thresholds. It does not choose a favorable
metric after results. A minimum subsequent gamma2 proposal compares Performance
Synthetic V1/V2 at 10 Hz, then V2 at 5 Hz, with a conditional enriched 5 Hz case only
if adoption is pursued; historical timing/slack/Planning contracts are explicit.
This proposal is not authorization or implementation of computational follow-on work.

The additive, preparation-only Workbench preset is runnable with
`Launch_APEX_Physics_V2.command` using the existing Workbench environment, on its
own 127.0.0.1:8505 server. No server was launched by this task. It exposes the
five cases, common SI initial state, controller settings, synthetic provenance,
scientific foundation categories and clearly labeled retained diagnostics, with
execution disabled and no run handler.

The main GUI belongs to separate branch `codex/workbench-v2-ui` at
`cbd2ae1`. `workbench_gui.patch` adds one distinct page to that GUI; `git apply
--check` passed against its exact unchanged app source. The patch is prepared,
not applied to the other worktree. `workbench_integration_target.json` binds its
owner/target/source/patch hashes. No historical GUI preset or reader was rewritten.
External Simulation and Pi packaging remain specifications, not completed integrations.

## Independent review handoff

Use [REVIEW_HANDOFF.md](REVIEW_HANDOFF.md). Review the exact delivered commit and
source hashes, replay the focused regression, inspect raw/restored decisions and
rejection cases, confirm metric definition/common initialization, and inspect the
additive GUI hook. A separate reviewer must issue the Engineering outcome before
Primary authorizes any replacement execution. This authoring chat does not count
its own tests as independent review, formal Verification or scientific acceptance.
