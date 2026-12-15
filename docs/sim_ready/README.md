# SIM-READY-V1 Control module

Final closure is complete: see [standalone package guide](FINAL_HANDOFF.md) and
[closure Verification](CLOSURE_VERIFICATION.md). The newly authorized independent offline
case passed once and is consumed. The earlier gated moving allowance described below remains
unrun and separate; its historical records have not been changed.

**SIM_READY_V1_CONTROL_MODULE_DELIVERED.** Independent Engineering Review and focused
Verification passed implementation `4fe3a45e1138f4a5b5a0a26186f9e33e82a4bf04`.
The containing delivery changes documentation/evidence only. The conditional moving smoke is NOT RUN:
Planning/Safety R1–R3 disposition, bounded moving-start approval and an authentic initial
applied-input seed are absent. No historical W1 allowance is reused.

This is a new isolated branch `codex/sim-ready-v1`, rooted in
`19073ddb318d136f88b0fe45ca122da48fa0e535`. That documentation-only W1 Verification
delivery verified candidate `90e20cbe7abeed3d08c8f55d26886dd28ae75b19`, whose executable
producer is `e577f2c00bde2092f6bd1bd403b72aa9ca10713a`. The original accepted scientific
baseline is `48adbdf64d492592d15e23c917aca71fa58aa8a5`. Later W1 formal Verification
PASS supersedes the supplied review package's older pending-review observation; W1
Primary acceptance is still not independently established. This assignment authorizes
the new integration work. No research branches were merged or cherry-picked.

The original W1 and frozen scientific files are unchanged. Additive composition uses
the same N8, dt=0.1, four substeps, objective, solver options, synthetic vehicle, combined
grip, original Architecture A predictor, TVLQR equations and packet buffer. The geometry
provider changes explicitly to pinned Levine. Its original source, CSVs, YAMLs, map,
metadata, manifests and adverse evidence are copied byte-for-byte under
`resources/sim_ready_v1/`, retaining their folder structure. `configs/sim_ready/resources.json`
pins all 49 received files including the assignment and Revision 04. Originals are untouched.
The review package indexes other Phase 5/6/7 files in Simulation's project; those indexed
source/report/lock/wheel files were not included in this handoff and are not claimed inspected.

Revision 04 is the proposed joint interface, superseding older timing suggestions. Its
SHA256 is `2f5ab6461b7471d7351543e095e46424d9ed459e4720dd39f8598c3a9df2c776`.
The separate Primary runtime amendment permits only individually validated patch targets.

## Runtime and entry points

`apex.sim_ready.runtime.open_control(...)` bootstraps a fresh Linux process and returns
`(ControlModule, LinuxAdmission)`. Source must be a clean exact reviewed Git revision with
the verified W1 ancestor, original GitHub remote and only the task allowlist changed.
All preexisting source/configuration/tests/evidence except the two standing handoff/decision
documents remain identical to W1. Source and received resources are hashed and live imports
are checked. Admission records are process-owned; deserialized or constructed copies fail.

Two distinct policies are retained:

| Target | Identity and disposition |
|---|---|
| `linux_arm64` | Supplied Linux/aarch64 CPython 3.12.16 sidecar, exact 29 dependency pins plus explicitly admitted pip25.0.1; three supplied METADATA identities; not locally available |
| `linux_arm64_py31214` | Verified alternative `apex-pi-compute:v0`, immutable image `sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3`, exact CPython3.12.14 executable and ten runtime distributions; native/interface Verification PASS |

The available image is **not** Simulation's `apex-mpc:py312-arm64-v1`, whose supplied
image ID is `sha256:a43d0d9209faebf5edd6175ccbd6546faf0873167cb5e180bef5042a87fe930a`.
The difference explains the patch-version observations; it is not evidence the supplied
sidecar metadata was incorrect. No Docker rebuild or dependency installation was performed.
The alternative omits plotting/testing tooling; its exact runtime closure is pinned separately.
Ruff/pytest remain host review tools; pip25.0.1 is explicitly pinned, not silently ignored.

