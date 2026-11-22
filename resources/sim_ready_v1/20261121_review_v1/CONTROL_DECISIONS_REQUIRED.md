# Decisions requested from Control and partner owners

**Status: REQUIRES APPROVAL — all decisions below are OPEN; none authorizes implementation or numerical execution.**21 November 2026. Suitable to forward directly with[README.md](README.md).

## Exact evidence/source baseline

-Current environment and installed bytes:[SIM_DEPENDENCY_INVENTORY.json](SIM_DEPENDENCY_INVENTORY.json), [current_environment_observations.json](current_environment_observations.json), [levine_static_observations.json](levine_static_observations.json).
-Existing source-bound decisions:`docs/MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md`; prior evidence`docs/MPC_PHASE7B{2_W1_SOURCE_INTEGRATION_PLAN,3_TIMING_AND_INTERFACE_REPORT}.md`.
-W1 producer`e577f2c00bde2092f6bd1bd403b72aa9ca10713a`; WORK delivery`90e20cbe7abeed3d08c8f55d26886dd28ae75b19`, documentation-only child, each in`external/control_w1/<SHA>/`.
-Scientific frozen source`48adbdf64d492592d15e23c917aca71fa58aa8a5`; original plan`63d56fc366de7464e1c71a4f831c87ec03d31a2f`. Retrieved WORK says WORK_COMPLETE_PENDING_REVIEW; formal Verification/Primary acceptance not established here.
-Implemented truth/state contracts:`docs/mpc_phase5/STEP_TRUTH_V2_CONTRACT.md`, `docs/mpc_phase6/STATE_HANDOFF_V1_CONTRACT.md`; clearance:`docs/path_planning_phase2/audit.json`.

Full exact paths and SHA-256:[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). No blanket pytest/consumed launcher should be used to inspect these sources.

## Sendable decision checklist

| ID | Requested explicit decision / missing deliverable | Responsible owner | Evidence / proposed boundary | Status |
|---|---|---|---|---|
|C01|Confirm authoritative W1 executable/WORK delivery and later acceptance disposition; supply raw software-gate/independent review evidence if required|Control lead/Primary|Fetched source is pending review, not a new accepted Linux delivery|REQUIRES APPROVAL|
|C02|Approve new strict Linux ARM64/Python3.12.16/OpenBLAS target, source revision/allowlist/ancestry/native import policy while retaining original Darwin checks|Control + Integration|Current environment inventory ready; original literal admission rejects target|BLOCKED pending approved new policy|
|C03|Freeze exact dependency/native library inventory, pip/ruff treatment, IPOPT/linear solver and per-worker actual-thread qualification|Control|Current three installed METADATA/header observations; earlier loaded OpenBLAS evidence; full RECORD/native proof missing|REQUIRES APPROVAL|
|C04|Approve a narrow Control-owned pinned Levine provider/composition with exact track/ref hashes, width clipping/virtual flags, margins and a_ref=Fx/m semantics|Control + Planning|Existing Phase 2 API works in older native bench; gamma2 approval does not transfer|BLOCKED pending new composition/review|
|C05|Select exact-event model feedback contract/event owner as first proposed numerical route, or provide another accepted design|Control + Simulation|50 Hz/latest+delay cannot satisfy100 Hz exact-now; no restamping permitted|REQUIRES APPROVAL|
|C06|If delayed feedback is wanted, supply explicit time-aware API, model/history/uncertainty/error/max-lag bounds and qualification; otherwise leave disabled|Control, Simulation, Safety|Existing50 ms wall age does not establish simulation-current state; predictorA is not automatically a delayed-state estimator|REQUIRES APPROVAL|
|C07|Approve full preparation worker/Session ownership, local pending ticket→Prepared attachment, warm/reset and result-availability semantics|Control + Integration|Blocking frozen prepare cannot be deserialized as the original local pending object; N8 full rollout/gains must stay intact|BLOCKED pending Control-owned extension|
|C08|Decide current-feedback/release-result applicability, internal bounds, deadline/miss classification and same-time event order|Control + Simulation|Historical release audit is not fresh current state; no automatic Phase 7A snapshot policy transfer or nominal timeline shift|REQUIRES APPROVAL|
|C09|Approve numerical initial actual-input seed, requested/proposed/checked/latched/observed record, atomic latch/ack/hold coverage, unknown and duplicate disposition|Control + Simulation + Safety|[APPLIED_INPUT_CONTRACT.md](APPLIED_INPUT_CONTRACT.md); observe_applied is caller assertion only|REQUIRES APPROVAL|
|C10|Disposition R1/R2/R3 using actual footprint and continuous/swept/tracking reserve; supply corrected owner version or formally reviewed requirement disposition, vehicle configuration hash|Planning + Safety; Control reviews corridor|[PLANNING_CLEARANCE_REVIEW.md](PLANNING_CLEARANCE_REVIEW.md); no physical approval exists|BLOCKED for driving|
|C11|Agree model/CG/reference-point identity, initial alignment/transition, dynamic minimum0.5 versus command cap0.30 policy; future Gym speed/PID↔Fx/m mapping belongs to separate scope|Control + Simulation + Planning + Safety; actuator owner for future mapping|No cap/model changes, rolling start, automatic merge or physical control permission|BLOCKED for live closed loop|
|C12|Approve nominal-only episode lifecycle and actual no-more-steps/application end acknowledgement; decide pending same-time faults/cleanup/evidence/resource failure|Control + Simulation + Safety|[SIM_EPISODE_TERMINATION_SPEC.md](SIM_EPISODE_TERMINATION_SPEC.md); no physical stop invented|REQUIRES APPROVAL|
|C13|Issue separately bounded software implementation/review scope, then new target admission/construction and numerical allowances if gates pass; preserve original closed ledgers|Control lead/Primary + Integration|Consumed W1 G0/G1/smoke remain CLOSED_NO_RETRY; a new clone/output name does not create permission|BLOCKED for execution|

