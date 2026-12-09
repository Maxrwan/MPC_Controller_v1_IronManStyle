# A1-Pi — WORK_COMPLETE_PENDING_ENGINEERING_REVIEW

Primary [authorization](PRIMARY_AUTHORIZATION.txt) extends the verified A1 delivery
`27fb682c3b7bfb98a6e8d376e3d275f39bc916d8`. This work prepares Pi measurements;
it does not adopt a predictor or repeat the consumed six-case campaign. No Pi
measurements are available from this delivery. The exact delivery SHA is supplied
after commit. [Source manifest](source_manifest.json) binds executable/fixture
contents; all 467 accepted scientific bindings are checked before dispatch.
See the [review handoff](REVIEW_HANDOFF.md) and [WORK record](WORK_RECORD.json)
for scoped checks, the retained setup failure and the successful single actual
C smoke at `d5b0992597ce6b1444c7b86c298270a89119c1fd`.

## Configurations and retained comparator decision

| A1-Pi configuration | Exact implementation | Interpretation |
|---|---|---|
| A | Production `ActuationPredictor.predict`, unchanged legacy API | Original nonlinear baseline; no unnecessary experimental release snapshot on A |
| B | Previous A1 **C**, `experiments/a1/predictors.py::Candidate("C")` and its `PlannerAdapter` | Nominal sampling plus wrapped current six-channel error; separately defined causal pending-input preview; both required capture layers included |
| C | `experiments/a1_pi/handoff.py::PredictionFreePlanner` | Latest authoritative solve-start state and applied input; no explicit future handoff-state prediction or future input preview |

B is selected using the [independently reviewed retained results](../a1/campaign_20261208/results/REPORT.md),
not predictor speed alone. Previous C completed both operating points and retained
physical/continuity gates; previous nominal-only B terminated gamma-2 at 4.555 s
on heading mismatch -0.2007293781 rad versus 0.20 rad. Neither was adopted.
Selected comparator B still fails the prospective policy: CE5 prediction RMS
degraded 13.4%; gamma-2 mean preparation savings were only 4.0%, tracking/prediction
RMS degraded about 43.8%/49.9%, with two additional deferred urgent releases and
two busy triggers. Its CE5 mean preparation savings were about 8.1%. It is an
informative experimental comparator, not an accepted operational choice.

## Prediction-free mathematics and authority

At solve start `t0`, C uses the latest authoritative canonical state `x(t0)` and
actually applied preceding input. It invokes the original MPC controller,
admission, packet construction and full-horizon TVLQR gain builder, with the
nominal origin at `t0`. The causal delay estimator and original release schedule
remain in use; they do not produce C's state. Essential NMPC horizon prediction,
reference/terminal preparation and solver work remain.

At eligibility `th`, read a state estimate stamped at `th`. Find a unique forward
segment of the new nominal absolute progress `s_i <= s_actual < s_(i+1)`:

```
alpha = (s_actual - s_i) / (s_(i+1) - s_i)
tau = t_i + alpha * (t_(i+1) - t_i)
suffix = original_packet.trim(tau)
new_times = th + (suffix.times - tau)
```

Translate gain times by the same offset. Nominal states, controls, curvatures and
gains are copied/sampled by existing packet interpolation and zero-order hold;
none is reset to measured values and no vehicle state is propagated by alignment.
Gains are built on the entire original solution **before** clipping, so this
experiment saves no gain-construction work. A fractional first node uses the
existing interpolant, not a new exact flow or relinearization.

Canonical unwrapped `s_abs` carries lap identity. Lookup remains modulo track
length inside existing geometry code; alignment never selects a lap modulo
length. Reversing/plateau progress, wrapped-only ambiguous input, outside-solution
progress, stale/future state, exhausted suffix, missing gains and fixed commitment
packets fail closed. Existing 50 ms minimum reserve and the original time-age
guard also apply. The latter can conservatively reject C even if progress suggests
more reserve; no freshness protection was weakened.

A pending-only packet proxy resolves at the unchanged runner's candidate-sampling
phase, before its six-component continuity and model checks. Buffer insertion
receives an ordinary immutable packet. Old command authority and active TVLQR
tracking continue throughout the solve. The original handoff, actuator, rate,
reserve, model-domain and fallback machinery stays in charge. Experimental
scientific runs stop immediately on rejected handoff, invalid model, optimizer/
admission/slack failure or unexpected fallback. Limits are unchanged.

Synthetic runs use the same perfect-state assumption as the accepted baseline.
`ObservedPlant` only publishes the unchanged plant step result; it does not add
physical steps. A real estimator must provide the same timestamped authoritative
state contract before any later integration. No estimator or actuator deployment
is supplied here.

## Run on the Pi

Use a native **Linux ARM64 Raspberry Pi** and the established Python 3.12.14
benchmark environment. This repository launcher is source based, so it runs the
new checked-out V2 code rather than the older controller baked into the load-test
image. It reuses that environment's exact nine-package wheel lock, copied from
`codex/pi-compute-load-test` revision
`ae3444e82cb98489412868e8c705eddd6322e32f`. The old image/source package is untouched.
No new framework, ROS or hardware-access dependency is introduced.

```sh
git fetch origin codex/lightweight-handoff-prediction
git checkout --detach <delivery-SHA-from-handoff>
# Reuse the established environment if already present, otherwise:
python3.12 -m venv .venv-a1-pi
.venv-a1-pi/bin/python -m pip install --only-binary=:all: --require-hashes \
  -r docs/computation/a1_pi/requirements.lock
.venv-a1-pi/bin/python -m pip check
export APEX_A1_PI_PYTHON="$PWD/.venv-a1-pi/bin/python"
./tools/a1_pi.sh check --output results/computational_a1_pi/pi-readiness
./tools/a1_pi.sh preparation --output results/computational_a1_pi/pi-preparation
./tools/a1_pi.sh solve --output results/computational_a1_pi/pi-solve
# Or, instead of the two benchmark commands, run both serially once:
./tools/a1_pi.sh all --output results/computational_a1_pi/pi-all
```

