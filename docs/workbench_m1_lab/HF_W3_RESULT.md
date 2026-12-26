# HF-W3 · Experiment C stopped at the second C2 activation

**C2_AUTHORITY_STOP**. The frozen-controller comparison used the parameter
mapping in [the register](HF_W3_PARAMETERS.md), the same frozen graph, the
historical gamma-1 trajectory, and identical initial conditions and logical
availability rules. Independent Engineering Review passed exact execution
revision `3a5d4fd51f3e0423a1ce2a2bde1682c818829142` and independently exercised
the production receipt boundary with a C2 discrete steer and off-grid hold.
Source-pinned qualification passed. Maximum reference-envelope low-slip
NMPC multiplier was 0.22330, TVLQR damping error 6.94e−5, and short C2 1 ms
versus 0.5 ms refinement differed by at most 1.51e−7 in the worst component's
SI unit. An optimizer-free harness initially applied the neutral latch twice
at reset. Removing that duplicate fixed qualification before any reservation.
[Prospective protocol](HF_W3_PROTOCOL.md) · [Qualification](hf_w3_experiment_c/qualification.json)

## Experiment C results

| Quantity | C1 matched V2 | C2 SlipX Mode A |
| --- | --- | --- |
| Smoke | Passed at 3.000 s | Stopped at 0.302461482 s |
| Progress at final sample | 8.5611 m | 0.78166 m |
| Successful solves, activations, applications | 20, 19, 275 | 3, 1, 14 |
| RMS lateral, heading, speed on common 0–0.302461482 s | 0.02457 m, 0.07570 rad, 0.06204 m/s | 0.02948 m, 0.09765 rad, 0.06225 m/s |
| Minimum clearance over each retained smoke | 0.37003 m | 0.36926 m |
| Peak native grip indicator | 0.37429, V2 axle | 0.63771, SlipX maximum wheel |
| Mean optimizer / preparation wall time | 57.49 / 89.73 ms | 42.67 / 73.03 ms |
| Mean outer plant interval wall time | 5.25 ms | 7.46 ms, including inversion |
| Maximum realized force residual | V2 analytical force closure | 0.99285 µN |

C2 admitted plan 1 at the common **159.461482 ms** stitch. At plan 2 activation
(**302.461482 ms**), the newest 100 Hz estimate gave a **−1.04743 rad/s** yaw
residual against the plan's first node, beyond the frozen **1.0 rad/s** bound.
Exact-time truth gave **−1.04275 rad/s**. The incumbent still had **0.657 s**
reserve. All three optimizer solves succeeded, and applied force stayed within tolerance. The first three prepared plans and release events match exactly across C1/C2. On 65 common state times, the maximum yaw-rate difference was 0.72319 rad/s and the maximum lateral-position difference was 0.01150 m.
This is an activation-authority failure under structural plant substitution.
The traces support a mismatch in predicted yaw evolution of the two plant
packages. Attribution to a specific tire, load transfer, drivetrain or
relaxation mechanism requires a controlled ablation.

The ledger consumed **2 of 4 closed-loop attempts**, both smokes, with **0 lap
attempts** and **69.71 aggregate worker-wall seconds**. No retry was made.
Controller preparation and optimizer timings are recorded independently of
plant timing. The C journal gives C2 full interval timings, force preflight
timings and 37,967 map evaluations. It does not separately time the internal
stage inversion or every individual TVLQR update. Full-smoke timing averages
have different support and are host descriptions. The common interval includes
the neutral startup and part of the first activated packet.

![Experiment C common-support tracks and errors](hf_w3_experiment_c/comparison.png)

[Raw traces, ledger, and metrics](hf_w3_experiment_c/) · [Independent activation readback](hf_w3_experiment_c/independent_readback.json) retain prediction packets,
authority and application events, nominal and corrected input histories, body
motion, and C2 per-wheel force, load and slip stages. The metric reader aligns
predicted nodes with subsequent journal times. The historical Task 007B
gamma-1 case shares geometry and reference but predates frozen M1. Its
59.012767 s zero-progress-weight comparable lap is historical context, since
Experiment C has no lap times. The accepted M1 release uses a different
gamma-2 profile. [Historical Task 007B results](../TASK007B_RESULTS.md)

## Finer integration and future AWD work

See the [separate numerical investigation](HF_W3_NUMERICS.md). The 3.5 kg
results permit a further numerical design study. Experiment A retains its
HF-W2 stop. Supported graduation findings are the C1 test pass and the
specifically measured C2 authority stop, plus scoped numerical integration
evidence. The simulation uses provisional parameters.

The APEX-specific AWD work is ready for **scope and data review**. Start with
the physical measurement and source distinctions in HF-P0, establish track
width, loaded radius and steering calibration, and quantify unknown tire,
inertia and drivetrain parameters. Reuse the Mode A harness to check native
authority and Mode B for explicitly non-exact actuator characterization.
The Experiment C stop remains a prerequisite engineering question. Hardware,
physical validation, adaptive integration and later campaigns need separate
authorization.
