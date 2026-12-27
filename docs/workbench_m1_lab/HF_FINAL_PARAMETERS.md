# HF-FINAL effective vehicle and provenance

The vehicle treatments overlay the accepted HF-W3 L2 mapping of the frozen
2 kg bicycle parameter block. Each instantiation loads an independent SlipX
model and reads back its copied L2 parameters. The historical spool case and
upstream reference assets remain available for replay. The qualification
command exercises C2-OPEN and C2-FINAL.
[Parameter and endpoint implementation](../../tools/apex_workbench/m1_lab/higher_fidelity/wfinal/plant.py) ·
[HF-W3 mapping](HF_W3_PARAMETERS.md)

| Effective quantity | C2-SPOOL | C2-OPEN | C2-FINAL | Provenance |
| --- | ---: | ---: | ---: | --- |
| Mass, kg | 2.000 | 2.000 | 2.000 | Frozen V2 comparison. |
| Yaw inertia, kg·m² | 0.025 | 0.025 | 0.025 | Frozen V2 comparison. |
| Front / rear axle distance, m | 0.150 / 0.150 | 0.150 / 0.150 | 0.150 / 0.150 | Frozen V2 comparison, 0.300 m wheelbase. |
| CG height, m | 0.040 | 0.040 | 0.040 | Frozen V2 comparison. |
| Front / rear axle nominal cornering slope, N/rad | 45 / 45 | 45 / 45 | 45 / 45 | Frozen V2 comparison. SlipX halves axle input once to 22.5 N/rad per nominal contact. |
| Front / rear track width, m | 0.240 / 0.240 | 0.240 / 0.240 | 0.182 / 0.182 | Spool and Open inherit the reference. Final uses the reported physical APEX track-to-wheelbase ratio as a geometric guide, 0.300 × 0.156 / 0.257 ≈ 0.1821 m. |
| Effective rolling radius, m | 0.050 | 0.050 | 0.038 | Final scales the reported unloaded tire radius, 0.0325 × 0.300 / 0.257 ≈ 0.0379 m. APEX loaded rolling radius remains unknown. |
| Nominal per-wheel longitudinal slip stiffness, N per unit slip | 120 | 120 | 68.6 | Final approximately preserves the upstream nominal stiffness-to-static-load ratio, 120 × 2 / 3.5 ≈ 68.57. The explicit effective nominal L2 input is 68.6. |
| Front / rear relaxation length, m | 0.045 / 0.045 | 0.045 / 0.045 | 0.020 / 0.020 | Final's shorter length is a Primary-approved synthetic assumption reflecting the smaller vehicle and softer tires. Experimental identification remains outstanding. |
| Nominal longitudinal / lateral friction | 1.0 / 1.0 | 1.0 / 1.0 | 1.0 / 1.0 | Matched nominal V2 coefficients. |
| Tire load exponent, MF-lite C and E | 0.15, 1.68, 0.42 | 0.15, 1.68, 0.42 | 0.15, 1.68, 0.42 | Pinned upstream reference. |
| Nominal drive allocation | AWD, 50:50 | AWD, 50:50 | AWD, 50:50 | Pinned L2 allocation before projection and tire limits. |
| Differential | Spool | Open | Open | HF-W3-R1 supported removing the two-locked-axle assumption from the nominal synthetic vehicle. |
| Steering travel and sampled increment | ±0.400 rad, 1 rad/s | ±0.400 rad, 1 rad/s | ±0.400 rad, 1 rad/s | Frozen native contract. |

The symmetric SlipX static load is 4.903325 N per contact and 9.80665 N per
axle using 9.80665 m/s² gravity. V2 uses 9.81 m/s². Each contact's
load-sensitive force limits and slip stiffness scale with
$(F_z/F_{z0})^{1-0.15}$. Radius enters reported wheel speed and inherited
drivetrain bookkeeping. The stock continuous actuator, resistance and
electrical parameters remain intact in the source. Mode A uses the qualified
exact body-force map and held steering endpoint. Four-wheel kinematics,
load transfer, combined grip and tire relaxation remain in operation.
[APEX geometric data and measurement limits](HF_P0_RECOMMENDATION.md) ·
[Pinned L2 source](https://github.com/ibrahimsel/slipx/blob/468490f5cf46386ad9fce463336deedd559b6912/src/core/slipx_core/src/l2_double_track.cpp)

The source YAML's 0.550 m overall length and 0.300 m width belong to the
provisional upstream reference body. Both exceed the approved wheelbase and
wheel-center tracks, respectively. The loader only copies the dimensions
present in L2's parameter schema. Overall body length and width stay in
source metadata. No scene body or footprint participates in Mode A
execution. The campaign continues to measure clearance from the CG to the
track corridor with the original frozen controller geometry and authority
checks. A complete body and tire footprint needs additional dimensions.
The transverse inertias remain the HF-W3 values of 0.0125 and 0.035 kg·m²,
with their HF-W3 proportional-scaling provenance. Planar L2 uses the yaw
inertia. The revised values are approved synthetic assumptions. Their
physical validation on APEX remains outstanding.
