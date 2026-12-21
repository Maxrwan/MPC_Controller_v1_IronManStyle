# WB-SID offline identification laboratory

Run `./Launch_APEX_Workbench_M1.command` in the isolated checkout and open
**System Identification**. For a first run, choose **Noise-free axle
stiffness**, keep the two adjustable stiffnesses and fixed inertial/geometry
values, start the case, and open **Inspect runs**. Select the combined
steer and accel/brake validation maneuver. Then inspect the low-slip case
to see why optimizer convergence alone cannot identify friction or shape.

WB-SID uses the frozen independent NumPy V2 plant and an open straight
Frenet chart for offline maneuver generation and output-error propagation.
The actual held steering is slew-limited and recorded alongside the
template request. The force diagnostics show model-derived axle forces in newtons. The truth configuration and its diagnostic history
are separate from the training inputs passed to the estimator. Initial
and fitted predictions replay the exact same acquired input histories
and supplied six-component initial states. Independent validation uses
whole maneuver recordings excluded from optimization.

SciPy bounded nonlinear least squares uses fixed observation masks and
per-channel SI residual scales. Parameters are normalized by their M1
nominals. The numerical rank uses a floating-point SVD tolerance.
The practical rank counts normalized Jacobian singular values of at least
0.5 RMS uncertainty units per unit normalized parameter change. This is a
local engineering heuristic. The tool flags near-bound values, weak
directions and nearly aligned sensitivity columns. It provides no covariance
or confidence intervals. The convergence trace counts all residual calls,
including finite-difference probes. If one validation replay stops in the
model domain, the comparable metrics use only their shared valid prefix.

The [SID measurement sequence](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/6dd4f7201956133a52a41047829ed8921e6fd52c/docs/m1_preconsolidation/SID_PLAN.md)
starts with loaded geometry, mass, CG, inertia, actuator and clock calibration.
Fix quantities supported by independent measurements. A common scaling of
mass, yaw inertia and cornering stiffnesses can preserve normalized-input
response in this V2 model. Small-slip slopes convey little peak or shape
information. CG height needs changing longitudinal demand with lateral
excitation or independent load observations. Standstill, drivetrain, wheel
rotation dynamics, actuator delay and resistance are outside the model.

## Offline CSV

Schema `apex.sid.observations/1` uses one CSV and one JSON metadata file
per complete maneuver. Download the metadata template in **Imported**.
A synthetic recording provides a round-trip example by downloading its
observation CSV and metadata JSON from **Timestamp, frame and input provenance**.

- CSV includes `timestamp`, `delta`, `a_cmd` and the declared observations.
  Original time may be seconds, milliseconds or integer nanoseconds.
  Original stamps are retained, with relative seconds used for propagation.
- Specify the original source and calibration, explicit aligned CG-state
  frame, signed road-wheel steering in rad, and actual net body-x tire force
  divided by mass in m/s². Record each command change on the common clock.
  Inputs are right-continuous zero-order holds. The final row includes
  the actual input at that endpoint. The hold coverage assertion and
  complete initial state are required. The loader rejects gaps over 100 ms.
- Supported fit channels are `vx`, `vy`, `r`, `body_ax` and `body_ay`.
  Body acceleration uses the CG tire force divided by mass. Declare all
  units. Blank observations stay missing. Optional raw IMU and wheel-speed
  channels are retained without substituting them for calibrated CG data.
  Unknown actuator reconstruction or calibration makes fitting unavailable.
- Mark whole maneuvers as training or validation before fitting. An input
  history with the same initialization and holds cannot be relabeled as
  independent validation. The operator owns calibration, disjoint acquisition
  and alignment of physical recordings.

Run folders are separate under `results/workbench-m1-lab/system-identification`.
SID and racing share the same single-worker lock. Each maneuver is bounded at
10 simulated seconds, each fit at 200 residual calls, and each manual worker
at 180 wall seconds. A synthetic failure preserves its valid and failed-prefix
diagnostics. Ordinary cases are SCRATCH until explicitly saved as RETAINED.
Export carries the baseline and candidate identities, fixed and adjustable
parameters, bounds, data identities, residual metrics and limitations. The
candidate export is offline and has no automatic Workbench or M1 activation.

## Focused synthetic verification

| Case | Residual calls | Observed result |
| --- | ---: | --- |
| Noise-free axle stiffness | 30 | Recovered 53 and 37 N/rad to numerical precision. Practical rank 2/2. Held-out yaw-rate RMSE fell from 0.30944 rad/s to numerical precision. |
| Low-slip grip and shape | 7 | SciPy converged at the initial values, with numerical rank 3/3 and practical rank 0/3. Friction and both shapes remained unresolved. |
| Noisy held-out validation | 30 | Recovered 53.0264 and 36.9936 N/rad. Held-out RMSE fell from 0.14100 to 0.02163 m/s in vx, 0.12123 to 0.01217 m/s in vy, and 0.40431 to 0.02942 rad/s in yaw rate. |

The three cases used 5.308 s inside the original worker timing records and
9.101 s of outer process wall time including startup. Eight generated maneuvers
completed. Independent review reconciled all residual counts, held-out
metrics, excitation coverage, parameter recovery and the export identity.
Post-run changes for full wall accounting, explicit null directions, shared
partial coverage, and import validation were checked with optimizer-free
fixtures. The three fits were left as originally recorded. No NMPC solve or
physical experiment was run for this assignment.

Chrome verified the SID setup, held-out maneuver plots, the low-slip warning,
candidate download, and compatible training and validation CSV uploads.
