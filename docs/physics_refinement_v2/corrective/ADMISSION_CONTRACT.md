# Optimizer-output initial-progress restoration, version 1

Status: implemented; WORK_COMPLETE_PENDING_REVIEW. Reviewed mathematical candidate:
`88ddfe3483fdc5c8a5096c4c1f666f687ac318cc`. Primary accepts the mathematical direction
for continued synthetic development, not scientific freeze. The known initial
state is the exact supplied NLP input: startup state, or the
unchanged predictor output on recurring preparations. It is not a replacement
with release/application truth. This contract changes optimizer-output admission
only; it does not change a vehicle equation, canonical
state convention, solver tolerance, measured state or launch location.

## Admission sequence

1. Copy the numeric solver decision into owned float64 storage. Reject malformed,
   complex or nonfinite decisions. Preserve the original shape, finite numeric
   values and float64 little-endian byte representation in
   `optimizer_output_admission`. Nonfinite rejected numeric values retain their
   bits without emitting invalid JSON. Complex/non-numeric values are rejected;
   diagnostics explain the rejection. No solver-owned array is overwritten.
2. Require the original NLP parameter initial state to equal the known canonical
   state. Evaluate the **unmodified** decision using the original `problem.evaluate`
   and original variable/constraint bounds. Preserve the original feasibility
   policy: constraint/equality tolerance 1e-6 and variable-bound tolerance 1e-8.
   Require finite objective/constraints. A raw failure cannot be rescued by repair.
3. Only if those checks pass and the first progress discrepancy is within the
   existing equality tolerance, copy the decision and set **index 4 only** to the
   exact known initial progress. Every other state coordinate, later progress
   node, control and slack remains unchanged. Near the s=0 lower bound, the raw
   negative discrepancy must also satisfy the tighter existing 1e-8 m variable
   tolerance; the 1e-6 m equality tolerance is not permission to admit -1e-7 m.
4. Independently call the original NLP evaluator again on the copied decision,
   with the **same parameters and bounds**. Recheck all constraints, variable
   bounds and the initial six-state equality at the unchanged tolerances. Require
   the restored initial-progress equality residual to be exactly zero. Reject if
   restoration makes a previously tolerable shooting residual exceed tolerance.
5. Check downstream canonical and physical domains without repairing them:
   exact nonnegative progress at every nominal/RK4 evaluation state; the existing
   packet nondecreasing-progress tolerance 1e-9; finite states/domains; the existing
   dynamic-speed tolerance 1e-10 m/s; original actuator limits; axle loads >1e-9 N;
   original tire-demand domain; and the existing physical Frenet denominator.
   Original NLP evaluation still checks its stronger denominator/load constraints
   and every RK4 stage at the original feasibility tolerances. Reject any remaining
   domain failure, including a tiny invalid later progress node. The only repair
   remains the first progress coordinate.
6. Store/use the accepted copied decision for warm start, packet construction,
   gain preparation and tracking. Keep original solver statistics unchanged; the
   admission record separately reports raw/restored objective and feasibility,
   restoration values/reason and downstream-domain outcome. `diagnostics()` owns
   a detached copy of this record so callers cannot mutate the retained output.

The original solver status is not proof of admission. A rejected successful
solver result keeps `Rejected_invalid_optimizer_result` and no controller solution.
The existing fallback/application rules are unchanged. V2 scientific runs still
stop rather than claim qualified fallback recovery.

## Retained failure regression

The preserved packet has first progress **-5.447932501988259e-55 m** with known
initial progress 0. The raw decision is numerically feasible; downstream canonical
validation still correctly rejects that negative reference. The new admission
copy restores only its first progress to 0, re-evaluates the NLP, and permits
packet/gain construction, tracker update and a single existing 5 ms NumPy RK4
regression step. The original failed packet/evidence remains unchanged.

Important evidence limit: the original failed run saved its packet states and
controls, not the complete solver decision/slack matrix. The regression fixture
copies those recorded states/controls and explicitly supplies zero admissible
slacks for replay. It is **not** claimed to reconstruct the original complete
IPOPT output. The exact failing coordinate and downstream mechanism are retained.
New admissions now record the entire numeric solver decision before restoration.

Focused tests include valid zero/positive progress, numerical initial residuals,
material negative progress, oversized positive discrepancy, raw-feasibility
failure, a raw-feasible/restored-infeasible shooting case, strict canonical/speed/
packet rejection, malformed/complex output, mismatched known initial parameters,
owned diagnostics, and retained startup→packet→gain→tracking/plant-domain checks.
No full lap, new reference optimization or replacement campaign is run here.

## Scientific scope preserved

| Component | Retained foundation/status |
|---|---|
| Front force rotation and CG Newton-Euler balances | Established mechanics, unchanged |
| Reduced Magic Formula functional form | Literature-supported approximation, unchanged |
| Friction-circle combined-force scaling | Hybrid engineering approximation, unchanged |
| Shape/stiffness/friction values | Synthetic assumptions, not identified tire coefficients |
| Projected normal-load-proportional body-x allocation | Accepted provisional synthetic choice; not an identified drivetrain |

The 13 source/configuration members in the prepared plan are byte-identical to
88ddfe3, including both independent force models, tire law, reference preprocessor,
NMPC formulation/cost, TVLQR, nonlinear predictor and packet semantics. Full
preparation timing includes the added admission checks; this task performs no
new timing qualification or computational optimization.
