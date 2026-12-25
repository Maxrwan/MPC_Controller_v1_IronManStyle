# HF-P0 higher-fidelity plant recommendation

**WORK_COMPLETE_PENDING_REVIEW** · 25 December 2026

**Select SlipX L2 for the first reference-vehicle implementation.** It provides four independently
evaluated contact patches, combined tire-force limits, lateral tire relaxation and both axes of load
transfer in a small, headless plant. Its shipped car is a complete **provisional** reference. Choose
NeoRacer MuJoCo if independently rotating wheels, steering linkage or dynamic suspension become primary
research questions. Keep the first SlipX work package small and make a constrained native force interface
a condition for a later closed-loop comparison.

The authoritative GitHub parent `codex/workbench-m1-lab` resolved to
`4ced26de43ff9df9bddebe8d11a2c97120e968fa`. HF-P0 is based directly on that commit on
`codex/workbench-high-fidelity` in a separate Git clone and worktree. The primary checkout already used
that local branch name at `4d8b206` and contained untracked exports. The existing Workbench uses the
independent NumPy V2 bicycle plant and the frozen M1 1.0.1 wheel (wheel source
`40b54a438924457983d51fac1cb8b493097a7a78`, protected release tag target
`11ee315b0653213df494230d1fab8b28829b5550`). [Workbench parent][parent] · [Frozen identity][identity]

## Candidates and strength of evidence

| Implementation and source pin | Implemented dynamics and native interface | Integration and reference evidence |
| --- | --- | --- |
| **SlipX L2** · `468490f5cf46386ad9fce463336deedd559b6912` · Apache-2.0 | Four nonlinear MF-lite contacts, an ellipse coupling longitudinal and lateral demand, force-dependent two-pass quasi-static longitudinal/lateral load transfer, load-sensitive peak grip and lateral relaxation. Wheel speed and longitudinal slip are algebraic, so L2 cannot represent inertial spin-up or lock-up transients. Parallel front steer with a second-order, slew-limited servo. RWD/FWD/AWD, fixed 50:50 AWD demand split and open/spool/LSD axle options. `DriveInput(steer_cmd, accel_cmd)` accepts steering target and pre-actuator demand. ESC torque/current/regen caps and battery sag are quasi-static, with SOC integrated. | **Low** for stock headless stepping, **moderate** for a force-mode seam and Workbench evidence. C++/pybind11, RK4 or semi-implicit Euler, explicit caller-supplied `dt`. Same-build repeatability is the appropriate target. Default 0.5 m/s slip denominator floor regularizes forward dynamics. Treat standstill, reverse and wheel-local low speeds as outside the first study. The source ships a complete provisional car and identification methods. L3 remains unimplemented. I found no published physical validation of the pinned L2 and its supplied set. [L2 implementation][slip] · [Loads][slipload] · [Reference car][slipcar] · [Identification][slipid] |
| **NeoRacer MuJoCo** · `e34c8d47ce947653064ea3730d3ba26b82ebdcbe` · GPL-3.0-only | Four rotating wheels, prismatic suspension and resulting dynamic normal loads, Ackermann constraints and a servo. AWD through a motor tendon. NeoRacer uses a DC motor and firmware-style speed/ESC loop. RACECAR Neo V2 uses a fitted speed actuator with a simplified center shaft. Elliptic contact friction couples tangential forces. It supplies no identified slip-response or tire load-sensitivity law. | **Moderate to high**. Fixed 1/360 s implicit-fast contact stepping needs a clock policy for Workbench’s off-grid events and a separate Python environment (upstream requires ≥3.14 with MuJoCo 4.1.0). Pin solver, platform and all reset state for replay. Assets include Git LFS content. Review redistribution terms before adoption. The NeoRacer hardware preprint documents the platform and primary browser simulator. The pinned MuJoCo source has its own, narrower calibration record. [NeoRacer MJCF][neo1] · [RACECAR Neo V2 MJCF][neo2] · [Stepping][neostep] · [Hardware preprint][neopaper] |
| **CommonRoad MB** · `commonroad-vehicle-models 3.0.2` official source archive SHA-256 `874de3b173f7b39869b69ec8da71690f849766af8623525e3e96f8a33d034f8e` · BSD-3-Clause | 29-state ODE with four wheel angular states, roll/pitch and sprung/unsprung motion, per-wheel normal loads and combined-slip/camber Pacejka. The supplied simplified tire peaks and stiffness scale with load, with no separately parameterized degressive peak-friction law. Common front steer angle integrated from a rate command. Acceleration request becomes split wheel drive/brake torque via mass and radius. A nonzero front/rear drive share models torque allocation across both axles, with no motor or differential dynamics. | **High** for an RC transplant, straightforward Python import. Caller owns integrator, steps and tolerances. Below 0.1 m/s the RHS uses a kinematic branch, and mutates negative wheel-speed entries. Guard solver trial states and initialization. Complete full-size Ford Escort, BMW 320i and VW Vanagon benchmarks. The IV 2017 paper documents benchmark construction, with no RC validation for these sets. GitLab clone timed out. Its [3.0.2 update listing][crcommit] identifies abbreviated `8de05893`. The exact audited artifact is the hashed release archive. [Release source][cr] · [Model documentation and paper][crpaper] · [Low-speed issue][crissue] |
| **AutoRally Gazebo** · `48bae14fe4b2d56e5ca11fd2fec3d7dfac7a0e75` · Apache-2.0 for inspected simulation packages | 1:5 scale. Four rotating wheels, shock joints, simulated weight transfer and Ackermann joint control. Xacro uses directional contact friction, with the tire-friction plugin commented out. The active controller sends signed throttle-derived effort to the rear axles without a differential model. No fitted combined-slip or tire load-sensitivity law in this path. | **High**. Configured Xacro and controller YAML use mixed measured, manufacturer and modeled quantities. Gazebo/ROS joint control needs additional clock, reset and macOS deployment work. Goldfain et al. report measured inertias and fitted analytical single-/double-track and full-vehicle models with real trajectory/yaw comparisons. That evidence belongs to the analytical models. The inspected Gazebo path implements different dynamics, and the authors flag limited fidelity near the friction limit. A reusable release of the fitted analytical double-track plant was not located in the audited repository. [Xacro][arx] · [Controller][arc] · [Goldfain et al., simulation and identification][arpaper] |

