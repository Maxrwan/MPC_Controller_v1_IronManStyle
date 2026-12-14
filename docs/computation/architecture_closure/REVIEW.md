# Architecture closure qualification review

**BLOCKED_STOP_FOR_PRIMARY.** The shared unrestricted linked IPOPT artifact
passed local Engineering Review and the bounded fresh-process checks. The
ASAP-R native installation hit its authorized build deadline. The racing
comparison and target qualification remain pending this prerequisite.

| Source or evidence | Exact identity |
| --- | --- |
| Accepted A1-CT delivery | `d9e5925aebe31671007b768863bf23ee60b16059` |
| Shared artifact build and both fresh loads | `0a32f5a4094be7f1f9be3962a6741912824a34a1` |
| ASAP-R nominal graph and build attempt | `08fcc6109c23cb1080dbc9c65b026f1e0ca9cf2a` |
| Separate Pi retry | `a975523c7e5a88f6fbdfc4b6424f3c0ca6a9b135` |
| Shared numerical graph SHA-256 | `da68e0214944dbe6e6df857a3db26b91617c06d0f21963899b57239459a8c0d8` |
| Shared installation manifest SHA-256 | `01e59bc3750bed46838610e8063618404de5b5094ccbcf109b8b014fb42a8c0a` |

## Qualified unrestricted graph

The build used CasADi linked serialization and the accepted IPOPT adapter
with `-O2 -fno-fast-math -ffp-contract=off`. It compiled in 87.121 s, linked
in 0.361 s, initialized in 89.340 s including both and serialized in 0.202 s.
The installed envelope includes the graph, original controller configuration,
NLP inputs, outputs and sparsity, numerical bounds, platform
and native dependency identity, generated C, solver bytes and linked library
hashes.

Each of two fresh Mac ARM64 workers verified the manifest and artifact
hashes, observed the linked native image and loaded with its compiler and
linker entry points blocked. Both passed the five symbolic oracle comparisons
in all three retained G2G10 contexts and obtained admitted results with
matching requests, objectives, states, inputs and gains for the same
preparations. The original solver statuses, iterations, invocation clocks
and decisions are retained. This common qualified graph is eligible for
sharing by A-JIT and ASAP-JIT under this installed source and ABI.

| Worker | Cold linked load (ms) | First IPOPT invocation (ms) | Mean of two later IPOPT invocations (ms) | First / later mean full instrumented preparation (ms) |
| --- | ---: | ---: | ---: | ---: |
| 76320 | 160.46 | 14.92 | 15.23 | 44.60 / 54.45 |
| 76338 | 159.06 | 14.14 | 12.31 | 45.20 / 48.66 |

The samples use three different retained contexts and the established
predictor A. Instrumented preparation includes in-process observation work.
Cold loading excludes generating and compiling the graph. These
measurements characterize the local package and loader. A Linux ARM64 build,
target load and sustained scheduling qualification remain open.

## ASAP-R blocker

**AC-GATE-WORKER-01**, native installation for the reserve graph.
Expected a successful worker within 300 s to produce the linked solver.
The supervisor initiated its planned one-second shutdown at **299.027 s**,
returning `supervisor_timeout` and worker exit **−15**. The accepted compiler
wrapper then observed `worker_gone`, stopped the compiler process group
with exit **−9**, and retained its **288.174 s** compile receipt. There was no
link invocation, completed native library or load attempt for this graph.

The generated source is 12,893,245 bytes. The command was the reviewed
`/usr/bin/cc -O2 -fno-fast-math -ffp-contract=off -fPIC -c` invocation.
Peak sampled compiler-tree resident memory was 682,688,512 bytes, with
minimum available memory 1,280,376,832 bytes. Minimum observed free storage
was 16,240,312,320 bytes. The supervisor reached the time limit. The record
contains no observed memory-, disk- or optimizer-admission rejection.
The original compiler and worker logs are retained, including their empty
contents and the partial object files. The elapsed span does not establish
the eventual compile completion time.

The fixed reserve profile and overlay passed the eight focused symbolic and
independent model checks. The overlay changes nominal steering, rate and
force-input bounds, and adds squared axle-force inequalities for each
interval's 16 RK4 stage states plus its endpoint with that interval's held
input. Adjacent held controls are both checked at an internal shooting
node. The force and axle-load terms come from the accepted V2 symbols.
These software results leave reserve feasibility under racing and
continuous-time intersample utilization open.

## Verification and remaining authority

The four persistence gate tests and three applicable retained JIT software
tests passed, along with eight reserve checks. All 467 scientific bindings
were checked at both executable sources. Two one-use build claims were
consumed. Shared qualification and the stopped reserve build charged
425.665 s combined. The evidence archive verifies all 60 members and
contains 46,828,372 uncompressed bytes. The archive SHA-256 is
`d392c7aaf849cc1191d79a4fd559a6c38fa679e251cdc82a1783bddf8d099585`.

The prerequisite blocked a three-architecture comparison before any
closed-loop dispatch. Zero nominal laps, disturbance laps or Pi runs were
attempted. The shared artifact and nominal reserve graph are delivered
as qualification work. The continuous ASAP runtime, comparative
qualification, architecture selection and consolidated Pi execution
package remain incomplete. Existing scientific defaults and the separate
Pi retry remain outside this change.

Primary can resolve the blocker by changing the authorized reserve
installation allowance for the identical graph and flags, or explicitly
separating the unrestricted comparison from the reserve qualification.
The timeout alone does not establish a sufficient revised build window.
Both possibilities remain Primary decisions. The original one-use
identity remains consumed.

[Prospective correspondence](CORRESPONDENCE.md) ·
[Qualification receipt](qualification_status.json) ·
[Archive inventory](evidence_manifest.json) ·
[Retained qualification evidence](retained_qualification.tar.gz) ·
[Subsequent consolidation dependencies](CONSOLIDATION.md)
