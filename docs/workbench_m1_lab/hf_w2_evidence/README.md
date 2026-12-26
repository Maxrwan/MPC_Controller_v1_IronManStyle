# HF-W2 qualification evidence

Read back the stopped campaign from the repository root.

```sh
hf_evidence=docs/workbench_m1_lab/hf_w2_evidence
(cd "$hf_evidence" && shasum -a 256 -c CHECKSUMS.sha256)
uv run --python 3.12.14 --no-project -- python -B \
  "$hf_evidence/independent_gate.py" . "$hf_evidence"
```

The checker consumes retained observations and the pinned source. It starts
no plant simulation and no controller. The [qualification producer](../../../tools/apex_workbench/m1_lab/higher_fidelity/w2/qualify.py)
uses Python 3.12.14, the installed M1 wheel and ordinary frozen Workbench
dependencies, and the HF-W1 patched SlipX wheel in a separate environment.
From the root with those packages available, run
`PYTHONPATH=. python -m tools.apex_workbench.m1_lab.higher_fidelity.w2.qualify NEW_DIR`
to regenerate the reference and repeat only the optimizer-free qualification.
Exit 2 records the failed gate. The controlled 100 ms maps are fixed-input
numerical diagnostics. The separate ledger records closed-loop consumption.

The original harness attempt and partial SHA-256 values are retained.
The reference and SlipX configuration compare byte for byte between that
attempt and the fully recorded qualification, so the matching files are
stored once. The derived SlipX files retain the HF-W1 upstream
[license](../../../tools/apex_workbench/m1_lab/higher_fidelity/upstream/LICENSE) and
[notice](../../../tools/apex_workbench/m1_lab/higher_fidelity/upstream/NOTICE).
