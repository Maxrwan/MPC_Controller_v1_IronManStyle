# Retained correctness evidence applicability

Subject: exact scientific source `2d8697ed5ccb0decc8ec02979328808ae48e1c74`;
corrected reviewed delivery `6014c1b147c2b318fa23445df9d9bb49be8d775f`.
This is the per-check reuse decision required by the minimal Verification plan.
It is not a claim that every historical suite tests every current dependency.

All source/configuration/fixture/test inputs in the 467-member manifest match the
exact scientific commit and reviewed delivery. Python/platform, six numerical
package versions and all 23 previously recorded native-library hashes match the
retained environment. No relevant numerical dependency or native-thread policy
change was found. Source/import/configuration sets and exceptions below were
inspected without importing third-party numerical libraries.

| Required behavior | Retained evidence reused | Applicability decision |
|---|---|---|
| V2 force rotation, reduced tire law, NumPy/CasADi parity, AD/RK4 and reference semantics | Corrective d0bfe9b final 203-check command, specifically `test_physics_v2.py` and `test_physics_v2_reference.py`; original model-analysis records | The complete 69-member static import/declared configuration set is byte-identical. Reference binding's additional model/track/coordinate file dependencies are included. Relevant model/configuration and numerical environment agree; reuse these checks, without claiming the whole 203 selection unchanged |
| Numerical integration fidelity | Original 32-sample DOP853/RK4 fidelity record, seed20261204 | Independent NumPy/CasADi model, integration, state/geometry and numerical parameter values are unchanged. Maximum scaled error0.0025491602 and parity residuals remain the original sampled observations; neither new integration nor broader-domain qualification is asserted |
| Optimizer admission, invalid-output rejection, NMPC snapshots and TVLQR | Independently reproduced 94d339a 250-check command, specifically the admission/MPC/NLP/tracker files and retained invalid-output fixture | All scientific `src`, these tests, fixture and controller configuration remain identical. Static over-approximate imports encounter changed orchestration modules: the test-used `worker.load` is AST-identical, with unchanged input files; other changed paths are resolved below. Do not label all250 tests freshly executed or blindly unchanged |
| Scheduler, authority, latency, fixed deadlines and observer behavior | 94d339a independent scheduler/chronology/latency/committed-prefix/fixed-handoff/prediction-diagnostics checks | The entire 93-member dependency/configuration set is byte-identical. Reuse within this original assertion scope; successful imposed-latency racing is separate evidence |
| Completion and scientific stopping | 94d339a completion/preparation/failure checks; newer overlapping affected30 record; complete retained physical histories | `completion.py`, assertions, scientific planner and strict runner are unchanged. Test-used `execution_plan.load_plan` is AST-identical and prepared completion criteria/configuration remain unchanged. The changed prediction helper has only the independently verified ownership correction below. Newer30 covers current supervisor/failure paths; fresh independent history reconstruction confirms actual two-crossing/window populations |
| Prediction export ownership and approved scalar metric | a21a325 independent exact-source tabular regression, corrected49-check record and fresh independent scalar reconstruction | Current helper differs from94d339a only by `to_numpy(copy=True)`, preserving inputs while retaining interpolation/wrapping and six-channel arithmetic. Exact-source input-preservation/fourth-step/no-extrapolation regression and its test bytes still match. The disclosed49-run overlap is preserved and supplies no timing claim. Independent final review rebuilds all1554 targets/9324 channel errors, maximum difference2.22e-16 |
| Mandatory preflight, failure preservation, ceilings and optional-cache/moving gates | a21a325 six-check/protocol probes; gamma-2 affected30 and exact successor11 | Current `run.py`, contract and metric modules match the30 snapshot. Its five gamma-2 test cases are the exact4199-byte prefix recovered from immutable45dbee, still present in the current test file. The whole `gamma2.py` later changed for the cache observer, so no blanket30 source-identity claim is made. Final11 source/test identities match immutable1bf5e1a/current and cover the corrected observer plus actual construction with solve/preprocess/step/run forbidden |
| Parameter/cache binding and supported operating points | Retained cache file/payload/model/vehicle/tire/Planning bindings, earlier independent reviews and complete final independent review | Rehashed exact cache bytes/payload, every model dependency and registry vehicle/tire identity. Selected P2 configuration and conservative reference identities are unchanged. P4 remains unavailable; no cache generation, alternate guess or favorable metric substitution |

The broad 95-member optimizer/MPC import set and 71-member completion import set
are intentionally recorded as **not wholly byte-identical** to94d339a. Changed
files are `execution_plan.py`, `worker.py` and the prediction helper, as applicable.
Their test-used unchanged functions, newer affected checks and exact-source
ownership regression resolve applicability; changed authorization/dispatch code is
not certified merely by old test filenames. Full current scientific data and gate
assessment additionally comes from the fresh independent review, not producer flags
alone. This is selective behavior/dependency reuse, not blanket250 reuse.

Historical counts **203, 250, 30 and 11 overlap** and are not summed. No pytest,
solver, reference reconstruction or physical/numerical campaign was repeated during
this Verification. No required assertion remained uncertain after the above checks;
therefore no pre-execution repeat justification was needed. The complete unrelated
repository integration/regression suite is not claimed freshly run or silently
substituted for the specifically authorized minimal plan.

Both the reviewer's and producer's overbroad precommit-snapshot assumptions are
retained as audit/preparation-development failures, resolved by exact prefix recovery.
They are not numerical experiments or hidden changed scientific outcomes.
Original command/selection, source maps, logs, environment, function comparison,
snapshot proof and earlier reproduction receipts are preserved byte for byte in
[supporting_evidence.tar.gz](supporting_evidence.tar.gz), with
[member hashes](support_manifest.json). The independent review's own audit code,
records and qualification of reuse remain separate.
