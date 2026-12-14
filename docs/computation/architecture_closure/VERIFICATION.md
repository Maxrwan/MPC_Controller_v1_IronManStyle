# Architecture closure Engineering Review and Verification

**VERIFIED_AWAITING_ACCEPTANCE** for the bounded local work and the prepared
target handoff. This disposition covers reproducible code and evidence, including
the recorded ASAP and reserve stops. A-JIT alone qualifies to enter the separate
target phase.

## Engineering Review

The reviewed racing implementation is
`3679d48c5d72b699e9182c62cd8a960ea74adf15`. The immutable target executable
is `7c46ecf4715eaeb6f2306b6c913a005ede699e1a`. The delivery commit adds the
reports and archives to that target executable. All 467 scientific bindings
and both protected tag identities match.

- A-JIT uses the same AsyncRunner release, delay estimator, predictor,
  trajectory buffer and applied-input chronology. It adds the sealed backend,
  strict scientific stopping and out-of-clock observation.
- ASAP advances against the logical plant clock. Planned suffixes start at
  their original timestamp and the existing packet stays in authority through
  its prefix. A later solve can anchor in a still-future admitted packet.
  Readback verified packet 30's exact future nominal anchor against packet 29
  and reproduced the 1.267621 rad/s physical handoff error. Packet 30's
  original optimized state was preserved at rejection.
- All 344 optimizer requests and admitted outputs were uniquely accounted for
  across the three cases. All three persisted physical endpoints and raw
  histories reconciled. The ASAP rejection is in the terminal diagnostic.
  The scoped handoff-event counter in the first analysis has no record for
  that diagnostic-only stop. The readback reconciles one rejection overall.
- The original shared artifact remains qualified with its two prior fresh load
  results. Both reserve build attempts and their partial artifacts remain
  preserved. Native reserve parity and behavior were unavailable after the
  watchdog. The mathematical reserve checks use the existing symbolic and
  plant evidence.
- The target package compares the supplied generated C to the graph produced
  during an explicitly authorized installation. Sealed target loading and
  numerical checks occur twice in fresh processes with toolchain denial. The
  coordinator measures full release-to-visibility latency with concurrent
  tracker service and external state replay. Target compilation, numerical
  execution and scheduling remain unobserved.

## Focused Verification

The exact target executable passed 18 focused closure cases covering
continuous scheduling and authority, artifact and toolchain integrity,
unchanged reserve bounds and stage constraints, and agreement with independent
Physics V2 force calculations. Ruff and Git whitespace checks passed. The
initial readiness suite and replay data audit were optimizer-free. The shared
numerical parity receipt from the accepted predecessor was reused. No lap or
persistent artifact qualification was repeated.

The offline sparse checkout was built with 565 tracked files, relocated from
a fresh extraction, and checked with Git integrity and file checksums. Source
and package checks verified the 467 bindings, exact branch and release,
A-JIT initial state and byte-bound generated C and replay trace. Each inactive
authorization request was rejected before workload preflight under an injected
host response. No target worker was dispatched.

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
VECLIB_MAXIMUM_THREADS=1 PYTHONPATH="$PWD:$PWD/src:$PWD/scripts" \
python -B -m pytest -p no:cacheprovider -q \
  tests/unit/test_a1_closure_asap.py \
  tests/unit/test_a1_closure_persistence.py \
  tests/unit/test_a1_closure_reserve.py
```

| Accounted work | Wall seconds |
| --- | ---: |
| Accepted prior qualification and original reserve attempt | 425.665 |
| One authorized reserve recovery | 881.854 |
| Runtime readiness, including unavailable-export readback | 22.780 |
| One-use racing and supervised disturbance selection | 205.421 |
| Bounded retained-data analysis | 11.937 |
| Final retained-data reconciliation | 12.320 |
| Focused source verification | 36.870 |
| Portable source assembly and relocation readback | 13.090 |
| **Total charged** | **1609.937 of 3000** |

The retained archive contains 93 files and 86,520,344 uncompressed evidence
bytes. It was read back member by member and reconciled to the manifest.
The original ledgers and first qualification archive were preserved. The
supervised stages stayed within the disk reservation, monitored free-space
floor and output ceiling.

## Delivery identities

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Retained recovery and racing archive | 20,324,609 | `73106e1c8dcf2deab5d4fb995114900ea11c95ea5bc1777e9235298913795f8d` |
| Local analysis | — | `cbfe501c89a66e5e89dd2b6e24a39dbb2426fd24ae916f370bd9d81843c63187` |
| Study ledger | — | `e8157ffd283be6a0fd729fd69f2c04af8b48e1cc362a3b7035476319fbbc6e0f` |
| Target plan | — | `43fe83788f73be42925c352355a79d7a8a97c702d02ddfe869fb9c657d491556` |
| Portable Pi qualification archive | 10,131,219 | `b466b52ed99d042092c3bb2d0b4b78f06a2e1ba0005b0d1ba4855b0684807036` |

The Pi proposal has one build, two fresh load processes, one 12-second idle
window and one 12-second representative-workload window. Sum of worker limits
is 1,300 s. The 870 s shared compiler watchdog gives margin over the previously
reported 430 s native compile. Required resources are 8 GiB free before
dispatch, a 1 GiB monitored free-space floor, a 1 GiB availability floor for
memory, and at most 1 GiB of output. The archive includes inactive phase grants,
native build input, causal replay data, dependencies, instructions and a
result-collection command. [Pi plan](target_plan.json) · [Runbook](PI_RUNBOOK.md)

[Execution and evidence report](REPORT.md) ·
[Machine readback](verification_readback.json) ·
[Retained evidence manifest](retained_recovery_manifest.json) ·
[Milestone 1 dependencies](CONSOLIDATION.md)
