# WB-M1 frozen controller laboratory

Run `./Launch_APEX_Workbench_M1.command` from this checkout. Open
[Workbench](http://127.0.0.1:8531) if the browser does not open automatically.
The launcher uses this checkout's isolated `.wb-m1` environment.

For a fresh checkout on Mac ARM64, use Python 3.12.14 and a compatible binary
wheel index or local wheelhouse. The frozen APEX wheel is included.

```sh
uv venv --python 3.12.14 .wb-m1
uv pip install --python .wb-m1/bin/python --only-binary :all: \
  'streamlit>=1.50,<2' 'plotly>=6,<7' \
  'casadi==3.8.1' 'numpy==2.5.3' 'scipy==1.18.1' 'pandas==3.0.6' \
  'psutil==7.2.2' 'threadpoolctl==3.7.0' 'osqp==1.1.3' \
  tools/apex_workbench/m1_lab/assets/apex_control-1.0.1-py3-none-any.whl
./Launch_APEX_Workbench_M1.command
```

## First session

1. Open **M1 histories**, choose **Startup activation**, and switch between the
   accepted and original journals. Plan 1 activated at 0.159461482 s in both.
   Its progress error was +0.000013 m after correction and +0.626803 m originally.
2. Open **Plan 29 stitch** in both histories. The original stopped at 4.390 s.
   The accepted plan 29 activated with +0.053799 m lateral truth error.
   Use **Event ›** and **‹ Event** to inspect records that share a timestamp.
3. Open **Synthetic execution**, select **Transient**, and start the default 2 s
   run. The first state can take several seconds while the backend initializes.
   Choose latest-state display or 1× simulated-time playback. Use the worker
   controls to pause, single-step, resume or cancel at the next event boundary.
   Once stopped, use the V2 timeline and plots to review the result. Choose
   **Save as retained** to keep the provenance, journal, metrics and HTML plots.

## Scope and evidence

The runner adapts the accepted M1 execution driver. It uses the installed public
composition, preparation, publication and exact-native interfaces and the
independent V2 plant. The exact frozen settings include ASAP Preview, TVLQR,
committed steering preview, startup prediction and command eligibility.
Read-only authority inspection uses the same version-bound session fields as
the acceptance driver. The local CasADi 3.8.1/IPOPT backend is injected with
one-thread controls and logical preparation visibility. The host exposes no
native pool count for this build. Solver wall time and renderer time do not
determine synthetic deadlines.

Original artifacts are byte-identical copies from the protected M1 release.
The viewer reconstructs world XY and Planning error from canonical Frenet
states. It retains same-timestamp journal order, shows future trajectories
after commitment and uses the exact-native latch receipt for applied commands.
A prepared artifact has no native timestamp. The full-lap endpoint sample and
interpolated crossing are distinct. Historical grip is available as peak axle
utilization. Scratch states additionally record axle slips, forces and utilization
from existing V2 plant diagnostics. Startup prefix traces supply tracker
errors, steering intent and preview intervals where recorded. The live public
proposal supplies preview-limited steering, with unconstrained desired steering
unavailable. Dense active-trajectory errors remain available at recorded
activations and in the original tracker traces. Browser playback and native
journals expose the remaining observations at their recorded cadence.

SCRATCH is the default. One source-bound worker at a time can run for up to 40 s
simulated and 180 s worker wall time. Results live under
`results/workbench-m1-lab/`. RETAINED is an explicit save. QUALIFIED requires
its own protocol and independent acceptance. The historical M5-A gate stays
with its original evidence and does not gate this scratch mode.

All SIRL channels remain disabled. A subsequent Workbench task can use the
existing `ControlSession.advisory_channels` entry point for lateral reference,
velocity semantics and acceleration feedforward. Future experimental modes
can supply their own identities for weights, delays, plant parameters and
disturbances. This launcher exposes the exact M1 profile only.

## Focused verification

One 5.000 s developer smoke completed with 34 releases, 32 activations,
471 exact-native applications and 13 stitch lease cancellations. The worker
reported 19.217 s wall time and 2.308 s summed preparation. The outer
supervisor observed 29.850 s wall time. Pause and one native-time step were
checked in that run. Independent Engineering Review matched its recorded
state vectors, proposals, preparation states, activation errors and applied
commands exactly to the corresponding accepted prefix. Reviewed history
readback and native ordering passed. No automated full lap, sweep or Pi run
was made. The protected tag and original release checksums were verified.
