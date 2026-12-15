# Comparative Pi 5 package v2

**Local package Verification complete, awaiting Primary acceptance.** [Transfer](delivery/APEX-Pi5-v2.tar.gz)
· [checksum](delivery/APEX-Pi5-v2.tar.gz.sha256) · [operator README](README.md)
· [separate target request](TARGET_REQUEST.md) · [Mac checks](local_checks.tar.gz)

Packaged executable revision `e5f44b3005e4393d0b85fed90a2419d029b06c28`.
Only A-JIT and ASAP Preview are dispatched. The original comparative
[implementation](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4a5774ff9733d41c60d458355075949b8ee3cf97/experiments/a1_closure/target_replay.py)
sampled loop time before receiving a reply and stamped the returned packet with a later
visibility time. Passing the earlier timestamp into buffer insertion could yield
`not_available_yet`. The corrected loop services pending applications again after
commit, refreshes observation and clock, and preserves physical continuity, validity,
deadline and reserve checks. Actual latch time anchors the next slew calculation.

### Evidence boundary

The two requested recent target returns were unavailable. The available prior
[comparative record](../architecture_closure/prepi_assignment2/REPORT.md) verifies
packaging. Desktop benchmark and retry transfers were outgoing packages. The older
November pi5_results.zip contained a startup-only run and a run with 23 recurring
preparations averaging 206.08 ms. These are different workloads. No December
failure population or hardware calibration was inferred from them. The stale-time
mechanism above follows directly from source. Confirm the exact returned failure
records separately when available.

### Installation and gates

One Linux ARM64 linked solver in a fixed persistent directory, using the shared
normalized C fingerprint, strict O2 flags and installation-only compiler wrapper.
A supervisor-confirmed build publishes the seal. Subsequent launches load automatically.
The optional `python3 run.py --load-only` forbids building. Missing, incompatible or
partial cached payloads block reuse and do not cause an automatic second build.
The linked native image itself is target-local. The transfer contains no native binaries.

Two fresh parity processes check the shared 88/123/386 graph, serialized identity,
base numerical bounds, ABI, dependency hashes, options, native image, signatures,
payload hashes and five oracle comparisons. Each compares symbolic and native
requests, admission, objective, trajectories, inputs and gains using existing tolerances.
Preview additionally applies the time-aware first row and .9 rad/s nominal increments
throughout solve and admission, with unmodified physical limits. The three
[Preview snapshots](preview.json) use accepted lap plans 17, 25 and 143 and their
prior admitted warm seeds nearest the three retained A-JIT fixture progress values.

### Prospective sequence

- **A.** Twenty warm-seeded preparations per maneuver and prediction bin for A-JIT
  (17, 50, 100, 150, 200 ms), and twenty per maneuver at the retained 192 ms
  fractional lead for Preview. Record fresh load and startup separately. Seed
  restoration precedes the timed exchange. Measure actual IPC, lookup, optimizer,
  geometry, reference, postprocessing, admission, gain generation and feedback.
  Preview also times dense nominal sampling, prospective commit checks and steering
  projection. Fixture commitment is a computational probe using the fixture clock.
  Report empirical mean, median, p95, maximum and count. Iteration statistics are
  counts despite the generic distribution field suffix. Component clocks overlap.
- **B.** Use no lap outcomes. For A-JIT interpolate the first supported crossing of
  median complete latency and prediction duration. Require endpoint support and
  local absolute slope below one. Keep the rolling ten-sample estimate and 200 ms
  period. For Preview initialize from pooled median, keep five samples, choose
  the larger of 40 ms and the maximum observed positive rolling-median residual
  plus one 10 ms service period. Stop outside the 300 ms estimator domain, if
  initial lead reaches 750 ms, or if margin reaches the minimum sample. These
  conservative readiness checks do not guarantee future deadlines. Keep 100 Hz
  feedback and the 5 ms application objective.
- **C.** One conditional nominal lap each with measured local in-process solution
  readiness driving simulated availability. A-JIT uses the strict asynchronous
  runner. Preview uses time-aware releases, immutable stitches, 200 ms committed
  preview and the original TVLQR. Its clock covers release through preparation
  before commit, excluding journal writes. Actual commit work remains a separate
  measurement. The plant moves in simulation time while awaiting a packet. A late
  Preview preparation stops the case. No replacement trajectory is fabricated.
- **D.** Replay the first 12 s of each successful C state history in real wall time
  with a concurrent planner process and tracker coordinator. Idle first, then the
  same approved departmental processes if provisioned. Record actual release,
  receipt, commit, activation, skipped periods, estimator changes, reserve, feedback,
  projection, physical checks, ready time, latch time and lateness. Visibility and
  commitment have distinct clocks. The previous two Mac tracker calls above 5 ms
  remain unresolved. Report both compute overruns and actual sample-to-latch delays.
  Replay commands cannot affect the recorded state. This is software chronology,
  with no physical device interface or concurrent closed-loop qualification.

Review lap time, speed, yaw, heading, lateral tracking, feasibility, authority and
reserve alongside the 150 ms average objective. Count activations and release misses,
check 5 Hz A-JIT and completion-triggered Preview separately. Compare CPU seconds per
simulated second in C and per real second in D, including the different renewal
rates. The replay coordinator includes diagnostic work. Its measured communication
residual also includes scheduling. Summary CPU for completed preparations excludes
pending work, so inspect supervisor process samples too. A completed window is not
a deadline pass or a worst-case guarantee.

### Verification

Independent Engineering Review passed after correcting latch chronology, cache
publication and resume binding. All 467 source bindings and both tags matched.
The extracted package verified all 552 manifest payloads. Real Mac load-only parity
passed on all three requests per candidate. Short 0.85 s simulations achieved four
A-JIT and 22 Preview activations with estimator changes. No accepted lap was repeated.
Extracted-source checks exercised all 15 A-JIT bins and three Preview requests once,
then 0.79 s concurrent replay per method with 3 and 18 activations, 79 latches each,
no skipped tracker samples and three pending Preview handoffs. The only subsequent
packaged module delta tightened departmental process verification.

The Mac host gate rejected launch and resume as intended and both generated verified
partial archives. A separate [operator rehearsal](workflow.log) used stand-ins for Pi
telemetry, hardware, departmental processes and guarded workers to exercise the full
stage driver and no-repeat resume. Original [test harness](workflow_probe.py) runs from
a clean extraction with the repository, scripts and src on PYTHONPATH. These local
checks establish packaging and software behavior. Linux build, real co-load,
target adaptation, laps and hardware reliability remain for separate acceptance.

All [81 focused tests](focused.log) passed on the packaged source revision.
