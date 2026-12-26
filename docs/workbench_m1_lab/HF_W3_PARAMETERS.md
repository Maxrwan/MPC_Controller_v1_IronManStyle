# HF-W3 Experiment C parameter register

The APEX Control 1.0.1 frozen wheel supplies both the original V2 controller
parameters and the C1 bicycle parameters. C2 loads the pinned SlipX L2 reference
into a separate in-memory effective parameter object. The shipped reference and
HF-W2 3.5 kg equal-friction configuration retain their original bytes.

| Quantity | C1/V2 | Effective C2/SlipX | Provenance and scope |
| --- | --- | --- | --- |
| Mass | 2.0 kg | 2.0 kg | Frozen M1's `physics_refinement_v2.json`. |
| Yaw inertia | 0.025 kg·m² | 0.025 kg·m² | Frozen M1. L2 roll and pitch are algebraic. Its required but unused transverse inertias are 0.0125 and 0.035 kg·m², obtained by scaling the provisional upstream values by the yaw-inertia ratio to retain a consistent tensor. |
| Axle distances and wheelbase | 0.150 m each, 0.300 m total | Same | Frozen M1. |
| CG height | 0.040 m | 0.040 m | Frozen M1. SlipX uses it in its own load-transfer model. |
| Steering | ±0.400 rad, 1 rad/s sampled increment | Same | Frozen M1 port contract. C2 applies the admitted value to both front wheels at the event and holds it. Mode B retains its stock servo. |
| Static normal load | 9.810 N per axle | 4.903325 N per wheel | Equal axle distances and mass. Frozen V2 uses 9.81 m/s² and pinned SlipX uses 9.80665 m/s², a retained 0.034% nominal-load difference. |
| Small-slip lateral slope | 45 N/rad per axle | 45 N/rad on each L2 axle input, 22.5 N/rad per tire | Frozen M1. C2 substitutes the effective loaded L2 inputs directly. The upstream implementation halves these axle inputs and computes its MF-lite slopes at the local nominal loads, so no second halving or stale 3.5 kg nominal-load scaling is appropriate. |
| Nominal friction | 1.0 common V2 circle coefficient | 1.0 in both directions on all contacts | Match peak reference coefficients at static load. Tire law, force envelope and response to load transfer retain their original distinct formulations. |
| Drive allocation | V2 load-proportional body-longitudinal allocation | AWD with 50:50 nominal front/rear allocation | C2 overrides the upstream RWD layout. The stock L2 AWD code splits candidate demand equally before differential and grip constraints. Realized front/rear forces need not be equal and are not the V2 force allocation. |
| Axle differential | No counterpart in V2 | Spool | Retained upstream setting, one differential type across driven axles. Its wheel-speed closure and unequal tire loading can cause different left/right forces with the same nominal axle demand. |
| Front and rear tracks | No counterpart in V2 | 0.240 m each | Inherit the provisional upstream reference without inferring physical APEX dimensions. |
| Loaded rolling radius | No counterpart in V2 | 0.050 m | Inherit provisional upstream radius. |
| Longitudinal slip stiffness | No counterpart in V2 | 120 N per unit slip | Inherit the equal front/rear L2 value. |
| Tire load sensitivity | No equivalent L2 exponent | 0.15 | Inherit the upstream provisional MF-lite load-sensitivity exponent per tire. Longitudinal and lateral load transfer remain part of the contrasting dynamics. |
| Tire dynamics and shape | V2 bicycle formulation | Relaxation length 0.045 m, MF-lite C=1.68 and E=0.42 | Inherit upstream values. Equal initial slope does not equate nonlinear or transient behavior. |
| Electrics, rolling resistance and servo | Ideal native endpoint | Stock parameter fields retained | HF-W1 Mode A bypasses ESC, battery, rolling and aero resistance, and steering-servo lag. The fields remain intact for the separate Mode B workflow. |

The adapter records maximum individual-wheel ellipse utilization for each C2
axle group and retains every wheel's native force, load, slip and limit.
C1 axle utilization and C2 per-wheel utilization represent their respective
force budgets. Their numerical values are meaningful within those definitions.

Reset initializes geometric relaxed slip angles, wheel speed using local
longitudinal velocity and rolling radius, and the upstream electrical reset
state. Latch preflight evaluates the exact new steering angle on a copied
state with the requested body force. Rejection preserves the previously
committed plant state and command. Integration uses the HF-W1 stages and
force tolerance. The zero-duration force-probe wall time is recorded
separately from the interval integration wall time. Inversion evaluation
counts are recorded for every stage. The interval time includes inversion,
integration and projection.
