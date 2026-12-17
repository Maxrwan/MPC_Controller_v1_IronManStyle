# M1 · APEX Control 1.0.1 · synthetic freeze

Release tag `apex-control-m1-v1.0.1` binds this record and the unchanged
runtime from [40b54a438924457983d51fac1cb8b493097a7a78](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/commit/40b54a438924457983d51fac1cb8b493097a7a78).
[Wheel](apex_control-1.0.1-py3-none-any.whl) · [SHA-256](SHA256SUMS) ·
[Source files, assets and dependency pins](identity.json) · [Installed environment](../release/local-dependencies.json)
· [Configuration](../REGISTER.md) · [Mathematics](../CONTROLLER.md)
· [Authority](../INTERFACES.md) · [Runtime](../IMPLEMENTATION.md).

## Install and scope

Verify the checksums from this folder. In a clean CPython 3.12 environment with
the pinned binary dependencies available, run
`python -m pip install --only-binary=:all: ./apex_control-1.0.1-py3-none-any.whl`.
Use the [session example and retrieval procedure](../release/INSTALL.md#retrieve-the-existing-pi-artifact)
with this wheel version. Use compose for explicit synthetic backend injection as
in [accept.py](../../../tools/m1/accept.py). Simulation supplies the independent
plant, clock, selector and actual receipts. Supervisor retains selection and
Embedded retains enforcement and acknowledgement.

**Pi admission pending.** The [installation manifest](../release/pi-artifact.json)
matches seal `8a1adc04c3f75d43b22284e4962c59eab0a0366f0bbe8c9433846507d6ef3c76`.
It binds the generated C, linked image, serialized solver, ABI, graph, options
and oracles. The original payload and compatible host were unavailable.
Primary's finalization contingency permits the synthetic release with loader,
manifest and retrieval instructions. An admitted original installation remains
mandatory for open_session. No rebuild, fallback, Pi execution or new parity claim.

## Why the first attempt failed

[Original evidence](../release/RESULT.md) · [Prospective correction](PLAN.md)
· [All twelve missed applications](cuts.csv) · [Failed tracker trace](failed-tracking.jsonl.gz)
· [Corrected prefix](corrected-prefix.jsonl.gz).

The first discrepancy precedes steering cancellation. The historical
[Preview lap](../../computation/architecture_closure/tracking_recovery/REPORT.md)
started its clock after preparation at 5.26953050918 m/s, yaw rate 1.113010 rad/s,
with the first nominal pair already held (0.09 rad, 0.105574 m/s²).
The rolling fixture exercised C2 asynchronous startup in domain at 4 m/s,
yaw rate 0.844864 rad/s, with a zero external hold. Both used G2G10 heading,
offset, zero progress and zero lateral velocity. No unique basis for choosing
4 m/s is recorded. C2 deliberately used a genuine release snapshot without
predicting motion, then assigned it to the future first knot. That timestamp
error propagated through nominal anchors and shifted primal warm starts.
The speed loop corrects velocity, with no direct progress correction.

At the 159.461482 ms activation, true progress led nominal by 0.626803 m.
The gate used the latest 150 ms estimate (+0.589779 m). At 3.350 s the
true gap was still 0.537202 m. At 4.090 s failed and historical nominal
steering were −0.074254 and −0.074278 rad at nominal progress 20.826 and
20.839 m. The failed plant was already at 21.318 m. Lateral error was
0.084150 versus 0.022173 m, yaw-rate error −0.4894 versus −0.1418 rad/s.
Near reversal the nominal schedules also differed. At 4.360 s the failed
nominal was −0.2890 rad versus −0.2675 at the nearest historical nominal
progress. Steering applied at 4.365 s reached −0.3490 rad at full slew.
Plan 29 committed at 4.374 s. At its 4.390 s stitch fresh feedback equaled
truth and lateral error reached 0.198539 m, heading +0.100119 rad and
yaw-rate error −0.682528 rad/s. The other five bounds passed.

Only startup prediction changed in the lap. Replay confirmed native holds
from the estimate stamp and forecast the last pair to the first stitch using
the existing V2 predictor, splitting at latch events and at most 5 ms.
No future observations or new authority enter the forecast. Validate the
predicted anchor and inhibit on prediction failure. Recurring requests still
use committed nominal anchors only. First acceleration changed from 2.0000
to 1.8553 m/s², then plan 2 first steering from 0.08038 to 0.12673 rad.
True startup progress error fell to 0.000013 m (latest feedback −0.037011 m).
The same plan 29 stitch passed at 22.100927 m with 0.053799 m lateral error.
At 22.190438 m (4.420 s) tracker error was 0.057073 m, a matched-progress
comparison distinct from activation. This isolates startup alignment as a
sufficient correction for this exposure. It cannot isolate effects of speed
alone, or exclude interactions with the application schedule.

## Timing and software correspondence

Historical logical delays start with a 150 ms estimate plus 40 ms margin.
Production uses the Pi initial 119.4614815 ms plus 40 ms. The 143 ms startup
completion is excluded from the estimator. Thus the first recurring release
at 143 ms stitches at 302.461482 ms versus historical 0 → 190 ms. Recurring
143/164/136/167/152/146/161/138 ms visibility cycles update the last-five
median on commit. After one and two samples the estimates are 143 and
153.5 ms. Subsequent stitches match historical offsets plus 143 ms
(e.g. 469 and 643.5 ms versus 326 and 500.5 ms). This mixed exposure was
distinct from gated recovery, stress, CR-NIQ and measured Pi histories.

Due applications precede feedback, completion, commitment and due activation.
Service fixes the next request before tracker publication, worker preparation
follows it. Historical release followed sampling. The token uses committed
nominal data independently of the newly proposed command. Uncommitted packets
are invisible to preview. Fractional activation uses the latest 100 Hz sample,
while journal actual_error uses event truth. Failed-prefix lateral readings
differed by up to 0.006278 m. Historical pending commands could cross a stitch.
C2 prospectively cuts leases and invalidates pending offers at takeover.
All twelve original cuts recurred at identical times. Each cost one 10 ms
opportunity, giving a 20 ms hold. The next tracker still limits movement to
0.01 rad, at most half the elapsed allowance. At 4.095 s a −0.114028 rad
request expired, holding −0.107748 rad. The earlier error was already growing.
Preview reachability assumes available slots and cannot guarantee a sequence
through cuts. The policy is conservative, required by current C2 eligibility
and unnecessary to change for this correction. No expired proposal was revived.

The historical two-request fixture checked 123 parameters, initial guesses,
bounds, raw admission, packets and gains. An optimizer-free reconstruction
fed all 30 failed admitted seeds back through the worker, checking anchors,
shifted guesses, request-specific bounds, dense sampling, gains, pruned versus
full committed preview and all 423 proposals. All 411 acknowledged commands
matched. Retained seeds are post-admission, so this cannot recover raw solver
iterations. Trace time is sample time in seconds. Targets give knot time, angle,
remaining ticks and lower/upper reachable angles. Interval is the resulting
projection range. Error follows canonical order. Historical columns give
nearest nominal progress, nominal and applied steering, lateral, heading and
yaw-rate errors. Units are SI.

## Acceptance and independent review

[Journal](journal.jsonl.gz) · [Claim](claim.json) · [Receipt](receipt.json)
· [Worker summary](worker.log). Isolated Darwin ARM64 CPython 3.12.14,
CasADi 3.8.1 IPOPT, explicit local backend without JIT. Historical persistent
native parity does not establish identical iterates. Plant time advanced at
event-clipped steps up to 5 ms. Logical visibility governed preparation.
Summed measured preparation was 15.058830 s. No effective native pool count
was observable and there is no real-time qualification.

| Gate | Observed | Limit |
|---|---:|---:|
| Lap, s | 31.271040 | 31.811606 |
| RMS lateral, m | 0.034460 | 0.048166 |
| RMS heading, rad | 0.060668 | 0.100303 |
| RMS speed, m/s | 0.390202 | 0.415273 |
| Peak feedback lateral at activation, m | 0.055063 | 0.150000 |

Minimum sampled CG clearance 0.283457 m, maximum axle utilization 0.854554,
minimum active reserve 0.624 s and peak elapsed slew 1 rad/s within roundoff.
208 releases, 207 completions and commitments, 206 activations. At finish
plan 207 awaited activation and 208 remained in flight. 3,112 selections
reconcile to 3,008 exact-native applications, 103 lease expiries and one pending.
Total worker wall 18.392767 + 78.419795 = 96.812562 of 300 s. No diagnostic
or replacement lap after correction.

Independent Engineering Review passed source and journal readback for this
synthetic scope. Focused Verification passed 70 tests, installed disabled-SIRL
identity, isolated imports, wheel records and file hashes, wrong-host refusal,
467 scientific bindings, protected tag identities and event reconciliation.
All three advisory channels remain disabled.

Keep the [CR-NIQ consequential robustness deficit](../../computation/cr_niq/REPORT.md),
local 34 m discrepancy, directional recovery and [Pi evidence limits](../README.md).
For the isolated Workbench use a separate installation and copies of these
journals. Keep this tag immutable. Future [SID work](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/6dd4f7201956133a52a41047829ed8921e6fd52c/docs/m1_preconsolidation/SID_PLAN.md)
must use separately versioned identified parameters. Physical grip, actuator
and swept-footprint evidence, departmental workload and 100 Hz ROS/Embedded
timing, coupled launch/stop, missed-stitch continuation, SIRL efficacy and
defensive racing remain [deferred](../BLUEPRINT.md#remaining-obligations).