Admission requires fresh CPython `-P -S`, hash seed0, no foreign Python environment, all
installed versions/RECORD member hashes and supplied/pinned METADATA identities before
numerical import. It records actual executable/RECORD/native file hashes, loads NumPy/SciPy/
CasADi/IPOPT, checks the bundled IPOPT3.14.19 header, loaded MUMPS/plugin/ELF ARM64 identities,
actual OpenBLAS pools at one thread and actual OS thread count. It does not assert equivalence
of Darwin and Linux binaries or call any optimizer. Original Darwin admission is untouched.

Use a read-only source mount with its Git common directory accessible at the original
absolute path. In a fresh restricted Linux container, set memory≤1GiB, PIDs≤128,
one CPU, no network, read-only root, bounded `/tmp`, and a new diagnostics directory.
The entry point enforces cgroup-v2 memory/PID admission, CPU≤120s and file≤128MiB limits;
the supervisor enforces launch-through-cleanup wall≤180s and aggregate diagnostic output≤128MiB,
kills its process group on failure and records cleanup. Numerical runs require separate gates.

```sh
env -u PYTHONPATH -u PYTHONHOME PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 \
  python -P -S scripts/sim_ready/launch.py \
  --site /usr/local/lib/python3.12/site-packages \
  --revision EXACT_REVIEWED_40_CHARACTER_SHA --target linux_arm64_py31214 \
  --verify-interface --output /diagnostics/FRESH_DIRECTORY
```

This command checks admission and scripted interfaces only. It neither starts ROS/Gym
nor performs a genuine solve. The original N8 symbolic composition is exercised with a
backend that refuses solving; mocked packets remain explicitly scripted. A plugin/library
check is not a genuine numerical smoke. Keep the admission host isolated from ROS2Humble's
Python3.10 environment. No detached Control worker is required for the offline contract.

The available alternative image has no Git executable. Use the explicit portable export
route rather than silently bypassing source admission. On the host, run
`python -P -S scripts/sim_ready/export.py --revision EXACT_SHA --destination /tmp/NEW_EXPORT`.
The host validates the exact clean Git revision, W1 preservation and resource identities,
then copies tracked files and prints a `manifest_sha256`. Mount the export read-only in
Linux and pass that independently retained digest with `--source-manifest-sha DIGEST` to
the launcher, or `source_manifest_sha=DIGEST` to `open_control`. Linux checks every exported
file, the exact inventory, origin/revision/W1 identity and resource pins. There is no
automatic fallback from Git failure and no trust in a colocated manifest without the
separate digest. The export preserves received source structure and contains no Git history
or ignored experiment outputs; their originals remain in the repository untouched.

## Callable interface and event order

Use `ControlModule` with an admitted composition factory for genuine integration. Default
`timing_mode="strict"` delegates to unchanged W1 exact-capture-time admission. Explicitly
select `simulation_50hz_held_feedback` for the approved simulation mode. This means
**50 Hz genuine feedback / 100 Hz TVLQR calculation / 50 Hz applied commands**.

The 50 Hz feedback described here applies to this simulation handoff.
The [physical Control contract](../standstill_launch/CONTRACT.md) calls
for 100 Hz original estimates, TVLQR and eligible nominal proposals.

1. `initialize(feedback, 0, actual_input=..., actual_input_time=0)` consumes a declared
   actual held seed. It never infers that seed from a requested command. Native composition
   validates the forward model domain, original corridor and initial reference alignment.
2. `begin_preparation(feedback, 0, startup=True)` runs the original gated startup. Call
   `complete_preparation(ticket, feedback, 0)` and require accepted valid authority before
   any first nominal proposal. Then call `check_startup_preposition(feedback, 0)`. Simulation
   must keep motion gated, preposition exactly the accepted startup packet's first nominal
   pair, and report it through `observe_startup_preposition(report, feedback, 0,
   prelaunch_wall_seconds=ACTUAL_OBSERVED_DURATION)`. This distinct prelaunch operation
   records the original unmodelled prelaunch time and authentic pair. Moving commands and
   recurring releases remain inhibited until that report. It cannot bypass rate checks during
   motion. Startup host cost and preposition duration are retained separately, not called zero-cost.
3. Submit authentic `Feedback(step_id, step/50, state, clock)` every20ms through
   `submit_feedback`. At the intermediate10ms callback pass the **identical original sample**.
   Sample ID0/capture0 starts each epoch. Consecutive IDs/times are required; restamping,
   missing, conflicting, reordered, future or older samples inhibit until explicit reset.