**Reference choice.** Use SlipX’s shipped `reference_1_10` directory and loader, including the
`sponge_carpet.yaml` pairing and limits. The 3.5 kg RWD/spool car has a 0.320 m wheelbase, 0.240 m tracks,
0.060 m CG height, 0.050 m effective radius, 0.050 kg·m² yaw inertia and 0.40 rad steering travel. Nominal
tire inputs include 210 N/rad cornering stiffness per tire, 120 N per unit longitudinal slip,
`mu_x0=1.05`, `mu_y0=1.10` and load exponent 0.15. Its geometry is class-informed, inertia is estimated
and tire/actuator values are engineering assumptions. Preserve its RWD and carpet pairing in the reference
profile. Published 1:10 work demonstrates a method for fitting axle lateral force from steady cornering
and reports 0.87/1.35 N fit residuals after excluding 25.5% of points. That experiment supports a
measurement method. Its reported fit characterizes that test vehicle and surface. [SlipX set and
provenance][slipcar] · [ICRA 2023, §III-B and Fig. 2][rcpaper]

**Empirical alternative.** NeoRacer ships two runnable parameter sets with field-level provenance. Its own
1:12 car uses measured steering stops, stationary servo steps and low-speed steady-speed checks, with
estimated tire friction/springs and inherited inertia and CG height. RACECAR Neo V2 has ten recorded
straight runs and two full-lock circles with command, odometry and IMU time series. Comparison tests allow
2% steady-speed and 3% full-lock-radius error. Calibration and comparison reuse reference manoeuvres, and
V2 retains estimates of mass distribution, springs and wheel inertia. The pinned report describes start
overshoot and stopping discrepancies. These checks provide local manoeuvre evidence, with aggressive
combined-slip cornering and held-out race-lap accuracy still open. [NeoRacer provenance][neospec] · [V2
provenance][neospec2] · [Runs][neoruns] · [Calibration tests][neotests]

## Workbench adapter

**Current boundary.** The M1 worker constructs `DynamicBicycleV2(p, ref.track, tire_physics=tire)`, calls
`step(x, u, dt)` and `diagnostics(x, u)`, and records axle results. Its plant steps are at most 5 ms with
shorter steps at exact scheduled events. Feedback is at 100 Hz, with a 5 ms command application delay. The
held input is replaced at the authorized application event. The packaged
`ExactNativeSimulationPort.acknowledge` checks identity, application timestamp and equality of the
prepared and latched native pair. Its latch history drives controller eligibility and preview. The matched
V2 plant uses instantaneous net body-x allocation and enforces the native force target through its tire
model. [Worker][worker] · [Matched V2 plant][matched] · [Reviewed wheel][wheel]

