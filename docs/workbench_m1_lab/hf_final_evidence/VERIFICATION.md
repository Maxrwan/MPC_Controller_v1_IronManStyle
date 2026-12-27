# Independent Engineering Review and focused Verification

Execution revision `100f523b1bd10e21ab89d7f1787368eba8ce61b2` was bound
before the first reservation. Its parent was Primary's accepted
`f83f96fcc667e6ca4dccfd45bef342b12a44f5b9`.

| Check | Result |
| --- | --- |
| Pre-execution Engineering Review | Independent reviewers inspected the effective L2 mapping and pinned source, receipt ordering, unchanged authority call, event endpoints, worker reservation and timeout behavior, streaming evidence gates and section rationale. The splice count was corrected before launch. The stitch observer was changed to let the frozen activation execute before sampling diagnostic residuals. Compile checks covered all five declared compositions. A mocked nonzero exit and timeout each archived partial bytes and prevented any subsequent reservation. |
| Pre-execution verification | Three plant checks and three runner checks passed. The optimizer-free certificate passed, including both measured stiffness mappings, all 9,266 force stages, production receipt and seam readbacks, and each configuration's 1 ms vs 0.5 ms comparison. The packaged frozen controller and reference passed their manifest checks. |
| Independent post-execution Engineering Review | Two independent readers checked the Stage 1 journal and ledger. C1, C2-SPOOL and C2-OPEN shared the first three prepared states, controls and seeds. OPEN differed from SPOOL in differential only. All 632 intervals and 633 states through 3.000 s, 20 admitted solves, 19 activations, 275 applications and nine expected lease cuts were reconciled. The second-stitch sampled/exact OPEN yaw residual pair was −0.353193/−0.331821 rad/s. Force residual stayed below 1 µN. The reviewers reproduced the post-terminal NumPy boolean serialization failure and upheld STOP. |
| Independent force, time and prediction readbacks | Independent wheel rotation recovered body force to 8.88e−16 N, with worst per-substep yaw-state RK4 closure of 2.22e−16 rad/s in the separate audit. The readers reconciled complete progress, authority, native history and the absence of later reservations. The compared ranges are 0–3 s and 0–8.55562 m against C1, and 0–0.302461482 s and 0–0.78166 m against C2-SPOOL. |
| Workbench preservation | 24 Workbench objective, treatment, native replay and SID checks passed. The first run lacked the ignored historical NMPC replay fixtures in the high-fidelity checkout. A partial path substitution then failed the fixture root guard. The passing run supplied both the retained fixture root and its runs subdirectory from the existing NMPC lab checkout in the test process only. No fixture was regenerated and user-facing source did not change. |
| Frozen and historic assets | 93 existing evidence manifest entries passed across HF-W1, HF-W2, HF-W3, HF-W3 numerics and HF-W3-R1. Existing reference, frozen controller assets, original plants, Workbench worker and UI files are byte-identical to the accepted base. The frozen M1 tag still peels to `11ee315b0653213df494230d1fab8b28829b5550`. |
| SlipX provenance | The local checkout is exactly `468490f5cf46386ad9fce463336deedd559b6912` plus the tracked HF-W1 patch. The three changed source files match the archived patched build source. The certificate binds the local extension SHA-256 `75b41da0956d582bdf648596b304d961055e3a8f9414fbe400e482a40d44d39e`. |
| Final artifact verification | The raw compressed file round-trips to the ledger's uncompressed SHA-256. Its last state is 3.000 s, followed by the retained error, with no summary. The metrics and figures were regenerated from read-only journals. The new package has a complete checksum manifest. |

The smoke journal supports the differential isolation finding. Formal
verification applies to the evidence, preflight and preserved source
bindings. The campaign stopped before revised-vehicle closed-loop testing.
Existing tests do not cover the newly composed worker's terminal JSON
serialization. Target that path before any separately authorized launch.

## Focused check entry points

Run in the pinned Workbench/HF-W1 environment.

```sh
PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python -m pytest -p no:cacheprovider -q \
  tools/apex_workbench/m1_lab/higher_fidelity/wfinal/test_plant.py \
  tools/apex_workbench/m1_lab/higher_fidelity/wfinal/test_runner.py
```

The Workbench tests were `test_m2_inspection.py`, `test_m3_treatments.py`,
`test_scratch_replay.py` and `test_sid_offline.py`. For the retained replay
fixture, point the imported `tools.apex_workbench.nmpc_scratch` object's
`OUTPUT` to the existing NMPC laboratory's
`results/apex_workbench_nmpc_lab_v1` directory and `RUNS` to its
`runs` child before calling pytest. The default paths are used by the
application.

[Exact artifact checksums](CHECKSUMS.sha256) · [Readback commands](README.md)
