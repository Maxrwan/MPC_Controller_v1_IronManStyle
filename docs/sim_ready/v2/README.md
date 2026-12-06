# APEX Control SIM_READY_V2

**WORK_COMPLETE_PENDING_REVIEW. Genuine numerical qualification is blocked:** the sole
authorized attempt failed startup admission before motion and is consumed. No retry is authorized.
See VALIDATION.md and the independent audit. This additive integration subsystem retains the V1 scientific
source and synthetic configuration. It owns nominal control and logical scheduling. It grants no
physical motion permission. Read [delivery evidence](VALIDATION.md) for actual executed checks.

The recipient calls the admitted `apex.sim_ready.v2.runtime.open_control` factory or uses the
AF_UNIX client. Internal NMPC, delay prediction, gain generation, packet admission and TVLQR
are coordinated by `APEXControl`. No component reconstruction is needed.

- [Authoritative API and timing](APEX_Control_Integration_Contract.md)
- [Physical environment requirements](Physical_Simulation_Requirements.md)
- [Installation and connection commands](QUICK_START.md)
- [AI implementation context](AI_IMPLEMENTATION_CONTEXT.md)
- [Evidence and analysis](EVIDENCE_GUIDE.md)
- [Bounded limitations and missing artifacts](LIMITATIONS.md)

Machine-readable messages live in `schemas/sim_ready/v2/`. The PDF contracts beside these editable
sources carry the same content. The source archive includes runnable implementation and examples;
the exact numerical Docker image must be transferred separately. ARM64 evidence does not establish
Linux AMD64 qualification. No actual Gym/ROS lap is claimed.

See [optional reference/velocity progression and recorded replay](PROGRESSION.md). Constant1m/s
is the initial required benchmark; compliant spatially varying body-vx profiles use the same API.
Reference speed does not impose an actuator cap. Subsequent Simulation evidence must include
exact engine/source/vehicle/launch identities and original physics/application histories.
