# Results and Evidence Guide

Every run requires a fresh output directory. Core evidence schema is `apex.evidence/2`. Files use
UTF-8 JSON/JSONL and CSV with header rows; empty fields mean unavailable, never zero. Arrays are
numeric NPZ without pickle. Raw records append and flush; full-history derivation occurs after the
run. Default aggregate accounting is128MiB, maximum1000 packets,20001 estimates,40001 truth
samples,10000 public ticks per epoch and at most8 epochs/32 reference revisions. Resource caps
and observed limits are separately recorded by the Docker supervisor. Reset finalizes the current
epoch and writes the next under epochs/UUID; truth timestamps never mix across reset sessions.

| File | Schema / meaning |
| --- | --- |
| manifest.json | Source/export/configuration/reference/runtime/plant/timing identities and scope; no implicit target equivalence |
| summary.json | Disposition, actual coverage, outcomes, counts, tracking/localization RMS, unavailable observations; OPEN_OR_INTERRUPTED until finalized |
| feedback.csv | session, sample_id, original valid_time/event_time/arrival_time [s], clock/frame/track, six canonical SI channels, health and uncertainty JSON |
| truth.csv | independent physical time [s], six canonical SI channels, optional X/Y [m]/psi [rad], provenance and physical_observation JSON |
| references/SHA256.json | Immutable complete supplied reference revisions including samples, curvature, body-vx, activation, coverage and provenance |
| commands.csv | Separate checked/requested rows and application-report rows joined by proposal/application identity; native, translated and physical observations are distinct |
| preparations.jsonl | Every release: exact ticket/snapshot, actual preceding input, reference identity, diagnostics, original predictor/preview/slacks; second original_packet row retains all packet bytes in JSON even on interruption |
| packets.npz | Original timestamps, states, controls, gains/gain times, source state, predicted state and curvature arrays under indexed keys |
| packet_index.json | Source session/reference, original timing metadata, NPZ keys, pending/accepted/rejected status and reasons; no acceptance-time rebasing |
| handoffs.jsonl | Original completion/offers, acceptance/rejection, scheduled availability, urgent demand and busy nominal releases |
| tracking.csv | Time and reference/packet IDs; truth minus Planning lateral/heading/vx; separately six truth-minus-active-nominal errors |
| prediction_errors.csv | Original plan/reference/release origin, original future timestamp, six truth-minus-original-nominal errors or CENSORED_NO_TRUTH |
| localization_errors.csv | Six estimate-minus-independent-truth errors at original estimate validity times |
| timing.csv | Logical time and operation, actual host wall/CPU, tracker/step time and fixed logical availability; transport overhead column is explicitly unavailable unless supplied |
| authority.csv | Active plan identity and remaining nominal horizon [s] at each command event |
| physics.jsonl | Original physical substep start/end, pre/post canonical states, actually held input, active packet/reference and plant provenance; supplied by the plant owner |
| events.jsonl | Lifecycle, reference updates, original Control events, rejected inputs, inhibits, failures and termination |
| plots/ | Post-run standardized PNGs and availability.json, generated without executing the controller |
| CHECKSUMS.sha256 | Final file inventory; run plots tool updates it after adding figures |
| supervisor.json / worker.log | Outer process exit, wall/resource limits, original stdout/stderr and cleanup, distinct from controller scientific outcome |

State ordering is vx,vy,r,e_psi,s_abs,e_y. Velocities are m/s, yaw rate rad/s, angle rad, progress/
lateral position m. Commands are steering rad and native force/mass m/s²; longitudinal force is N
only where actual mass and interface establish that conversion. Instantaneous actuator observations
must be labeled as such; interval-average reconstructions carry the physical interval and method.
No estimate of plant tire forces or clearances is invented when those observations are absent.

