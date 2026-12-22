# APEX M1 Simulation SDK · Levine

This SDK binds the original APEX Control 1.0.1 implementation to the Simulation team's
Gym-derived vehicle and its supplied `phase01-integration-v1` Levine global reference.
The composition identifies itself as `apex.m1-simulation-sdk/levine-rk8-exploratory-1`. The reference's
producer/derivative metadata declares offline structural validity and lacks driving
approval. Use this distribution for bounded synthetic compatibility work.

**Operating scope.** This separate RK4×8 composition covers bounded synthetic
Levine global-reference work. It uses eight 12.5 ms nominal RK4 steps per
100 ms shooting interval and the same dense interpolation ceiling. The
original SDK archive and primary M1 RK4×4 release are separate. The standalone
fixture records supplementary numerical warnings without using them to reject
admitted trajectories. Its original 0.5–6 m/s controller domain and model,
constraint, handoff and application protections still apply. See
[verification](VERIFICATION.md) for execution evidence and scope.

## Install

Extract the entire ZIP. From the extracted directory, run:

```sh
sh install.sh
```

This checks every archive file, creates an isolated CPython 3.12 environment,
installs the original wheel and binary-only hashed dependencies, compares the
installed Control files with the wheel, and checks the Levine graph and bounds
without running a solve. Set `APEX_SDK_PYTHON312` to an absolute CPython 3.12
interpreter path if needed. Offline installations can pass
`--no-index --find-links /path/to/wheelhouse` to `install.sh`. The lock files and
`composition.json` list exact filenames and digests. The CasADi/IPOPT backend is
the local binary-wheel plugin, with its own identity and no Pi installation.

Dependency targets are Darwin ARM64 (macOS 14 or later) and Linux x86-64 (glibc
2.28 or later). Linux uses a separate Python 3.12 worker from the ROS Humble
coordinator. Real-time throughput and physical deployment are outside this SDK.

## Simulation repository at a888fb5

The pinned source must already be able to run its managed native Gym bridge.
Keep its original plant and geometry assets, local ROS overlays, clock owner,
native held-input attachment, endpoint readback, clearance/stop-reserve guards,
and lifecycle control. The compatibility patch is for the coordinator only.

From the Simulation checkout in the existing Humble environment:

```sh
export APEX_SIM_SDK_ROOT=/absolute/path/to/APEX_M1_Simulation_SDK
export APEX_SIM_SDK_PYTHON="$APEX_SIM_SDK_ROOT/.venv/bin/python"

git apply --check "$APEX_SIM_SDK_ROOT/compat/simulation-a888fb5.patch"
git apply "$APEX_SIM_SDK_ROOT/compat/simulation-a888fb5.patch"

python3 scripts/humble/m1_gym_session.py --output /tmp/apex-sdk-rest
```

Use a fresh output path on every invocation. For a separately approved bounded
global-reference integration run, pass the existing
`--approval 'Approve Phase 16E bounded Gym M1 rolling trial'` (350 ms).
The patch also admits the existing one-second ground-truth approval and keeps
the Bridge's original operating limits. These modes use the explicit synthetic
nominal selector. They keep the existing external native Gym endpoint, including
its legacy attachment to Gym. The SDK itself uses ordinary Python entry points.

The patch exchanges only the worker launch/identity check, removes the legacy
coordinator's dynamic extraction of the IPC Peer, and passes the actual startup
hold readback instead of just the requested pair. It preserves `tick`, `permit`,
`receipt`, `reset` and `close`, plus the existing frame size and message ordering.
The default worker requires explicit `select`. The patched synthetic coordinator
requests `--synthetic-selector` to match its original lockstep behavior.

## Python entry point

`apex_sim.open_session(now_ns=..., epoch=..., frame="map",
clock="nominal-simulation", endpoint_id="gym-native", latch_producer="gym-native",
feedback_source="ground_truth", wake_owner=...)` opens one immutable composition
on one owner thread. The optional wake callback may only enqueue owner service.
Use the dedicated SDK environment and import before initializing numerical
libraries in that process.

