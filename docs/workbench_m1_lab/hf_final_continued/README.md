# HF-FINAL continued campaign evidence

[Scientific report](../HF_FINAL_CLOSURE.md) ·
[Continuation protocol](../HF_FINAL_CONTINUATION.md) ·
[Independent review and verification](VERIFICATION.md)

The continued ledger starts with the exact original failed Stage 1 ledger
bytes. It appends retrospective scientific acceptance, the corrective
execution binding and the four remaining reservations and outcomes. The
Stage 1 archive, stderr and optimizer-free qualification are retained once
in [the original package](../hf_final_evidence/README.md).

The archive manifest lists compressed and decompressed SHA-256 values. The
SlipX full lap gzip stream is split into three ordered byte parts solely for
repository transfer. Concatenation restores the complete gzip journal.
The native state at each terminal endpoint and the interpolated logical
crossing are separate records.

## Read-only reproduction

Run from the repository root in the pinned Python/SlipX Workbench environment.

```sh
evidence=docs/workbench_m1_lab/hf_final_continued
(cd "$evidence" && shasum -a 256 -c CHECKSUMS.sha256)
hffinal_replay=$(mktemp -d)
cp docs/workbench_m1_lab/hf_final_evidence/1-open-smoke.jsonl.gz "$hffinal_replay/"
cp "$evidence/"*.jsonl.gz "$hffinal_replay/"
cat "$evidence/"4-final-lap.jsonl.gz.part0[123] > "$hffinal_replay/4-final-lap.jsonl.gz"
shasum -a 256 "$hffinal_replay/4-final-lap.jsonl.gz"
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  python -m tools.apex_workbench.m1_lab.higher_fidelity.wfinal.evidence "$hffinal_replay" "$hffinal_replay/figures"
cmp "$evidence/analysis.json" "$hffinal_replay/figures/analysis.json"
```

The command uses saved journal data. The historical execution used
`continue-campaign` at `10b227236b8f0cc7d0e5c5bc6d47c31cc13795d2`
with the original live ledger under the shared Workbench lease. The consumed
ledger cannot be continued again. A future closed-loop launch needs its
own authorization and ledger.
