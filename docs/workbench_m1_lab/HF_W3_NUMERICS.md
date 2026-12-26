# HF-W3 · Bounded 3.5 kg RK4 investigation

**Exploratory numerical evidence.** HF-W2 remains the operative stop.
The experiment preserves the frozen derivative, horizon, objective and
reference. [Prospective screen](hf_w3_numerics/PROTOCOL.md) ·
[Raw maps and timing](hf_w3_numerics/screen.json)

## Accuracy and cost by pathway

The zero-slip symmetric front/rear vehicle gives comparable yaw and lateral
rates of −430.08/v and −240/v s⁻¹. They follow from mass, yaw inertia, axle
distances and both tire slopes. The classical RK4 real negative stability
radius requires 14 steps per 100 ms at the reference minimum speed and 31 at
the existing 0.5 m/s admitted floor. Stability at the floor alone is too weak
a design criterion. Coupling, steering, load transfer and tire slip change
the derivative, so the numerical probes evaluate the actual nonlinear map
and full state and input Jacobians at the HF-W2 rolling seed and at the two
reference speed extrema with labelled feedforward steering and acceleration
inputs. Only three candidate shooting resolutions were evaluated. The
diagnostic reference at 0.125 ms was cross-checked at 0.25 ms.

| Shooting steps per 100 ms | Maximum endpoint error (mixed SI) | Maximum relative state / input sensitivity error | Median full-node map / sensitivity call |
| --- | ---: | ---: | ---: |
| 32 | 5.26e−7 | 1.57e−6 / 1.06e−6 | 71 / 325 µs |
| 40 | 2.10e−7 | 6.31e−7 / 4.27e−7 | 82 / 397 µs |
| 64 | 3.08e−8 | 9.44e−8 / 6.41e−8 | 125 / 607 µs |

At the 0.5 m/s floor, the analytic 100 ms yaw multiplier is 0.00894 with
32 steps and 7.58e−17 with 40, versus continuous 4.40e−38. This calculation
makes 40 steps a useful second candidate despite the much smaller difference
on the retained reference. For feedback at the same floor, 5 ms gives a 10 ms
yaw multiplier of 48.23 and 2.5 ms gives 0.02443 versus continuous 0.000184.
That supports an admitted-domain check even when the reference is faster.

All evaluated integration stages met the finite-state, speed and Frenet
denominator checks. Those samples do not establish an envelope-wide proof.
The unscaled map condition number near the slow reference sample grew from
1.1e13 to 3.7e13. This diagnostic reflects a nearly damped degree of freedom
and mixed state units. It is not an estimate of the condition of the
multiple-shooting constraint Jacobian or IPOPT's KKT system.

- **Dense trajectory.** It advances a node state at fixed preview curvature
  using the shooting-step ceiling and a final partial interval. Keeping that
  ceiling consistent gives endpoint closure at roundoff and a 57 ms diagnostic
  interior error of 5.24e−7 to 3.07e−8 across the three counts. A 25 ms ceiling
  would retain the HF-W2 stiffness defect even after correcting shooting.
- **TVLQR.** Its 10 ms update is separately discretized. Reducing the internal
  step from 5 to 2.5 ms reduced the maximum sampled nonlinear map sensitivity
  error from about 2.0e−3 to 1.0e−4. The retained HF-W2 slow zero-slip
  modal damping error likewise fell from 0.07660 to about 0.00136.
  On a constant-input 80-row synthetic gain packet, gain computation
  took 6.3 versus 8.2 ms. Terminal scheduling uses separate ZOH/DARE
  computation and does not inherit shooting substeps.
- **Handoff.** Startup held-force propagation and the rolling predictor both
  call the same variable-step map with a 5 ms ceiling and re-query curvature.
  At the retained startup held input, 5 and 2.5 ms ceilings produced mixed-SI
  error 1.76e−5 and 9.31e−6 at 120 ms relative to a 0.5 ms diagnostic.
  Median costs were 21.2 and 44.2 ms. At 300 ms these rose to 58.4 and 122.1 ms,
  with errors 5.78e−5 and 2.72e−5. These timings isolate state propagation.
  Rolling feedback, event timing and real plant mismatch add separate costs
  and errors. At the 0.5 m/s floor the 5 ms local yaw probe also fails
  the RK4 stability bound. The startup forecast alone does not support
  retaining that resolution over the full domain.

## Paired isolated solver result