Each directory is exclusive and retained on failure. Do not run `all` after the
separate modes merely to improve an unfavorable sample. The launcher sets native
thread controls before a fresh worker; backend readback and observed process
threads must be SINGLE. Keep other workloads/tests/rendering stopped. Source and
all-worktree preflight, 8 GiB initial reservation, 1 GiB disk floor, 64 MiB new Pi
output guard, bounded 900 s worker wall and no automatic retries are enforced.
Use the native cloned repository; a host worktree's absolute `.git` pointer is
not a portable container mount. Actual hardware execution remains with the Pi
owner; none was performed by this assignment.

The compact [fixtures](fixtures/manifest.json) contain six exact retained A-source
release contexts: near-straight motion, largest preview curvature change and
strongest braking in each point's first lap. They include current state, active
packet/inputs/gains, pending/applied input chronology, actual tracker.previous,
causal estimate, preceding release and warm seed. No B/C outcome filtering was
used. Straight fixtures have small nonzero curvature; they are not invented exact
straight equilibria. The admitted conservative `reference_final` is extracted
verbatim, hash-bound and loaded without regeneration. The geometric gamma-2
reference and other needed data are already versioned in this repository.

## What the modes measure

`preparation` uses **actual `MPCController.compute_control`**, with a boundary
sentinel immediately at `solver.solve(request)`. It performs no optimizer call
or actual plant step. All methods share each snapshot and warm seed. Snapshot
deserialization/restoration is outside timing; required B captures, binding and
copies are inside. A is the original production implementation rather than the
more heavily instrumented A from the previous campaign.

Default: three recorded warm-ups, then 100 steady repetitions per fixture/method,
rotating method order. Initial controller/predictor/gain setup and warm-ups are
reported separately. One separate detailed profile per group times actual
reference/geometry, terminal matrix, warm shift, state/input conversion, decision
packing, parameter updates, A's RK4/domain evaluations and predictor feedback.
Profile spans are inclusive/nested and must not be summed. Primary totals have
these optional wrappers disabled. Timer-only overhead is reported, not subtracted.
Full-horizon TVLQR construction and progress clipping use retained solutions and
are reported separately as post-solve costs. The clip fixture uses an earlier
accepted solution covering the later recorded state; it is mechanical timing,
not evidence that a newly solved C trajectory tracks successfully.

`solve` contrasts the accepted legacy smooth-combined-grip symbolic formulation
with explicit V2 on three matched gamma-2 geometric scenarios. The common V2
registry has the same relevant physical values as V1; no V2 enrichment is imposed
on V1. N=8, dt=0.1 s, four RK4 substeps, lateral scale 2, margin 0.08, reference,
progress weight and exact IPOPT options are held fixed. This isolates formulation,
not an exact historical V1 replay. Tire law, front force rotation/allocation,
longitudinal domain constraints and consequently NLP row counts differ necessarily.
Both use the current unchanged accepted optimizer-admission implementation.

The actual backend invocation has an exclusive clock. Its raw answer/request,
iterations/status, primal residual, admission and feasibility diagnostics remain
available. First invocation, later cold restarts, preceding-state seed solves and
own-formulation warm solves at the successive retained release are distinct.
No V2 solution is silently supplied as V1's warm seed. A seed failure leaves the
dependent warm attempt explicitly unrun. Default three repetitions means at most
54 solves; no simulated vehicle or handoff predictor runs in this mode.

Machine results are `summary.json`, `preparation_samples.jsonl` and/or
`solve_samples.jsonl`; the launcher writes `SUMMARY.md`, invocation, preflight,
supervisor and exit records. Times are seconds in JSON, milliseconds in tables.
Median/max/count are always reported where available; p95 requires 20 samples,
p99 requires 100. Missing tails remain unavailable. Period exceedances are
descriptive deadline implications, not WCET/real-time qualification. Failures stay
visible; success-only distributions do not qualify a failed population.

Environment records include CPU/affinity/governors/frequency, actual thread pools,
software versions and available device identity, temperature and throttling
observations. Missing telemetry is explicit. Thermal snapshots are not continuous
maxima. An ARM64 host without identified Raspberry Pi hardware is not labeled as
Pi evidence. Solver timing proves neither physical correctness nor hardware readiness.

## Synthetic gate and stopping status

Only `smoke` has a fixed one-use identity, 0.65 s C run, 60 ms controlled complete
preparation delay, 5 Hz release, 100 Hz TVLQR and zero tracker delay. This tests
integration mechanics, not comparative performance. See the focused check and
smoke records supplied with the handoff. No previous lap was repeated.

The [focused comparison contract](comparison_contract.json) prepares A/B/C at
three retained gamma-2 segment origins with identical initial states and 60 ms
logical preparation delays. It remains **disabled pending Primary acceptance**.
Support for genuine complete Pi timing replay rejects wrong source/configuration,
missing phase coverage and trace exhaustion; no Pi values are invented or
constructed by adding component quantiles. Measured preparation and actual
handoff eligibility/release times remain separate.

The short C smoke passed two recurring handoffs and retained one final pending
packet. It does not qualify C. Original packet times and complete raw observations
are in the [evidence archive](evidence/manifest.json); the recorded C retiming map
and derived suffixes must accompany any future historical packet analysis.

WORK, Engineering Review, formal Verification and Primary acceptance remain
distinct. This delivery grants no broader comparison, production change, research
merge, SIM_READY_V2/Gym modification, actuator access or physical deployment.
