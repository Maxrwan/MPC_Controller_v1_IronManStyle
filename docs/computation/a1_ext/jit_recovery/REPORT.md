# A1-JIT recovery results

**VERIFIED_AWAITING_ACCEPTANCE.** Independent review and focused Verification
passed for the corrected candidate and the retained local evidence.
[Independent review](independent_review/REVIEW.md) ·
[Verification record](verification_record.json)

**C-JIT passed local parity and is ready for optional target benchmarking.**
The accepted A/B/C benchmark remains independently executable. The optional
native stage covers the three G2G10 contexts exercised here. It requires
Primary authorization before execution.

The accepted A1-EXT delivery is `b83f07f39387411b75041cf2af41d5a78b1750f0`.
The O2 attempt used `1408012b68420a728685ef4cee4dacc070bc664b`. Retained parity
readback used `07feff7`. The final review candidate, including the native
benchmark contract, is `0de41d9d043db8428cb222f4d948afd14483f1e1`.
Its 467 scientific bindings match the accepted hashes.

## Build outcome

CasADi 3.8.1 generated 6,483,228 bytes of C on macOS ARM64. Apple Clang 17
compiled it through the existing CasADi shell importer with
`-O2 -fno-fast-math -ffp-contract=off -fPIC`. The linker used `-shared`.
Both returned zero in the first attempt.

| Phase | Observed time |
|---|---:|
| Generated C file, creation through final write | 0.324 s |
| Oracle setup and source generation through compiler entry | 0.739 s |
| Compiler wrapper | 75.664 s |
| Linker wrapper | 0.294 s |
| IPOPT JIT initialization including compile and link | 77.374 s |
| IPOPT JIT initialization outside compile and link | 1.416 s |
| Full C-JIT pipeline construction | 85.980 s |

The file timestamps measure emission within the oracle setup and generation
span. The supported constructor does not expose a standalone clock for its
in-memory generation work. Compiler-tree RSS peaked at 501 MiB in the sampled
observations. Offline readback peaked at 187 MiB. The acquisition did not
record a reliable peak RSS for the solve and gain timing phase. A separate
host Python process appeared late in the compilation window. The timings are
descriptive observations on this Mac.

The timed acquisition persisted all 36 samples, then exited with a journal
readback `KeyError`. The reader looked for the plan ID on the record rather
than in its nested cost object. The corrected reader recovered every sample,
loaded the exact linked library to evaluate the compiled oracles, and issued
the parity result. There was no second compilation or solver run. The original
exit and error log remain in the evidence package.

## Numerical equivalence

All 18 pairs had identical retained requests and successful IPOPT termination,
original feasibility and admission, and TVLQR gain construction. Iterations
matched at 14 straight, 11 braking and 10 corner entry. The largest absolute
differences were 1.78e-14 in objective, 8.89e-16 in state, 1.00e-15 in input and
4.66e-14 in gains. At the same decisions, parameters and multipliers, the
largest oracle differences were zero for objective and constraints, 7.11e-15
for the gradient, 5.56e-17 for the constraint Jacobian and 1.39e-17 for the
Lagrangian Hessian. Feasibility and admission evidence for every pair are
retained alongside the original backend outputs and gain records.
The maximum recorded original constraint violation was 7.66e-8 before and
after restoration. Variable-bound and initial-state equality violations were zero.

## Timing

Times below are recurring mean / median / maximum in milliseconds. Both
configurations reused the same retained warm seed for each respective fixture.
The one true first call per backend appears separately. The corpus contains
five recurring samples per variant in the straight fixture and six each in
braking and corner entry. Each fixture ran its C repetitions followed by its
C-JIT repetitions. This was a fixed-order comparison.

| Retained context | C solver | C-JIT solver | C solution ready | C-JIT solution ready |
|---|---:|---:|---:|---:|
| Straight | 45.830 / 45.868 / 45.985 | 16.432 / 16.761 / 17.020 | 65.014 / 65.033 / 65.232 | 38.152 / 38.322 / 40.723 |
| Braking | 39.013 / 39.197 / 42.722 | 10.800 / 10.750 / 11.146 | 59.453 / 58.874 / 65.995 | 29.906 / 29.955 / 30.252 |
| Corner entry | 35.920 / 36.827 / 38.372 | 10.223 / 10.005 / 11.256 | 59.643 / 60.856 / 63.967 | 33.101 / 32.877 / 34.489 |

The first solver calls were 58.47 ms for C and 14.80 ms for C-JIT. Joint
solution-ready times for those calls were 80.45 ms and 36.38 ms. Recurring
mean solution-ready time fell by 41–50% across the three fixtures. This small
sample supports a target experiment. It does not estimate tail quantiles or
the improvement on a Pi.

## Artifact reuse and target handoff

CasADi supports loading generated native functions as `external` and
serializing JIT functions with source, link or embed behavior. Local readback
reused the linked Mac oracles successfully, with hashes for the library and
generated graph source. The prepared Pi route compiles its own G2G10 graph
once, records the graph and artifact identities, validates the native oracles,
and reuses that same backend during the timing window. Cross-process IPOPT
backend caching is not enabled. Any separate cache would have to bind the
exact graph, compiler and flags, binaries, platform, architecture and package
versions before loading.
[CasADi generated-code documentation](https://web.casadi.org/docs/#generating-c-code) ·
[JIT options](https://web.casadi.org/api/html/d4/d89/group__nlpsol.html)

The optional launcher uses a separately authorized setup and timing window
after the accepted A/B/C benchmark. It preserves the V1/V2 solver comparison
and retains unavailable or failed optional results independently.
[Pi setup and exact commands](PI_EXECUTION.md) ·
[Pi configuration manifest](../pi_manifest.json)

All 43 focused software checks passed. The separate recovery allowance used
118.05 s of the 900-second worker budget and one compilation attempt. Raw
evidence occupies about 16 MiB. Previous ledgers and evidence remain intact.
[Evidence manifest](evidence_manifest.json) · [Resource account](resources.json)
