# Deferred physical-modeling register

The implemented V2 law is a synthetic model. These are explicit unresolved
physical assumptions, not experimental findings about the eventual vehicle.
No extra state or library is introduced by this register.

| Assumption / scientific basis | Expected limitation | Measurements and recommended resolution point |
|---|---|---|
| Ideal axle allocation proportional to quasi-static normal load, now defined for net body x projections | No measured torque split; front wheel force compensates lateral-force rotation, including at zero net a_cmd. Actual drivetrain may not realize it | Motor/differential layout; per-axle wheel torque and longitudinal force under traction/braking/cornering. Resolve during drivetrain SID before physical model adoption |
| Instantaneous requested longitudinal force | Omits motor electrical/mechanical lag, wheel slip, deadband and force saturation beyond the synthetic circle | Command-to-wheel torque/force step and sweep responses, battery-voltage dependence, brake response. Replace allocator/force-realization component through configuration and a specified actuator interface after evidence |
| Steering angle command plus rate bound; gated initial preposition | No identified servo dynamics, backlash, steering compliance or commanded/actual angle distinction | Timestamped actual road-wheel angle, command latency, rate/step responses, geometry calibration. Resolve at actuator characterization; a new state needs a separate evidence-based model specification |
| Quasi-static longitudinal load transfer from body inertial ax | Valid for a level road with negligible pitch angular acceleration; no pitch transient/grade effects | CG height, axle scales, pitch/IMU and axle-load time histories. Validate/revise after mass/geometry SID |
| No lateral load transfer or suspension | Axle aggregation hides inside/outside tire unloading and nonlinear load sensitivity | Track widths, CG/roll-center geometry, corner weights, wheel loads, suspension/roll measurements. Add only if axle bicycle fails measured maneuver validation |
| Constant common mu | Road, temperature and tire variation absent; no friction estimator | Controlled traction/braking/cornering tests on intended surface with load/temperature records. Replace synthetic mu by identified per-condition values before physical handling claims |
| K proportional to Fz and D=mu*Fz | No measured load sensitivity, camber, relaxation or aligning moment | Front/rear force-slip-load sweeps with units/sign calibration. Fit independent axle K,C,D/load laws through versioned configuration; no invented tire fit |
| Reduced MF C_f=C_r=1.3, E=0 | Symmetric unmeasured post-peak tails; C sensitivity 1..1.6 is synthetic only | Independently identified front/rear nonlinear force curves. Add E/shifts only if fit residuals justify them |
| MF lateral law multiplied by a force-circle reserve | Hybrid coupling reduces combined small-slip stiffness; no measured combined-slip surface or wheel-speed dynamics | Combined traction/braking/cornering force maps. Resolve before claiming physical combined-slip accuracy; do not add a full drivetrain just for a constitutive fit |
| Forward vx>=0.5m/s, no standstill/reverse model | Tire slip angle and controller/reference construction do not cover launch from rest. Four-substep prediction fidelity is sampled above 1.1m/s | Low-speed/transition measurements and dedicated numerical-domain study. Standstill/startup remains separately gated; no automatic switch introduced |
| No rolling resistance/aerodynamic force/drag/downforce | a_cmd is tire force/m, so speed decay and power requirements are unrealistic where these matter | Coastdown tests, speed/force/power and aero data. Introduce explicit resistance terms only after specification and review of a_cmd/load-transfer semantics |
| Fixed 100Hz lateral TVLQR plus longitudinal P | Ignores full six-state coupling in feedback design; saturation destroys unconstrained LQR guarantees | V2 mismatch/disturbance evidence first, then identified model tests. Full coupled feedback redesign requires demonstrated incompatibility and Primary approval |
| Quasi-steady reference preprocessing | Variable curvature/speed yields nonzero yaw/lateral dynamics defects despite stationwise force equilibrium | Use current full-channel defects and matched laps; spatial reconstruction only if the simplest approximation is insufficient. Never change Planning line/speed to hide infeasibility |
| Historical terminal P schedule, 1..3m/s/100Hz | Mismatch to nonlinear racing up to6m/s, 0.1s prediction and delayed/asynchronous execution; no terminal region | Separate V2 terminal assessment if experiments expose a mechanism. Invariance/decrease/recursive feasibility need explicit analysis; Riccati matrices alone prove none of these |
| Synthetic timing/scheduling and perfect state | No sensor/estimator, network, ROS, physical latch, WCET or thermal guarantee | Preserve 50Hz external contract; identify timestamp/CG/input truth, execute separately reviewed Simulation/board/physical gates. Frequency selection remains scoped: conservative enriched5Hz, representative geometric gamma-2 10Hz, with gamma-2 5Hz retained as a feasible tradeoff |

Mass, inertia, geometry, friction, stiffness, front/rear shape, limits and provenance
are configuration data. Unknown motor/resistance/actuator coefficients are named
in the registry assumptions rather than assigned fictional values. Existing load
and plant/prediction injection boundaries remain independent. Adding richer
actuator/drivetrain states is not claimed to be a configuration-only operation;
such a change needs the physical interface/model specification above.

The gamma-2 CACHE attempt failed when the current nonlinear root-finding method
evaluated an inadmissible acceleration trial near s0.599858m. This does not prove
that an admissible solution is absent. **Constrained offline reconstruction** is
a possible future investigation on the unchanged Planning line/body-speed profile,
with explicit physical/input-domain handling and separately specified method and
feasibility evidence. It must retain the existing defect-reduction, steering-rate
and periodic-seam prerequisites rather than relax them to obtain a cache. No such
implementation, changed guess, CACHE retry, speed change or P4 execution is
authorized here. The supported geometric-reference selection does not depend on
resolving this optional capability.

Computational Track A (preparation/native compilation) and Track B (solver
alternatives) remain explicitly outside this assignment. They must preserve the
reviewed mathematics and wait for scientific acceptance.