After the C campaign stopped, two fresh single-thread processes consumed the
same pre-reserved initial decision and parameter vector, constructed from the
retained HF-W2 startup. Both used the same equations, weights, horizon, sampled
nominal steering limit and IPOPT settings apart from their integration
resolution. The stage-domain row counts differ by design. Existing optimizer
admission accepted both solves. Dense+gain time includes the gain builder's
on-demand sampling of the new dense packet. The preparation subtotal sums
optimization, admission, dense packet creation and dense gain construction.
It excludes one-time graph construction and a live scheduler's other work.

| Measured quantity | 32 steps | 40 steps |
| --- | ---: | ---: |
| IPOPT iterations | 20 | 20 |
| IPOPT optimization wall | 0.667 s | 0.812 s |
| IPOPT constraint / constraint-Jacobian wall, cumulative | 0.081 / 0.131 s | 0.099 / 0.169 s |
| Maximum primal infeasibility | 1.43e−12 | 1.12e−11 |
| Dense samples, replay of all 80 times | 57.0 ms | 66.8 ms |
| Dense+gain preparation | 71.2 ms | 81.4 ms |
| Measured preparation subtotal | 0.772 s | 0.934 s |
| Complete isolated worker wall | 14.75 s | 16.57 s |

The common request hash is `fd8bc03a3505b9ef38463e26b5ea54e1ae6b64c70eee8b77103fd060cba4d3d0`.
The paired work consumed **2/8 isolated solves and 31.322/180 worker-wall
seconds**. Both optimizer success and admission passed. The run shows no
iteration reduction at 40 steps, with about 22% more optimizer wall than
32 steps. A retained-trace readback process overlapped part of the 40-step
worker. Treat this wall-time difference as descriptive. The pair cannot identify whether nominal solver iteration counts would
change across a family of different initializations. The 25 ms HF-W2
defect remains retained without any new solve on that map.
[Request, raw solver output, and ledger](hf_w3_numerics/isolated/)

## Latency and further work

A simple local estimate between 120 and 300 ms gives another 0.21 ms of
forecast computation per additional 1 ms of forecast at the 5 ms step
ceiling, rising to 0.43 ms/ms at 2.5 ms. Under an illustrative scheduler in
which a forecast covers all added preparation time, a fixed-point relation
would amplify an incremental preparation cost by roughly 1.26× or 1.76×
respectively. The actual M1 logical availability sequence and lease
semantics remain fixed. This estimate describes a potential interaction in
a measured-latency system. It does not measure model mismatch, forecast
quality as time increases, or real-time feasibility.

**Recommendation.** Finer fixed RK4 is a credible accuracy remedy for
shooting and dense reconstruction on these probes. Compare only the least
expensive candidates that meet the whole-domain accuracy and derivative
criteria. Keep independent numerical budgets for feedback and handoff.
The measured cost increases warrant profiling before an operational
selection. Both local measured preparation subtotals exceed the 0.300 s
bound on the existing delay estimate, prior to any expanded forecast
work. This makes a wholesale fixed-resolution adoption an unattractive
computational compromise for the present asynchronous architecture. A
test on the target deployment and representative requests would be
needed to judge whether a cheaper numerical route fits that budget.

Adaptive integration merits a dedicated assignment. Use dimensionless local
stiffness indicators from the scaled fast Jacobian block, plus a separate
embedded error estimate or paired refinement test. Account for mass,
inertia, axle lengths, cornering slopes, loads, combined slip and velocity.
At the same speed saturation may reduce a local tire slope while load
transfer, coupling and proximity to the domain boundary change the mode
and integration-error behavior. A diagonal yaw estimate gives a useful
screen and cannot replace full coupled checks. Select bounded per-node
counts before graph evaluation from the prepared warm-start path, freeze
them throughout the solve, and recheck the optimized path against the
same accuracy criteria. This preserves a differentiable symbolic map
within a solve. CasADi graph/cache strategies should use a small bounded
palette to limit construction and sensitivity cost. Changing an integer
count inside the NLP can switch the map and its derivatives abruptly.
Validate terminal, dense, feedback and handoff consistency separately.
No adaptive architecture, changed integration or resumed 3.5 kg trial is
admitted by these results.


The offline scripts are under
[`w3_numerics`](../../tools/apex_workbench/m1_lab/higher_fidelity/w3_numerics).
`screen.py` emits its raw JSON from the pinned environment.
`campaign.py` binds the screen and retained HF-W2 hashes, creates the
common request, and reserves each fresh solver subprocess before it may
load the NLP backend. The solver consumes each reservation once and
writes the optimizer result before gain preparation. The retained
fixtures and timing are specific to macOS ARM64, Python 3.12.14, and
the frozen M1 environment. These are host measurements rather than
target timing guarantees.
