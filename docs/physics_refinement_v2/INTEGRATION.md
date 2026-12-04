# V2 propagation and external Simulation change contract

Corrective update: an additive execution-disabled GUI preset and standalone
launcher now expose the revised model, planned cases, common initial state and
retained diagnostics. The [main-GUI hook patch](corrective/workbench_gui.patch)
is prepared and applies cleanly to its bound owning checkout; it has not been
applied there. See [corrective WORK](corrective/WORK.md). All external Simulation
and Pi packaging obligations below remain specifications, not completed integrations.

This branch supplies a new experimental composition. SIM-READY-V1, its source
manifests, archived exports, accepted packet semantics and external 50Hz facade
are preserved. No external engine, board or existing Workbench worktree has been
modified. The following distinguishes implemented candidate integration from
changes owned by another branch/repository.

## Owning-source audit

| Consumer | Candidate disposition |
|---|---|
| Independent NumPy plant | `apex.physics_v2.plant.DynamicBicycleV2`; all six state rates, projected forces, yaw moment and load/force diagnostics use V2 |
| NMPC symbolic model | Independent `SymbolicBicycleV2` injected into `MPCProblem`; no shared NumPy tire evaluation |
| Domain/force constraints | Projected-demand bound plus conservative control box keeps all input trials within analytic closure. Existing load and RK4-stage state guards retained; friction-circle feasibility guaranteed by selected law |
| Delay compensation | Existing nonlinear `ActuationPredictor` receives the same injected V2 model. Its cloned tracker uses V2 problem bounds, so held/feedback inputs remain in the admitted force/load domain. Model parameters/tire must match composition |
| TVLQR preparation | `TrajectoryPlanner` derives all RK4 Jacobians from that V2 symbolic model at100Hz. No cached legacy gains reused |
| Terminal cost | Deliberately retained static-load small-slip design; its nominal-straight leading lateral linearization agrees with V2. This reduced heuristic is documented, not silently represented as exact nonlinear V2 terminal dynamics |
| Fallback | Linear small-slip design remains historical, with1..3m/s/corridor domain. Experimental worker stops on fallback; no V2 fallback qualification is claimed |
| Reference provider/preview | Optional explicit vy,r,body-heading,steering,a_ref fields; course heading remains with the Planning source. Legacy sample defaults are unchanged. Offline cache checks exact source interpolation and model/vehicle/tire identities |
| Experimental Workbench | New isolated worker composes V2 and exports raw states, controls, events, packets and model-specific force/body-acceleration telemetry. Companion report renders these artifacts. Existing GUI's frozen profiles remain untouched; see below |
| Pi benchmark | New composition is portable Python/CasADi source, but the existing vendor package remains frozen legacy. Repackage only after review with V2 source/config/model/cache identities; historical Pi timings cannot qualify V2 or5Hz |
| Parameter admission | One strict versioned JSON registry with SI/provenance/ranges. Plant/prediction use independently supplied `VehicleParameters`; mismatch runs alter plant stiffness only |
| SIM-READY facade | No V2 source admission/profile is created or substituted into V1. New facade admission/export must bind the reviewed candidate and retain50Hz feedback/application,100Hz TVLQR, packet/application authority and no-more-steps rules |

The owning Workbench is on `codex/workbench-v2-ui`, separate from SIM-READY's
ancestry. Inspected `tools/apex_workbench/lap/worker.py`,
`nmpc_scratch_worker.py`, `nmpc_weight_worker.py`, `dynamic_lab.py`,
`qualification_reference.py`, `jobs.py` and their explicit frozen identities.
Their constructors import `DynamicBicycle`/`RACING_TIRE_PHYSICS`; changing those
names globally would silently reinterpret old archives. This branch therefore
provides a separately named experimental runner/report and composition rather
than merging unrelated GUI/history code. GUI selection remains a precise
integration obligation: add a **new** experimental preset using `compose`, bind
V2 source/config/cache identities in its producer capture, instantiate the V2
plant observer, label wheel Fy versus body front-y and actual body ax/ay, and
route saved evidence to a V2 namespace. Preserve all existing preset hashes and
archive readers; never label historical V1 runs as V2. No existing GUI preset
is claimed migrated by this delivery.

## F1TENTH Gym source audit