| Method | Meaning |
|---|---|
| `observe_startup_hold(readback, now_ns)` | Genuine endpoint readback with `time_ns`, `application_id=0`, and `native_latched={delta,a_cmd}`. Same `initialize` contract as the pinned Bridge, including its 250 ms startup hold. |
| `observe_ground_truth(wire, now_ns)` | SIM-READY/2 exact-stamp CG feedback at the 100 Hz observation boundary. Supply body `[vx, vy, r, e_psi, s_abs, e_y]` in SI, signed left-positive Frenet coordinates and genuine acquisition stamp. |
| `observe_estimate(state_estimate, now_ns, clock_id=...)` | Available when initialized with `feedback_source="localization"`. Pass the original typed, map/Levine CG `StateEstimate` including original stamp, sequence, publication time, `valid_for_ms`, mode and flags. This mode has offline interface coverage only. |
| `service(now_ns)`, `next_event_ns()` | Service exact advertised deadlines and visible preparation boundaries. Return an immutable offer only when the frozen session publishes an eligible proposal. |
| `select(offer, now_ns, valid_until_ns=...)` | Supply the external selector's decision for this offer and lease. The controller does not own selection. |
| `prepare_application(now_ns)`, `acknowledge(receipt, now_ns)` | Get a one-use permit at the native application event, apply the exact pair, then forward the endpoint's genuine same-event receipt. The pinned endpoint's post-application hold is 50 ms. |
| `diagnostics()`, `reset(now_ns)`, `close(now_ns)` | Read bounded scalars or revoke the epoch. A simulator reset requires a fresh SDK session and endpoint epoch. |

Advance the plant to the minimum of the next sample, scheduled application,
SDK event, and a 5 ms integration cap. At a coincident event, cancel expired
selections, apply and acknowledge a due eligible command, ingest due feedback,
then service visible results and immutable handoffs before selecting a new
offer. Do not round fractional boundaries. The deterministic fixture keeps
logical result visibility separate from host completion. A late or missed
boundary inhibits authority. Planner computations stay off the owner thread.

`delta` is front road-wheel angle in radians. `a_cmd` is net longitudinal body
tire force divided by mass in m/s². Only the actual held input enters M1 history.
A speed setpoint, steering-rate input, measured acceleration or command echo
cannot substitute for the endpoint receipt. Receipt identity is tied to the
trusted local worker and Bridge owner channel.

To exercise the extracted SDK without ROS:

```sh
.venv/bin/python -EBs example.py --seconds 0.35 --output /tmp/apex-sdk-example
```

The example independently integrates a NumPy V2 plant, uses the AF_UNIX worker,
and journals actual held-input applications. It provides a synthetic integration
example, separate from Gym/ROS execution and vehicle validation.

## Troubleshooting and scope

| Symptom | Check |
|---|---|
| Package, dependency, graph or assets refused | Run `.venv/bin/python -EBs verify.py`. Use the matching locked wheels and original asset set. The manifest records provenance and the 88/123/642 graph layout. |
| No first proposal | Verify actual startup hold, healthy fresh state, correct map/Levine identity and rolling dynamic eligibility. The 0.5–6 m/s model domain and original 40 ms scheduling margin are in force. |
| Deadline, activation or permit rejected | Service the exact nanosecond event, confirm receipt arrival in the same logical event and inspect the logged reason. A committed stitch cuts earlier leases. Retiming and replaying an expired permit are invalid. |
| Localization timing or health rejected | Preserve the source message and shared clock. Never relabel a delayed estimate as synchronous ground truth or fall back silently. |
| Active local/obstacle reference requested | This SDK only admits one global reference at startup. Preserve Integration's obstacle invalidation and expiry containment in all local modes. Immutable per-request preview, native feedforward, hard corridor semantics and source execution authority require a separate contract. |

The SDK uses ±0.4 rad steering, 1 rad/s steering rate, −3..+2 m/s² longitudinal
input, Physics V2, eight 100 ms RK4×8 intervals, frozen costs and TVLQR methods,
shifted primal warm starts, ASAP scheduling and disabled SIRL. The host verifies
the original wheel and SDK assets for reproducibility. Python processes and
file checks provide integrity checks in the intended deployment workflow.