**Proposed I/O.** Inject a lab-only plant endpoint at worker composition. It owns the immutable parameter
profile and persistent SlipX state (including lagged per-wheel angles, servo state, algebraic wheel-speed
history and SOC). Initialize from the canonical Frenet state using the Planning track’s inverse pose
transform, with explicit, reproducible initialization for the hidden states. Advance a held command over
the exact requested `dt` using bounded RK4 substeps, starting with a proposed 1 ms maximum and a final
remainder. Check convergence at half the maximum step before committing a step selection. Preserve event
boundaries and the original controller clock. Return time-stamped CG truth as `[vx, vy, r, e_psi, s_abs,
e_y]` in SI. Use SlipX body forward/left and CCW yaw, and project the world CG pose onto the same
centerline with a continuity window, positive-left offset, wrapped heading error and seam-aware unwrapped
progress. Fail explicitly on ambiguous/invalid projection or unsupported motion. Log world pose,
projection quality and actual plant endpoint time separately from an interpolated crossing. [SlipX
conventions][slipconv] · [APEX Frenet helpers][coords]

The command remains `[delta_rad, a_cmd_mps2]` with positive-left equivalent road-wheel steer and requested
body-longitudinal tire force per mass. For plant mass `m_p`, request `F_req = m_p * a_cmd`. Measure
realized plant tire force from the model’s four contact forces, `F_tire_x = sum(Fx_i*cos(delta_i) -
Fy_i*sin(delta_i))`. Publish `F_tire_x/m_p`, measured-in-simulation steering (both fronts plus equivalent
angle), separate resistance, and CG `dvx/dt`. In the planar L2 model with resistance, `dvx/dt =
F_tire_x/m_p - F_resist/m_p + r*vy`. The L2 diagnostics’ `ax` includes resistance and omits the body-frame
transport term. Tag snapshots by substep endpoint and flag algebraic wheel speeds/slip. Log interval
extrema and force tracking residuals, per-wheel forces/slips/load and ellipse utilization, saturation and
wheel unload. Define the unloaded-wheel diagnostic explicitly and keep axle-equivalent summaries distinct
from the matched plant’s native axle utilization.

- **A · Constrained force realization for structural mismatch.** First test a narrow upstream seam that
  feeds a body-x force target into L2’s existing force evaluation, bypassing ESC/servo lag, battery and
  resistance for this mode. Apply the ideal equivalent angle subject to the admitted steering travel/rate.
  Preserve contact geometry, per-wheel budgets, load transfer, differential/allocation and lateral
  relaxation. Determine feasibility using the rotated, delivered body forces, including the steered
  lateral contribution. Any bounded inversion of the upstream force map must hold at integration stages
  within prospective force tolerance. A future exact-native path must preflight feasibility at latch time
  and acknowledge only an installed native input. If a later substep loses feasible force tracking,
  preserve prior receipts and the failed trial state as evidence, stop before any additional controller
  event, and never substitute the clipped result into native history. If reuse requires a new tire law or
  wheel dynamics, or there is no stable admissible force realization, stop and return for selection
  review.
- **B · SlipX drivetrain and servo.** Stock L2 maps its input demand to `m_p * accel_cmd * R` before
  limits and allocation, then rotates and sums the realized forces and subtracts resistance. Native APEX
  numerical demand may drive this stock path for a separately labeled open-loop characterization, with
  demand and achieved force both retained. The target steer, modelled servo angle, accepted demand,
  delivered torque and force are separate records. A future translated closed-loop interface needs review
  of applied-input history and startup authority. Acknowledging the pre-actuator demand as observed exact
  plant input would invalidate that history.
- **C · APEX actuator realization.** Await calibrated loaded data or the reconciled embedded
  implementation. The audited V11 loop integrates requested acceleration into a speed reference, shapes
  ESC pulses with speed PI, acceleration correction and provisional feedforward, and has state-dependent
  direction/braking logic. The motor encoder reports shaft motion. A force estimate would require separate
  vehicle-motion and actuator evidence. The separate effort protocol documents another endpoint whose
  loaded response is still unverified. [Manual V11 implementation][embsrc] · [Embedded technical
  report][embreport]

## Three configurations and parameter ownership

