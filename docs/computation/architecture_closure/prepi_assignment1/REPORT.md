# Final pre-Pi technical preparation

**Engineering Review PASS · Verification VERIFIED_AWAITING_ACCEPTANCE**

Time-aware ASAP-R-JIT met the local native build, symbolic-to-native parity
and equivalent disturbance-recovery gates. Both A-JIT and time-aware
ASAP-R-JIT are locally eligible for the proposed comparative Pi replay.
The 467 scientific file bindings, protected tags, and accepted A-JIT and
time-aware ASAP-R control sources match their established identities.

| Evidence | Source revision |
| --- | --- |
| Accepted time-aware ASAP-R delivery | `8cc34362f6cefe1fc0a1739ce1eaee11270a87aa` |
| Accepted time-aware ASAP-R scientific executable | `0aba1d637484ab7c46f4316aa05a513bec7c35d2` |
| Monitored native installation | `3dff4e331324de4f7db80d8ceab7a4bbfa1afe82` |
| Two parity processes and one disturbance worker | `edb00bf2ff50b14f4b47f051c6ba18a1788c7262` |
| Comparative runner and focused verification | `afff001ec8f935ba7e54589165dde70ea63f4480` |
| Existing A-JIT Pi executable | `7c46ecf4715eaeb6f2306b6c913a005ede699e1a` |

## Native installation and parity

One strict `-O1 -fno-fast-math -ffp-contract=off` installation preserved
the generated C for the accepted 88-decision, 658-constraint graph. The
Apple Clang 17 compile took **1,274.703 s**, linking took **0.335 s**,
serialization took **0.283 s**, and the monitored worker occupied
**1,286.656 s** of the separate build-only allowance. The process tree
peaked at 979 MiB RSS. Across 253 samples the Mac remained on AC at nominal
thermal pressure, with at least 1.39 GiB available RAM and 26.62 GiB free disk.
macOS did not publish a numeric CPU frequency cap on this host. The direct
power, thermal-pressure and process-tree telemetry remained available.

The persisted manifest SHA-256 is
`2e3db3d86b18259e65da8b45ef5e1b6bf7374c4ad637c1c2da27cc58944c72a6`.
The manifest seals the C, library and linked serialization, records ABI,
dependency digests, graph, oracle signatures and options, and binds the
exact installation revision. The local payload requires the recorded
Darwin ARM64 ABI and pinned dependencies. Linux ARM64 requires a native
build of the same graph in the target campaign. [Build decision](BUILD.md) ·
[Artifact and numerical readback](RESULTS.json)

| Parity fixture | First steering increment bound (rad) | Symbolic and native iterations |
| --- | ---: | ---: |
| Gated startup | 0.0900 | 22 |
| Ordinary fractional stitch | 0.0549 | 19 |
| Exact-node stitch | 0.0900 | 18 |
| Fractional stitch near the first failure region | 0.0414 | 19 |
| Fractional stitch near the second failure region | 0.0333 | 14 |

Both fresh processes loaded with the compiler and linker blocked. Their
load times were **214–218 ms**, and first backend invocations took
**56–59 ms**. The five-fixture pass compared exact backend requests,
objective and constraints, gradient, Jacobian, Lagrangian Hessian,
solution and feasibility, raw and restored admissions, tire reserves, and
the gain-ready packet. The four recurring fixture solves took **31–39 ms**
and complete fixture preparation took **56–67 ms**. The second process
rechecked startup and the final fractional fixture. The largest observed
oracle difference was (1.14 × 10^{-13}). The largest packet state,
input and gain differences in the five-fixture run were respectively
(3.56 × 10^{-15}), (1.64 × 10^{-15}) and (3.34 × 10^{-14}).
These timings describe the MacBook environment.

## Native disturbance and retained comparison

Both disturbance cases used the same initial physical state, G2G10
reference and plant, and an off-tracker-tick +0.025 m lateral perturbation
chosen inside the same physical-progress and admissibility window. The
retained equal-progress recovery decision requires ±0.010 m lateral
and ±0.020 rad heading bands for at least 0.30 s within the observed
two-second window. Time-aware ASAP-R-JIT used its incumbent nominal
time-aware lap as the unperturbed reference and its accepted variable
logical availability sequence. The native trajectory was allowed up to
40 simulated seconds. A-JIT is a retained comparison.

