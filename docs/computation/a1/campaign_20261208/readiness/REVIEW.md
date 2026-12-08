# Targeted independent A1 readiness re-review

Disposition: **CHANGES_REQUIRED** at `e7e0df0b5a523ec8919b7dbf27abbe408ec0187a`.
No genuine dispatch is authorized by this receipt. Initial `review_0d922b6.md` and its non-PASS receipt remain retained.

## R5 — Shared export allowance is accounted for retrospectively

The new durable `ExportBoundary` begins before raw export/reconciliation/finish. Parent charging through worker exit and supervisor inspection correctly captures those costs. Counted cache/temporary paths and removal of the exhausted-budget 1 s clamp are also correct.

However, `campaign.py:231–232` accumulates the charge only after worker exit, and `remaining(1200, case_analysis_wall)` is not evaluated until final analysis at line270. Worker supervision at line201 checks only the per-case and 4,500 s cumulative moving-worker limits. Repeated slow raw export/reconciliation phases can therefore consume more than the shared 1,200 s before final analysis, and later workers can still dispatch after that pool is exhausted. Enforce the remaining shared export deadline while each export phase is running and before further dispatch, including bounded cleanup/inspection. Do not modify accepted scientific sources.

## R2 — Explicit exhaustion/fallback without a failure string is misclassified

`AsyncRunner` can record a fallback and break with `stop_reason=exhausted_outside_baseline_domain` or `fallback_outside_validity_domain` while `failure` stays None. `analysis.compare:588–592` identifies hard failure only through startup status, nonpartial failure text or nonpositive clearance. These known scientific exhaustion/fallback stops therefore become `INCONCLUSIVE_PARTIAL_OR_REFERENCE_EVIDENCE`. Classify known scientific stop reasons and observed fallback/rejection/domain failures as hard rejection, while preserving true duration/resource censoring as inconclusive.

## Corrected R1–R7 findings

The remaining inspected corrections are satisfactory: original backend answer/request arrays retain float64 bits and unchanged return identity; admitted packed/state/control/slack decisions are recorded separately before gains; strict positive center clearance is enforced; paired invalid-forecast hard rejection is separate from relative-performance failure; complete paired strata, spatial coverage, offsets and secondary clean subsets are exported; explicitly derived checkpoint views preserve unavailable in-flight evidence; replay-only prefix decoding is outside the cost timer while actual prefix construction and both capture layers stay inside; native/paired cold setup, stages and failed-terminal-attempt costs are retained; actual import origins, NumPy Accelerate linkage, dependency versions and observed SINGLE are checked; scientific startup stops and point-specific timeout continuation retain evidence without retry. Urgent release provenance uses the first unconsumed demand.

One bounded reporting improvement remains useful: forward whole-worker `summary.json` evidence_wall_s/evidence_cpu_s into the comparative export. Existing per-preparation evidence distributions cover only in-span evidence, whereas the summary totals also retain pre-call/postmeasurement evidence. This does not alter adoption mathematics.

## Source and reference preservation

All 467 frozen bindings match. Scientific src/scripts/configs, dependency files and tests/conftest.py are unchanged from the accepted executable. The af86589 protocol, proposal and original candidates remain unchanged. The actual imported repository modules in the retained check manifest all resolve to this worktree and match current bytes. Original A arithmetic, release chronology, pending-input target ordering, source/reference/initial identity checks and prospective thresholds remain satisfactory from the initial audit.

## Focused check provenance

Reused inherited scoped software evidence: `checks_correction/04_pytest.log`, 60 passed, exit0; no tests repeated in this re-review. `audit_e7e0df0.json` independently verifies all source/test/binding hashes, all84 imported repository module origins/hashes, all467 accepted bindings, current Python/package versions against the retained04 environment, exact lock versions and the empty transitive scientific/dependency/conftest diff. The retained environment uses Python3.12.14, NumPy2.5.3, SciPy1.18.1, CasADi3.8.1, pandas3.0.6, Matplotlib3.11.2, psutil7.2.2 and threadpoolctl3.7.0; actual NumPy BLAS/LAPACK is Accelerate and one thread was observed.

The first metadata-only audit invocation used the system Python without tomllib and failed before writing artifacts or loading numerical modules; it was corrected to the named workspace Python. No solver, plant evolution, genuine runner, campaign, reference regeneration or benchmark was executed.

## Required next step

Pin the narrow R2/R5 correction and reconcile its affected checks, then obtain targeted independent re-review. No other consequential implementation, mathematical, population, metric or source/provenance defect was found in this targeted audit.
