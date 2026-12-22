# Levine RK4×8 verification

**Acceptance failed.** The sole five-second attempt contained at 1.051 s
when Plan 7 crossed the 0.65 m/s predicted-stage qualification limit after
original optimizer admission. Six exact activations and 87 native receipts
preceded containment. No corrected distribution was published. See the
[recorded outcome](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/codex/m1-simulation-sdk/docs/m1_simulation_sdk/LEVINE_RK8_RESULT.md).

The scoped candidate is `apex.m1-simulation-sdk/levine-rk8-1`. Its source,
reference, limits, coupled preflight and smoke gate are recorded in the
[Control repository](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/codex/m1-simulation-sdk/docs/m1_simulation_sdk/LEVINE_RK8_PLAN.md).
The original RK4×4 SDK's Plan 5 failure is retained separately. The optimizer
uses the original constraints and bounds and the extra stage evaluations
of the 12.5 ms nominal integrator. The original 0.5 m/s model floor is outside
the bounded qualification. No live Gym/ROS, commanding Localization,
obstacle avoidance, lap or physical controller performance is claimed.
