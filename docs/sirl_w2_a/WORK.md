# SIRL-W2-A — numerical evaluation

**WORK_COMPLETE_PENDING_REVIEW. Both velocity arms returned eligible no-ops; velocity-learning
efficacy remains UNTESTED.** No signal gate was relaxed and no slowdown was manufactured.

Exact numerical implementation: `1b7256d9a3d088387d6d03d25b0d0dad7195c5e7`, branch
`codex/sirl-w1`; reviewed predecessor `4b5d057c9c791a1d617eaeeeef64c5b6311f4571`.
Controller/model/loader pin: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
The delivery commit contains this report and the retained evidence; its SHA follows after push.

The [prospective protocol](PROTOCOL.md) was frozen before dispatch
(SHA256 `ca2312b04682131590b066ffcce82cb2b3701962d18bbd5a665bde40b0f2157d`).
Nominal mu 1.0, plant mu 0.25, Cf=Cr=45 N/rad; original gamma-1 speed, accepted NMPC/TVLQR/
nominal backup and controlled 35/55/45/25 ms planner, 5 ms codriver application timing remain fixed.
Both original and retained lateral geometries passed continuous serialized-reference admission.
The actual controller consumed their admitted packages. No production or frozen source changed.

## Measured execution

Full metrics score the native-supported second lap; pilots score only 18–31 m and supply no
learning observations. Each complete baseline pair reproduced spatial error, utilization and
realized speed exactly at recorded numerical resolution. This is deterministic synthetic
repeatability, not a physical noise or repeatability estimate.

| Trial | Target RMS / peak [mm] | Peak utilization | Near saturation [s] | Actual lap [s] |
|---|---:|---:|---:|---:|
| A health | 14.373873 / 47.519053 | 0.994331 | 0.250 | — |
| B health | 6.069408 / 16.827241 | 0.994211 | 0.180 | — |
| A baseline 1 | 6.914273 / 58.692595 | 0.994412 | 0.285 | 59.571812 |
| A baseline 2 | 6.914273 / 58.692595 | 0.994412 | 0.285 | 59.571812 |
| B baseline 1 | 3.229396 / 16.816880 | 0.994215 | 0.180 | 59.569683 |
| B baseline 2 | 3.229396 / 16.816880 | 0.994215 | 0.180 | 59.569683 |

All six passed controlled offline health/chronology gates: no model-domain failure, invalid
command, solver failure, fallback, boundary violation, modeled miss or resource stop. Minimum
center clearance was at least 0.327370 m; maximum slack below 9.092e-11 m. Full-lap seam
mismatches were 0.071534 mm (A) and 0.135073 mm (B), below the retained 1 mm bound.
Retained lateral geometry B reduced RMS by 53.2938% relative to A in this plant; this describes
frozen lateral-reference performance, not velocity adaptation.

## Why both velocity arms stopped at a no-op

| Mode | Repeated RMS scatter | Stations with utilization >0.8 | All signal gates | Disposition |
|---|---:|---:|---:|---|
| A → C velocity-only | 0 mm | 19 / 1548 | 0 | Eligible no-op; retain A |
| B → D combined, lateral frozen | 0 mm | 17 / 1548 | 0 | Eligible no-op; retain B |

Every utilization-trigger station failed the retained ±5% realized/reference speed eligibility:
A overspeed 7.4635–31.3951%, B 7.3937–31.5009%. Without that speed check, 19 A stations and
13 B stations meet the remaining conditions. The recorded learning-region masks are empty;
region-P95 retention scores are therefore undefined, not zero or replaced by another region.
Descriptive whole-grid utilization P95 is 0.691550 (A), 0.678705 (B).

No QP, nonzero proposed correction, learned candidate pair or post-correction response exists.
Desired reduction and admitted baseline squared-speed reduction are zero everywhere; QP cost
and proposed QP weights are **not applicable**. All 310 velocity weights remain zero. Retained
lateral weights/package remain byte-identical to W1-B update 3. Separate complete vectors and
reference lineage are in [weights_and_lineage.json](weights_and_lineage.json).
There is no new upstream braking/downstream acceleration propagation. Original and commanded
speeds coincide; realized velocity excursions remain distinct (maximum local excess about
0.3621 m/s on full records). C/D were evaluated as signal no-ops, not newly executed laps.
Uniform controls were not dispatched: matching an unchanged targeted profile would duplicate
its baseline. No matched-lap-time superiority, first-update retention or cumulative viability
claim is available; the stronger 10%/10%/25% targets were not evaluated.

[Measured spatial errors, utilization and speed eligibility](demand_gate.png);
[original/commanded/realized trajectories and zero speed corrections](actual_results.png).
Native records, both repeats, command histories, observations, masks, authority and source hashes
remain in the evidence archive. No unsupported seam blending or extrapolation was introduced.

## Software, resources and disposition

80 focused software checks passed in 274.01 s, then one appended uniform-control admission
check passed in 49.08 s with exact unchanged implementation/prior-test applicability established
by hashes. All denied NMPC construction, vehicle stepping and simulator runs. An earlier
79-pass development gate is retained. Scoped Ruff/format and whitespace checks passed.
Software fixtures (including favorable updates) are not measured learning results.

W2 consumed **1,123.260858 / 3,600 s, 6 / 14 attempts**: controller supervisor wall
1,102.131326 s plus static preparation 21.129532 s (A 9.441167, B 11.688365).
Remaining 2,476.739142 s / 8 attempts were not spent after signal no-ops. QP/prepared learned
reference costs are N/A. Full-run throughput was 0.5481–0.5583 simulated s/wall s; measured
native thread counts were [1], maximum recorded peak RSS 259.672 MiB. No allocation reset,
borrowing, retry, new mismatch or tuning occurred. W1 remains byte-identical at
1,807.435470 s / 13 attempts.

All **9 host codriver and 13 planner deadline exceedances** remain recorded. Observed real-time
compliance failed; controlled offline eligibility does not remove those events or qualify deployment.
Same-agent optimizer/physics-denied reconciliation checked 102,206 native states/segments,
51,102 applications, 5,112 plans, all package identities, paired metrics, ledgers and 330 historical
indexed files. This is WORK evidence reconciliation, not independent scientific Verification.

**Recommendation: defer Workbench integration.** The execution/observation route works, but
velocity efficacy is unresolved because the retained signal admits no learning stations in the
single authorized scenario. Any further experiment or eligibility amendment requires Primary
Engineering Review. No physical estimator/deployment, frozen-source changes, Workbench changes
or independent Verification was undertaken. See [machine summary](results_summary.json) and
[archive index](evidence.json). Stop here at `WORK_COMPLETE_PENDING_REVIEW`.
