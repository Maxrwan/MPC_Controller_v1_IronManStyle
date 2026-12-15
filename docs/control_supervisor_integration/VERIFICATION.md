# Engineering Review and Verification

**PASS · VERIFIED_AWAITING_ACCEPTANCE**

- Control foundation `02e032d78bd918bbd406cc3ce72308a81a2bb85a`.
  Supervisor patch base `641a5e13df5bbee9491f107593ec309a43b7488b`.
  Patch SHA-256
  `c30bea61cb6d738bcc2cf937d1301c8d1fe5d30edd7d575dc41d4cbe71879b98`.
- The checked Perception `StateEstimate.msg` from the December 7 handoff
  has SHA-256
  `6734e20896670549f849609959a6226c3057a606351f1b6e57ebc533982cd346`.
  The adapter validates that message's schema, original clock and frame,
  track identity and exact canonical field ordering.
- 12 focused Control tests passed. 110 Supervisor tests passed after
  applying the patch to a clean copy of Mohamed's exact revision. A
  cross-repository codec test passed using the real Control serializer
  and patched Supervisor parser and pairing. No changes were pushed to
  the Supervisor repository.
- A mocked ROS wrapper forwarded 100 intact original input messages in one
  synthetic second. The same fixture published state 50 times and never
  refreshed a reused input. It also exercised a late Backup command and
  an explicit nominal inhibition. The remaining cases cover continuing
  valid authority after a failed preparation, expired authority and
  silence, stale/invalid feedback and input history, readiness-gated
  re-entry, startup limits, brake and latch behavior, invalid Backup,
  and existing departmental flags.
- The bounded-queue check offered 10,000 already constructed optional
  observations to a capacity of 64. It retained 64 and counted 9,936
  dropped offers. The local CPython observation was 125 ns median and
  167 ns p95 per offer. This measures the in-memory offer only, with no
  competing ROS executor, encoding, or native plant work.
- [Retained evidence readback](retained_verification.json) verifies the
  original input hashes. The A-JIT case exposes 156 optimizer events and
  155 accepted handoff records. The failed ASAP-JIT run exposes 32 optimizer
  events, 31 completed preparation records and 29 earlier accepted
  handoffs. At 4.550 s it records rejection of packet 30 with
  `AC-ASAP-HANDOFF-01`, 0.650 s on active packet 29, and yaw-rate error
  +1.267621 rad/s. The time-aware ASAP-R nominal result projects 208
  optimizer events, 207 recurring preparations and 205 handoffs. These
  identities and counts retain the original stage and timestamp meanings.
- All 467 protected scientific bindings were checked. The archived A-JIT
  and dual-candidate Pi handoffs matched their original SHA-256 values.
  No controller campaign, generated command dispatch, ROS graph or
  physical actuator session was executed.

The 100 Hz result is a callback and provenance check in pure software.
DDS compatibility, cross-topic loss and timing, estimator clock agreement,
exact Embedded input history, external launch ownership, physical braking,
and independent command expiry still require their respective owners'
validation and Primary acceptance. The existing proposed command-silence
limits are provisional.
