# SIRL-W1-B — three retained offline learning updates

**WORK_COMPLETE_PENDING_REVIEW. Controlled offline lateral-learning viability target met;
observed real-time deadline compliance FAILED.**

Numerical producer: `86b6ff5f1a0b3bc1342f193b1b29dc7be313c57f`.
Reviewed predecessor: `74307082e3ad35f8113c9629cd645a73d0e1f3ce`.
Accepted controller: `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
Branch: `codex/sirl-w1`. The final containing delivery commit is reported after push.

## Narrow amendment and checks

The [prospective protocol](PROTOCOL.md) separates controlled offline scientific eligibility,
host observations and real-time compliance. The worker, controller, learner and independent
physical/numerical gates are unchanged. A separate `offline_assessment.json` retains each
legacy disposition and every timing event; the controlled exception requires native evidence
of replay availability, valid/fresh actual applications and correct held commands throughout
physics segments. It cannot authorize measured-latency exceptions or physical deployment.

The retained W1 and W1-A 15% pilots were reused without a new short baseline repeat. Their
spatial arrays, states and actual applied inputs are bit-identical, with **0 m observed scatter**;
the W1-A historical rejection and original stopped campaigns remain unchanged. Both pass
the separately scoped offline admission. Predictor/TVLQR/backup front stiffness remains
45 N/rad and plant stiffness 38.25 N/rad. Gamma-1, the original target and its speed interpolant,
310 periodic cubic basis functions, gain 0.25 and regularization eta 0.01 remain fixed.

Before numerical dispatch, **27 focused checks passed, 0 failed, in 8.22 s**, with optimizer
construction denied. The reviewed 85-pass prerequisites are inherited for byte-identical
mathematical/worker leaves, separately from these new checks. Scope tests cover host-only
exceedances, modeled misses, combined physical failures, unsupported timing modes, immutable
retained dispositions and denied deployment authority. No broad or independent Verification.

## Actual response and complete-lap results

The signed section gate passed: baseline RMS **15.922195 mm**, positive **14.475830 mm**,
equal-and-opposite negative **17.396259 mm**, against the retained 0.1 mm resolution floor.
Only 22 fully observed compact-support coefficients were active. The positive probe improved
RMS by 9.08%; the negative probe worsened it. These are section diagnostics, not learned
full laps or proof of a global sensitivity sign. Each signed admitted curve has a maximum
absolute spatial correction of 4.178778 mm.

Full trials start at s=1 m and score the complete second traversal, from L to 2L, using only
native-supported alignment. The two full fixed-mismatch baselines also have bit-identical
spatial arrays, states and applied input histories, with zero observed scatter.

| Tested reference | RMS [mm] | Peak [mm] | P95 [mm] | Disposition |
|---|---:|---:|---:|---|
| Matched A | 6.223698 | 45.188582 | 13.110114 | Eligible baseline |
| Fixed-mismatch B1 | 6.369325 | 44.513297 | 12.800545 | Eligible baseline |
| Fixed-mismatch B2 | 6.369325 | 44.513297 | 12.800545 | Retained baseline |
| Update 1 | 5.017672 | 32.660933 | 10.069586 | Retained |
| Update 2 | 3.799980 | 24.659312 | 7.626263 | Retained |
| Update 3 | 3.403597 | 23.131162 | 6.869866 | Retained final |

Final RMS improvement is **46.5627% (2.965728 mm)** over fixed-mismatch B, exceeding the
20% target and absolute resolution gate. All trials passed scientific health and coverage;
all full laps passed the realized-seam gate. Each learning candidate passed independent
nondegradation checks against both the previous retained reference and B. No modeled deadline
miss, solver/preparation failure, fallback, boundary violation or chronology failure occurred.
Complete scored-lap times were
59.509543 s for B and 59.474759 s for update 3; speed was not learned.

The admitted combined correction maxima were 8.469156, 16.700859 and 19.848659 mm.
The existing increment bound scaled update 1 to 0.770855 of its proposal. Update 2 used
scale 1; update 3 used the existing smooth half-step to satisfy the second-derivative bound
(final maximum 0.0998391 1/m, limit 0.1 1/m). Final curvature change is 0.0926150 1/m
(limit 0.1 1/m). No tested learning candidate was rejected; the negative probe was diagnostic
and was never retained. The campaign stopped normally after the three prescribed updates
with its target met. No retuning, mismatch search, rescue rerun or additional update occurred.

[Proposed/admitted corrections and recorded errors](learning_results.png).
[Original, retained commanded and realized trajectories](retained_trajectory.png).

## Separate computational disposition

The new eight trials contain **16 codriver-path exceedances of 10 ms and 28 planner-preparation
exceedances of 100 ms**. Every event, native timestamp, duration and available component
measurement remains in the native evidence and separate assessments. The largest codriver
path was 92.173 ms; the largest preparation was 259.104 ms. These observations do not identify
a host scheduling root cause. All replay availability and 5 ms modeled applications remained
independent of those measured durations, as checked against the actual holds.

For full-lap B1 / update 1 / update 2 / update 3, preparation P95 was
55.939 / 56.274 / 54.659 / 54.597 ms; codriver-path P95 was
1.206 / 1.198 / 1.190 / 1.186 ms. The existing 25% relative timing-deterioration comparisons
did not trigger, but **computational promotion remains ineligible because deadlines were
exceeded**. The 10 ms requirement is unchanged. No real-time qualification or physical claim.

## Resources, evidence and recommendation

Eight new numerical trials consumed **1567.391455 s** supervisor wall. The unchanged shared
ledger retains the prior 240.044015 s, for **1807.435470 / 7200 s and 13 / 23 attempts** total.
No resource stop or numerical retry occurred. Single native-thread execution was observed;
maximum worker high-water RSS was 267,763,712 bytes. New evidence includes 149,515 native
states, 74,756 actual applications, 149,515 physics segments and 7,479 successful preparations.

[Machine results](results_summary.json), [evidence index](evidence.json) and the indexed archive
retain all eight new native recordings, original worker reports, scoped assessments, requests,
weights, proposed/admitted reference packages, curves, history, focused-test logs and plots.
The archive has 181 members and 94,541,666 compressed bytes, delivered as
[part 1](retained_evidence.tar.gz.part01) and [part 2](retained_evidence.tar.gz.part02).
Concatenate them in order; the index gives each part's SHA256 and the assembled archive hash.
The same-agent retained-data audit denies optimization and physical stepping, reconciles
metrics, applications/holds, source identity, fixed speed, prior-evidence preservation and the
shared ledger. It is not independent scientific Verification.

The result supports the amended offline hypothesis under this fixed discrepancy. It does not
isolate mismatch compensation from existing nominal tracking-error compensation, establish
asymptotic/global convergence, or establish physical repeatability. A nonzero residual remains,
and the final derivative bound is nearly active. Frozen-reference independent validation has
not run. **Recommend Engineering Review of this successful offline result; keep Workbench
integration deferred until separately authorized review/Verification gates are met.**
Squared-velocity SIRL remains the intended next phase only; no implementation is authorized here.
