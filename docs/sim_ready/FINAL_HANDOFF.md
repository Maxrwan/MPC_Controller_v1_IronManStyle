# SIM_READY_V1_CONTROL_HANDOFF

**SIM_READY_V1_CONTROL_HANDOFF_COMPLETE**

**LOCAL_LEVINE_NUMERICAL_SMOKE_PASS**

This is the standalone Control package for Simulation. It preserves the original N8/0.1s/
0.8s horizon/four-substep NMPC, combined-grip model, Architecture A prediction, TVLQR and
packet buffer. The supplied Levine provider and existing soft corridor/0.08m margin are
retained. Synthetic vehicle parameters remain mass2kg, yaw inertia0.025kg m², wheelbase0.30m,
lf=lr=0.15m, CG height0.04m, axle stiffness45N/rad and mu1. No physical identification is claimed.

## Obtain and verify

The release consists of `SIM_READY_V1_CONTROL_HANDOFF.tar.gz`, its separately reported
archive SHA256 and bundle-manifest SHA256. After checking the archive checksum, unpack it
in a new directory. `BUNDLE.json` gives the exact source revision, source-export digest,
runtime target, required image and every file identity. `CHECKSUMS.sha256` covers the
bundle files. Keep the separately supplied manifest digest as the trust anchor.

The Docker image is **not included or rebuilt**. Load the owner-provided image archive:

```sh
docker load --input /path/to/apex-pi-compute-v0-image.tar
docker image inspect sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3
```

On the verified producer host, that archive can be transferred separately using
`docker image save --output apex-pi-compute-v0-image.tar sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3`.
The source bundle does not pretend to contain or recreate those numerical binaries.

The wrapper requires that exact Linux/ARM64 image, Python3.12.14 and the pinned numerical
distributions. It does not pull a similarly named image or install into ROS. The intended
Simulation Python3.12.16 sidecar remains a separate Simulation-owned target.

## Launch the packaged interface check

From the unpacked directory, with a new diagnostics path outside the bundle:

```sh
python3 run_control.py --manifest-sha BUNDLE_MANIFEST_SHA256 \
  --diagnostics /absolute/path/to/new-control-diagnostics
```

This validates the actual package, mounts its source read-only, uses a writable diagnostics
directory and runs the source/runtime/native admission plus scripted endpoint demonstration.
It enforces Linux/ARM64, the immutable image, network-none, one CPU,1GiB memory,128PIDs,
64MiB temporary storage and≤180s deployment wall. The admitted worker has CPU≤120s and
retained output≤128MiB. It owns its child process group and exits/cleans up without ROS/Gym.
The check prohibits optimizer construction; it is separate from any genuine numerical result.
Inspect `packaged_verification.json`, `verification/result.json` and `verification/probe.log`.

To reproduce an export from a clean repository checkout, use its full exact HEAD SHA:

```sh
python3 -P -S scripts/sim_ready/bundle.py --revision EXACT_40_CHARACTER_HEAD_SHA \
  --destination /absolute/new-parent/SIM_READY_V1_CONTROL_HANDOFF
```

## Connect Simulation

Public implementation: `source/src/apex/sim_ready/module.py`. In the isolated admitted
Python3.12 process, add `source/src` explicitly and call `apex.sim_ready.runtime.open_control`
with `root`, installed `site`, exact revision, endpoint ID, source-manifest SHA and
`target="linux_arm64_py31214"`. Select `timing_mode="simulation_50hz_held_feedback"`.
`open_control` returns the module and process-owned admission; no ROS/Gym transport is required.

State is `[vx,vy,r,e_psi,s_abs,e_y]` in SI. Output is `[delta,a_cmd]`: equivalent front-road-wheel
steering angle in radians, and total longitudinal tire force divided by mass in m/s².
It is not a speed target. Bounds are delta±0.4rad, steering rate1rad/s, a_cmd[-3,+2]m/s²,
forward vx[0.5,6]m/s. Centerline Frenet errors stay distinct from racing-reference channels;
s_abs stays unwrapped. `Fx_total=m*a_cmd`, while dynamic `dvx/dt=a_cmd+r*vy`.

1. Initialize with authentic state and actual held input. Solve/complete startup plan0.
2. Keep motion gated; check the startup preposition, actually latch `startup.controls[0]`,
   and report it with the observed prelaunch duration. No moving command is allowed before this.
3. Submit genuine feedback every20ms; reuse exactly its original ID/capture time at the10ms
   intermediate callback. Calculate TVLQR every10ms; only genuine20ms events select/check/apply.
4. Report the exact actually latched native pair at the same simulation event using the
   session/endpoint/one-use application IDs. Intermediate proposals never become applied history.
5. Release NMPC everyfive20ms steps with the current genuine sample. Retain the genuine result
   until release+100ms. Deliver completion/handoff before a coincident new release. A stored
   result has no authority until source/gains/continuity/reserve/expiry checks pass. No overlap.
6. Observe exposed urgent demand using the original policy; only genuine feedback can release.
7. On inhibition, revoke future steps/applications and close. Simulation must confirm no more
   steps. Reset creates fresh components/session and requires initialization/startup again.

The complete callable sequence is in `source/examples/sim_ready/fake_endpoint.py`; its states
and preparation packets are labelled scripted, and it is not a simulator adapter. Detailed
contracts are in `source/docs/sim_ready/README.md`. Prior review/evidence remains preserved there.

## Local numerical qualification and external ownership

The 50 Hz feedback described here applies to this simulation handoff.
The [physical Control contract](../standstill_launch/CONTRACT.md) calls
for 100 Hz original estimates, TVLQR and eligible nominal proposals.

Primary separately authorized one new offline2s NumPy-plant case with initial state
`[1,0,-0.002733,-0.008398,0,-0.493774]` and actual initial held input`[0,0]`. Genuine startup,
preposition,100Hz calculation/50Hz feedback and application,100ms release/availability and
the independent original5ms NumPy substep are required. It has its own consumed/no-retry claim;
it neither consumes historical W1 allowances nor grants an external moving test. Consult the
final closure evidence for its actual outcome. **The sole case passed and is consumed; do not
rerun it.** It completed20genuine successful preparations,19recurring handoffs,200TVLQR
calculations and100moving application events over2simulated seconds. Review/verification,
metrics and limitations are in `source/docs/sim_ready/CLOSURE_VERIFICATION.md` and
`source/docs/sim_ready/closure_status.json`. The containing delivery is a documentation-only
descendant of reviewed implementation `b66788b08f75b4fd959d5d1b3c9cfb88944b550d`.

Simulation owns Gym/ROS, its scheduler, actual engine conversion and saturation, application
reporting, world/Frenet/model-origin alignment, external closed-loop demonstration and confirmed
termination. Planning owns the reference and R1–R3/full-track footprint observations. Safety
owns permitted external moving starts and driving/physical clearance. Those external tasks do
not block the standalone Control software handoff. Cross-container compatibility, real-time
feasibility and physical safety have not been established by this package.
