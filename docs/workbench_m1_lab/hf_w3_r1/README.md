# HF-W3-R1 diagnostic evidence

[Diagnosis and proposed replacement gate](../HF_W3_R1_DIAGNOSIS.md) ·
[Predeclared comparison](PROBE_PROTOCOL.md)

- `replays.csv` and `probe_ledger.jsonl` record the four open-loop traces
  and their budget. Command columns describe the input used to reach the row,
  with the neutral reset command at time zero.
- `metrics.json` records six-state replay readback, the stage moment and
  force audit, and the activation residual decomposition. A packed reset or
  final RK-stage sample uses `stage_sample_columns`. C1 moment samples
  contain front/rear (xF_y) and net body (F_x,F_y), in that order.
- `tire_grid.csv` records front and rear contact-scale sweeps. For each axle
  use the common sign of the SlipX coordinate. The V2 calculation uses the
  opposite alpha input and retains its returned lateral-force sign. Load
  points are the two observed extremes and the SlipX nominal load. Demand
  points include zero and the extrema of the observed absolute
  wheel-frame force to normal-load ratio. The grid compares the tire laws at a shared contact demand.
- `yaw_diagnosis.png` plots the common retained interval and two diagnostic
  replay treatments. The nearly coincident V2 replay is available in the CSV.

The base is `924e43270ceb60c12f1ed03dba8be98af2fde44d`. The retained
journals pass the HF-W3 C manifest. Analysis uses the frozen M1 1.0.1
installed assets and the pinned HF-W1 SlipX build on macOS ARM64,
Python 3.12.14. The build archive uses SlipX
`468490f5cf46386ad9fce463336deedd559b6912` with the checked-in
`apex-l2.patch` (SHA-256 `1cae7f61dd891b849bed0eb71ea81bb81d5266b42e342337c37166e6948b5668`).
The resulting wheel SHA-256 is
`f8de6e2df5f355143bcda89dad8a2ed94715c3119f820ae43adae7dc8ae6f136`.
See the [HF-W1 environment record](../hf_w1_evidence/build.txt).

From the repository root, verify the two sets of artifacts and regenerate
the reader outputs using the previously saved traces. Substitute the
pinned environment's Python if it is outside the active environment.

```sh
evidence=docs/workbench_m1_lab/hf_w3_r1
(cd docs/workbench_m1_lab/hf_w3_experiment_c && shasum -a 256 -c CHECKSUMS.sha256)
(cd "$evidence" && shasum -a 256 -c CHECKSUMS.sha256)
readback=$(mktemp -d)
cp "$evidence/replays.csv" "$readback/"
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 \
  python "$evidence/analyze.py" "$readback"
cmp "$evidence/metrics.json" "$readback/metrics.json"
cmp "$evidence/tire_grid.csv" "$readback/tire_grid.csv"
```

The `--replay` option documents how the four dynamic diagnostic traces
were generated. The verification command above reads their saved results.