For each response supply owner/name, decision date, approved/rejected/deferred, exact source/target/reference/config identities, numeric bounds and unresolved items, allowed next stage, experiment/test names and limits, and exclusions. Missing decisions leave the dependent stage blocked. This table is not an automatic approval form; no row is pre-approved.

## What is already ready / Simulation provides

The five requested **review inputs** are assembled: inventory, exact Levine artifacts/corridor semantics, step/clock timeline, explicit proposed numerical application record and clearance/termination review. Simulation provides source/static/current metadata and preserved historical tests with their original scope. It has not supplied a fabricated physical ack, complete live truth clock map or new numerical result.

## What remains unverified or incomplete

New W1 port/native admission, Levine composition, actual per-operation feedback availability, detached preparation extension, application/episode owner enforcement, physical vehicle/CG/force observability, Planning clearance disposition and new execution permission. Current software review readiness does not mean implementation/experiment/live readiness.

## Staged follow-up for approval, not execution instructions

1. **Review this package:** Control answersC01–C13 and requests corrections; Planning/Safety disposition physical issues. No source or environment work automatically follows.
2. **Software-only implementation scope:** new Control-owned revision and pure fake/stdlib contracts for target/source admission, widths/reference binding, timing/identity, worker lifecycle, application and termination. Preserve frozen snapshots/algorithms/old gates. Software tests outside consumed W1 suites only, named in the new scope.
3. **Separate environment/admission scope:** approved exact dependencies/native records, fresh isolated worker probes and native thread/loaded-library proof in a separate reviewed target, preserving current image/ROS installation. No optimization implicitly permitted.
4. **Separate construction/numerical scope:** source-bound admission first; then a newly authorized bounded2s independent numerical asynchronous case on explicitly model-consistent Levine state/reference, full W1 interface and truthful actual-input/end evidence. Not a retry of historical smoke; timing/model assumptions must be approved before calling it an integrated demonstration.
5. **Only after passes/review:** longer moving-model case, then one/two-lap model cases under separately approved bounds. Later stationary live truth/shadow and still-later command-gated simulator driving require independent activation/start/safety/clearance/termination permission. They are outside this handoff.

## Eventually required tests

The topic documents enumerate exact negative cases. Minimum software coverage: source/dependency/hash/record mismatch; reference seam/lap/corridor identity; delayed/future/conflicting IDs and epochs; worker stale/token/warm/reset; false/unknown/replayed application; nominal expiry/replacement rejection and no-more-steps enforcement. Native/backend/admission, numerical moving-model and live tests require their separate gates. None was run in this documentation task.
