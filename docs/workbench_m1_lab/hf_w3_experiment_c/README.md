# Experiment C retained evidence

The two journals, exact-source qualification, reservation ledger and independent
readback are retained here. Every native time is in nanoseconds. The
reproducible entry point is
`tools.apex_workbench.m1_lab.higher_fidelity.w3.runner` in the isolated Python
environment described in HF-W1, with the frozen M1 wheel and Workbench
dependencies installed. `qualify` is optimizer-free. The campaign takes a
fresh output directory, the reviewed Git revision and its exact-source
qualification JSON. This record has consumed its two smoke attempts.

The read-only `summarize.py <folder>` reads the journals with the same
reference support, computes metrics, and renders the comparison plot. It
requires the Workbench environment and Matplotlib. Verify all artifacts with
`shasum -a 256 -c CHECKSUMS.sha256` from this directory.
