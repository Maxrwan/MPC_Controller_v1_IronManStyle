# Representative racing preparation — targeted readiness review

Current status: **WORK_COMPLETE_PENDING_REVIEW**. The independently gated gamma-2
program is complete; see [RESULTS.md](RESULTS.md), [exact proposed source and
configuration](FREEZE_PROPOSAL.json) and [Verification proposal](VERIFICATION_PLAN.md).
P1/P2/P3 passed two laps each; the single failed cache attempt blocks P4.
The preparation/readiness history below is retained with its original chronology.

Primary [authorized](PRIMARY_AUTHORIZATION.txt) targeted conservative confirmation
and conditional minimum P1/P2/P3/conditional P4 execution. The fresh-context
[conservative PASS](conservative_independent/REVIEW.md) on exact
`c19d98c01c90ee5b16cc8e41d2c82b4addd56001` independently confirms 475 bindings,
137 archive members, 7,036 checkpoint records and 7,428 individual prediction-channel
errors. No conservative experiment was rerun. Original G5 failure/recovered acceptance
and earlier procedural issues remain visible.

The original 512 MiB output budget could not retain the planned matrix. Primary's
[resource-only amendment](RESOURCE_APPROVAL.txt) approves 1 GiB aggregate, retaining
512 MiB per journal, existing wall limits and the 1 GiB free-disk floor. The parent
checks disk/output throughout its polling loop and records every disk sample/minimum.
A 5 GiB pre-dispatch reservation covers future raw, temporary, archive and Git
packaging plus the unchanged floor; actual free space exceeds this substantially.

[Execution contract](EXECUTION_CONTRACT.md) fixes the exact gamma-2 source, common
zero-progress state, reset semantics, timing, two-crossing/80 s completion,
historical quality gates and before-data metric/coverage/adoption policies.
The exact new initial identity is in [the derivation](initial_state_derivation.json).
One configuration sampling attempt was preflight-blocked; it performed no numerical
initialization. It was retained and only attempted again after the competing process
exited. The successful derivation was pure Planning/configuration sampling.

Implementation is one closed fixed-action gamma-2 wrapper plus a small contract
and assessment module. It reuses the reviewed supervisor, partial recorder,
completion checker, strict runner, admission, predictor, models, TVLQR and reference
generator. No general-purpose experiment framework or mathematical change.
`run.py` adds only optional aggregate ceiling and continuous-polled disk monitoring;
default aggregate/journal ceilings remain the old 512 MiB. Gamma-2 alone passes 1 GiB.

P1 uses historical Performance V1 vehicle values and exact historical NMPC options,
with separately labeled existing admission/type/injection wrappers. P2/P3/P4 use
the unchanged authoritative SID-ready V2 registry. [Preservation](preservation.json)
and [compatibility diff](V1_COMPATIBILITY_DIFF.patch) retain baseline48adbdf and all
17 protected V2 members/three older archives. No physical coefficients, solver,
controller targets, horizon, weights, integration or terminal policy changed.

The original geometric/body-speed source and all five Planning constituents are
bound. Data collection retains original optimizer decisions before packet/gain work,
all physical/authority checkpoints and original packets. Historical A forecast
reconstruction uses captured actual tracker.previous, without altering the A
predictor or injecting the committed prefix. All six original fourth-step errors
and unavailable/censored targets are retained. No pure-model-accuracy inference.

Correctness evidence: initial44 passed, then30 affected checks after the final
resource-monitor changes (counts overlap). The current8-test module adds actual
P1/P2/P3 construction probes with solve, preprocess, plant step and runner.run
explicitly forbidden; all8 pass under pre-import native SINGLE. Pre-recorded
source/invocation manifests and live exclusion records are retained. The subsequent
11-test module passed in 21.01 s after the independent readiness finding below;
it includes the same construction probes and three diagnostic-observation checks.
Actual closed
CACHE entry was also checked with NumPy/SciPy/CasADi/pandas imports forbidden and
denied before any worker, guard, cache or numerical bootstrap. Ruff/diff checks pass.
No racing, reference-generation or physical experiment is represented by these tests.

