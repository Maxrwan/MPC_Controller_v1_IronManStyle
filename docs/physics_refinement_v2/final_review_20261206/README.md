# Final Engineering Review — CHANGES_REQUIRED

Independent [review](independent/REVIEW.md) and [receipt](independent/receipt.json)
cover delivery `48897b200e7218253b6cdd30527b9bcc4751844b`, scientific source
`2d8697ed5ccb0decc8ec02979328808ae48e1c74` and historical baseline
`48adbdf64d492592d15e23c917aca71fa58aa8a5` on `codex/physics-refinement-v2`.

**Blocking finding ER-01:** the producer narrative says two urgent P3 releases;
complete retained histories show **six**, comprising two immediate and four
deferred after busy triggers. The original `analysis.json` correctly records six.
The independent reviewer reconstructed all 11 raw arrays from P3's 2,154 complete
journal records and matched the six actual urgent preparation IDs.

Minimum required correction is consistent reporting of six urgent releases,
two immediate/four deferred, in the following exact reviewed locations:

- `docs/physics_refinement_v2/gamma2_20261205/RESULTS.md:203`.
- `docs/physics_refinement_v2/FORMULATION.md:41`.
- `docs/CODEX_HANDOFF.md:15` at reviewed revision 48897b2.

The numerical histories, raw counts, metrics and original worker exits must remain
unchanged. This finding needs no source correction, CACHE retry, P4 execution,
new lap, propagation or experiment. The reporting error does not itself invalidate
the run or establish a tracker miss; it prevents an accurate final scientific
reporting/selection handoff as written.

Under [Primary's explicit stopping condition](PRIMARY_AUTHORIZATION.txt), stop
with CHANGES_REQUIRED. The candidate reports are not corrected in this review
delivery. Only this review record and the current handoff status are added.
The rest of independent final review remains uncompleted, as itemized in the
receipt. All 467 bound source/configuration/test identities were checked; that
partial identity success is not a full Engineering Review PASS.

Formal Verification did not start, since its conditional gate requires review
PASS. No correctness test was repeated; no solver, reference generation, numerical
campaign, source change, freeze, promotion, A1 or deployment occurred. After an
authorized reporting correction, the reviewer must finish the remaining review
against the corrected exact delivery before any conditional Verification.
