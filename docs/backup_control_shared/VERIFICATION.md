# Engineering Review and Verification

**PASS · VERIFIED_AWAITING_ACCEPTANCE**

| Identity | SHA-256 or revision |
| --- | --- |
| Accepted Control foundation | `99407fc1b19c55761f75811c0f1107984bffc192` |
| Original Supervisor | `641a5e13df5bbee9491f107593ec309a43b7488b` |
| Original Backup | `a491d611f0c6fca70c2f3297f8c75fc0a5691a2e` |
| Cumulative Supervisor patch SHA-256 | `1ca21b4d3f23ea149d581d7535ac9f9ac50bac4e3d58886ff0d534b594f0e4be` |
| Backup patch SHA-256 | `315f651223f5b2894cca0ebeb056d098cbb7a03d420c085891be01157e283b88` |
| Shared profile SHA-256 | `9da4bcb4bbbb40f4248eeee6ec3898d53c54b387eb7cc4f2b1afc1e97e47bd95` |

- Both patches passed `git apply --check` and applied to clean copies of the
  exact reviewed revisions. The cumulative patch starts at the original
  Supervisor revision. The earlier accepted patch and both external
  repositories remain preserved.
- **131 focused tests passed** across the Control adapter, patched Supervisor,
  and combined suite. The combined suite instantiated the real adapted
  Backup and patched Supervisor wrappers with an in-memory transport. It
  exercised MPC-only failure with healthy localization, localization loss
  with independent Backup observations, profile and effort rejection,
  stale inputs and blocked gaps, and exclusive selection with original
  stamps and deadlines.
- The combined test re-fed the selected Backup pair as a **synthetic confirmed
  latch**. The real Control adapter admitted its history. Nominal
  re-entry waited for genuine software readiness and a compatible steering
  transition. An unacknowledged prior selection inhibited takeover. Existing
  nominal forwarding and the 50 Hz supervisory watchdog/state behavior
  remained covered by the earlier focused suite.
- Five upstream geometry helpers matched the pinned Backup ASTs. The
  curvature and distance speed laws retain their existing expressions. Only
  the authorized physical configuration, actual-steering anchor, forward-only
  behavior, freshness and longitudinal proposal boundary changed.
- The scalar held-input fixture verified proportional sign, positive
  and negative saturation, nonnegative speed during an idealized stop,
  and zero requested force at rest. It does not model the coupled plant,
  tyre slip, actuator deadbands, actual brakes or transport delays.
- The profile matched both frozen nominal configurations without a solver
  call. Verified the source hashes cited by the profile, all 467 protected
  scientific file bindings, and both frozen Pi archive fingerprints.
  The exported shared modules and patched ROS files parsed with Python
  3.10 grammar. No new racing or physical experiment was run.

Live ROS compatibility and timing, independent speed quality, external
launch, application-boundary steering and lease enforcement, physical braking
and Embedded acknowledgement remain commissioning gates. The implementation
keeps science and runtime selection separate from those gates.