Truth is an explicit independent input to evaluation, never a fallback estimator. Localization error
compares estimate to truth. Planning tracking uses the supplied reference evaluated at truth progress;
active nominal tracking compares truth with the actually active packet at the same physical time.
Prediction error compares future truth with each original packet's original predicted state/time,
including rejected and pending packets when truth exists. Heading differences are wrapped; absolute
progress is never wrapped. Truth is linearly interpolated only within recorded coverage (unwrapped
heading before interpolation). No extrapolation, fabricated endpoint or later acceptance origin is used.
Censored prediction nodes remain explicit; compute metrics only for identified observed populations.

After the worker has ended, in the existing plotting environment:

```sh
VECLIB_MAXIMUM_THREADS=1 MPLCONFIGDIR=/tmp/apex-v2-mpl \
  python3 source/scripts/sim_ready/v2/plots.py /absolute/run/directory
```

Plots cover Frenet Planning/truth/estimate, six localization errors, Planning/active-nominal tracking,
original prediction errors, requested/validated/observed native applications, speed, authority/reserve
and timing. Synthetic plant modeled combined demand and center corridor clearance are plotted only
when the original truth row explicitly declares synthetic_plant_diagnostics. These are neither measured
Gym forces nor full-footprint clearance. Raw commands retain actual latch/physical observations; unavailable physical steering, tire utilization
or footprint clearance must not be misrepresented. World-pose plotting requires actual aligned world
observations; the default canonical Frenet plot avoids inventing them. Independent analysis can read
CSV/JSONL directly and use `numpy.load(...,allow_pickle=False)` for packet arrays.

On failure retain partial files, original worker exit/log and one-attempt claim. A crash before final
aggregation may leave packet_index OPEN; reconstruct exact original arrays from original_packet
JSONL records. Do not delete a failure and replace it with a successful retry.

The retained failed7d25347 attempt predates future-only initial-feedback receipt instrumentation: its
original feedback.csv has zero rows, while the source state/sample/time/clock survives in preparation
records. Do not backfill that file or claim health/uncertainty/arrival metadata were recorded there.
It contains one genuine initial plant truth observation and zero physical steps; no meaningful animated
replay can be generated from that single state. The supplied replay procedure applies to future genuine
recordings with at least two states. Original failure files remain unchanged.

The corrective replacement has 401 genuine recorded plant states. Its separate derived directory
includes eleven standard plots and a 41-frame / 20fps Frenet GIF covering 0-2s, without physics
execution or interpolated display states. Original eighteen run checksums remain unchanged.


## Corrective admission and actuator extensions

Each preparation now retains exact NLP initial/parameter/guess snapshots, complete raw optimizer
vectors and byte hex, raw/restored feasibility and admitted candidate values. Full solver x/g/objective
output is separately retained even when original success/finite checks reject it. Prediction states,
packet/gains and warm-start use only the admitted copy. Requests/records survive later gain failures.
Nonfinite diagnostic floats use apex.ieee754/1 with original float64 little-endian hex; they never enter
controller inputs and do not relax admission. Existing finite fields/column meanings remain unchanged.

actuator.jsonl is a new apex.actuator-evidence/1 stream for apex.gym.conversion/application/interval/
adapter-result messages. Native requested/validated pair, translated action, actual target acceptance,
post-buffer target, raw/constrained input, physical angle, saturation/delay and retrospective effects
remain separate. Predicted fields are never relabeled observed. Retrospective reconstructed a_equiv
states actual interval/method and is neither measured tire force nor eligible exact-native history.
Unavailable observations remain null/absent. Actual target has not been qualified.

The replacement contains201 feedback rows (one identical sample0 reused during same-time startup),
401 original truth rows,400 physical substep histories,200 moving reports,20 original packets/gains,
19 accepted and one pending at stop. Original-time prediction populations are144 observed and36
future-censored nodes. Replay/plots use a separate derived copy; original raw checksums remain intact.
These are synthetic truth-feedback results, not localization-estimation performance in the actual stack.
