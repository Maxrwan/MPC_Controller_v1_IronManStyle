# HF-FINAL retained evidence and reproduction

[Result](../HF_FINAL_RESULT.md) · [Prospective protocol](../HF_FINAL_PROTOCOL.md) ·
[Parameter register](../HF_FINAL_PARAMETERS.md) · [Engineering review and verification](VERIFICATION.md)

- `qualification.json` binds the reviewed execution revision, input hashes,
  measured parameters of both new variants, native receipt and numerical
  checks.
- `ledger.jsonl` records the one reservation, worker exit, stage outcome and
  prospective stop. The remaining four stages are unreserved.
- `1-open-smoke.jsonl.gz` holds the original compressed journal, including its
  terminal state and failure. Its decompressed SHA-256 is
  `7ad30a819f78b1e873a8e989e2761787fc434040184bd9277917574b85864130`.
  `1-open-smoke.stderr` retains the original traceback.
- `analysis.json` and figures are readbacks of this journal plus the two
  original HF-W3 C journals. No historic journal is duplicated here.

Use Python 3.12.14, the frozen APEX Control 1.0.1 wheel and the pinned
HF-W1 SlipX source and patch. The campaign used macOS ARM64 and a local
installation of SlipX 0.3.0 from the patched checkout, whose native
extension hash is recorded in the certificate. The separate archived
HF-W1 wheel is a different build of the pinned source. Its native binary
has a different hash. Rebuild from the pinned source for new environments
and record their binding. [Workbench setup and HF-W1 build](../README.md)

Regenerate the figures without running a controller or advancing the plant.

```sh
(cd docs/workbench_m1_lab/hf_final_evidence && shasum -a 256 -c CHECKSUMS.sha256)
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
python -m tools.apex_workbench.m1_lab.higher_fidelity.wfinal.evidence \
  docs/workbench_m1_lab/hf_final_evidence /absolute/fresh/readback
```

The exact reviewed execution source is
`100f523b1bd10e21ab89d7f1787368eba8ce61b2`. In a clean checkout of that
revision, the prospective entry points are

```sh
python -m tools.apex_workbench.m1_lab.higher_fidelity.wfinal.runner qualify /absolute/new-qualification.json
python -m tools.apex_workbench.m1_lab.higher_fidelity.wfinal.runner campaign \
  /absolute/fresh/campaign /absolute/new-qualification.json 100f523b1bd10e21ab89d7f1787368eba8ce61b2
```

Qualification is optimizer-free. The campaign command is a provenance
record for the authorized attempt and requires separate authorization
for any new closed-loop use. The original revision contains the
documented terminal serialization defect.
