# A1-CT Verification and evidence handoff

**Engineering Review PASS. Verification PASS. VERIFIED_AWAITING_ACCEPTANCE.**
These dispositions qualify the engineering evidence. The two nominal scientific
stops and the unfavorable comparative and disturbance results remain in force.

| Evidence identity | Revision or artifact |
| --- | --- |
| Accepted A1-JIT experimental base | `c4976f8b94eb28d651d95522d8dc8afdb42a6097` |
| Exact executable for all ten simulation claims | `3352ee0bde3a3a022dedc4011fab30807b58a91d` |
| Corrected offline analytical readback | `cbdc03d75967f21e1bfd6bb024eca14f85056e72` |
| Exact-clock and terminal-attempt readback | `3ce171d71690687d502f35e93bf162353039b3a3` |
| Accepted scientific source | 467 checked bindings and both protected references |
| Archive identity | 84,609,688 bytes, 157 verified member hashes |
| Archive SHA-256 | `3b35ac0a85a50547b2588684325f72b5ace9b5f807db5fb8f95d34b99141fba9` |

## Review and closeout

- The original numeric outputs bind ten one-use attempts to the pinned harness
  revision, including two scientific stops and two genuine disturbance runs.
  The open scientific questions are recorded in the [report](REPORT.md).
- Forty-one focused predispatch checks passed. They exercised the release-frequency
  and graph identity, logical timing under zero/injected/measured conditions,
  original-to-suffix alignment, gain indexing, packet protections, recorder
  diagnostics, scalar Riccati identity and ordered scaled-transition calculation.
  The pinned startup separately checked the 467 bindings, actual SINGLE and
  condition, reference and preceding-input identities.
- Retained readback reconciled 2,160 original solver calls with their optimizer
  observations, 2,145 accepted recurring handoffs and the durable terminal prefixes.
  All reconciled results retained raw feasibility and the admitted initial
  progress identity. The exact-clock audit confirmed three native oracle receipts,
  common graph and configuration, and the published and unpublished plan histories.
  Counts exclude preparation-only oracle checks.
- The independent reviewer sampled 47,031 checks across the ten histories,
  including 40 raw optimizer/admission requests, 60 interior AD/FD comparisons,
  28,530 same-authority energy decompositions, 60 same-state handoff energy and
  fixed-weight checks, 70 normalized gain-grid witnesses and 6,339 product-boundary
  checks. The two disturbance windows reconcile to their own nominal trajectories.
  The reviewer raised one reporting issue on the terminal unpublished preparations.
  The [supplemental readback](parity_readback.json) now gives their original
  timings, slack, iterations and admission, separately from the prepared-history
  distributions. All concerned observations remain in the archive.
- Gain reconstruction matched the original recorded schedules. Maximum Bellman
  identity residual was (5.46\times10^{-12}). One startup derivative stencil per
  case is rightfully censored at the canonical (s=0) boundary. The original
  analysis reader failure and its traceback remain in `readback_attempt01/`.
  An archival-only interpreter mismatch survives in `packaging_attempt01/`.
  Both were reconciled from original data with the pinned runtime. There was no
  replacement simulation, compiler rerun, numerical optimization or target testing.

Final delivery also passed the repository lint rules for the A1-CT files. Three presentation-only lint changes named the existing release-key function and wrapped two unchanged diagnostic strings. The evidence applies to the original computation and readback.

The independent review bound the following deliverables by SHA-256.

- Reviewed report `87e3a6b98e48ce339b448b32ff0f4d77591d963848b385182321008039d1b83d`. Delivery removes one blank trailing line. [REPORT.md](REPORT.md) `9955e267f9c72cb09fd393fbad8193a79e0500d98147d2b6a44c5224b25ac043`
- [analysis.json](analysis.json) `71bb3b3a46f1db24d0a59fe5efb889f382bc4927baedc4e2fee14dbeb6eab7ac`
- [parity_readback.json](parity_readback.json) `df2610dc513fa298df4dbb58e21aaaa69c5a4d06fe8c52d2bc74951e92e01951`

## Resources and artifacts

The [ledger](ledger.json) reports 987.417 s for the simulation phase including
selection, compilation and cleanup. Worker clocks stayed within their individual
900 s caps. Native compiles and links stayed within the 300 s per-build watchdog.
Focused tests took 40.97 s. The original and corrected analysis workers took
81.726 s and 108.731 s. Formal verifier readback took 4.947 s. Exact-clock parity
readbacks and the independent audit took less than 15 s combined. Archive creation
and member rehash took 10.693 s. This accounts for less than 1,250 s of the
5,400 s experimental worker allowance including compilation and analysis. The
lowest supervised free-space observation was 13,838,565,376 bytes, above the
1 GiB floor. The preserved raw, documented delivery and new Git objects together
remain below the 1 GiB experimental storage allowance.

Read the [protocol](PROTOCOL.md), [report](REPORT.md), [comparison data](analysis.json),
[disturbance selection](disturbance_selection.json), [Verification receipt](verification.json),
[figure set](figures/), and [archive manifest](evidence_manifest.json).
The original histories, raw backend decisions, admission records, native build
receipts, stop diagnostics and full per-packet control-theory calculations are
in the [retained archive](retained_evidence.tar.gz).

To reproduce the offline analyses in a disposable checkout, restore the archive
below `results/computational_a1_ct/` and keep the preserved receipt and readback
directories. Use the pinned Python 3.12.14 environment, and select a separate
output copy before recomputing any derived files.

```sh
export PYTHONPATH="$PWD:$PWD/scripts:$PWD/src"
export PYTHONDONTWRITEBYTECODE=1
export VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$APEX_PYTHON" -B -m experiments.a1_ct.campaign analyze
"$APEX_PYTHON" -B -c 'from threading_study.config import configure_accelerate; configure_accelerate(1); from experiments.a1_ct.verification import audit; audit()'
"$APEX_PYTHON" -B -c 'from threading_study.config import configure_accelerate; configure_accelerate(1); from experiments.a1_ct.parity_readback import main; main()'
```

Pending Primary acceptance and the separately collected hardware benchmark.
Physical integration, operational adoption, target replay and production freeze
remain deferred.