1. **Matched APEX baseline.** Keep the existing synthetic V2 plant and byte-pinned M1
   controller/reference. It anchors software regression and the effect of the complete vehicle
   substitution.
2. **Independent reference.** Keep stock SlipX parameters for the reference and label the A/B realization
   modes. For a later structural comparison, build a separately identified lab-only bicycle/controller
   parameterization using the existing experimental composition as the seam. Supply the same mass, yaw
   inertia, `lf/lr`, wheelbase, CG height and effective equivalent-steer limit. Match local axle slopes at
   static loads (420 N/rad front and rear for this symmetric set). Predeclare the common grip rule. The V2
   circle cannot match both SlipX peak axes, so a conservative candidate is `mu=1.05`, with residual
   envelope mismatch reported. Document the approximation for allocation, relaxation and load sensitivity.
   Keep weights, algorithm, rates and solver settings pinned and rebuild prediction and TVLQR from the
   same experimental parameters. The V2 load-proportional allocation and SlipX's RWD/spool remain part of
   the structural difference. Attribute effects to the plant package until a separate ablation isolates a
   mechanism. Use this **same** controller on matched-parameter bicycle and SlipX plants with mode A,
   common initial conditions, Planning reference and overlapping validity bounds. Run the exact frozen M1
   versus SlipX separately as a combined structural/parameter test. An identified-versus-assumed parameter
   comparison should vary parameters at fixed plant and actuator structure.
3. **APEX-specific SlipX.** Build a separate parameter manifest only after reference integration. Record
   value, SI unit, source/revision, measurement condition, category and uncertainty or unresolved status
   per field. Use measured, derived from measurements, identified, manufacturer specification,
   literature-derived, engineering assumption and software configuration as distinct categories. The model
   supports simulation-based robustness assessment. Held-out physical manoeuvres would be required to
   claim predictive validity for the real TT-02. [Workbench experimental composition][weights] ·
   [Parameter treatment path][treatments]

| APEX intake | Mapping and limitation |
| --- | --- |
| Weighings of 1.670 kg total, 0.819 kg front and 0.868 kg rear. Wheelbase 0.257 m, `lf=0.1322 m` and `lr=0.1248 m`. | Total and axle weighings are reported measurements. Axles sum to **1.687 kg**, 0.017 kg above the separate total. The supplied CG distances are consistent with normalizing the axle readings by their sum. Preserve raw values, provisionally keep separately reported total with the derived geometry, and reweigh the same race-ready setup before identifying load-sensitive parameters. |
| Track 0.156 m. Unloaded radius 0.0325 m. Clearance 0.023–0.026 m static and 0.009 m compressed. Reported spring compression 0.010 m. | Provisionally use 0.156 m for both wheel-centre tracks, pending separate measurement. The unloaded radius is a geometric datum pending loaded rolling radius. Use the proposed 0.050 m height and 0.035–0.070 m exploratory range only as engineering assumptions. Clearance and spring travel are insufficient to infer wheel travel, wheel rates, geometry or motion ratios. |
| Static steering at 1250/1500/1750 µs | Left +20°/0°/−18°, right +18°/0°/−20°. Store the individual measured endpoints (convert to radians) and `±0.33161256 rad` as the reported equivalent limit. SlipX parallel steer can consume the equivalent limit. Store the actual linkage measurements for a future Ackermann/linkage model. Intermediate angles, asymmetry, backlash and dynamic response need calibration. |
| TT-02 AWD, 8.27:1, Torque Tuned 54358, THW-1060-RTR, Carson CS 6 Reflex, 2S 5.2 Ah LiPo | Hardware identifiers and nominal specs. Confirm differential hardware, gear ratio and exact servo variant. The SlipX fixed split is a model assumption. 7.4 V nominal and 8.4 V full do not identify empty voltage, sag, current limits, efficiency or braking torque. ESC neutral 1500 µs and raised-wheel startup near 1565 µs are observations. 1000–2000 µs and forward/brake/reverse are configured. No fitted motor-to-ESC gain follows. |
| MT6701 16,384 counts/motor revolution, MPU-6050, Pi 5/ESP32-S3. Software uses 100 Hz telemetry, 1 rad/s slew, ±0.5 m/s² manual limit, +25/−10 km/h reference caps | Hardware inventory and software settings. Verify encoder timing and gear/rolling-radius scale with independent ground speed. None of the software settings measures vehicle capability. Manual V11 is a commissioning baseline. |

