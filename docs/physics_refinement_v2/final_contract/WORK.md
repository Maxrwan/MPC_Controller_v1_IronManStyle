# Final execution-contract corrective WORK

**WORK_COMPLETE_PENDING_REVIEW.** Primary accepted the independent review findings
against `d0bfe9b60ca687ca62db72639204b9eda5040821` and authorized only these bounded
corrections and focused tests. Branch `codex/physics-refinement-v2`; the containing
commit is the new candidate and its exact SHA/URL is supplied in the delivery.
No replacement case, reference regeneration, gamma-2 campaign, GUI deployment,
Simulation/Pi work or computational optimization was authorized or performed.
The execution gate remains closed at worker, direct racing and supervisor entry.

## Finding-by-finding resolution

| Finding | Implementation and evidence | Disposition |
|---|---|---|
| P1: incomplete cases can pass | `completion.py` checks one full G5/E5/G10 lap, full six-second D5/M5 windows, future two-crossing contract, actual zero-progress initial state, physical progress/time brackets, reported crossing times, confirmed endpoint and record gaps. D5 verifies specified increments, before/after state, actual recorded perturbed state and five-second post interval. Empty/zero/partial/inconsistent evidence is censored/nonpassing; missing metrics are unavailable. Tests use serialized histories. | Implemented; pending independent review |
| P2: model-invalid handoff can continue | `AsyncRunner` opts into strict model-invalid stopping only for the V2 harness. Common direct/waiting/fixed paths and startup preserve candidate/reason, physical and nominal state/command, applied command, timestamp and active packet. No subsequent motion/application follows the stop. Ordinary timing/reserve/continuity rejection remains distinct; default operational recovery is unchanged. Injected failures test all paths and default behavior. | Implemented; pending independent review |
| P3: preparation/partial evidence loss | Planner keeps original optimizer status/statistics/admission, separate preparation failure and per-attempt diagnostics. Early observer syncs before packet construction/gains. V2 `ScientificPlanner` journals attempts before raising. Append-only identity/optimizer/preparation/handoff evidence and bounded physical delta checkpoints survive interruption. Returned raw data reconcile with persisted histories and endpoint. Supervisor preserves logs, exit/timeout reason and the last complete record, explicitly marking torn/in-flight data unavailable. | Implemented; pending independent review |
| Stale E5 cache | Explicit plan binding selects original `reference_final` file/payload identity, verifies original model/source cache binding and mathematical gate, and rejects missing/stale/changed/contradictory selection before motion. Tests extract original archived bytes without preprocessing. | Implemented; pending independent review |
| Primary prediction metric | Reuses historical Task007C prediction interpolation on accepted original fourth-step nodes, gated startup inclusion, all six errors, original nominal timestamps, accepted/eligible/excluded counts, per-lap spatial coverage and no extrapolation. Zero/missing denominator policy and unchanged 10%/10% rule are tested. No adoption result is claimed. | Preserved and operationalized |

## Focused checks

[Validation record](validation_record.json) binds exact source/test/configuration
bytes, commands, environment, logs and preservation identities to the reviewed
base. Counts overlap and must not be added:

- `focused-01.log`: 49 passed, one injected-fixture assertion failure. A nominal
  0.02 m sentinel was tested with exact equality after interpolation, so the first
  candidate was not rejected by the test double. Production checks were unchanged.
- `focused-02.log`: 55 passed, one remaining test assertion requiring exact
  interpolated 0.02 m. Corrected that assertion to compare its representation;
  production physical/solver tolerances were unchanged. Both logs are retained.
- `focused-03.log`: 56 passed, including the then-current new failure/completion
  tests, cache/gates and original optimizer admission regressions.
- `affected-regression-01.log`: 249 passed, retained before the final timestamp
  representation guard. Its prior source hashes are archived.
- `affected-regression-final.log`: **250 passed**, covering final new tests and affected
  NMPC/NLP/tracker, asynchronous chronology, latency, committed-prefix, fixed-handoff,
  diagnostic timing, prediction noninterference and historical physics-metric tests.
  The final added test checks the existing 1e-10 s scheduler event tolerance in
  disturbance evidence reconciliation; it changes no physical or solver tolerance.
- `gui-01.log`: one headless AppTest, all five selections, disabled execution and
  forbidden numerical APEX imports. No server was launched.
- Scoped Ruff lint/format and Git diff/JSON/local-link checks are retained.

Numerical correctness tests used fresh serialized existing Accelerate SINGLE
processes. Some established affected unit tests invoke static solver checks or
short straight fixtures; no racing worker/case or replacement numerical campaign
was dispatched. Test durations and the supervisor's nonnumerical timeout stub
are not timing qualification. No dependency installation or numerical retuning.
Broad formal regression and exact-revision scientific acceptance remain deferred.

## Evidence and frozen scope

The original 76 indexed raw artifacts and their archived members, eight corrective
logs and both old archives are preserved. The 13 prepared scientific source/config
bindings, optimizer admission module and MPCController are byte-identical to the
reviewed candidate. New source edits concern orchestration, evidence and offline
assessment only. All original failure, partial, missing and unfavorable records
retain their original identities; the supplied-zero-slack fixture is unchanged.

The new compact [evidence archive](evidence.tar.gz) contains test/check logs,
environment, test selection and preservation inventory, with
[checksum](evidence.sha256). It does not contain a replacement run or claim that
fixture histories are genuine racing observations.

The main checkout was on `codex/sirl-w1` at frozen `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
It and preexisting `exports/` were preserved. Work used an isolated checkout of the
requested branch. The original vehicle/tire/reference/terminal/NLP/IPOPT/TVLQR/
nonlinear predictor/input semantics and previously accepted admission restoration
were not redesigned. V1 GUI and external packages remain unchanged.

See the updated [execution protocol](../corrective/EXECUTION_PROTOCOL.md) for
case identities, completion rules, strict policy, durable boundaries, budgets,
metric policy and cache binding. Checkpoint/append instrumentation cost is
reported separately where available, and is not pure NMPC computation. A forced
kill can lose work after the last persisted checkpoint; unavailable data are
not invented. This is a remaining observational boundary, not a completeness claim.

Next: [targeted independent Engineering Review](REVIEW_HANDOFF.md), concentrating
on these corrections and affected dependencies. Stop at WORK_COMPLETE_PENDING_REVIEW.
A later Primary instruction must separately authorize any numerical execution.
