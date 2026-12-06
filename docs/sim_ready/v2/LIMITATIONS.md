# Remaining Limitations and Owner Obligations

The implementation is a nominal Control subsystem. The original failed startup is preserved; the
one separately authorized corrected2s local smoke passed and both claims are consumed. Engineering/Verification evidence is scoped
in VALIDATION.md. Source package availability is not physical deployment approval.

- Actual Simulation Gym engine source, ROS bridge/current command endpoint, Linux AMD64
  image/native inventory and valid startup/motion agreement are absent. The supplied Phase7 ZIP,
  AMD64 dependency lock and Phase11F.4 PDF establish historical context, not those actual sources
  or runtime compatibility. Exact external identities are in configs/sim_ready/v2/corrective/external_materials.json
  in the source tree, not assumed installed on the target.
- No actual Gym/ROS actuation, truth-feedback run, estimated-feedback run or full lap was executed.
  Existing accepted synchronous Simulation baseline was not modified. The ARM64 original runtime
  is available and separately admitted; it does not qualify AMD64/WSL2 or ROS3.10 native numerics.
- The only actuation contract is exact observed native front-angle plus force/mass latch. The
  independent synthetic plant satisfies it. Gym target-speed/PID, steering-rate-only, saturation,
  external speed caps and asynchronous/delayed application require actual source characterization
  and reviewed semantics. No approximate speed conversion is fabricated or application validation disabled.
- Reference support is same-track forward Frenet periodic/finite sampled geometry and body-vx,
  supplied curvature, authoritative corridor and explicit zero force reference. It does not establish
  dynamic feasibility. Arbitrary Cartesian/time-parameterized/reverse/discontinuous references and
  enriched dynamic targets are unsupported. Runtime replacement requires explicit reset/startup;
  live switching is rejected. Withdrawal/expiration inhibits without a fallback command.
- Startup requires externally established dynamic-domain state/input. Synthetic preposition does
  not qualify physical startup. Original Levine map/closure/clearance concerns, CG alignment,
  R1-R3 and swept-footprint checks remain external obligations.
- Sensor realism, estimation health policies beyond the strict healthy envelope, physical steering,
  tire forces, slip, full footprint clearances and sensor-specific uncertainty must come from their
  owners. Empty/unavailable evidence is explicit; controller quantities are not measured plant truth.
- Deterministic fixed logical preparation delay is qualified only for the selected100Hz/10Hz mode.
  Host wall/CPU observations are descriptive. No hard real-time, Pi, AMD64, hardware, physical safety
  or universal frequency qualification is implied. Existing V1 timing/latency scientific evidence is
  preserved; the historical full campaign is not rerun.
- Transport is local one-client JSONL AF_UNIX with private filesystem permissions and finite bounds.
  It is not a remote network protocol, ROS message package or reconnect/replay service. Clock and
  physics ownership remain external. A failed bridge call revokes its local enabled flag; the owner
  must actually stop physics and invoke its separately approved safety behavior.

Before external testing, the Simulation owner supplies exact engine/endpoint sources and runtime,
reference/origin metadata, authentic100Hz estimate semantics, actual initial input and valid startup,
command characterization straight/corner sequences, bounded plant step-refinement where applicable,
termination/resource criteria and external motion/safety owner. Independently confirm readiness, run
one short isolated truth-feedback test, then a matched estimated-feedback test only with separate
execution authorization. This corrective assignment authorizes no actual Gym/ROS movement or lap.
No automatic retry or gate relaxation is permitted. These missing prerequisites do not prevent review
of the complete standalone implementation, schemas, transport, examples, docs and evidence package.

See [optional reference/velocity progression and recorded replay](PROGRESSION.md). Constant1m/s
is the initial required benchmark; compliant spatially varying body-vx profiles use the same API.
Reference speed does not impose an actuator cap. Subsequent Simulation evidence must include
exact engine/source/vehicle/launch identities and original physics/application histories.


The source-verified upstream candidate is delivered with zero endpoint calls, explicit unsupported
input-history semantics and a Primary policy proposal. It is not complete Gym compatibility. Actual
modifiedCGsource/parameters/PID/queue/observations, a scientific history decision, AMD64 admission,
valid startup and external readiness remain outstanding. No additional numerical campaign or actual
Gym/ROS lap is authorized. See corrective/ for exact source identities, assumptions and procedures.
