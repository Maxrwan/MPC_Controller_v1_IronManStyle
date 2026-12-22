# Levine RK4×8 exploratory verification

This RK4×8 SDK preserves the frozen M1 wheel and the 88/123/642 Levine prediction
graph and bounds. The exploratory fixture removes the extra 0.65 m/s containment
floor and records supplementary numerical warnings. The preceding contained
Plan 7 attempt remains documented in the [historical result](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2b9c34214218560672be9e0f650fcb349fb2781e/docs/m1_simulation_sdk/LEVINE_RK8_RESULT.md).

The [execution protocol and evidence](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/codex/m1-simulation-sdk/docs/m1_simulation_sdk/LEVINE_EXPLORATORY_PLAN.md)
describe the scoped verification. Live Gym/ROS, commanding Localization, obstacle
avoidance, formal numerical qualification and physical operation require separate
evidence.
