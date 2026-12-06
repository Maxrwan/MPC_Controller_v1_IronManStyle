# V1 optimizer-output admission correction

Primary authorizes this narrow correction to reviewed34805cb. The mechanism is selectively ported
from `2d8697ed5ccb0decc8ec02979328808ae48e1c74:src/apex/control/mpc/admission.py`.
No PhysicsV2 model/formulation is imported. The original V1 equations, bounds, controller/solver
options, terminal schedule, parameters, TVLQR, trajectory authority and canonical validators remain.

1. Before solving, retain owned exact NLP initial state, full parameter vector and warm-start guess.
2. Preserve the raw solver decision, shape and float64 little-endian bits. The solver adapter also
   retains raw x/g/objective evidence when its existing success/finite/feasibility policy rejects.
   Original result status/success/solution=None behavior and original statistics remain intact.
3. Verify real, correctly shaped finite output and parameter initial-state equality. Independently
   evaluate raw output with the original NLP/bounds and the owned parameter snapshot: constraint/
   equality tolerance1e-6, variable tolerance1e-8. Raw infeasibility cannot be repaired.
4. Restore only first-state progress, decision index4, to the exact known NLP initial progress if its
   discrepancy meets the unchanged tolerances. Recurring input is the original nonlinear predicted
   handoff state. It is never replaced with future plant truth. Other states/nodes/controls/slacks
   retain exact values. Measured feedback is never clamped.
5. Reevaluate the entire candidate using the same parameter snapshot, equations and bounds. Require
   exact initial-progress equality and existing canonical/physical/RK4/packet domains. Reject any
   failed raw/restored check; no tolerance, solver or corridor relaxation occurs.
6. Use the admitted copy consistently in solution/warm start, prediction, packet and gain preparation.
   Reject mutation of the original solver request. Expose detached diagnostics. Last prediction
   retains request and raw/admission evidence even if later gain/packet preparation fails.

The historical7d25347 failure and consumed claim are immutable. Regression fixture
`tests/fixtures/sim_ready_v2_corrective/startup_failure.json` preserves genuine original6x9states,
2x8controls and full2x9slacks, repacked into88decision coordinates. Historical full NLP parameters
were not saved: preview/state/previous input and terminal matrix reconstruct them under V1. This
classification is explicit; the fixture is not a new solve or a claim of original parameter-byte identity.

Diagnostic nonfinite floats are encoded as `apex.ieee754/1` objects with original float64 byte hex;
this is an evidence serialization extension only, never a controller input or admitted numeric repair.
The new replacement is separately bounded by `configs/sim_ready/v2/corrective/replacement_smoke.json`.
Independent readiness and focused Verification are prerequisites. The old --smoke claim stays consumed;
--replacement-smoke uses a different exclusive ledger. A failed replacement cannot be retried.

The sole replacement subsequently passed on144e82b after independent readiness and focused
Verification. Both claims are now consumed. Full numerical disposition and exact receipts are in
../VALIDATION.md; no additional dispatch is authorized.
