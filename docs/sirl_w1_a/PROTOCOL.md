# SIRL-W1-A — prospectively amended numerical continuation

Primary accepted the original recorded scientific stop and authorized W1-A against reviewed
delivery `900290cc76f7aa5985b990cf07b832804bc56da3`. The old W1 campaign, protocol, native data,
corrected audit and evidence archive remain immutable. This is a separately identified execution
under `results/sirl_w1_a/`, on the existing `codex/sirl-w1` branch.

The revised question is whether the approved basis-function SIRL law reduces repeatable
immutable-target error under the fixed 15% front-stiffness discrepancy. It does not isolate
mismatch-induced compensation from compensation of nominal tracking error. Original failure
of the +1 mm mismatch-RMS-increase criterion is preserved, not retrospectively accepted.

Reuse the recorded 15% pilot after checking archive/member hashes, controller source, nominal
45 N/rad and plant 38.25 N/rad composition, target/basis/learner identities, dependency versions,
unchanged numerical-worker leaves and original shared-budget prefix. Repeat this baseline once
to measure spatial RMS scatter. No other mismatch search or extra nominal pilot is admitted.

Prospective pilot eligibility: target RMS >=2 mm, RMS >=5*repeatability scatter, basis-fit residual
<=30% of RMS, and every existing independent health gate. No matched-RMS-increase criterion.
All correction, derivative, curvature, geometry, slack, boundary, chronology and resource limits
remain unchanged. Learning gain, basis spacing, regularization, controller and speed are fixed.

Use the existing compact-support restricted projection for the signed direction pilot. Save raw,
proposed and admitted weights/curves. Positive and negative admitted corrections must be equal
and opposite. The positive direction must improve RMS beyond max(0.1 mm,2*scatter), and its
RMS advantage over the negative direction must exceed the same resolution. Health, admission
or unresolved/unfavorable response stops progression. A section is not a full lap.

If those gates pass, retain the reviewed full-lap sequence: matched A, two fixed-discrepancy B
baselines, three initial candidate updates, justified extension to five with six as the hard
ceiling. Freeze the amended protocol before these comparisons. Retain all original candidate
nondegradation checks and the final >=20% RMS-improvement target. No post-result parameter rescue.
Independent frozen-reference validation and Workbench integration remain deferred.

The shared `results/sirl_w1_execution_budget.json` retains the already consumed 191.045906 s.
The aggregate remains <=7200 s, <=23 total numerical attempts and all previous per-trial caps.
There is no allowance reset from the new output directory.

Commands from the existing configured macOS ARM64 checkout:

```sh
VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -B -m experiments.sirl.run --stage software --amendment-w1-a
VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -B -m experiments.sirl.run --stage campaign --amendment-w1-a
```

The amendment software gate tests the changed progression, budget sharing and reuse checks with
optimizer construction denied. The reviewed 85-pass prerequisite suite is inherited only for
byte-identical mathematical, alignment, reconstruction, metrics, worker and source-isolation
leaves. Native trials use fresh serial source-pinned real APEX workers. Source/config identities,
actual native states/applied inputs, derived spatial errors, proposed/admitted packages and
retention/rejection history remain separate records. No frontend or safety/controller source changes.
