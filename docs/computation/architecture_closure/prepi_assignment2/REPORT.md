# Assignment 2 comparative Pi qualification package

**Engineering Review PASS · Verification VERIFIED_AWAITING_ACCEPTANCE**

The transfer archive contains a compact offline Git checkout at
`7a42a93b77c607cc3c2d0c38bfd6c677e313d3d8` and one operator launcher.
It binds the exact Assignment 1 replay and parity inputs to the final
temporary-only plan for A-JIT and time-aware ASAP-R-JIT. The archive
includes the operator README, verified dependency lock, and the separate
Primary request. Its SHA-256 is
`e11a0cc53152d590b470ff716fac43dfabed89475b84d7f442671c1d62b65ebb`.

[Final plan](TARGET_PLAN.json) · [Primary authorization request](AUTHORIZATION_REQUEST.json) ·
[Operator README](distribution/README.md) · [Machine-readable verification](VERIFICATION.json)

## Engineering Review

Compared the packaged source and data against accepted Assignment 1 delivery
`dccb5f69e99396fb8774e51cfa798b71a710aefd`. Controller mathematics, TVLQR,
optimizer settings, replay histories, and time-aware release-to-commit
estimator behavior match the reviewed sources. Each retained trace provides
1,200 observations and reaches beyond both previous ASAP failures by its last
observation at 11.99 s. The corresponding progress is 57.846 m for A-JIT
and 58.079 m for ASAP-R-JIT.

The finalized plan runs one 12-second window per eligible architecture under
each workload condition. It calls for one ARM64 native installation per graph
using the reviewed strict flags, two fresh loading and parity processes, and
one numerical thread per process. Candidate-specific failure remains separate
from campaign-wide hardware or resource stops. The launcher reports
installation and compiler/link elapsed time, hardware monitoring, stage
results and the verified archive path. The output guard measures the entire
owned temporary workspace, including caches, against the 1 GiB cap.
Recovery only handles an exited campaign and preserves evidence before cleanup.

Recorded-state computational replay measures Pi computation and timing.
Its command records are software outputs, with IPC between the planner and
replay coordinator. The target path has no physical device command interface.
Native Linux artifact generation, device telemetry availability and target
timing will be established during the authorized Pi campaign.

## Verification

- Checked the distribution SHA-256, extracted it to a clean location, and
  verified 599 member checksums. The offline sparse Git checkout passed
  `git fsck` with both protected tags and all 467 scientific bindings.
- Ran all 13 focused, optimizer-free packaging and runner tests in the clean
  extraction. They cover authorization, monitored process failure, hardware
  flags and temperature, aggregate workspace output, independent candidate
  behavior, archive checksums, cleanup and interruption recovery. The first
  restricted Mac verification could not read the process tree via `sysctl`.
  The same package passed with normal Mac process-observation access.
- Verified the single launcher, Mac rejection for target preflight, missing
  grant rejection, and exact-request rejection when presented as a grant.
  Checked the positive initialization and missing-tool responses using
  host and telemetry doubles, and checked the pinned dependency versions
  against the available Python 3.12.14 environment.
- Checked the read-only workload helper on a local test process. It emits
  exactly one selected command token with the process name and label.
  The observed test signature carries no departmental approval.
- Read back the original A-JIT-only archive checksum. Preserved its pinned
  executable and separate package. Numerical expenditure remains 2,051.444 s,
  with the prior installation separately charged 1,286.656 s.

## Primary authorization

The prior Pi results and A-JIT-only authorization requests available for
review do not supply verified current departmental signatures. Primary
needs one label, exact process name, and one stable full command argument
per approved process. The command `./launch.sh workload LABEL PID ARGUMENT_INDEX`
collects these fields from a real selected process. The included request
already binds the exact release source, target-plan digest, one-use campaign
identity, temporary mode and absent artifact reuse. The approved signatures
and the separate Primary execution grant are pending.