For an APEX L2 profile, prioritize repeatable corner weighing, actual wheel-centre geometry, loaded
rolling radius, CG height and yaw inertia, and steering sweeps/steps with synchronized wheel angle, speed,
gyro and commands. Use low-slip steady cornering and transient steer to constrain axle stiffness and
relaxation. Add coastdown, loaded drive/brake tests with independent ground speed, and combined-load tests
to identify resistance, slip, peak friction and actuator response. Synchronize ground speed, IMU, encoder,
battery and pulse records. Separate the braking protocol from reverse, and qualify any inferred force
against drag, IMU pose and body-frame transport. Keep load sensitivity as a labeled assumption until a
multi-load test supports it. SlipX requires yaw inertia and tire inputs for the force study. Load
distribution in L2 is algebraic and its lateral axle split assumes a quasi-static yaw balance. Its loader
also requires inertia tensor entries and stock L2 actuator/electrical fields, so isolate unused
assumptions or bypass them only in the reviewed ideal mode. Wheel rotational inertia, dynamic roll/pitch,
spring/damper rates, motion ratios and roll stiffness distribution can wait for SlipX L2. NeoRacer,
AutoRally and CommonRoad need measured or otherwise justified equivalents for their rotating wheels,
suspension and inertia. Contact-friction tuning in MuJoCo/Gazebo and CommonRoad’s full-size tire
coefficients require independent RC evidence before APEX prediction claims.

Team-source readback used the shared Drive, both named reports and `car.yaml` at the reviewed perception
revision `7fc57ec71b9a76edecb702f001c7818a0ce47e5c`. Its delay/slip placeholders are software values. The
embedded source was inspected at `95ac2d870d2595ff09c64f304272fa34c6a9d063`. Planning repository access
resolved `721367a46fec37a2bedb94b685b7d32f2acd23ca`. The first comparison uses the Workbench’s pinned
frame and reference. [Drive][drive] · [Perception work record][perrecord] · [Physical car
configuration][car] · [Planning source][planning]

## Bounded HF-W1 proposal

1. Pin and record SlipX source/build, toolchain, dependency lock, parameter-file checksums, initial
   conditions and runtime manifest. Add an opt-in, off-by-default plant-only path with baseline assets
   intact. Stay headless and use only the stock reference data. Prove vanilla L2 build/import/reset and
   one-step adapter parity using the B input. Implement the smallest reusable A seam only if the
   feasibility probe supports it.
2. Predeclare a compact open-loop matrix with one straight drive/brake case, step steer, one combined
   braking/turning case through saturation, and a low-speed rejection case. Include a mirrored step steer,
   one exact repeat and one half-step refinement per admissible case. Cap each scripted trace at 2 s. Keep
   NMPC and TVLQR inactive during this package. Verify mirrored turns, axis/force signs, normal-load
   balance, friction limits, force/mass rotation and residual, justified steering rate/travel, resets,
   finite states, projection and seam crossing, exact off-grid command holds, and repeatability on the
   same build. Check step refinement, record differences between stock L2 and mode A, and retain each
   force-infeasibility event. Verify legacy baseline identity via focused entry-point, receipt, replay and schema checks.
   Count any necessary added headless probes separately from later dynamic results.
3. Stop for review with raw traces, build identity and explicit pass/fail outcomes. The key risks are
   force-mode feasibility, steering and allocation mismatch, low-speed conditioning, parameter
   identifiability and clock/projection errors. A later separately authorized campaign should match
   reference and timing, including zero, injected and measured latency, stale states, physics continuing
   during solve and skipped deadlines. Measure errors on common time/progress, lap completion/time and
   clearance, per-wheel tire utilization, constraint excursions, prediction error at matching horizons,
   trajectory stitch continuity, solver failures and deadlines, and plant/solver cost separately. Retain
   failures, timeouts, partial runs and uncertainty sensitivity. Qualify Pi timing and vehicle
   prediction in separate studies.

**HF-P0 checks.** Static candidate and Workbench source inspection plus isolated ARM64 import feasibility.
No vehicle rollout, optimizer, controller change, firmware change or physical experiment was performed.
The SlipX source build imported at Python 3.12.14 as 0.3.0, and instantiated the shipped 13-state L2/RK4
model. CommonRoad 3.0.2 imported on the same Python and loaded its Ford Escort parameters. The NeoRacer
source built at Python 3.14.3 as 0.39.0 and imported alongside MuJoCo 4.1.0. The first XML load exposed
Git LFS pointers. After materializing and hash-checking 35 pinned mesh assets, both MJCF models compiled
headlessly and allocated simulator state at time zero. AutoRally execution was not probed. HF-W1 awaits
Primary acceptance.