4. At each100ms event, deliver eligible completion/handoff **before** a new release. Completion
   uses genuine current feedback. `complete_preparation` checks the original local ticket,
   source state and timeline, requires the full original100Hz gain schedule, then delegates
   continuity/reserve/expiry to original W1/buffer
   rules. A late event keeps original timestamps and is accepted/rejected by those rules.
5. Call `calculate_tvlqr(feedback, now)` every10ms. Native reference/gain lookup uses decision
   time. Retain capture time/ID separately. At20ms events, call `check_application` on that
   same-event proposal; it uses actual previous pair/time and original packet authority.
6. Simulation selects/latches the checked pair and supplies `ApplicationReport` to
   `observe_applied(report, feedback, now)` at the same simulation event. Endpoint/session/
   one-use IDs, time and exact pair must match. Only then advance actual input history.
   Caller assertions are labelled OBSERVED_BY_CALLER, never independent physical acknowledgments.
7. At100ms releases, after same-time completion and current application, call
   `begin_preparation` with the authentic current sample. The original predictor forecasts
   to release+100ms; the genuine prepared result is retained privately. A `Preparation`
   ticket confers no packet authority. Early completion returns NOT_READY. Busy releases
   are recorded as MISSED_RELEASE without starting/queuing another solve. Simulation owns
   five-step event scheduling. Preparation host wall/CPU and simulated availability are separate.
8. A boundary inhibition is terminal for that epoch. `close(reason)` clears pending tickets
   and packet authority. Simulation must independently confirm no more steps/applications;
   close is not braking or proof of physics cessation. `reset()` constructs fresh components,
   changes Session identity and requires a new explicit initialization/startup. Old tickets,
   proposals and application reports cannot reopen a reset session.

Intermediate proposals are ignored by the endpoint and cannot be checked for application.
Held mode restores native tracker.previous to the actual supplied pair after every proposal.
The original10ms proposal steering clamp remains; a20ms application is additionally checked
against actual elapsed application time. There is no new gain/rate law. Architecture A still
forecasts on its original100Hz feedback grid; mismatch with held external feedback is an
explicit simulation fidelity limitation. The original NumPy plant substep remains≤5ms.

The original urgent-replan observer still samples native TVLQR error on each100Hz decision,
retains its two-consecutive-sample thresholds/latch and consumes demand on a serviced release.
`diagnostics().urgent_pending` exposes demand to Simulation. At non-nominal opportunities,
Simulation may call `begin_preparation(..., urgent=True)` with the genuine current20ms sample;
there is no automatic Control-owned scheduler. Nominal100ms opportunities retain priority.
Urgent demand stays latched while busy. Odd held-feedback callbacks cannot supply a genuine
release-time state and are not eligible for a solve under this specific joint interface.

Only VALID_NOMINAL carries a command. Replacement REJECTED may retain usable old authority;
no nominal authority yields explicit inhibition. Unknown/missing application disposition blocks
further commands. This version requires same-event exact-native-pair latch reports. Asynchronous
acks or a speed/PID engine without observable native applied input require a jointly reviewed
adapter policy; the module does not fabricate force equivalence or successful acknowledgments.

## Commands, reference and Simulation checklist

Canonical SI state is `[vx,vy,r,e_psi,s_abs,e_y]`; command is `[delta,a_cmd]`.
Positive steering is equivalent front road-wheel angle toward a left turn (radians).
Positive a_cmd requests forward longitudinal tire force/mass; negative requests braking.
The unchanged synthetic configuration admits delta∈[-0.4,0.4]rad and a_cmd∈[-3,2]m/s²,
with the original1rad/s steering-rate limit. `Fx_total=m*a_cmd`; dynamic
`dvx/dt=a_cmd+r*vy`. This is not a speed command. Simulation owns engine saturation,
steering conversion, direct-force mapping or a separately validated approximate velocity/PID
conversion and requested-versus-realized logging. It must preserve actual application history.

