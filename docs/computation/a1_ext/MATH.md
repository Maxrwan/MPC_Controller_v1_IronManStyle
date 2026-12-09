# One shared continuity objective

Retain the accepted objective,88 decisions,386 V2 constraint rows, N=8, dt=.1 s,
RK4=4, solver options, physical limits, TVLQR weights and all authority policies.
Only the experimental objective gains the following parameterized soft terms.

At release t0 let d_hat be the existing causal rolling estimate and P_old the
active immutable packet. For each covered grid node t0+k*dt, sample P_old using
its existing state interpolation and input zero-order hold. Do not extrapolate;
uncovered targets have zero weights and explicit coverage reasons. Gated startup
has no old packet and therefore has zero continuity weights.

Use the dimensionless triangular kernel
`h(t)=max(1-|t-d_hat|/(2*dt),0)`. State weights are `w_x[k]=h(k*dt)` for k>=1;
`w_x[0]=0` because measured x0 is fixed. Input weights are the exact stage-average
`w_u[k]=integral_[k*dt,(k+1)*dt] h(t) dt / dt`. There is no terminal extension or
hard equality to the old plan.

```
Q_c = diag(4,4,1,200,0,200)       # vx,vy,r,e_psi,s_abs,e_y; accepted scaling
R_c = diag(25,1)                 # delta,a_cmd; accepted input scaling
e_x[k] = x_new[k] - x_old(t0+k*dt), with wrapped e_psi difference
e_u[k] = u_new[k] - u_old(t0+k*dt)
J_x = sum_k w_x[k] * e_x[k]' Q_c e_x[k]
J_u = sum_k w_u[k] * e_u[k]' R_c e_u[k]
J = J_APEX + lambda_x*J_x + lambda_u*J_u
```

The zero progress weight follows existing tracking normalization and avoids
introducing an unapproved progress objective or forcing an old temporal progress
schedule. Absolute progress/lap identity is retained for geometry and final
clipping. Heading differences use the existing periodic convention via
atan2(sin(delta),cos(delta)); its branch at pi is not a new physical constraint.
All original objective weights and input-increment terms remain untouched.

One setting is fixed prospectively: E=(.1,0), F=(0,.1), G=(.1,.1). Ten-percent
relative strength in existing normalized units, localized to two prediction
intervals around expected handoff, is a weak engineering screening choice, not
an identified physical coefficient. It leaves the original full-horizon tracking
objective and every hard gate in force. No weight adjustment is authorized to
rescue a failure. Both coefficients zero return the original C problem/path.

Alignment is causal **time alignment**, not a guessed future measured state.
At actual eligibility th, progress clipping selects original new-plan time tau.
The penalty references old(tau), while actual old authority is sampled at th.
Diagnostics retain tau-(t0+d_hat), th-(t0+d_hat), old(tau)-old(th), and all original
timestamps. This mismatch is measured, not repaired using future truth.

At a handoff, use the same actual state for old/new counterfactual tracker
evaluations. Decompose desired-command change into nominal feedforward change,
state-reference error change at the old gain, and gain change at the new error.
Retain actual first applied-command change separately, including native latency,
saturation and rate limiting. A nominal-input benefit cannot establish corrected
command continuity or physical safety.

Before dispatch, selection uses equal scenario weights. Within each scenario,
jump RMS includes every recurring handoff (startup has no old authority), and
tracking RMS uses every native recorded physical state against the unchanged
geometric reference at its absolute progress. Tracking channels are vx,vy,r,
wrapped e_psi and e_y; s_abs residual is identically zero by this definition and
is reported, not used as an improvement criterion. Per-case RMS values are
pooled by their quadratic mean. All numerical attempts, including gated startup
and a successfully computed final pending packet, enter mean iterations and
solution-ready computation. An incomplete case cannot qualify.

Actual applied-command jumps use the first native application sampled under the
new plan and its immediately preceding native application (or gated startup
command). They are distinct from the two counterfactual desired commands at
handoff. Missing applications are censored with reasons; missing metrics make
selection inconclusive. There is no extension beyond termination. The original
reference-enrichment adoption decision and its fourth-step prediction definition
are not reopened or replaced by these local candidate-selection criteria.