The supplied Simulation handoff records engine revision
`4fdb9c7e6fb7c701290f4dc18377d07c1681724f`, with November21 source-byte
observations. The live engine/repository on the Simulation owner's machine is
not accessible here. We fetched the corresponding **upstream pinned**
[dynamic_models.py](https://github.com/f1tenth/f1tenth_gym/blob/4fdb9c7e6fb7c701290f4dc18377d07c1681724f/gym/f110_gym/envs/dynamic_models.py)
and [base_classes.py](https://github.com/f1tenth/f1tenth_gym/blob/4fdb9c7e6fb7c701290f4dc18377d07c1681724f/gym/f110_gym/envs/base_classes.py).
The fetched hashes exactly match the supplied November21 observations:
`dynamic_models.py`:e9bebc447179163c11d536228c29a5cc155b6d9916f06e5ad2358259d03af6f6;
`base_classes.py`:8f198397851c5eebfa27562b8d56222e4cc4731eac92344a5128695ffd3b53f6.
This is pinned-source evidence, not a current running engine or parameter-memory
inspection.

In `vehicle_dynamics_st`, Gym's state is `[X,Y,delta,v,psi,r,beta]`; although its
docstring calls v x-velocity, its world kinematics are `Xdot=v*cos(psi+beta)`,
`Ydot=v*sin(psi+beta)` and `vdot=u_accel`, making v the represented speed
magnitude in that implementation. Its equations are a linearized single-track
beta/r model with load-transfer terms and normalized `C_Sf,C_Sr` factors, not
our axle N/rad stiffnesses or reduced MF/circle. It has a kinematic switch below
|v|=0.5m/s. It does **not** implement our complete front-force transformation
or a nonlinear wheel-force circle. Copying Cf=45 into C_Sf is dimensionally
and scientifically wrong; low-slip effective axle stiffness is represented by
`mu*C_Sf*Fzf` and `mu*C_Sr*Fzr` in those equations.

`base_classes.RaceCar.update_pose` buffers steering commands (two-element
buffer), maps desired speed/steering through `pid` to acceleration/steering
velocity, applies speed-dependent acceleration and steering-rate constraints,
and integrates using its selected RK4 or Euler path. Thus `/drive` desired
speed and road-wheel angle are not a direct `(delta,a_cmd)` force pair.
The buffer is a discrete implementation delay, not an identified physical servo.

Even a direct call to Gym's acceleration port requires conversion: for an exact
body model, `vx=V*cos(beta)`, `vy=V*sin(beta)`, and
`Vdot=cos(beta)*a_body_x+sin(beta)*a_body_y`; it is not generally equal to
`a_cmd` or `dvx/dt`. The old linearized Gym equations are not an exact invertible
realization of V2 at finite slip. A speed/PID adapter cannot silently claim
native force realization or identical tires. Keep engine mismatch explicit.

## Minimum Simulation implementation choices

Choose one with the Simulation/Primary review chain before moving externally:

1. **Matched experimental V2 plant endpoint:** inject the independent NumPy V2
   plant behind the renderer/sensor shell; accept SI wheel angle and **net body
   tire force/mass** directly, held at actual latch times. Initialize CG pose,
   body velocities/r and held pair explicitly. Use the authoritative vehicle/tire
   registry and5ms independent plant integration. World integration obeys
   `Xdot=vx*cos(psi)-vy*sin(psi)`, `Ydot=vx*sin(psi)+vy*cos(psi)`, `psidot=r`;
   map Frenet geometry as specified. Do not evaluate V2 through Gym's old beta/r
   RHS or add its PID/steering delay on top without declaring a mismatch.
2. **Keep Gym as a deliberately mismatched plant:** retain its tire/actuator/input
   model and identify/log the applied engine acceleration, steering state,
   actual held inputs and time. Add an explicit reviewed speed/steering adapter;
   do not label its output `a_cmd` truth. Characterize prediction/tracking mismatch
   in a separately reviewed comparison. This option does not update Gym physics.

For a matched endpoint, the exact wheel-force equations, units, branch/domain,
loads and parameter derivations are in [FORMULATION.md](FORMULATION.md). A new
source/profile manifest must bind candidate Git SHA, registry SHA, tire identity,
Planning track/source/interpolation hashes and reference-cache hash. Every report
must say which engine/plant/model version actually generated the state.

Required Simulation-side software tests before a separately authorized moving run:

- Native/body/world sign, CG origin, course/body/beta conversion and canonical
  ordering; both steering signs and asymmetric geometry.
- Zero steering, acceleration/braking/cornering, full X/Y force and yaw moment,
  mg/load transfer, tire envelope and projected-demand domain rejection.
- Compare supplied NumPy/CasADi derivative and equivalent-geometry RK4 fixtures;
  independently test any new world-coordinate plant transcription.
- Exact latched native pair/hold interval and source/proposal/check/ack identity;
  no inferred force truth from `/drive`, desired speed or nominal optimization.
- Genuine50Hz feedback/application plus held100Hz intermediate calls; delayed,
  stale, missing/conflicting application reports; skipped planner/tracker deadlines
  separately; active trajectory reserve; fault/termination with no further steps.
- Cache invalidation for model, vehicle, tire, track or Planning changes; seam
  continuity; unchanged requested line/body-speed; infeasible reference rejection.
- Plant motion throughout zero/injected/measured solving latency, application-state
  staleness and actual steering-rate enforcement using preceding actual latch.

Supplied Simulation files and SIM-READY-V1 release are unchanged. The external
integration deliverable is this precise change/test specification. No external
message, engine patch, live test or deployment is claimed.
