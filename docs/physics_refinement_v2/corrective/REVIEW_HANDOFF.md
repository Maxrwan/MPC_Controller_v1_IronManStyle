# Independent Engineering Review handoff

**Requested outcome:** independent review of the corrected implementation on
`codex/physics-refinement-v2`. Status is WORK_COMPLETE_PENDING_REVIEW. Primary has
accepted the force-rotation/reduced-MF/circle/synthetic direction as provisional;
no scientific freeze, replacement case execution or computational work is authorized.

Review target: the containing delivery commit, with exact SHA/URL in the delivery
message, based on reviewed 88ddfe3483fdc5c8a5096c4c1f666f687ac318cc. The machine
[validation record](validation_record.json) binds source/test/configuration/fixture
hashes and logs. Review immutable Git contents, not a moving working tree.

## Admission questions

- Confirm raw feasibility uses unchanged 1e-6 constraint and 1e-8 variable tolerances,
  plus the exact known NLP initial state; restoration cannot rescue raw infeasibility.
- Confirm only decision index 4 is assigned from that initial state. Check ownership:
  original solver array, measured state and other decision entries are unchanged;
  original numeric output and both evaluations remain inspectable in diagnostics.
- Confirm original NLP and original bounds are independently evaluated after
  restoration, with the same parameters; full initial equality is rechecked and
  restored progress equality is exactly zero. Inspect the raw-feasible but
  restored-infeasible regression to ensure the second evaluation is consequential.
- Confirm all other canonical/packet/physical-domain failures reject, including
  nonfinite/complex/malformed outputs and low-speed/remaining invalid progress.
  Check restored warm-start/packet/gain/tracker use and unchanged authority.
- Inspect the exact retained negative-progress fixture and its provenance limit:
  original packet states/controls are real; zero slacks are supplied for regression,
  not claimed as original IPOPT slacks. Inspect the preserved original failure.

## Scientific and integration questions

- Compare all unchanged mathematical sources/parameters against 88ddfe3. Keep the
  five foundation categories in ADMISSION_CONTRACT.md distinct. The allocator is
  provisional synthetic, not identified drivetrain behavior.
- Confirm one common Planning-derived physical initial state at s_abs=0 for G5/E5,
  reset warm/buffer state and previous command, unchanged reference line/body speed,
  no startup shift and no hidden extra online reference solve.
- Confirm the original adoption/stop thresholds. Resolve the “prediction RMS”
  operational definition **before** replacement authorization; do not infer that
  passing the nominal-reference defect gate proves closed-loop improvement.
- Inspect the distinct execution-disabled GUI preset, pure snapshot, no numerical
  imports/run handler, prepared main-GUI patch and target identity. V1 artifacts
  remain historical; external Simulation and Pi integration are still incomplete.
- Inspect the minimum gamma2 proposal separately. Do not interpret conservative
  windows, a static solver test or a GUI test as near-limit/Pi/physical qualification.

## Reproduction (tests only)

Use a fresh checkout of the candidate, its existing numerical environment and no
conflicting measurement workload. The following are correctness tests, not new
replacement cases:

```sh
VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=.:scripts:src .venv/bin/python -c \
'from threading_study.config import configure_accelerate; configure_accelerate(1); import sys,pytest; raise SystemExit(pytest.main(sys.argv[1:]))' \
-q tests/unit/test_optimizer_admission.py tests/unit/test_physics_v2_preparation.py \
 tests/unit/test_mpc.py tests/unit/test_nlp_snapshot.py tests/unit/test_trajectory_tracker.py \
 tests/unit/test_physics_v2.py tests/unit/test_physics_v2_reference.py \
 tests/unit/test_async_chronology.py tests/unit/test_latency.py \
 tests/unit/test_committed_prefix.py tests/unit/test_committed_prefix_runtime.py \
 tests/unit/test_fixed_handoff_contract.py

VECLIB_MAXIMUM_THREADS=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false PYTHONPATH=. \
 tools/apex_workbench/.venv/bin/python -m unittest discover \
 -s tools/apex_workbench/tests -p test_physics_v2_panel.py
```

The GUI test needs the existing Streamlit Workbench environment; no new dependency
is installed by this task. `git apply --check` for `workbench_gui.patch` was performed
on the independently owned GUI checkout; do not apply it there as part of read-only
review. The standalone page on this candidate is already available for inspection.

## Exit / authority

Return an independent PASS or concrete corrections against the exact candidate.
Even PASS alone does not consume or authorize a new experiment. Primary must
separately authorize replacement execution, approved metrics and fresh case
identities/budgets after review. Keep original failed evidence, do not retry to
remove adverse outcomes, and do not promote a release or start computational
Tracks A/B from this handoff. This delivery claims neither independent review
completion nor VERIFIED_AWAITING_ACCEPTANCE.