Levine is loaded through the supplied unmodified `planning_adapter`, `apex_track` and
`t5_reference` modules, not a reconstructed racing line. Track period62.77379646790066m;
logical geometry/boundary fingerprints a44e46d238cf50c2/4b4ba85fac93f3ba are distinct from
file SHA256. Lookup is periodic; s_abs stays unwrapped. Source widths include83 virtual
right closures and the original d_min=0.1 Frenet clipping (36 stations), without a second
vehicle-margin subtraction. Native tracker margin0.08m is preserved. Reference speed1m/s
is body-longitudinal; omitted a_ref=0 is the native Fx/m reference target, not dvx/dt.
Frenet left-positive `e_y=-sin(psi_ref)*(X-X_ref)+cos(psi_ref)*(Y-Y_ref)` and
`e_psi=wrap(psi-psi_ref)` are checked against the source projection and seam behavior.

Simulation must implement the20ms authentic sample/application events,10ms held callbacks,
five-step releases and distinct five-step availability events, completion-before-release order,
busy misses, exact original sample/clock/reference/session identities, genuine release snapshots,
command selection/latching/reporting, engine conversion, world/Frenet alignment and nominal-only
termination/cleanup. No ROS/Gym classes, scheduling loop or external plant is owned by Control.

`examples/sim_ready/fake_endpoint.py` is a working executable connection example. Its packets
and state samples are labelled SCRIPTED_ONLY; it never invokes a solver or a plant. It shows
31 TVLQR calls,16 moving checked model reports plus one distinct prelaunch report,
100/200/300ms releases, deferred completions and shutdown.

`configs/sim_ready/levine_local.json` records one potential2s synthetic case and finite caps.
Its initial state is an explicit reference-based synthetic candidate, not the Gym spawn.
The spawn is about0.669m away; the old0.30m/s cap conflicts with the dynamic minimum0.5m/s.
R1–R3 clearance, simulator CG/reference origin and moving-start approval remain Planning/
Safety/Simulation responsibilities. Their absence blocks the conditional moving test. No retry,
long lap, ROS/Gym movement, parameter/model change or physical safety claim is authorized here.

## Verification and remaining owners

[Independent review](ENGINEERING_REVIEW.md) passed corrected implementation4fe3a45.
Fresh focused Verification:94 passed/0 failed/skipped, with optimizer construction denied;
17 new Python paths pass lint/format. New timing/API/reference/runtime tests and original
strict W1 Session/feedback tests are included. The historical scientific campaign was not
repeated because the original scientific/W1 implementation and configurations are unchanged.

The exact host-verified source export passed Linux ARM64 CPython3.12.14 native/interface
admission:6197 installed RECORD member hashes;77 initially loaded native files including
IPOPT3.14.19/MUMPS; actual one-thread NumPy/SciPy OpenBLAS pools and one OS thread before
and after the interface checks. A separately labelled native getter probe confirmed1thread
for CasADi's private OpenBLAS, which threadpoolctl does not enumerate. No binary-equivalence
claim is made. Original N8 symbolic composition and Levine preview passed with a denying
backend. The fake endpoint completed31 decisions,16 moving checked reports and one gated
prelaunch report, with release/completion ordering and confirmed fake-owner shutdown.

The container memory/PID caps, worker CPU/output caps and supervisor wall/cleanup checks
passed; actual verification wall was5.22s, descriptive only. A separate fresh3.12.16-policy
negative was correctly inhibited on the3.12.14 image and cleaned up. These are software/
native admission checks, not numerical experiments or real-time performance measurements.

[Machine record](verification.json) binds exact revisions, source/runtime identities, tests,
limits and logs. [Evidence archive](verification_evidence.tar.gz) includes the hash-indexed
native inventories and raw test/endpoint records for review after push. The local raw directory
is `results/sim_ready_v1/verification_4fe3a45/`. The containing delivery changes documentation
and evidence only; runtime/source/test bytes equal the reviewed implementation.

Control-owned implementation is delivered. Simulation owns its external adapter, actual
sidecar enrollment, scheduler, engine conversion/native applied-input observability,
world/Frenet/CG alignment and enforced no-more-steps termination. Planning/Safety own R1–R3
and permitted moving-start conditions. The supplied3.12.16 sidecar remains untested because
that distinct image is absent. The single local2s allowance has not been consumed; no new
optimization, local moving smoke or external closed-loop run occurred in this assignment.