| Metric | Retained A-JIT | Time-aware ASAP-R-JIT |
| --- | ---: | ---: |
| Disturbance progress (m) | 23.1183 | 23.1137 |
| Disturbed lap duration (s) | 31.1229 | 31.0912 |
| Recovery dwell starts after injection (s) | 1.380 | 1.205 |
| Peak excess lateral error (m) | 0.0250 | 0.0341 |
| Peak excess heading error (rad) | 0.0328 | 0.0432 |
| Peak excess yaw-rate error at equal progress (rad/s) | 0.3822 | 0.6778 |
| Steering-rate clamp observations | 561 | 405 |
| Application-time steering-rate clamps | 0 | 0 |
| Peak actual front/rear tire utilization | 0.860 / 0.867 | 0.866 / 0.859 |
| Peak nominal front/rear tire utilization | 0.828 / 0.867 | 0.800 / 0.800 |
| Accepted recurring handoffs | 154 | 205 |
| Minimum active trajectory reserve (s) | 0.460 | 0.620 |

The native lap admitted all **208** computes, including startup and
terminally censored future availability. It accepted all **205** reached
recurring handoffs, with zero rejected handoffs, fallback or tracker misses.
Readback reconciled 6,548 states, 3,109 command observations and 207
recurring plans. The largest handoff yaw-rate error was **0.814 rad/s**
against the 1.0 rad/s limit. The active-nominal yaw-rate error RMS and
maximum at tracker samples were 0.124 and 0.893 rad/s. The nominal steering
first-row bound varied from 0.02295 to 0.08100 rad. Every recurring backend
request used its recorded nominal left-limit input and corresponding
numeric constraint. All first steering steps met their request bounds
and the original nominal-state stitch gate. The recovery dwell ran from
1.205 to 1.505 s after injection.

In the disturbance run the MacBook median/p95/p99/max solution-ready times
were **63.61/76.80/87.25/115.28 ms** over 206 recurring completions. Backend
median/p95/p99/max were **35.97/48.62/58.42/87.23 ms** over 208 invocations.
Median gain construction took **14.53 ms**. Timing comparisons between these
retained runs reflect differing release schedules and contexts. The larger
peak excess errors and earlier recovery dwell in the reserve run are
observations from the single matched perturbation method. The result supports
local synthetic disturbance qualification. Physical and Pi real-time
qualification still need their own evidence. [Numerical readback](RESULTS.json)

## Review, verification and resource disposition

- Confirmed the first steering bound is numerical on the exact original
  NLP row for native optimization and independent admission, then restored
  before the next request. All remaining bounds and the frozen controller,
  plant and TVLQR sources retain their hashes.
- Examined target release-to-commit chronology, late rejection, future
  reference authority, 100 Hz tracker, actuator application delay, separate
  idle/workload evidence and independent A-JIT eligibility. Verified
  workload exclusion, the source-bound worker grant, hardware stops,
  retained partial timing and verified-archive cleanup in focused checks.
- The closure regression run passed 32 tests. The final exclusion-only
  change plus applicable runner checks passed 9 tests. Combined coverage
  is 33 distinct tests, with previously applicable closure tests reused.
  Reviewed the exact local numerical claims, compiled payload checksums and
  fresh-process results. Reconciled raw disturbance evidence separately.
- Historical numerical expenditure remains 1,879.435 s. New worker
  expenditure is 112.009 s. A conservative 60 s charge covers fixture,
  test, readback and packaging work. Total additional charge is 172.009 s
  and the cumulative charge is 2,051.444 s. The 1,286.656 s installation
  stays in its separate one-use ledger. [Evidence and ledger](EVIDENCE.json)

The target proposal is inactive. Both measurement traces span 12 s and
continue past the previous failure sites at 23.103 m and 25.090 m. Each
architecture uses its own retained state history from the same synthetic
track and starting condition. Target observations are computational
replay with actual wall-clock timings. Assignment 2 requires Primary
acceptance, an exact final plan and grant, the approved departmental
workload signatures, and the checksummed target distribution. The
existing A-JIT qualification retains its pinned branch and executable.
[Target readiness and remaining prerequisites](TARGET_READINESS.md)
