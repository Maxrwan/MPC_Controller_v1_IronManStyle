# Actual Simulation response checklist

The machine assumption register is `configs/sim_ready/v2/corrective/compatibility_assumptions.json`.
It distinguishes CONFIRMED_UPSTREAM, REPORTED_EXTERNAL, CONFIRMED_TARGET, ASSUMED_CANDIDATE
and UNKNOWN. There are currently zero actual-target confirmed entries. Each row names evidence,
consequence, required inspection/test and affected component so the response can produce targeted edits.

Supply an immutable response package containing:

- Installed conventional Gym repository/revision plus actual base_classes.py, dynamic_models.py,
  f110_env.py and modifications, file hashes and applicable notices; historical hash lists alone are insufficient.
- Actual configured parameter dictionary, geometry/CG/frame/footprint origin and units; modified
  low-speedCGblend0.4..0.5m/s and0.10s relaxation equations/branch/reset behavior.
- Exact speed PID/controller implementation and effective gains, steering queue/reset/delay/limits,
  previous acceleration-to-speed adapter, endpoint definition and available actuator observations.
- Explicit physical speed limit, integration cap and approved experiment envelope; effects on positive
  acceleration near1m/s. No cap is silently adopted/removed because the reference is1m/s.
- Clock/physics-step owner, actual integrator/timestep/substeps, lockstep coordinator, ROS bridge and
  messages. The new external event grid is10ms, not five10ms steps per synchronous50ms command.
- Authentic StateEstimate construction, physical point, all six state channels, track/Frenet mapping,
  frame/timestamps/sequence, health and uncertainty conventions. No restamping or hidden truth fallback.
- Actual LinuxAMD64/Python3.12.16 image/container/executable/distribution/native identities. The
  supplied AMD64 lock is preparation evidence only; existing ARM64 admission does not establish equivalence.
- Valid startup and actual initial input, external motion/safety owner, stop/no-more-steps procedure,
  run resource/coverage conditions and original Phase11F.4 command/physics/feedback histories where available.

After source inspection, update only the affected version/profile/endpoint components. Confirm the
scientific input-history decision separately before any translated control application. Keep the
existing Simulation baseline unchanged; no actual Gym/ROS lap or physical test is authorized here.