The initial readiness review of `45dbee00193436cbe048500494e79970b26fbfd5`
identified a blocking evidence defect: an internal dense-diagnostic failure after
completed roots lost its phase/location and incorrectly censored the generation
grid. The [original finding](readiness_independent/initial_45dbee_finding.json)
is preserved. The successor adds a cache-only phase/location observer around the
unchanged root and defect functions. Generation and each diagnostic phase have
separate started/completed counts; encountered failures are durable immediately.
Dense diagnostic progress is checkpointed every 32 locations, so abrupt termination
can leave at most that interval unconfirmed. No numerical source, scalar order,
solver call, root acceptance criterion or diagnostic value is changed. The exact
successor still requires independent readiness PASS; the initial finding is not
itself resolved by producer checks.

Readiness sequence: reviewer inspects this exact source/conditions first. Upon PASS,
only CACHE is activated, once. Then reviewer independently dispositions its actual
assessment/cache identities (including any infeasible/censored outcome) before
moving cases. P4 stays blocked if its prerequisite fails; satisfactory P1/P2/P3
remain independently useful. Every moving predecessor requires original successful
summary/completed/reconciliation/worker exit; no failed moving case is retried or
relocated. Pure export failure must use separately reviewed offline recovery.

Review receipt requirements: disposition, exact reviewed_revision and a nonempty
`execution_source_sha256` snapshot covering the prepared runtime/code/config/test
files (exclude only the mutable authorization plan itself). The [snapshot](execution_source_snapshot.json)
is provided. Numerical motion receipt must additionally bind
`cache_assessment_sha256` and `cache_observation_accepted=true`. These are specific
conditional receipts, not blanket authority. Current execution_authorized is false.

After applicable PASS, complete the authorized bounded cases and formulation closure,
retaining every negative result. Stop at WORK_COMPLETE_PENDING_REVIEW. No automatic
freeze, A1, solver/predictor optimization, controller retuning, physical ID, hardware
or external deployment is authorized.

## Source-bound CACHE activation

Independent [readiness PASS](readiness_independent/REVIEW.md) covers exact
`1bf5e1aa797ddc172fba506b833cdeef611ae51a` and all 467 execution sources.
The initial finding is resolved by that review. This metadata-only activation
binds the receipt and opens the one prescribed CACHE attempt after fresh mandatory
preflight. No moving case is admitted: motion_review remains absent pending the
independent disposition of the actual CACHE assessment. No numerical case has
run at this activation. Scientific and resource conditions remain unchanged.

## Actual-cache disposition and geometric activation

The single [CACHE attempt](CACHE_RESULT.md) failed at an inadmissible acceleration
trial. Original exit2, all encountered evidence and unattempted coverage are retained.
Independent [motion-readiness PASS](motion_independent/REVIEW.md) on exact
`5736dfc605b32c6e628b337b9fbca2186fa31776` accepts that outcome and permits only
the original P1/P2/P3 sequence with unchanged source, scientific and resource gates.
P4 is NOT_RUN_INFEASIBLE; no cache regeneration or favorable substitution. This
metadata-only activation binds the actual assessment and motion receipt; all467
execution source hashes remain unchanged. No moving case has yet run.

## Completed authorized program

All three moving cases ran once at `2d8697ed5ccb0decc8ec02979328808ae48e1c74`.
Original summaries, completion and checkpoint reconciliation pass; each worker
exited0. P4 did not run. No conservative case, failed cache or successful moving
case was repeated. Complete retained evidence and original invocation identities
are inventoried in [validation_record.json](validation_record.json).

Prefer the unchanged V2 formulation with 10Hz geometric gamma-2, retaining the
separately validated conservative exact enriched cache at5Hz. Gamma-2 5Hz passes
hard gates but worsens tracking/prediction quality; it is retained as a feasible
compute tradeoff, not promoted as equivalent. No threshold is altered.
All 467 reviewed execution source/config/test hashes, 17 protected members, six
legacy anchors and three historical archives remain unchanged. Final report work
only reads retained data; both offline exports are byte-identical after lint-only
cleanup, with the original executed helper/manifest/output retained in the archive.

No formal Verification, scientific freeze, operational default change, A1, tuning,
hardware or deployment follows. Stop at WORK_COMPLETE_PENDING_REVIEW.
