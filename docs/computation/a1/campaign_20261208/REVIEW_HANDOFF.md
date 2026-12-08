Correction submitted for targeted re-review; see [CORRECTIONS.md](CORRECTIONS.md).
The initial review and49-pass provenance remain historical. Current corrected
software and environment evidence are in checks_correction/04_result.json.
Independent PASS must include environment_versions (python plus observed package versions).

# A1 campaign readiness handoff

Status: WORK_COMPLETE_PENDING_INDEPENDENT_READINESS. No genuine A1 dispatch.
Primary's [authorization](PRIMARY_AUTHORIZATION.txt) approves the unchanged
af86589 protocol/proposal, conditional on fresh-context independent readiness PASS.
The [binding](binding.json) overlays that authority; it does not rewrite the
historical proposal's closed execution flag. Exact candidate is the containing
implementation commit, supplied to the reviewer. Accepted V2 executable2d8697e,
acceptanceb8d3324, 467 bindings, original A1 candidates and historical evidence
remain unchanged.

Review new `experiments/a1/{campaign,runtime,metrics,analysis}.py` and
`tests/unit/test_a1_campaign.py`; reuse the pinned V2 scientific findings and
af86589 A/B/C checks. Focus on Primary section3, especially original A arithmetic,
real release/preparation chronology, pending input and target phases, full context
reconstruction, scientific stops, both capture layers and prospective criteria.
No scientific campaign, solver investigation, new ablation or numerical retry is
permitted during readiness. Do not change accepted scientific files.

`campaign.py` imports no numerical libraries before gate/owner/native checks. It
admits only the six approved ordered cases in the new one-shot output identity,
requires a pinned independent PASS plus matching source/binding hashes, and uses
the existing bounded supervisor. A failed A blocks B/C at that point; a scientific
candidate failure retains its raw evidence and permits unaffected cases. Nonzero
unexpected/runtime/integrity exits halt. Guard removal occurs only for this
supervisor's own marker during serial preflight, while its Python process remains
visible to other workloads. It restores the guard before dispatch. Unknown markers
remain blocking. Every worker must match its actual parent owner/claim.

`runtime.py` uses the unchanged V2 composition and original TrajectoryPlanner.
Scoped module-lookup aliases time original prefix construction/first capture and
return exactly original objects; aliases restore even on exception. The existing
release observer performs the second private capture/binding, then serializes its
owned evidence separately. A retains actual tracker.previous/legacy call. The
original AsyncRunner remains unchanged, strict model-handoff stopping is enabled,
and invalid preparation/slack/rejection/fallback stops preserve append-only evidence.
Original optimizer output is synced before gain/packet work.

Both capture layers plus prefix creation enter predictor and complete-preparation
wall/CPU costs. Complete preparation is its measured span minus explicitly timed
evidence serialization/payload-copy spans plus pre-call capture. Postmeasurement
timing-record writing is excluded from that span and included in overall evidence
cost/worker wall. Raw measured preparation includes within-span recording but not
pre-call evidence serialization or postmeasurement cost-record output; it is not
the entire instrumented worker. Retain all these boundaries. Timer/bookkeeping
operations not explicitly subtracted remain charged to preparation. Experimental
A includes captures and checks absent from the historical production path: no
production-savings estimate is claimed. Cold setup is separate.

The analysis uses one rotating A/B/C pass over every stored recurring release,
recreates both captures within its paired cost timer, and asserts exact native A
state/input reconstruction. Truth access is after prediction and uses recorded
interpolation only, with no new plant evolution/solve. Known applications at target
precede return; new target feedback is excluded from input truth. Complete paired
and native populations, partial failures, original accepted node4 and all-six
trajectory errors, startup policy, censored coverage, sectors, physical diagnostics
and individual criteria are exported. Partial failed-source replays are retained
as supplementary; primary criteria use every completed source case, consistent
with the approved protocol and candidate-specific continuation rule.

49 non-driving checks passed; [log](checks/pytest.log) and
[source/preflight manifest](checks/result.json). Autouse guards prohibit solver,
plant stepping, reference generation and genuine AsyncRunner execution. Existing
A symbolic forecasts are permitted software checks. No cost/accuracy claim follows
from test duration. Reuse this result if exact dependencies/assertions match;
repeat only to resolve uncertainty. No production/default or SIM_READY_V2 change.

Reviewer deliverable: `readiness/REVIEW.md`, and `readiness/receipt.json` with
`disposition`, `reviewed_revision`, `execution_binding_sha256` and complete
`execution_source_sha256` for campaign.SOURCES. PASS requires no consequential
implementation/metric/provenance/resource defect. Otherwise give concrete fixes.
No genuine dispatch is allowed before PASS. Bounded readiness corrections are
authorized without another Primary round trip; pin/reconcile their exact content.
