# SIRL-W2 — physics-constrained squared-velocity backend

**WORK_COMPLETE_PENDING_REVIEW. Implemented and software-tested; velocity-learning efficacy
is UNTESTED. No new controller-in-the-loop experiment ran.**

Implementation: `41aeeb5aca77d84d073fbb83bd800a6ad5b8d21f` on `codex/sirl-w1`.
Reviewed predecessor: `baedcdebf4f9ecaa7c959aa0aefb950f6137623c`.
Frozen controller/loader/model: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
The final containing evidence/report commit is supplied after push.

## Implemented formulation

```text
z_commanded = v_original² - Phi_v w_v
v_commanded = sqrt(z_commanded)
a_t = z_commanded' / (2q),  q = d(path arc length)/d(centerline station)
```

One regularized fixed-geometry QP fits a bounded, nonnegative desired squared-speed reduction.
Velocity weights are separate from lateral weights and have units m²/s². The initial basis
reuses W1's 310 periodic cubic functions at approximately 0.5 m spacing. Nonnegative coefficient
increments are a conservative sufficient restriction for reduction-only reconstructed fields;
whole-interval squared-speed, asymmetric acceleration/braking, curvature, steering-rate and
aggregate grip-surrogate constraints remain. Gain 0.25, eta 0.01 and per-update reduction ceiling
0.25 m²/s² are explicit research settings. The combined vehicle problem is not claimed convex.

The actual serialized/reloaded speed is checked independently, including original/previous
ceilings, interpolation error and C1 seam continuity. Export uses the existing loader's polynomial
format, with local refinement and stable knot placement; it does not change the velocity basis.
Derived tangential acceleration is **not** written into `a_ref_mps2`. Existing omitted/zero
force-over-mass pseudo-reference semantics remain. See [mathematics and assumptions](MATHEMATICS.md).

The [offline preparation API](../../experiments/sirl/velocity/prepare.py) composes demand,
QP and admission, writing a proposal, no-op or rejection. It cannot execute a controller or
retain a scientific iteration. Disabled, lateral-only, velocity-only and combined reference
modes are explicit. Velocity updates fix lateral geometry. Basis changes require zero reset;
there is no coefficient transfer or unrestricted simultaneous adaptation.

## Signal, reuse and software evidence

One utilization-excess signal requires two eligible comparable full laps, repeatable lateral
error, adequate realized speed tracking and curved-path demand. Its provisional utilization
target is 0.8. Speed error or steering activity alone cannot trigger slowing. Tire utilization
and force-derived acceleration are labelled synthetic diagnostics; physical force/utilization
estimation is absent.

Read-only reuse of the two actual W1-B mismatch baselines gives **zero active learning stations**
and zero desired velocity update. Their maximum aligned repeatable utilization is 0.329668,
below 0.8. No gamma-1 speed reduction was forced to manufacture a successful demonstration.
W1-B's 46.5627% lateral result remains controlled offline WORK pending independent Verification.

**71 focused tests passed, zero failed/skipped, in 244.44 s** on the implementation above.
NMPC construction, vehicle stepping and simulator execution were explicitly denied; mathematical
OSQP solves and accepted-loader/preview checks were allowed. Coverage includes analytic constant
acceleration, unequal capabilities, overlap, seam propagation, continuous overshoot, nearly
coincident export knots, infeasibility, rollback, all four modes, exact retained W1-B update 3
package equivalence, signal rejection/no-op and unchanged offline/real-time timing separation.
Lint, formatting and whitespace checks pass. No broad or independent Verification.

```sh
VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -B -m experiments.sirl.velocity.software
```

Earlier software negatives are retained: provisional +0.60/−0.80 limits could not admit the original
contour; redundant ordering constraints caused rejected unresolved QPs; export checks rejected
derivative overshoot/insufficient refinement. Final code uses the existing Planning bounds
+0.65/−0.85, conservative coefficient ordering, explicit export reserve and local refinement.
Physical admission gates and solver solved-status requirements were not relaxed. These were
software-development corrections, not retries of a racing experiment.

[Asymmetric squared-speed/velocity plots](asymmetric_profiles.png) and [numeric curves](asymmetric_profiles.npz)
are **analytic software fixtures, not racing results**. They show interior and seam corrections
with prescribed +0.03/−0.09 m/s² bounds. The fitted profile may attenuate the desired peak while
propagating braking upstream and slower acceleration recovery downstream.
The archive also includes one admitted serialized candidate from a constructed software-test
demand fixture, explicitly labelled as such; it is not a recorded vehicle-learning result.

## Proposed experiment and remaining decisions

The [prospective protocol](PROPOSED_PROTOCOL.md) proposes one plant-only synthetic friction
case, mu 0.25 versus nominal 1.0, with nominal cornering stiffnesses. Original and retained lateral
geometry contours pass static continuous admission under the proposed capabilities; the retained
lateral contour's bounds are +0.639240/−0.845616 m/s² and aggregate demand 1.748863 m/s²,
inside the prescribed +0.65/−0.85 and 1.962 envelope. Actual command-domain validity, baseline
health, excessive-demand headroom and velocity-learning benefit remain untested.

Compare disabled, retained lateral-only, velocity-only and sequential combined modes, with
repeatability and comparable-reference-time uniform slowdown controls. Initially propose one
velocity update per geometry, prospective tracking/demand improvement and lap-penalty gates.
The requested ceiling is **3600 s  / 14 attempts**, including optional section pilots; it is
**not allocated**. W1's ledger remains byte-identical at 1807.435470 s  / 13 attempts.

Primary review must approve the scenario, prescribed capabilities, signal thresholds,
acceptance criteria and a separate numerical allocation/execution route. Re-evaluate retained
lateral weights at changed velocity; do not inherit their efficacy or claim causal isolation.
The aggregate envelope is not per-axle force balance or a closed-loop feasibility proof.
Independent scientific Verification, physical telemetry/qualification and Workbench integration
remain deferred. No production, baseline, safety, integration or Workbench source changed.

[Machine results](results_summary.json) and [evidence index](evidence.json) bind source/tests,
all development logs, curves, static certificates and preservation checks. All 294 indexed prior
evidence files and historical archives were reconciled unchanged; no original stopped record
or timing flag was rewritten. Stop here for Engineering Review.