[parent]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/commit/4ced26de43ff9df9bddebe8d11a2c97120e968fa
[identity]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/tools/apex_workbench/m1_lab/assets/identity.json
[slip]: https://github.com/ibrahimsel/slipx/blob/468490f5cf46386ad9fce463336deedd559b6912/src/core/slipx_core/src/l2_double_track.cpp
[slipload]: https://github.com/ibrahimsel/slipx/blob/468490f5cf46386ad9fce463336deedd559b6912/src/core/slipx_core/include/slipx/load_transfer.hpp
[slipcar]: https://github.com/ibrahimsel/slipx/tree/468490f5cf46386ad9fce463336deedd559b6912/examples/cars/reference_1_10
[slipid]: https://github.com/ibrahimsel/slipx/tree/468490f5cf46386ad9fce463336deedd559b6912/docs/identification
[slipconv]: https://github.com/ibrahimsel/slipx/blob/468490f5cf46386ad9fce463336deedd559b6912/src/core/slipx_core/include/slipx/conventions.hpp
[neo1]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/blob/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/assets/neoracer.xml
[neo2]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/blob/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/assets/racecar_neo_v2.xml
[neostep]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/blob/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/src/neoracer_mujoco/racecar.py
[neopaper]: https://arxiv.org/abs/2607.26855
[neospec]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/blob/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/src/neoracer_spec/neoracer.py
[neospec2]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/blob/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/src/neoracer_spec/racecar_neo_v2.py
[neoruns]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/tree/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/assets/runs
[neotests]: https://github.com/Neobotics-Foundation-Inc/neoracer-mujoco/blob/e34c8d47ce947653064ea3730d3ba26b82ebdcbe/validation/test_racecar_neo_v2.py
[cr]: https://pypi.org/project/commonroad-vehicle-models/3.0.2/#files
[crcommit]: https://gitlab.lrz.de/tum-cps/commonroad-vehicle-models/-/blob/master/MATLAB/vehiclemodels/vehicleDynamics_ST.m
[crpaper]: https://commonroad.in.tum.de/tools/model-cost-functions/
[crissue]: https://gitlab.lrz.de/tum-cps/commonroad-vehicle-models/-/issues/1
[arx]: https://github.com/AutoRally/autorally/blob/48bae14fe4b2d56e5ca11fd2fec3d7dfac7a0e75/autorally_description/urdf/autoRallyPlatform.urdf.xacro
[arc]: https://github.com/AutoRally/autorally/blob/48bae14fe4b2d56e5ca11fd2fec3d7dfac7a0e75/autorally_gazebo/nodes/autorally_controller.py
[arpaper]: https://arxiv.org/pdf/1806.00678
[rcpaper]: https://f1tenth.github.io/publications/Pursuit_Controller.pdf
[worker]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/tools/apex_workbench/m1_lab/worker.py
[matched]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/tools/apex_workbench/m1_lab/assets/independent_v2.py
[wheel]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/tools/apex_workbench/m1_lab/assets/apex_control-1.0.1-py3-none-any.whl
[weights]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/tools/apex_workbench/m1_lab/weights.py
[treatments]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/tools/apex_workbench/m1_lab/treatments.py
[coords]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4ced26de43ff9df9bddebe8d11a2c97120e968fa/src/apex/coordinates/frenet.py
[drive]: https://drive.google.com/drive/folders/1PCa3aUHDGE4jqURG8knSklRRpxAXbOTu
[embreport]: https://drive.google.com/file/d/1Og2roL_bzWXwqqyt4taICBvet6RxzSNP/view
[embsrc]: https://github.com/alyeldeenahmed/APEX-Embedded/blob/95ac2d870d2595ff09c64f304272fa34c6a9d063/firmware/laptop_manual/acceleration_control.h
[perrecord]: https://drive.google.com/file/d/1LL5O5FWNwHy4DXBfqBWMDUhzuWXaxXuK/view
[car]: https://github.com/FatmaAshraf23/grad-perception/blob/7fc57ec71b9a76edecb702f001c7818a0ce47e5c/apex_bringup/config/car.yaml
[planning]: https://github.com/fayrouz-moharam/Path-and-trajectory-planning/tree/721367a46fec37a2bedb94b685b7d32f2acd23ca
