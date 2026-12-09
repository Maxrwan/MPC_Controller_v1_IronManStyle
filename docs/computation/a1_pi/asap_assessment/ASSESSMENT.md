# ASAP-MPC and previous nominal-only Candidate B

Assessment against exact candidate `5211673cf2d1533bcef0c6ff1f3d56e7b14e2ea3`.
Read-only source/literature investigation; no D implementation or experiment.

**Recommendation: reuse previous A1 Candidate B for the proposed D initialization
principle.** It already supplies the old nominal state at the prospectively chosen
handoff target as the NMPC initial condition. Retain its existing failed results
and distinguish this equivalence from implementing the entire ASAP-MPC scheme.

## Naming and direct source proof

| Label | Implementation |
|---|---|
| Previous A1 B; proposed D state principle | `Candidate("B")`: nominal-only future state |
| Current A1-Pi B | `Candidate("C")`: previous error-corrected lightweight candidate |
| Current A1-Pi C | Solve-start measured state, then progress-aligned suffix |

In [predictors.py](../../../../experiments/a1/predictors.py), lines106–114 zero
the entire six-channel error for method B and sample the old packet; lines154–156
return that sample at `end = release_time + estimated_delay`. Only heading is
wrapped to the existing canonical representation. No measured-state error is added
and no nonlinear state propagation produces B's initial state. Domain, horizon,
applied/pending-input and forward-progress validation can still reject a request.

The [planner](../../../../src/apex/control/trajectory/planner.py), lines47–55,
passes this returned state directly to the original controller. Its packet origin
is `release_time + estimated_delay` (lines69–76). The
[controller](../../../../src/apex/control/mpc/controller.py), lines65–99,
uses that state in the preview, warm-start first column and actual NLP parameter
vector. Thus, for the same intended target `T`, the implemented state rule is:

```
T = release_time + causal_delay_estimate
x_NMPC_initial = old_packet.sample(T).state  # canonical heading wrapping
```

This equivalence concerns the accepted predictor request, not a hindsight value
of the actual acceptance timestamp, which is unknown when optimization starts.
It applies to recurring releases. Gated startup still uses the measured state
before an old nominal packet exists (`planner.py` lines44–45).

## Literature comparison

ASAP-MPC samples a future state from the previous nominal plan, uses fast tracking
feedback, joins at a still-future point, and restarts optimization on completion.
The paper makes tracking quality and future allowance explicit design assumptions.
See [Dirckx et al., arXiv:2402.06263v2, §III-D–E and Algorithm3](https://arxiv.org/html/2402.06263v2).

| Aspect | ASAP-MPC principle | Existing previous A1 B |
|---|---|---|
| Initial state | Future sample of the previous nominal plan | Same essential rule; canonical heading wrapping and existing validity guards remain |
| Input handling | Nominal feedforward with fast state feedback; no APEX preceding-input prescription | Independently previews preceding input from release-known applied/pending commands, nominal samples, constrained tracker feedback and application steering clamp. It assumes zero unknown future tracker latency. It does not simply select the old nominal input at T |
| Future timing | Allowance δt=mTs; completion precedes the join | Uses a causal median-of-last10 estimate, initially17 ms and capped300 ms. This estimate is not a guaranteed completion upper bound |
| Merge | Stitch at the future state; discard the old remainder | New origin is T. Early-ready packets wait for T; late packets are time-trimmed at actual eligibility, after unchanged continuity/model/reserve checks. No hard equality joins the two plans at a later acceptance time |
| New solve release | Restart immediately on computation completion | Existing fixed planner opportunities plus urgent releases; busy opportunities are skipped. Completion alone does not launch the next solve |

The local timing/merge behavior follows
[asynchronous.py](../../../../src/apex/simulation/asynchronous.py), lines364–432,
455–500 and645–657; the estimator is in
[prediction.py](../../../../src/apex/control/trajectory/prediction.py), lines50–65.
The preceding-input loop is `predictors.py` lines116–156. No extra committed-input
prefix is fixed inside B's NLP; the forecast preceding command enters existing
input-increment costs and steering-rate constraints.

## Evidence reuse and disposition

The unchanged predictor SHA256 is
`86e6f9c81626e372c715022d344ca0325577a2068424299ecdc0a40c83e398a9`.
Its [retained report](../../a1/campaign_20261208/results/REPORT.md) and
[analysis](../../a1/campaign_20261208/results/analysis.json) already cover the
nominal-only B strategy: CE5-B completed but failed adoption criteria; G2G10-B
stopped at4.555 s with heading continuity error-0.2007293781 rad beyond0.20 rad.
Neither result is erased or reclassified by this literature comparison.

For a D defined only by the requested equation, creating a second implementation
would duplicate B. Reuse its code and retained positive/negative evidence with
the naming above. The existing histories do not become matched data for the new
short C segments, and they do not validate or refute the full paper's scheduling
and future-merge scheme. Changes to input initialization, prospective merge timing
or release policy would be meaningful additional differences requiring their own
Primary specification; they are not present in the proposed equation alone.

No new candidate, objective/regularization term, retuning, Pi run, broader matrix,
operational adoption or scientific acceptance follows from this assessment.
