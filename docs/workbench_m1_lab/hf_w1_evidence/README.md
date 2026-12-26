# Retained HF-W1 verification evidence

`raw/` contains the frozen 17-trace matrix and its ledger. The original audit
stopped at the straight stock force-gap coverage check. The separately retained
diagnostic metrics and independent reader account for the entire original
matrix, including that miss. `stock/` is the prospective two-trace straight
supplement, with first-case readback recorded before the second case reservation.

From the repository root, verify the evidence using Python 3.12 and its standard library.
These commands read the journals without running a plant or controller.

```sh
evidence=docs/workbench_m1_lab/hf_w1_evidence
(cd "$evidence" && shasum -a 256 -c CHECKSUMS.sha256)
uv run --python 3.12.14 --no-project -- python -B "$evidence/independent/independent_readback.py" "$evidence/raw"
uv run --python 3.12.14 --no-project -- python -B "$evidence/independent/independent_stock_readback.py" "$evidence/stock"
```

The plot script uses Matplotlib 3.11.1 and the HF build described in
[Workbench usage](../README.md#hf-w1-slipx-headless-plant). It plots only
retained observations. `independent/one_step.py` takes the implementation
name (`original` or `patched`) and reproduces its corresponding optimizer-free
stock one-step readback in the appropriate pinned SlipX environment.
