# Final standalone Control closure

**SIM_READY_V1_CONTROL_HANDOFF_COMPLETE**

**LOCAL_LEVINE_NUMERICAL_SMOKE_PASS**

Reviewed implementation: `b66788b08f75b4fd959d5d1b3c9cfb88944b550d`, branch
`codex/sim-ready-v1`. Previous delivery `ec7aaaa6ea5473ba5608523e1519ee60c74a5ceb` and
reviewed Control core `4fe3a45e1138f4a5b5a0a26186f9e33e82a4bf04` remain distinct.
Frozen scientific source is `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
This containing delivery updates documentation/evidence only after the reviewed implementation.

## Review and packaged software

The independent reviewer `/root/sim_ready_review` passed exact b66788b before numerical work.
The preceding candidates remain changes-required:5a71d469 indexed supervisor stdout too early;
84beda00 did not include final-index writes in the final wall/output disposition. Both defects
were corrected and independently reproduced using controlled, non-numerical checks. The final
code reconciles worker-owned files after exit, indexes all finalized streams, checks resources
after final writes and records FAIL if bookkeeping exceeds its budget. No numerical retry was
used to correct software. Original scientific/W1 and existing Control-core files are unchanged.

Fresh focused Verification: **112 passed,0 failed/skipped**; lint/format26 Python paths PASS.
Optimizer construction was denied for all software fixtures. The complete scoped selection
includes packaging/claim/finalization negatives and the existing held-feedback, application,
reference/runtime and strict W1 Session/feedback tests. The historical scientific campaign was
not repeated. Earlier review/verification records and their evidence archive remain unchanged.

The actual exported bundle was launched using its own top-level `run_control.py`. Bundle
inventory/hash admission, exact source-export identity, original N8 composition with a denying
backend, fake-endpoint sequence, loaded native libraries, actual SINGLE observations and cleanup
passed. This proof uses the exported artifact, not source-tree imports. Required image:
`sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3`, Linux ARM64,
CPython3.12.14, NumPy2.5.3, SciPy1.18.1, CasADi3.8.1, IPOPT3.14.19/MUMPS. No image rebuild,
dependency installation into ROS, or claimed3.12.16 sidecar admission occurred.

## One genuine offline result

Primary explicitly approved this separate, non-actuating case, its exact state and actual
initial held input. R1–R3 remain observations; they are not an external driving clearance.

| Observed item | Result |
|---|---|
| Initial canonical state | `[1,0,-0.002733,-0.008398,0,-0.493774]` |
| Declared actual initial input | `[0,0]` |
| Genuine startup nominal preposition | `[-0.00033641180796060814,-0.0001802223741718233]` |
| Recorded unmodelled prelaunch duration |0.000174125s |
| Simulated duration / physics / internal substeps |2.0s /100 /400 at original5ms |
| TVLQR calculations / moving applied pairs |200 /100 |
| Application reports including prelaunch |101 |
| Genuine preparations |20; all `Solve_Succeeded` |
| IPOPT iterations |19 startup;13 for each of19 recurring preparations |
| Accepted recurring packet handoffs |19 |
| Rejected/inhibited/missed-release events |0 observed |
| Native solve wall, min / median / max |36.78 /37.59 /59.38ms |
| Full preparation wall, min / median / max |50.16 /51.00 /70.47ms |
| Full preparation CPU, min / median / max |48.86 /49.64 /68.94ms |
| Maximum soft-corridor slack |9.092e-11m |
| Maximum absolute lateral reference error |4.908e-5m |
| Maximum absolute heading reference error |2.499e-4rad |
| Maximum absolute speed reference error |7.889e-5m/s |
| Minimum observed clipped-corridor center clearance |0.283183m |
| Minimum observed clearance after original0.08m margin |0.203183m |
| Observed vx range |0.999921 to1.0m/s |
| Native actual OS / private CasADi BLAS / other observed BLAS threads |1 /1 /1 |
| Peak sampled worker RSS |169,582,592bytes |
| Worker CPU / kernel self CPU |6.507 /6.680s |
| Worker wall / container launch-through-cleanup wall |8.211 /9.153s |
| Retained whole-case output |2,754,086bytes |
| Termination |`AUTHORIZED_2S_END`; independent model owner confirmed no more steps |

The numerical run loop alone took3.107host wall seconds for2simulated seconds. Preparation
wall/CPU observations are separate from the prescribed100ms simulated availability. None of
these values establishes real-time, embedded or WCET feasibility. Sampled RSS/thread peaks are
not continuous measurements; the1GiB cgroup cap additionally enforces the memory envelope.

Final canonical state:
`[0.9999828725920789,-6.936977811321255e-7,-3.007053013091387e-6,-0.011103234458819777,1.9997828499952677,-0.5143168596679526]`.

The worker used the original independent NumPy plant, genuine NMPC and genuine TVLQR. It
advanced physical5ms segments under the actual latched input; genuine samples remained20ms
apart, with original identities held at intermediate10ms decisions. Completion/handoff occurred
before coincident new releases. Native packet authority remained deferred by100ms; solver
success alone was not acceptance. Prepositioning occurred while motion was gated, with no
moving steering-rate exception. The sampled0–3m local reference screen and actual substep
model/corridor observations passed. This is not full-body/swept-path or full-track clearance.

The stable new-case ledger is `results/sim_ready_v1/closure_offline_2s/`. Its claim is
**CONSUMED_NO_RETRY**; no second numerical attempt is allowed. Historical W1 claims and the
previously unused external moving-smoke allowance were not reset, consumed or relabelled.
Post-exit audit verified16 worker-owned evidence files, all400 segments,200 decisions,101 latches,
20preparations,19availability events, exact source/claim bindings, caps, actual native observations
and cleanup. A final whole-ledger index binds the closed supervisor streams and final result.

An independent post-run read-only reconciliation also passed with no findings:28 finalized
ledger members,16 worker files,932 exported source files and935 bundle members matched their
recorded identities; chronology and all reported metrics reproduced. The reviewer observed
363 resource samples and confirmed all source/review/package/claim/runtime bindings. No solver,
plant, subprocess, test or driver was rerun for that reconciliation.

## Delivery and remaining work

[Final guide](FINAL_HANDOFF.md) gives package acquisition, exact image, launch, API, startup,
reset/shutdown and Simulation's connection checklist. [Machine record](closure_status.json)
binds detailed source/runtime identities, tests, packaged Verification, numerical observations
and raw evidence hashes. [Closure evidence](closure_evidence.tar.gz) carries the indexed raw
case, packaged checks and review records. The final release receipt supplies the containing delivery SHA,
archive SHA256 and manifest hashes without circular self-hashing.

Simulation owns its Gym/ROS adapter and actual scheduler, world/Frenet/CG alignment, engine
conversion and saturation, authentic external application reporting, external closed-loop test
and confirmed episode termination. Planning owns future reference versions and full-track
R1–R3/footprint findings. Safety owns external moving-start/driving approval and physical policy.
Those tasks do not block this standalone software handoff. No external simulator, hardware or
actuator connection was used, and cross-container compatibility has not been demonstrated.
