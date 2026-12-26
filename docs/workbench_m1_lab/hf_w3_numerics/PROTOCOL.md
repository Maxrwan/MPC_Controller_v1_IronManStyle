# HF-W3 numerical investigation screen

Use the retained HF-W2 provisional 3.5 kg package and the identical frozen V2
physical derivative. Keep all probes offline. Candidate shooting counts are
32, 40 and 64 RK4 steps per 100 ms. The symmetric low-slip poles −240/v and
−430.08/v and RK4 radius 2.78529 require 31 steps at the 0.5 m/s speed floor.
All three candidates clear this stability screen. Use 2.5 ms for the separate
feedback and handoff candidate, with 5 ms as the existing pathway where
analytically stable. Bind dense nominal output to each shooting count and hold
preview curvature constant over the node. Report 0.25/0.125 ms shooting
reference agreement to check the diagnostic reference. Use reconciled
absolute/relative errors and infinity norms for sensitivities, and label
unscaled state Jacobian conditioning as coordinate-dependent.

Use three fixed domain checks from the retained startup and the reference
speed extrema. The startup reproduces the original state and zero input.
The slow and fast cases use the local reference geometry and a labelled
feedforward steering probe with −1/+1 m/s² respectively. Forecast timing
uses the retained startup with zero held input at 50, 120 and 300 ms.
A candidate may advance to two isolated optimizer attempts at most, one each
for the two cheapest accurate candidates, on the same retained initial
decision and parameter vector. No candidate may modify operational code or
run a closed loop.

For this exploratory screen require finite stages, v ≥0.5 m/s, v ≤6 m/s,
Frenet denominator ≥0.01, mixed-SI state infinity error ≤0.02 and normalized
state/input matrix infinity error ≤0.02 on the three probes. Thresholds are
diagnostic materiality gates only. Report timing as local host measurements,
record overlap limitation if applicable, and serialize timing workloads with
Experiment C when practicable. No timing evidence determines admission or
scheduling. Stop after the map screen if solver resources or a reproducible
paired request are unavailable within this assignment.
