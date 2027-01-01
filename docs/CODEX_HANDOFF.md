# Rapid physical SID readiness

**SID_READY_AWAITING_PHYSICAL_DATA_AND_PRIMARY_ACCEPTANCE.** Lite 0.1.0 already
ships an exporter for its JSONL plus independently calibrated inputs.
The isolated branch fixes sparse-channel validation reporting and verifies
the Lite-to-Workbench fit, independent synthetic holdout and candidate readback.
First physical dependencies are the laden survey, genuine stop/expiry evidence,
measured steering, verified rolling state and signed longitudinal response.
See the [readiness handoff](physical_sid/HANDOFF.md) and [field procedure](physical_sid/FIELD.md).

---

# WB-W1 — Unified engineering laboratory

**VERIFIED_AWAITING_ACCEPTANCE** on `codex/workbench-unified-lab`. Independent
Engineering Review passed `2a0f565c81a8ec08d65774bebd605f96a8db9857`. Two
browser-launched 2.000 s smokes on the unchanged execution source consumed
56.504 aggregate worker-wall seconds. V2 and C2-FINAL both completed with
13 activations and 178 exact-native applications. The frozen controller and
accepted HF-FINAL campaign are preserved.

[Launch and usage](workbench_m1_lab/WB_W1.md) ·
[Verification, known limits and evidence](workbench_m1_lab/WB_W1_VERIFICATION.md).
Stop for Primary acceptance. The next assignment can define the SID input
semantics for new plant traces and the independently scoped SIRL advisory
workflow. Offline SID remains available and SIRL is disabled.

---

# HF-FINAL paired qualification complete

**VERIFIED_AWAITING_ACCEPTANCE.** Primary's corrective continuation ran
at `10b227236b8f0cc7d0e5c5bc6d47c31cc13795d2`. Stage 1 was accepted
scientifically offline after its terminal serializer defect. The original
STOP and consumed reservation remain intact. Stages 2–5 passed. The
C2-FINAL section crossed 41.1 m at 17.455979 s. The SlipX and matched V2
laps completed at 59.451194 and 59.451445 s. Five total reservations,
418.711 worker-wall seconds. Independent evidence review checked raw
digests, scientific gates, paired bindings, terminal crossings and timing.
Frozen control and existing Workbench source remain unchanged. Await
Primary acceptance. [Scientific closure](workbench_m1_lab/HF_FINAL_CLOSURE.md) ·
[Continued evidence](workbench_m1_lab/hf_final_continued/README.md) ·
[Workbench entry points](workbench_m1_lab/HF_FINAL_WORKBENCH.md)

---

# HF-FINAL comparative campaign

**CAMPAIGN_STOP_STAGE_1_TERMINAL_SERIALIZATION.** Independent Engineering
Review and focused Verification of the stopped evidence are complete.
Execution `100f523b1bd10e21ab89d7f1787368eba8ce61b2` on
`codex/workbench-high-fidelity`. Both open-AWD L2 treatments passed
optimizer-free qualification. C2-OPEN reached 3.000 s in closed loop,
renewed through plan 19 and reduced the plan 2 sampled yaw residual
from −1.04743 to −0.35319 rad/s under the unchanged bound. The worker
then failed to serialize its terminal NumPy Boolean. One attempt,
28.780 worker-wall seconds, zero subsequent reservations or lap results.
Scope awaits Primary disposition before any corrective execution.
[Results and artifacts](workbench_m1_lab/HF_FINAL_RESULT.md) ·
[Verification](workbench_m1_lab/hf_final_evidence/VERIFICATION.md) ·
[Workbench continuation](workbench_m1_lab/HF_FINAL_WORKBENCH.md)

---

# HF-W3-R1 Experiment C yaw-mismatch diagnosis

**VERIFIED_AWAITING_ACCEPTANCE** for the bounded diagnosis on
`codex/workbench-high-fidelity`, based on
`924e43270ceb60c12f1ed03dba8be98af2fde44d`. Independent review and focused
evidence readback support dual-axle spool scrub as the dominant source of
the C2 yaw mismatch. Opening the differential recovered 98.3% of the
common-input terminal yaw gap. Four optimizer-free traces consumed 1.607
worker-wall seconds and reproduced the C2 baseline exactly. The original
C evidence and separate RK4 investigation are preserved. No controller
source or configurations changed and no optimizer or closed-loop run was
executed. Primary decision pending on the proposed open-AWD replacement
smoke and the treatment of physically locked drivetrains.
[Diagnosis and replacement gate](workbench_m1_lab/HF_W3_R1_DIAGNOSIS.md) ·
[Evidence and focused checks](workbench_m1_lab/hf_w3_r1/README.md)

---

# HF-W3 Experiment C and numerical study

C1 passed the 3 s smoke. C2 stopped at plan 2 activation with a yaw-rate
mismatch beyond the frozen bound. Two attempts, no laps, 69.71 worker-wall
seconds. [Experiment C and AWD handoff](workbench_m1_lab/HF_W3_RESULT.md) ·
[Fixed RK4 study](workbench_m1_lab/HF_W3_NUMERICS.md).

---

# HF-W2 numerical prerequisite stop

**BLOCKED_BEFORE_CLOSED_LOOP** on `codex/workbench-high-fidelity`. The authorized
A1/A2 reference regeneration, matching audit and numerical screen are complete.
Independent review of `ba27b4d0abbbe3f09714bd4eaad28022fe143f71` confirmed that
the frozen NMPC RK4 map amplifies yaw at startup and that TVLQR misses the
prospective damping screen. Closed-loop consumption was 0 smoke attempts,
0 lap attempts and 0 worker-wall seconds.
[Result, evidence and HF-W3 handoff](workbench_m1_lab/HF_W2_RESULT.md)

---

# HF-W1 verification — SlipX reference plant

**VERIFIED_AWAITING_ACCEPTANCE** on `codex/workbench-high-fidelity`.
[Verification and HF-W2 handoff](workbench_m1_lab/HF_W1_VERIFICATION.md) covers
reviewed revisions `b722267abd2175932e1f269143700c2444b8789e` and
`0b5300e5b06df9101537e541e82ef0a1e87f4941`. The 19/20 trace campaign retained
the original stock coverage miss and satisfied it through a reviewed additive
pair. Mode A’s largest accepted force residual was 0.99972 µN. Mac ARM64,
optimizer-free and headless. HF-W2 awaits Primary authorization.

---

# HF-P0 handoff — higher-fidelity plant selection

**WORK_COMPLETE_PENDING_REVIEW** on `codex/workbench-high-fidelity`. Parent
`4ced26de43ff9df9bddebe8d11a2c97120e968fa`. The
[HF-P0 recommendation](workbench_m1_lab/HF_P0_RECOMMENDATION.md) selects SlipX L2
with its provisional reference vehicle and an admission condition for realizing
the Workbench native force command. Source and Mac ARM64 import checks are
complete. The deliverable changes documentation only. HF-W1, numerical
qualification, hardware measurements and physical validation await their own
authorization.

---

# Current handoff — V2 accepted-interactive operational

**WORKBENCH_V2_ACCEPTED_INTERACTIVE_OPERATIONAL.** Branch `codex/workbench-v2-ui`.
Accepted implementation `5d88a5478109d5ce93207170ceec60938a87e793`, frozen science
`48adbdf64d492592d15e23c917aca71fa58aa8a5`. [Primary](workbench_v2_operational/PRIMARY_WORK.md),
[delivery report](workbench_v2_operational/WORK.md), [machine evidence](workbench_v2_operational/work_record.json),
[user guide](workbench_v2_operational/USER_GUIDE.md).

The accepted-interactive policy is installed (SHA 4738fe6d…), with final exact independent PASS
9499e5b5… and explicit Primary acceptance e276d41f…. Manual 5/10/20 s Extended and Full Lap are
admitted for baseline/edited eight costs/fixed disturbance; V1 Transient stays unchanged. Fresh Full
Lap memory/disk checks occur once per explicit launch (>1,610,612,736 bytes each), under shared lease;
UI/reference helpers permitted. Source/environment/ownership/caps/cancel/evidence checks remain.
Historical used IDs/counters unchanged; ordinary runs do not consume them or need new research approval.

Sole normal-UI genuine baseline 5 s smoke 2026-11-11T160708.594424_0000_fe073e9a35714216accf3f91cc7cadae
at 3ccf294 completed / valid evidence / exit 0; 1,000 states/500 controls/50 packets, 26 verified artifacts. Worker CPU
23.010227 s, supervisor wall 27.1881254 s, peak RSS 208,699,392 bytes. Native duration end `4.999999999999915`
exposed an acceptance-only literal 5 guard; corrected with no clock/tolerance/data change. Final 5d88a54
compatibility re-review binds immutable original smoke source 3ccf294/policy/review/claim separately;
48 other producers and conditional execution code unchanged. No repeated smoke or Full Lap.

Focused main run: 169 passes/2 harness failures; both affected tests passed separately. Final correction: 38 metadata
passes; independent initial 15 and correction 5 passes, all counts separate. No broad Verification.
Actual launch/reuse/shutdown, Replay/Analyze, four enabled V2 selectors, unchanged Transient, saved
lateral 3.0 versioned draft and genuine 5 s/10 s noncontrolled Compare passed. No later Run click.
811 old files / 65 links rechecked; only the authorized live policy differs. 333 frozen/335 canonical files,
V1, renderer/clock/native worker/profile/launchers preserved. Original full-lap 39-member failed / valid evidence /
exit 2 and absent summary/result remain unchanged/replayable. All owned activity stopped; port 8503 is closed.

Double-click `Launch_APEX_Workbench_V2.command` in this configured checkout, or run the same file;
no manual policy installer or per-experiment Codex authorization needed. Synthetic/unqualified;
no guaranteed host capacity, physical validation or real-time claim. No automatic later stage.

---

# Historical handoff — V2 read-only lap recovery ready for Primary acceptance

**WORKBENCH_V2_FULL_LAP_RECOVERY_READY_FOR_PRIMARY_ACCEPTANCE.** Branch `codex/workbench-v2-ui`;
corrected source `f7c4e188c296f77dfbc7aa56e830d0315bf346a0`, base `3b2bdb0`. [Primary](workbench_v2_recovery/PRIMARY_WORK.md),
[WORK](workbench_v2_recovery/WORK.md), [machine record](workbench_v2_recovery/work_record.json).
Local lap-only NumPy scalar conversion preserves global numeric guards; explicit SHA-bound failed
archive recovery leaves summary absent and authoritative failed/valid/exit 2 unchanged. Existing
Replay/Analyze opt in, with persistent descriptive recovery warning. Controlled comparison requires
completed/valid/exit0 and no recovery; acceptance/execution admission remain untouched.

137 focused tests pass /1 deliberate deselection, 47.12s; no scientific execution imports. Browser
opened genuine seven-window recording, automatically continued verified windows, inspected active
packet 621/nine nodes/terminal absence and applied steering through final native 62.230s. Analyze shows
31.1719003976093s circuit, sectors and separately labelled 0.02095028863796588m circuit RMS. Failed
lifecycle remains visible; Run disabled. No new simulation, solve, plant step, pilot or retry.

794 historical files/65 links and 333 frozen/335 canonical files unchanged; all 39 manifest members
valid. Policy/consumed slots unchanged; no summary, worker result or acceptance proposal written.
UI/helper processes stopped. [Independent integrity PASS](reviews/workbench_v2_recovery/INTEGRITY_f7c4e188.md):
7 selected tests/30 scalar cases, original archive/source/environment/history/policy independently
checked. Its post-test sandbox process-inventory failure is retained; root confirmed cleanup without
rerunning tests. No broad review or Verification. This final delivery changes documentation only.
Primary acceptance is next. Stop at
WORKBENCH_V2_FULL_LAP_RECOVERY_READY_FOR_PRIMARY_ACCEPTANCE. Repeatable V2 admission remains a
separate source-bound Primary policy decision; this failed run cannot satisfy successful-run admission.

---

# Historical handoff — resumed V2 lap recorded, postprocessing failed

**V2_FULL_LAP_FAILED_PENDING_PRIMARY_DECISION.** Primary accepted the final UI and authorized one
resumed unused Full Lap attempt. Exact implementation `740a268a2d2c6b92a67a45456292a3b2cafb2479`,
execution delivery `f85ac524e3bca686b4971c005fda11d1bae84d5c`, branch `codex/workbench-v2-ui`.
[Report](workbench_v2_final/FULL_LAP_RESUME.md), [machine evidence](workbench_v2_final/full_lap_resume_record.json).

Fresh host/source/environment/ownership gates passed: RAM 1,788,477,440 bytes > unchanged
1,610,612,736-byte threshold; no competing process/active guard. The sole genuine run is
`2026-11-11T095747.505385_0000_6a18eaab96bd4949835d7c481116806e`; Full Lap slot consumed, no retry.
Native target_laps reached at 62.235s; complete-circuit interval 31.1719003976093s after the partial
launch crossing. Native full-lap lateral error RMS/peak 0.02095029m /0.09905057m; sectors and genuine
solver/resource measurements are retained in the report. Synthetic/unqualified, no physical claims.

Worker postprocessing rejected positive finite numpy.float64 crossing durations because the existing
numeric guard accepts only built-in int/float. Exact scalar-only reproduction retained; no rerun.
Workbench remains failed/evidence valid/exit2; production read_run also rejects absent summary.json.
All 39 manifest members validate. No fabricated summary, repaired status, proposal or interactive
acceptance installation. Ordinary V2 execution remains unavailable under the spent reviewed-WORK policy.

47 producers, 333 frozen runtime files, 335 canonical files and historical 13,280 files /573 links checked;
only authorized access-policy consumption changes old bytes. Source/environment and pilot unchanged.
No source/test modification, new review, pytest or broad Verification. Workers ended before inspection.
Delivery documentation only. Next: separate bounded Primary corrective WORK decision; retain failed
run and spent slot. No additional numerical execution, reset or new slot authorized by this handoff.

---

# Historical handoff — final V2 PASS, host RAM blocked Full Lap

**WORKBENCH_V2_FINAL_READY_FOR_PRIMARY_ACCEPTANCE.** Exact reviewed source
`740a268a2d2c6b92a67a45456292a3b2cafb2479`. `codex/workbench-v2-ui`, starting deliverye45059c.
[Primary authorization](workbench_v2_final/PRIMARY_WORK.md), [WORK](workbench_v2_final/WORK.md),
[machine evidence](workbench_v2_final/work_record.json). Primary accepts reviewedb1cc8b3 presentation
as the foundation and authorizes four cameras, illustrative12:1 wheel, nine-node derived-reference
microscope, bounded verified continuation, Full Lap900s/720s caps and one conditional baseline attempt.
No frozen scientific math, V1/Extended limit or original evidence changed. Historical pilot profile
remains readable under its exact old hash; current execution stays strict. The explicit source-bound
WORK policy transition is installed, preserving the consumed historical pilot and unused Full Lap slot.
105focused tests pass /1 deliberate deselection;2,847 JS assertions. Actual desktop/mobile, live
packet/node display, ratio distinction, historical isolation, verified two-window fixture continuation
and disposable-evidence quarantine checked. Cold reference construction remains about 13s; boundary
pauses possible. Independent review separately passed105 tests /1deselected plus its display oracles;
counts are not combined. All review/tests/UI/helpers ended before the once-only driver invocation.

The 2026-11-11 08:36:55 UTC host observation was BLOCKED: available RAM 1,380,417,536 bytes versus
unchanged required 1,610,612,736 bytes. Disk 17,695,334,400 bytes passed; no conflicting process or active
guard. Driver exit 1; no numerical execution/probe, Full Lap claim, slot consumption or retry.
Fresh source/environment execution gate was not reached; separate final read-only audit passed
all 47 reviewed producers,333 frozen runtime hashes and original pilot environment/evidence identity.
All 13,280 old files/573 links rechecked; only authorized access.json differs.335 canonical files and
V1/worker/clock/launcher identities preserved. Exact logs/hashes and limitations are in the WORK record.

Launch this configured checkout with `./Launch_APEX_Workbench_V2.command` or double-click its icon
(loopback 8503); original V1 launcher remains 8501. Delivery changes documentation only after review.
Recommend Primary accept the correction with the host blocker recorded, then separately decide
whether to resume the unused Full Lap slot after adequate capacity and fresh unchanged gates.
No successful full-lap acceptance proposal or repeatable V2 admission is installed.
Final stop: WORKBENCH_V2_FINAL_READY_FOR_PRIMARY_ACCEPTANCE.
No broad scientific Verification, qualification campaign, ROS/exporter, Docker or later stage.

---

# Historical handoff — V2 engineering UI ready for Primary acceptance

**WORKBENCH_V2_UI_READY_PENDING_PRIMARY_USER_ACCEPTANCE.** Branch `codex/workbench-v2-ui`.
Exact reviewed UI source `b1cc8b3d7b306a56adf99a63d8dc689c13856114`, starting delivery
`afa85389ccdb532816702f0ab5d3a4a49e54918f`. [WORK](workbench_v2_ui/WORK.md),
[machine record](workbench_v2_ui/work_record.json), [independent PASS](reviews/workbench_v2_ui/iteration_2/REVIEW.md).

Configure → Run → Replay → Analyze → Compare; shared graphite/lime tokens, large browser-timed
Canvas, synchronized actual-applied front steering, compact telemetry, explicit historical horizon
labels and secondary diagnostics/provenance. Actual1440×1100 and390×844 browser checks; retained
pilot playback and a clearly labelled80s/16,000-row transport fixture, no scientific execution.
87 corrected focused tests passed /1 deliberate deselection. Independent re-review:4 tests pass /
17 deselected,27,309 additional assertions; no counts combined. Initial cfe1b44 conditional review
is retained; optional missing-value plot gaps and export applicability conditions are closed.
Frozen333 scientific files, canonical334 files and retained13,279 files/573 links unchanged.
V1 producers/launcher/access and V2 execution/analysis/readers/profile remain unchanged.

V2 historical source policy is intentionally untouched/stale; UI acceptance does not reseal it.
Full lap remains blocked:551.42816 projected CPU >480s cap. Pilot consumed, full slot unused;
no genuine full lap or V2 treatment pair, no resource amendment or new campaign. Replay stops at
selected native-window boundaries; full data stays separate from bounded display payloads.
Original accepted V1 two-second path retains its existing guards. No new execution smoke ran.

Both owned UI servers stopped;8503closed, known PIDs absent; temporary browser tabs closed and
viewport reset. Source/tests/launcher remain the exact reviewed implementation in this docs-only
delivery. Launch: `./Launch_APEX_Workbench_V2.command` (8503); original V1 launcher remains8501.
Recommend Primary acceptance of UI only. No automatic formal Verification, source-policy reseal,
pilot/full lap, ROS/exporter, Docker, hardware or later stage. Local logs/screenshots are retained
and hashed; they are not off-host backup or physical/scientific qualification.

---

# Historical handoff — V2 reviewed WORK; full lap blocked by resource preflight

**WORKBENCH_V2_LAP_WORK_COMPLETE_PENDING_PRIMARY_ACCEPTANCE.** Branch `codex/workbench-v2-lap`.
Exact software sourcefdd494eb7ddf9b456b88cba243fbc704a4fd83c0 received independent **PASS**;
56focused tests/34.41s,0failures/errors/skips. [WORK](workbench_v2_lap/WORK.md),
[record](workbench_v2_lap/work_record.json), [PASS](reviews/workbench_v2_lap/iteration_2/REVIEW.md).
Original19aff13 BLOCKED review and R1-R3 reproductions preserved. Corrected terminal-pilot admission,
window-aware V2-only replay and missing-slack handling; all V1/scientific files remain unchanged.

One genuine10s baseline pilot2026-11-10T145233.755880_0000_f46cc76634dd4322b1720f37eb96442b
completed/valid/exit0:2000states,1000controls,100plans/packets,99handoffs,0failures/misses/fallbacks.
Wall36.805571s,pre-finalization CPU34.46426s,peak sampled RSS216,514,560bytes. Original source/
environment/integrity and native SINGLE control pass. No full lap completed; lap time unavailable.
Two metadata-only host preflights failed before claims; independently reviewed pilot-only headroom
correction preserved all source caps/full-lap gates. No scientific retry or claim reset.

**FULL_LAP_PREFLIGHT_BLOCKED_PENDING_PRIMARY_RESOURCE_DECISION:** unchanged reviewed projection
CPU551.42816s exceeds declared480s. No full-lap claim/worker/run; full slot unused. No higher cap,
new formula, second pilot or campaign. Primary must decide a reviewed resource plan before any
full-lap execution; unconditional full-lap acceptance is not recommended from this evidence.

Actual V2 launch/reuse/owned shutdown and genuine pilot metrics/replay checked. Full-lap Run button
disabled by gate. One1x replay9.995native/10.0071wall seconds; display observation only. Historical
12,546files/508links and333runtime files unchanged;32V2 producers match exact reviewed Git.
V1 policy/attempts/profile/launcher/renderers unchanged and accepted-interactive. Owned processes
stopped,8503closed,common lease free. Raw artifacts remain local/ignored; hashes are not off-host backup.

Launch V2 from configured checkout: ./Launch_APEX_Workbench_V2.command (8503); accepted V1
remains ./Launch_APEX_Workbench.command (8501). V2 reviewed-WORK remains gated: pilot consumed,
Full Lap blocked, repeatable V2 pending explicit Primary acceptance. Final delivery docs only;
no broad Verification, new physics/controller/scenario, sweeps, ROS2/exporter/hardware or next stage.

---

# Historical handoff — Primary acceptance and operational finalization

**NMPC_LAB_V1_ACCEPTED_FOR_SYNTHETIC_EXPERIMENTATION.** 10 November2026. Branch
`codex/nmpc-lab-v1`, base6e2d3b7009b637a8f67ec49b326a29c32bff2aa0. Primary explicitly accepted
447cc1e UX/laboratory for bounded synthetic experimentation. [Decision](nmpc_lab_v1/PRIMARY_ACCEPTANCE.md),
[acceptance record](nmpc_lab_v1/acceptance_record.json), [Operations](nmpc_lab_v1/OPERATIONS.md).

The existing local policy is accepted-interactive, bound to exact447cc1e producers and both original
independent PASS records. Only the already-reviewed panel producer differed from af3956; other14
producer identities match. No access-parser/worker/scientific/profile/renderer/analysis change.
Old policy628a6199… and all3consumed IDs/cases/grant preserved. No blind source reseal or budget reset.
Launcher now canonicalizes a shared venv directory; its approved interpreter/dependencies are reused
through the local ignored environment link. Generic ./Launch_APEX_Workbench.command works; no
Codex-specific absolute launch command is needed. Main checkout's unrelated branch is untouched.

Focused42passes/9.71s,0failures/errors/skips; zero scientific imports/probes/worker launches.
Actual normal launch from/private/tmp and owned reuse pass; approved10dependency RECORD trees verified.
Known test-only isolation delta/preparation negative retained; scientific/source equivalence unchanged.

Exact operational candidate480933c655991917f69dafaa40fb58419758a8c9 received independent PASS;
separate15guarded checks passed in8.74s. [Review](reviews/nmpc_lab_v1/operational/REVIEW.md),
[record](reviews/nmpc_lab_v1/operational/review_record.json). Review completed before the exclusive
single baseline smoke claim. One actual browser attempt20261110T113507881268Z_abbb79f98d324399a2070740ba4b95d3
completed/valid:2s,400native states/200controls,18.7401s supervisor runtime; no retry. Same333runtime
files/source/environment/limits; all11,135historical files/500links rechecked, only authorized policy
transition differs. Original3consumed cases/grant and old negative evidence unchanged.

Browser confirmed editor/draft save, genuine admission, Inspect playback, Control Analysis and
controlled unqualified comparison. One1× playback1.995simulated/2.0113wall seconds; display timing
only. Normal launcher startup/reuse/owned shutdown pass;8501closed and execution lease free.
Tool-PTY Control-C exit1 with verified cleanup is a route observation only. Retained setup/browser/
preflight negatives caused no extra scientific execution. Details and local evidence hashes in Operations.

This final delivery is documentation only; runtime/tests/launcher remain exact480933c.
Launch from this configured accepted branch checkout: ./Launch_APEX_Workbench.command, or double-click.
No broad formal Verification, scenarios, sweeps, exporter, ROS2, Docker, hardware or unrelated work.
Stop at `NMPC_LAB_V1_ACCEPTED_FOR_SYNTHETIC_EXPERIMENTATION`.

---

# Historical handoff — NMPC Lab V1 UX ready for Primary user acceptance

**NMPC_LAB_V1_UX_READY_PENDING_PRIMARY_USER_ACCEPTANCE.** 10 November2026. Branch
`codex/nmpc-lab-v1`, UX basea7cdc334d76f42ce589e217cd3fb9a7543744b9b. Exact implementation
`447cc1e60c064062c75f879c3c67e611a84cff31` received independent **PASS**, no blocking findings.
[UX report](nmpc_lab_v1/UX_CORRECTION.md), [machine record](nmpc_lab_v1/ux_record.json),
[independent review](reviews/nmpc_lab_v1/ux/REVIEW.md),
[review record](reviews/nmpc_lab_v1/ux/review_record.json). This delivery is documentation only.

Old5ms-per400ms playback was80× slow before figure overhead. The small Canvas2D component uses
elapsed browser time and four speeds, with native seek/step, pause/restart and active versus
historical prediction. Labelled XY interpolation never enters metrics, commands or events; kicks
remain discontinuous. One verified payload, then nonce/hash heartbeats; failures unmount/latch
quarantine, lost heartbeats clear browser data. Scratch classification is a restrained caption.

Final browser1×:1.995native seconds in2.0081wall seconds (+13.1ms);.25×7.9882s,.5×3.9926s,2×.9992s.
One observation per speed on finalsource; initial before-fix timings retained separately. Native
steps/seek, pause/end, packet authority, run switch, navigation, same-size/restored-mtime corruption,
explicit reopen and service-loss expiry all checked using retained data/disposable copies only.
Canvas visuals independently inspected. Cadence/detection latency/real-time are not qualified.

Parentfocused18passes6.10s, separate11 JS checks and one changed legacy display fixture1pass2.17s;
independent11Pythonpasses4.881s,11JSchecks and actual3recording/1200state/600command audit. Counts
are separate. Harness and first-frame negatives remain. No scientific import/execution or broad
Verification campaign. Original af3956 three genuine attempts stay consumed; no gate reset/enabling.

6393protectedfiles/324historicallinks,333runtime, primary56/345/25/4, C0 and original8ee2 renderer
findings preserved. Worker/scientific/profile/analysis/scheduling prefixes unchanged from UX base.
Both owned servers/tabs closed;8517/8518refused, sharedleasefree, no ownedscientificworkers.
Navigation restarts playback at0; existing Inspect catalog selection/default is retained behavior.

Next: Primary user acceptance of exact447cc1e. No repeatable Scratch, numerical experiment,
automatic acceptance, formal Verification, exporter, ROS2, Docker or unrelated work is authorized.

---

# Historical handoff — NMPC Lab V1 independently reviewed WORK awaiting Primary acceptance

**NMPC_LAB_V1_WORK_COMPLETE_PENDING_PRIMARY_ACCEPTANCE.** 9 November 2026. Branch `codex/nmpc-lab-v1`, base
`4f398cfa68bbad3f5d66068888aec70d948e1bb9`. Final exact presentation source
`8ee2b868e653d687383d6c4e2d38a3bece31319a` independently **PASS**, no blocking findings.
[Review](reviews/nmpc_lab_v1/REVIEW.md), [review record](reviews/nmpc_lab_v1/review_record.json), [WORK](nmpc_lab_v1/WORK.md),
[record](nmpc_lab_v1/work_record.json). Scientific source48adbdf remains unchanged.

Exact execution sourceaf3956fc2dc8c1a88051e87e2eae66010490a2fb passed independent review before
all three once-only2.0s attempts: accepted costs, only lateral2→1, accepted costs plus native
+.08m/−.04rad kick at.5s. All completed with valid retained evidence; no retry or extra run.
All three slots consumed; repeatable interactive execution remains pending Primary acceptance.
Source/env identities, packet/optimizer/plant/control associations and historical preservation
passed independent read-only post-execution audit. Actual native kick confirmed at.5s.

Reviewed8ee2 adds retained N=8 horizon nodes, objective components and
completion/validity/handoff/value classifications after Primary's read-only Development Bench
reference addendum. No N=4 assumptions/interpolation/runtime copied. Small GUI remains eight native
costs +one named disturbance; no general configuration editor or exporter. Canonical dataclasses,
source-controlled profile and explicitly versioned future selection remain the configuration path.

Pre-SVG132a8e3 guarded focused suite98passes/31deselected/66.59s,0failures/errors/skips; zero genuine science
in that invocation. Separate retained UI4passes/5.92s before SVG and4passes/6.05s after SVG, no scientific imports/launches.
Actual embedded-browser blank WebGL traces corrected with identical-data SVG plots; fresh server
shows15 SVG trace paths/2723 points/noGLcanvases. Original blank screenshots retained.
Prior failures including initial BLOCKED anchor race and all setup/harness negatives are retained.
The97-pass exactaf pre-execution gate remains separate. No broad scientific or Verification suite.

Replay/Analyze/Compare distinguish native states, racing-reference errors, solver predictions,
requested/applied clocks, descriptive recovery, local TVLQR indicators and comparison compatibility.
No performance superiority, physical validation, formal stability or hard real-time claim follows.
Sampled4process threads coexist with verified native Accelerate SINGLE control; no total-thread guarantee.

M5-A6329files/324links,333frozen runtime, primary56science/345qualification/25P/4oval, originalC0
and independently verified PRE-INT-W1 preserved. G1 OPEN. All results remain local/ignored; hashes
alone do not establish off-host retrieval. Existing one-click launcher unchanged; current isolated
checkout uses the installed primary environment via the explicit README Terminal command.

Independent final retained-data/UI3passes/1.657s on exact8ee2, separate from all prior counts.
This delivery publishes exact-copy consolidated review/report and updates documentation only;
source/tests/profile/launcher remain identical8ee2. Nonblocking stable operational-log finalization
is closed with the old checksum/history preserved. Browser servers/tab closed, port8516 refused,
shared lease free, no owned workers.

Next: Primary's explicit acceptance decision for the bounded software and stated synthetic limits.
Only later recorded acceptance may enable repeatable user-triggered Scratch within the fixed profile.
Future exporter work requires a separately scoped assignment and selected reviewed version/hash.
No further numerical execution, automatic acceptance, formal Verification, campaigns, ROS2/exporter
or hardware work is authorized.

---

# Historical handoff — M5-A V1 corrective review PASS; Verification authorization pending

**NMPC_WEIGHT_LAB_M0_V1_CORRECTIVE_REVIEW_COMPLETE_PENDING_VERIFICATION_AUTHORIZATION.**
4 November 2026. Exact corrected implementation/tests `77486baad920fa3101ebad37d64f028f4874152c`,
branch `codex/m5a-nmpc-weight-m0`; independent review **PASS**, no unresolved blocking findings.
This containing delivery changes existing documentation only. [WORK](apex_workbench_nmpc_weight_m0/WORK.md),
[machine record](apex_workbench_nmpc_weight_m0/work_record.json).

Mutable previews use a distinct non-authoritative namespace and descriptor-relative no-follow
atomic publication. First candidate `cab78f47ae4d21243b5f522aa5f46e631aede1d5` and its reproduced
namespace-swap failure remain preserved. V1-ER1-P1 is closed by the exact corrected revision.
Independent final PASS record SHA256 `460cc94da45d175396bd53ad6a1de025a37f49ecc29ca7a90eb2b6dc66e8c1a9`.

Only the authorized exploratory probe was restored after independent authentication:
SHA256 `dac35d357e64ef0e30702650ddef2b130503fab643315170cbfb80c4a53acb3e`.
Observed 443c09… bytes, original failed Verification and unknown writer/action remain preserved.
Gates/authority/claims and both native raw records/manifests remain unchanged. Historical readers
accept both records; current admission rejects changed source as intended. Both allowances consumed.

3 November final WORK: 47 passes / 31 deselected; independent review: 43 passes / 35 deselected plus 7 separate
adversarial cases. Each invocation has zero failures/errors/skips; counts are not combined.
4 November confirmed saved report/hashes after a reviewer usage interruption; no tests repeated.
No controller construction, fresh probe, optimizer solve, plant execution or formal Verification.
All 3,301 baseline M0 files / 191 links checked; only the permitted restoration changes. 333 frozen runtime,
56 scientific / 345 qualification / 25 P / 4 oval and C0 bytes match. G1 OPEN. Evidence remains ignored
and local; committed hashes alone do not prove off-host retrieval or historical capture authorship.

Next: Primary separately authorizes smallest fresh software Verification on exact `77486baad920fa3101ebad37d64f028f4874152c`. Preserve
failure evidence and consumed claims. No automatic Verification, new experiments, tuning or later stage.

---

# Historical handoff — M5-A formal Verification BLOCKED at evidence admission

**NMPC_WEIGHT_LAB_M0_VERIFICATION_BLOCKED_PENDING_PRIMARY_DECISION.** 3 November 2026.
Reviewed implementation `96be0969703f0675060208843c9920bca2187e3e`; tested documentation-only
delivery `d4315b74f643238fd6b6a49f8922fda3351188da`, branch `codex/m5a-nmpc-weight-m0`.
[Formal BLOCKED report](reviews/apex_workbench_nmpc_weight_m0/VERIFICATION.md),
[machine evidence](reviews/apex_workbench_nmpc_weight_m0/verification_record.json).

Production `verify_gate()` rejects changed retained exploratory software-probe bytes. Expected
SHA256 `dac35d357e64ef0e30702650ddef2b130503fab643315170cbfb80c4a53acb3e`; observed
`443c09d57db08eefeef2ae9ebc35d83767845b3161bbe4d461b90b23dcb237a4`. The mismatch preexisted this
Verification. Decoded values/types match an authenticated retained original wrapper, but `/imports`
member ordering differs. Gate/authority hashes remain unchanged; no file was restored or resealed.
The Run-panel Validate action statically reuses this gate-bound filename for a mutable preview;
the actual writer/action is unknown and was not inferred.

Formal regression invocations **zero**: no pytest collection/JUnit/new passes/skips/deselections.
Prior73 WORK passes and independent PASS reports remain historical, not new Verification results.
333 frozen runtime files and actual approved dependency identities match. Both native raw files
and manifests remain locally readable and hash-match delivered inventories; they are ignored local
evidence, not independently retrievable raw archives on GitHub. Full semantic/functional Verification
is incomplete. All3283 starting regular M0 files and191 links remain unchanged by this task.

Only this final documentation delivery changes tracked files. No implementation/test changes,
scientific execution, restored evidence, authority reseal, claim reset or later phase occurred.
Primary must decide on bounded preview/immutable-evidence correction and evidence recovery or
append-only reconciliation, followed by independent Engineering Review and a new Verification
decision. Preserve this failure. No new numerical experiment is needed or authorized by this report.

---

# Historical handoff — M5-A Engineering Review PASS; Verification pending

**NMPC_WEIGHT_LAB_M0_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION.** 3 November 2026.
Exact corrected implementation `96be0969703f0675060208843c9920bca2187e3e`, branch
`codex/m5a-nmpc-weight-m0`. Independent corrective and final retained-evidence reviews **PASS**.
[Final WORK/report](apex_workbench_nmpc_weight_m0/WORK.md),
[machine evidence](apex_workbench_nmpc_weight_m0/work_record.json).
This containing final commit is documentation only; code/tests and frozen science remain at the
reviewed identities. Current focused suite: 73 passed, zero failures/errors/skips; earlier counts
and failures remain separate. No formal Verification or final acceptance performed.

One NEW nominal lateral2.0 and one exploratory lateral1.0 attempt completed with valid evidence:
400 native states, 200 controls and 20 successful solver events each. Native duration end clock
1.9999999999999787s; last raw state1.9949999999999788s, without invented endpoint. Source, sole
treatment, imported identities, objective/prediction and command/plant-clock associations verified.
Actual read-only Inspect/Compare passes. Results remain synthetic / experimental / unqualified.
Both successor claims consumed; original failed nominal claim/gate/BLOCKED and prior reviews intact.

Final PASS record SHA256 ccc604f4c573825d11a51c5fab02b6d7b840ab1baf53471f0942ac014128a23c;
gate19217b49… and authority47ce3825… remain fixed. Raw cases, logs, reviews and diagnostic plots live
under ignored results/apex_workbench_nmpc_weights/; current derived JSON/labeled PNGs are v3, with
the valid v2 HTML companion. Superseded Boolean-count/label artifacts and all harness negatives
remain preserved. Full hashes/commands/13 changed paths are in the record.

333 frozen runtime,1023 protected tracked,545 original M0,56 scientific,345 qualification,25 P,
4 oval and C0 original152600-byte preservation checks pass. G1 remains OPEN. No owned processes
remain; lease free. Primary must separately authorize formal Verification. No extra numerical
attempts, campaigns, M5-B, R0/SID/Safety, ROS 2 or hardware work are authorized by this delivery.

---

# Historical handoff — M5-A R1/R2 corrective WORK

Primary authorizes bounded correction from `52c5f55c253ef88bc0bc66fb9504eef5af21d2b5` on
`codex/m5a-nmpc-weight-m0`; decision SHA-256
`8c5147b33c8da3270558ee43a140a10dd69397bdd9258fb091db24bfb03eb1f8`.
[WORK](apex_workbench_nmpc_weight_m0/WORK.md),
[record](apex_workbench_nmpc_weight_m0/work_record.json),
[contract amendment](apex_workbench_nmpc_weight_m0/EXPERIMENT_CONTRACT.md).
R1 uses strict finite canonical capture/worker snapshots, preserving scientific dataclasses/values.
R2 authenticates selected record, canonical owned directory, origin/alias/adapter/claim identity
before any lifecycle call. Frozen science remains unchanged. The sole M0-only `jobs.py` hook now
allocates one of the two run IDs reserved by the independent gate, preventing copied claim identities;
other adapters and lifecycle/resource mechanics remain unchanged.

Focused software checks precede independent exact-candidate corrective review. No numerical
execution until documented PASS. The new successor authorization preserves the original failed
claim/gate/BLOCKED unchanged and requires the exact grant plus corrective PASS/source/environment
checks. Only one NEW nominal2.0s attempt, then one exploratory2.0s if nominal is valid/comparable.
Any new genuine failure stops execution; no retry or formal Verification. After execution obtain
an independent exact-implementation/evidence assessment. No R0, M5-B or later work authorized.

Corrective review history is retained: `7d95098b` BLOCKED for capture/link authentication;
`e1fe6666` independently reproduced original-claim rebinding (raw evidence retained; final report
interrupted by service usage limit). The final local fix enforces all existing original authority
hash pins before lifecycle access. Affected workspace regression: 32 passed; earlier 66-case and
R1 passes remain separate. Fresh independent review is pending; zero new numerical attempts.

`d5be43a` review also BLOCKED successor gate/request rebinding; its complete independent report
and actual disposable mutation evidence are retained. The next candidate requires an independent
pin of the prebuilt gate bytes, with no cyclic authority reference, and binds both claims to its
two reserved identities. New admission/inspection negatives cover that full successor chain.

---

# Historical handoff — M5-A blocked before controller execution

**NMPC_WEIGHT_LAB_M0_BLOCKED_PENDING_PRIMARY_DECISION.** Exact implementation
`c745726fee6f4e33259aef3781ee5181d02afe08`, branch `codex/m5a-nmpc-weight-m0`.
[WORK/failure](apex_workbench_nmpc_weight_m0/WORK.md),
[machine record](apex_workbench_nmpc_weight_m0/work_record.json).
Nominal worker `20261102T183317195331Z_2c738f769a2d412cb23c036e850b182f` failed the
actual-versus-captured resolved-configuration guard before controller/plant construction. Its
failed outcome, valid retained failure manifest, nominal claim and global BLOCKED marker remain.
No optimizer solve, plant step, native result or simulated endpoint. Exploratory NOT RUN; no retry.

Read-only analysis identifies a sufficient tuple-versus-JSON-array snapshot mismatch at
simulation.failed_plan_ids. No complete actual resolved snapshot was retained on rejection.
Independent-context static Engineering Review of that exact candidate is **BLOCKED**, with two
P1 findings: R1, serialization-consistent comparison plus pre-construction round-trip/negative
tests is required; R2, M0 inspection reaches lifecycle reconciliation/cancellation before validating
canonical owned root, archive origin and alias conflicts. No historical archive alteration was
observed. Minimum corrections must preserve scientific values/guards and keep invalid/archive
routes pure reads. Full findings, evidence hashes and reviewer record are in the linked WORK/record.
No implementation correction or further project/scientific execution follows this blocker.
All 333 frozen runtime members/54 imported APEX module hashes and adapter/environment flags remain intact;
recorded processes are gone and the lease is available. Earlier software passes do not establish
genuine NMPC execution. Primary must decide on bounded R1/R2 correction and a replacement execution
grant; never erase/reset the failed claim. Not eligible for formal Verification. No M5-B, R0,
SID/Safety or hardware work. The final delivery is documentation only; implementation stays at
the exact reviewed SHA above. Historical checkpoints below do not authorize their pending steps.

---

# Historical checkpoint — M5-A software gates passed; bounded experiments pending

**M0_SOFTWARE_GATES_PASSED_PENDING_BOUNDED_EXPERIMENTS.** Primary authorizes bounded WORK on
isolated `codex/m5a-nmpc-weight-m0` from exact base `5831f22f8d64a69efd119edd181802adcd82dde2`.
[Contract](apex_workbench_nmpc_weight_m0/EXPERIMENT_CONTRACT.md),
[WORK](apex_workbench_nmpc_weight_m0/WORK.md),
[machine record](apex_workbench_nmpc_weight_m0/work_record.json).
Source-isolated frozen controller `48adbdf…`; nominal CostScales.lateral2 versus exploratory1,
with only stage heading/lateral coefficients changed. Native objective evaluation/association,
unchanged constraints, correct source/import/environment identities and owned guard order checked.

Final focused software invocation: 26 passed, zero failures/errors/skips. Earlier 16-pass/6-setup-error,
22-pass and24-pass invocations remain separate; a literal-only line-wrap check passed one callback
test separately. No numerical optimizer solve or plant step has run yet.
All outputs/runtime copies are under ignored `results/apex_workbench_nmpc_weights/`. Existing P/C0
viewers operate on original retained evidence read-only; accepted C0 G1 remains OPEN. Active
Pre-SID paths and frozen scientific source are untouched. Scope-specific architecture is documented
in the allowed experiment contract/WORK; docs/DECISIONS.md is outside this task's exact allowlist.

Next within this same authorized WORK: one nominal2.0s attempt, inspect its outcome, then at most
one exploratory2.0s attempt if no source/scientific-contract blocker. No retries/retuning; preserve
all failures/partials and request exact-candidate independent review afterwards. No full formal
Verification, M5-B, SID, Safety or hardware. PR #1 stays draft/unmerged.

Pre-execution correction: first admission failed on an absent legacy output root, before any
claim or worker. Its full log is retained. The supervisor now skips only absent historical roots;
eight affected software checks pass separately. Original26-case frozen/configuration evidence
remains applicable to unchanged components. The unused first software gate is preserved before
resealing against the corrected source. Both numerical allowances remain unused here.

---

# Current handoff — Primary C0 descriptive adapter acceptance recorded

**C0_DESCRIPTIVE_ADAPTER_ACCEPTED_WITHIN_VERIFIED_SCOPE.** Primary APEX accepted the exact implementation `d246f1e9639737e4ecbbd12f8bd0c9b2f1574712` on 2 November 2026, based on independent [Engineering Review](reviews/apex_workbench_v0_3_d/c0_adapter/iteration_2/REVIEW.md) and [formal scoped Verification](reviews/apex_workbench_v0_3_d/c0_adapter/VERIFICATION.md), verification delivery `d14f9ade48e9fdd3c9bb904cd9b58fd504e73035`. The [Primary acceptance record](reviews/apex_workbench_v0_3_d/c0_adapter/PRIMARY_ACCEPTANCE.md) is authoritative for the accepted scope and limitations.

Single non-simulation functional regression: **209 passed, 17 G2 skipped, 172 simulation-dependent deselected**, zero failures/errors, including **all 69 C0 tests passed**. No full new scientific/controller regression or simulation. Original historical file is admitted **descriptively only** with `G1 OPEN` and **`descriptive_only / source_unverified`**; no capture-source verification, numerical qualification or physical/controller-performance claims. HTML generation/reopening passed; **automatic browser delivery remains unconfirmed** within 10 seconds. Launcher supervision SIGINT status 0 versus terminal Ctrl-C SIGINT(2) are separate route-specific observations without generalized timing/exit guarantees.

Acceptance recording is documentation only; source/tests/dependencies, exact C0 evidence, frozen Control, 56 scientific/ 345 qualification/ 25 P/ 4 oval preserved evidence, prior BLOCKED outcomes and failed logs are not modified or requalified. Draft PR #1 stays unmerged; no release tag. Next task is **M5-A source-isolated genuine NMPC/TVLQR weight-lab planning only**. No implementation, simulation, scientific experiment, R0 or hardware work authorized. **STOP: C0 ACCEPTANCE RECORDED — NEXT WORKBENCH WORK PENDING PRIMARY AUTHORIZATION.**

---

# Current handoff — C0 descriptive adapter formal Verification PASS

**C0_DESCRIPTIVE_ADAPTER_VERIFIED_PENDING_PRIMARY_ACCEPTANCE.** 2 November 2026.
PASS within the explicitly authorized non-simulation software scope. Exact implementation
`d246f1e9639737e4ecbbd12f8bd0c9b2f1574712`; tested clean documentation-only review delivery
`dd0ff721ac88456f0111e1fc3eaf22d984e83250`, branch
`codex/apex-workbench-c0-descriptive-adapter`.
[Formal report](reviews/apex_workbench_v0_3_d/c0_adapter/VERIFICATION.md),
[machine record](reviews/apex_workbench_v0_3_d/c0_adapter/verification_record.json).
This containing delivery changes only report/record/handoff documentation; all 433 reviewed
behavioral/test/configuration/dependency/launcher identities remain unchanged.

One applicable functional invocation: **209 passed, 17 G2 skipped, 172 deselected**, zero
failures/errors, exit 0; all 69 C0 tests and 140 other Workbench cases passed. Simulation-dependent
cases were explicitly deselected before fixture setup under Primary's no-simulation restriction;
the scientific/model/controller repository suite did not run. No new full-repository numerical
regression or aggregation with WORK/reviewer counts is claimed. Exact commands, environment,
JUnit, exclusions and logs are retained in `results/apex_workbench_c0_verification_20261102/`.

Original 152,600-byte/SHA256 2bd7d238… C0 admission, all 4,034 original numeric tokens, pointers,
null/absence, chronology, source-unverified labels, fail-closed disposable faults/currentness and
removed native image/CSV/clipboard controls pass. Actual governed HTML generation and local browser
reopening pass. One live download click returned, but automatic file delivery was not confirmed
within 10 seconds; retain this platform limitation separately from core generation/reopening.
Launcher startup/ownership/reuse/error branches and both predetermined interrupt routes pass owned
cleanup; terminal shell SIGINT(2) remains distinct from supervisor exit 0. No owned server remains.

All 1,734 selected preexisting protected files retain hashes after execution, including all
56 scientific, 345 qualification, 25 P and 4 legacy oval files. All 53,515 historical result
size/mtime observations and 1,945 symlink targets are unchanged; metadata is not a full historical
content rehash. Prior BLOCKED reviews and failed correction logs remain preserved.

**G1 OPEN; descriptive_only / source_unverified remains mandatory.** No implementation repair,
controller simulation, scientific campaign, original qualification rerun, frozen-source change,
PR merge, release promotion, scientific reclassification, M5-A or later feature work occurred.
Stop for Primary acceptance with the stated regression scope and browser-delivery limitation.

---

# Current handoff — C0 descriptive adapter Engineering Review PASS

**C0_DESCRIPTIVE_ADAPTER_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION.** 2 November 2026.
Independent PASS at exact corrected implementation `d246f1e9639737e4ecbbd12f8bd0c9b2f1574712`,
branch `codex/apex-workbench-c0-descriptive-adapter`.
[WORK](apex_workbench_v0_3_d/c0_adapter/WORK.md),
[machine/evidence inventory](apex_workbench_v0_3_d/c0_adapter/work_record.json),
[independent iteration-2 review](reviews/apex_workbench_v0_3_d/c0_adapter/iteration_2/REVIEW.md).
This final delivery changes documentation only; runtime, tests, shape, contract and launcher
remain identical to the reviewed candidate. PR #1 stays draft/unmerged on its separate branch.

One bounded correction closed the initial BLOCKED R1: C0 has no native image/CSV/clipboard action;
only explicitly prepared, metadata-bearing HTML is offered. Initial `7f78df1…` BLOCKED review and
68-pass/1-fail text-display correction attempt remain retained. Final author focused run: 69 passed,
zero failures/errors/skips. Independent re-review: four probes and eight focused tests passed,
separate invocations. Earlier 67/24 author counts and reviewer 67 are historical, not aggregated.
All 56 scientific, 345 qualification, 25 P and 4 legacy oval files remain hash-preserved, along with
original155, Section A, the approved contract and earlier reviews. No scientific or controller
execution, campaign, qualification rerun or full formal Verification occurred.

**G1 remains OPEN; descriptive_only / source_unverified remains mandatory for this profile.**
Native browser delivery is not newly verified here. Stop pending separately authorized formal
Verification; no automatic acceptance, merge, provenance promotion or additional work.

---

# Current handoff — C0 adapter correction 1 pending independent re-review

**WORK_COMPLETE_PENDING_REVIEW.** 2 November 2026. On
`codex/apex-workbench-c0-descriptive-adapter`, initial candidate `7f78df1…` received independent
BLOCKED R1 for native image/CSV/clipboard output actions; the unchanged failed review is preserved
in `f60c523…` and [iteration 1](reviews/apex_workbench_v0_3_d/c0_adapter/iteration_1/REVIEW.md).
[WORK/correction](apex_workbench_v0_3_d/c0_adapter/WORK.md),
[machine evidence](apex_workbench_v0_3_d/c0_adapter/work_record.json).

Correction 1 disables native C0 Plotly exports and replaces interactive export/copy components
with static tables/plain text, retaining only the checked, metadata-bearing HTML path. Raw JSON
display boundaries preserve original whitespace. The reader, shape and approved contract are
unchanged. First correction run: 68 passed/1 failed (text trimming); retained. Final focused run:
69 passed, zero failures/errors/skips. Prior 67/24 counts remain separate historical invocations.
No simulation, controller, numerical campaign or formal Verification. G1 remains OPEN.

The containing commit is the corrected candidate for independent re-review. Stop after Engineering
Review pending separately authorized Verification; no merge or scientific acceptance. Original
56 scientific/ 345 qualification/ 25 P/4 legacy files and all earlier findings remain preserved.
PR #1 remains draft. One of two bounded routine correction iterations used.

---

# Current handoff — C0 descriptive-only adapter WORK pending review

**WORK_COMPLETE_PENDING_REVIEW.** 31 October 2026. Primary authorized one additive read-only C0
inspector on `codex/apex-workbench-c0-descriptive-adapter`, based on approved contract delivery
`79c450f28a2715e3a5284c8815b49e0b07bd9123`; contract `5bf6cce…` remains unchanged.
[WORK](apex_workbench_v0_3_d/c0_adapter/WORK.md),
[machine/evidence inventory](apex_workbench_v0_3_d/c0_adapter/work_record.json).
The containing commit is the candidate for independent review. PR #1 remains draft/unmerged.

Home/Inspect offer a separate C0 descriptive-only record with literal state/control fields,
chronology, missingness, original JSON and standalone HTML. Fixed byte/size/shape/authority gates,
exact numeric lexemes/pointers and late-render/export currentness checks quarantine changed
evidence. No execution identity, controller/worker path, comparison or qualification is added.
**G1 remains OPEN; all reference interpretations remain capture-unverified.**

Focused invocations: **67 new C0 passes** and **24 compatibility passes**, separately recorded,
zero failures/errors/skips; no combined-suite claim. AppTest covers actual navigation, no execution,
and real disposable evidence changes during rendering/export. All 56 scientific files, 345 retained
qualification files, 25 P files, 4 legacy oval files, original fixture, contract and earlier failed
reviews remain preserved. Initial static-harness/lint issues are retained and corrected; no failed
functional run or scientific rerun. No simulation, controller, campaign or full Verification ran.

Next: independent exact-candidate Engineering Review; at most two bounded routine correction
iterations. Stop after review pending separately authorized formal Verification. No automatic
PR merge, scientific acceptance, provenance closure or subsequent work.

---

# Current handoff — C0 descriptive contract independent re-review PASS

**C0_DESCRIPTIVE_CONTRACT_REVIEW_COMPLETE_PENDING_PRIMARY_WORK_DECISION. Outcome: PASS.**
31 October 2026. A fresh independent context reviewed exact corrected candidate
`5bf6cce22816bc8fd5a7d7bf84cefef87c69e358` on
`codex/apex-workbench-c0-descriptive-contract-v1`.
[Iteration-2 review](reviews/apex_workbench_v0_3_d/c0_descriptive_contract/iteration_2/REVIEW.md),
[machine record](reviews/apex_workbench_v0_3_d/c0_descriptive_contract/iteration_2/review_record.json).
R1–R4 all PASS; no new contradictory normative statements found. Contract SHA-256 remains
`31afeefac753dead492df26f90b5b6aa1d822de705e3a86c97dfba2a0f72fd62`.
This delivery adds review/handoff documentation only and does not amend the reviewed contract.

Independent inspection confirmed exact tokens, present-null/absent pointers, original control
keys and narrowly permitted unversioned/source-unverified admission. Original fixture, Section A
audit/blocked contract/inventory, iteration-1 BLOCKED review, scientific sources, tests and
Workbench application sources remain preserved. Only static documentation/JSON/hash/Git checks
ran; no project imports, tests, simulations, controllers, qualification or adapter implementation.
The interrupted reviewer resumed and confirmed its final decision; no partial check was promoted
to PASS. [PR #1](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/pull/1) remains a draft.

**G1 capture-time producer provenance remains OPEN.** PASS is for the descriptive contract only,
not software Verification or scientific acceptance. Stop here: any adapter or tests require a
subsequent bounded Primary WORK assignment. All other scientific gates remain unchanged.

---

# Current handoff — C0 descriptive contract R1–R4 correction

**C0_DESCRIPTIVE_CONTRACT_SUBMITTED_PENDING_INDEPENDENT_REVIEW.** 30 October 2026.
Primary authorized documentation corrections only on
`codex/apex-workbench-c0-descriptive-contract-v1`; [PR #1](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/pull/1)
remains a draft. The containing commit supplies the exact revised candidate for independent review.
[Corrected contract](apex_workbench_v0_3_d/c0_contract/CONTRACT_DESCRIPTIVE_ONLY_V1.md).
Original candidate `5f73ce324d698568d8ca03f881cbeb3c9d621406` and the independent
[iteration-1 BLOCKED review](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/02e7a3e82d8baf0c90719d876ce5c6662cc52fb2/docs/reviews/apex_workbench_v0_3_d/c0_descriptive_contract/iteration_1/REVIEW.md)
remain unchanged in Git; no review finding is erased or retroactively changed.

R1 corrects literal numeric lexemes throughout, including integer/real and signed-zero examples.
R2 identifies seven present-null fields and two absent fields at exact original JSON pointers.
R3 uses `time`, `application_time`, `physical_latency`, with clock/latency interpretations still
reference-derived and capture-unverified. R4 expressly admits only the exact 152,600-byte,
SHA-pinned, historically unversioned artifact with **G1 OPEN**; other artifacts, incorrect bytes and
unsupported contemporary contract identities/versions reject. No historical source/schema is invented.

Read-only standard-library JSON token/pointer/hash inspection confirmed 25 numeric pointer/token
cases, seven present-null fields, two absent fields, unchanged original155 bytes/SHA-256 2bd7d238…,
all 1,398 prior protected paths, all 888 Section A protected paths and all 428 accepted behavioral
identities. Whitespace/diff checks passed. No project imports, tests, simulations, controller runs,
qualification, adapter implementation or campaigns ran. Original Section A audit/blocked contract,
inventory, fixture, scientific sources, tests and Workbench application sources remain untouched.

Next: independent-context review of the exact revised commit, reassessing R1–R4 and contradictory
normative statements. Stop after PASS / PASS WITH CONDITIONS / BLOCKED. Even PASS authorizes no
adapter; a subsequent bounded Primary WORK assignment is required. **G1 remains OPEN throughout.**

---

# Current handoff — C0 Section A source/archive audit blocked

**C0_ARCHIVE_CONTRACT_BLOCKED_PENDING_DECISION.** 30 October 2026. Section A only, based on
accepted `f80a105d9ab3c1fcf5e28e97a0876fcb422c1c60`, branch `codex/apex-workbench-v0-3-d`.
[Audit/gaps](apex_workbench_v0_3_d/c0_contract/AUDIT.md),
[blocked draft contract](apex_workbench_v0_3_d/c0_contract/CONTRACT.md),
[source/evidence/type inventory](apex_workbench_v0_3_d/c0_contract/evidence_inventory.json).

Original155 is intact at152,600 bytes/SHA2562bd7d238…; native120 state/reserve and60 control rows,
fixed misses, busy skips, fallback and null acceptance are documented. All16 final-delivery source
hashes match immutable44e047;69 files form a conservative static reference import set, not capture
provenance. The raw file/three-file export directory has no capture revision, source closure or
environment/receipt. Neighboring pilot runtime hashes differ from final44e and belong to another
run; original blocked C0 metadata describes a different variable-handoff0.8s case. These sources
cannot authenticate the amended fixture's exact capture. The known byte hash does not close G1.

No Workbench admission or source-verified scientific view is authorized by this draft. Next decision:
locate an existing authoritative capture/source binding, or have Primary separately consider a
narrower descriptive-only/unverified-source scope; neither decision is inferred here. Independent
contract review and explicitly assigned WORK remain ahead of any adapter. V0.3-D acceptance and
RBT-S/N/V, future G/P execution, scientific/frozen/CT/Safety/hardware gates remain unchanged.

Only read-only standard-library JSON/hash/AST and Git inspection ran. No project/scientific imports,
pytest, Workbench import, parser/adapter implementation, fixture/exporter/worker or simulation.
Original evidence/source is preserved; raw audit materials are in
`results/apex_workbench_c0_contract_20261030/`. Stop after scoped documentation commit/push.

---

# Current handoff — V0.3-D accepted; next C0 task prepared

**V0.3_D_ACCEPTED_WITHIN_VERIFIED_SCOPE.** 30 October 2026. The user formally accepts exact
implementation `c5f3db6852af8f8ffccf4e5e9e6f11d01fa861b4`, following independent Engineering
Review and the single formal Verification delivery `af9311ed19e41045aa16dd1029d7191f8eae9c45`:
1,089 passed, 17 separately gated G2 skips, no failures/errors, preserved scientific evidence.
These are retained results, not new tests in this documentation task.

[Acceptance](reviews/apex_workbench_v0_3_d/PRIMARY_ACCEPTANCE.md),
[machine acceptance](reviews/apex_workbench_v0_3_d/primary_acceptance.json).
Local HTML generation/reopening and safe owned launcher cleanup are verified and accepted.
Embedded-browser automatic download remains unconfirmed within 10 s; native dialog inspection was
tool-restricted and the historical 1,558.497 s unique cause is unknown. Targeted supervisor SIGINT
exit 0, terminal foreground SIGINT(2) and prior tool exit 1 remain distinct route-specific observations,
without expanded failure, cleanup, latency or guarantee implications. Original reports stay unchanged.

**NEXT_C0_TASK_PREPARED_NOT_STARTED.** [Prepared assignment](apex_workbench_v0_3_d/NEXT_C0_TASK.md)
targets only original retained synthetic `original155.json` (known SHA256 2bd7d238…); its injected
planner reports `test_success`, while recorded deadlines miss and fallback occurs. This is software
availability evidence, not an IPOPT or physical failure. Initial read-only inspection confirms the
prior hash, native coverage and lack of an embedded schema/source envelope; it is task preparation,
not a completed contract audit. Next gate is a separately assigned producer/archive contract audit
and independent contract review before explicitly assigned read-only adapter WORK. No next-task
implementation, numerical test, exporter invocation, simulation or campaign ran here.

RBT-S/N/V and numerical budgets, future G/P controller execution, new scientific experiments and
frozen/CT/Safety/hardware work remain separately gated. Stop after this acceptance/preparation
documentation commit/push; no automatic progression. ADR-180 and roadmap record the same boundary.

---

# Current handoff — V0.3-D formal functional Verification

**V0.3_D_VERIFIED_PENDING_USER_ACCEPTANCE_AND_RBT_DECISIONS.** 30 October 2026.
PASS within the contracted software scope, with an embedded-browser delivery limitation.
Exact verified implementation `c5f3db6852af8f8ffccf4e5e9e6f11d01fa861b4`; tested clean review
checkout `49f7eb98fcec6fac5869371f70dc2e7d2daf7dff`, branch `codex/apex-workbench-v0-3-d`.
Containing delivery is documentation only; all 428 non-documentation behavioral identities match.

[Formal report](reviews/apex_workbench_v0_3_d/VERIFICATION.md),
[machine evidence](reviews/apex_workbench_v0_3_d/verification_record.json).
One full `tests/` + `tools/apex_workbench/tests/` invocation: **1,089 passed, 17 separately gated
G2 skips, zero failures/errors**, exit 0, 747.90 s. Split: 777 repository + 312 Workbench passes;
no WORK/reviewer counts aggregated. Approved Mac/Accelerate SINGLE, unchanged original deadlines.
Fresh read-only audits confirm P native clocks/events/diagnostics/nine sectors and historical
294 scientific/11 exporter hashes. Production qualification retains 17 original references/four
conditional pairs; four disposable integrity/source/environment faults reject. No campaign rerun.

Actual report generation and local Plotly reopening pass with exact native sector/event/source
identities and no external script/style dependency. One embedded-browser download returned the
click in 0.298 s but no new file was observed within 10 s; **automatic delivery NOT CONFIRMED**,
not counted as a successful download. Native Codex app inspection was tool-restricted. Historical
1,558.497 s tool delay remains unresolved; no app-latency attribution or performance guarantee.

Unchanged launcher startup/reuse/ownership/refusals pass. Targeted supervisor SIGINT exits 0;
actual terminal Ctrl-C terminates the foreground shell by SIGINT(2), frees port in 0.513 s and
leaves no owned survivor. Prior tool exit 1 stays retained without a proven unique cause. Both
owned loopback servers stopped and execution lease is available. All 56 scientific files match
accepted V0.2 Git; all 345 Q, 25 GP, 4 oval and 42 prior WORK/review evidence files hash-preserved.
All 49,675 historical result size/mtime observations and 1,713 links unchanged (metadata audit,
not a full historical-content rehash).

Recommend user acceptance of this exact source within the single-P inspection scope, retaining
the embedded-browser download limit. Successful P has no failure/fallback episode; C0 integration
needs a separate contract. G/C70 unsupported. RBT-S/N/V and numerical budgets remain Primary
scientific decisions. No RBT/C0/NMPC adapter, CT/Safety/hardware or later-stage progression.

---

# Current handoff — V0.3-D Engineering Review complete

**V0.3_D_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION_AND_EXPERIMENT_APPROVAL.**
30 October 2026. Independent **PASS** at exact source
`c5f3db6852af8f8ffccf4e5e9e6f11d01fa861b4`, branch `codex/apex-workbench-v0-3-d`.
Final delivery is documentation only. Primary C acceptance `7da7100` remains preserved.

One source-bound P/VIS-1R controlled_A read-only inspector, native sectors/events/diagnostics,
source-linked offline HTML and existing oval-form shortcut are delivered after independent
contract PASS. Historical worker/export8dbd1c5 is distinct from current source. No new racing,
RBT or qualification campaign; no full formal Verification. All56 scientific files,345 original
qualification files,25 GP files and4 old oval files remain content-hash identical.

[WORK](apex_workbench_v0_3_d/WORK.md), [machine record](apex_workbench_v0_3_d/work_record.json),
[independent review](reviews/apex_workbench_v0_3_d/iteration_1/REVIEW.md),
[contract](apex_workbench_v0_3_d/ARCHIVE_CONTRACT.md),
[unimplemented RBT-0.1](apex_workbench_v0_3_d/ROLLING_RESPONSE_PROPOSAL.md).
Implementer invocations:59 supplementary prior compatibility passes (earlier gp_panels presentation
hash during that run) and20 final exact-source new passes, separate counts;
initial13-pass/1-fail catalog-order regression retained and corrected without test changes.
Reviewer fresh20 new, seven prior UI and corrected two adversarial probes pass, separately reported;
initial9-pass/2-reviewer-assertion-error invocation retained. Production consumer retains17 original
references/four conditional pairs. No material implementation finding remains within reviewed scope.

Actual unchanged launcher startup from unrelated cwd, browser inspection/export and owned shutdown
checked;8501 freed. Control-C terminal exit1 remains unexplained. Download-tool1558.497s return is
retained as an unresolved interaction/harness observation, not an app latency measurement or guarantee.
Broader M4 failure inspection remains incomplete: this successful P case has no failure/fallback
record; G/C70 unsupported. Legacy oval lacks a source-bound retained artifact contract and is not
promoted to verified evidence. RBT-S/N/V numerical/validity/composition decisions and future G/P
execution profiles remain separately gated. Recommend exact-source formal functional Verification
and Primary scientific review of the proposal, with no automatic execution or later-stage work.

---

# Current handoff — Primary APEX formal V0.3-C acceptance

**V0.3_C_ACCEPTED_WITHIN_VERIFIED_SCOPE.** Primary recorded the user-requested acceptance on 30 October 2026 after checking the exact reviewed implementation `34f98a4894e457900d2fae3b2fd09ead4f5ba5a0`, independent PASS and single formal Verification (1,069 passed; 17 G2 gated skips; no failures/errors). See [formal acceptance](reviews/apex_workbench_v0_3_c/PRIMARY_ACCEPTANCE.md) and the preserved [Verification record](reviews/apex_workbench_v0_3_c/RESPONSIVENESS.md).

Scope: local engineering workspace over accepted finite synthetic Workbench experiments and existing recorded evidence; read-only native replay and bounded pairwise comparison, with current scientific and resource limitations. Historical failures remain retained; no real-time/physical validity, NMPC execution adapter, generic telemetry importer or hardware command path is accepted.

**S1/S2/S3 racing scenario decisions remain pending and independently gated.** V0.3-D may proceed via a scoped M4 engineering task (specific C0/asynchronous archive inspection and useful source-linked exports). Review new archive profile/timebase/provenance semantics before implementation; no new racing simulation, scientific qualification or frozen-source change is implied. Preserve the prior Verification handoff below as historical evidence.

---

# Current handoff — V0.3-C corrected responsiveness and formal Verification

**V0.3_C_VERIFIED_PENDING_USER_ACCEPTANCE_AND_SCENARIO_DECISION.** 30 October 2026. **PASS.**
Verified exact source `34f98a4894e457900d2fae3b2fd09ead4f5ba5a0`; clean tested documentation-only descendant
`d603575d5c399d261c458288f5efef8079353ccb`, branch `codex/apex-workbench-v0-3-c`.
Containing delivery changes documentation only. User acceptance and Primary scenario decisions remain pending.

[Combined correction/Verification report](reviews/apex_workbench_v0_3_c/RESPONSIVENESS.md),
[machine record](reviews/apex_workbench_v0_3_c/responsiveness_record.json),
[independent PASS](reviews/apex_workbench_v0_3_c/responsiveness/iteration_1/REVIEW.md).
N1 is closed for the bounded reference gate. Native frames are reused only within the current
presentation operation; callback seek avoids a duplicate rerun and secondary Compare details load
on demand. No persistent scientific cache, reader change or reduced integrity check. Original 45/60 s
test defaults/assertions remain unchanged. Original failures and89.886 s unknown-cause observation
stay preserved. Same profiler before/final Q cold 2.943/2.427 s, Q warm 2.878/2.349 s, three-run seek 9.903/4.869 s;
independent cold/warm 1.215/1.167 s and four-run seek 3.822 s. These are bounded observations, not guarantees.

One fresh full suite: **1,069 passed, 17 separately gated G2 skips, zero failures/errors**, exit0,
735.12 s. Split: 777 repository + 292 Workbench; counts include no earlier WORK/reviewer passes. No full
retry, threshold/deadline adjustment or unreviewed code change. Native Accelerate API SINGLE and
reference package versions confirmed; G2 variables absent. All compatibility, native replay/sample,
comparison, corruption/metadata, lifecycle/cancellation/locks and source preservation tests pass.

Actual production consumer revalidates 17 original references/four accepted pairs; six four-run edges
stay 3 qualified BASE / 3 illustrative treatment. Four disposable checksum/missing/source/environment
faults reject. Actual .125 samples and storedXY remain correct. No qualification trajectory rerun.
Formal launcher default 8501 startup/reuse/owned shutdown/error paths and legacy compatibility pass.
Actual automatic browser replay 19/.095 → 28/.140, then paused/stable 17.071 s; no execution commands.
All 425 reviewed behavioral hashes, 56 accepted scientific Git blobs, 345 Q-file hashes, 98 original
review evidence hashes and unchanged scenario documents pass. Old 44,303 result stats / 1,382 symlinks
unchanged; no owned worker/server remains, execution lease released, 8501 free. Raw evidence under
`results/apex_workbench_v03c_n1_20261030/` and independent review root.

Recommend user acceptance within verified local engineering/accepted finite synthetic scope. No
material responsiveness or blocking functional finding remains in this bounded Verification. Mac/
soft-containment/render-dependent replay limits remain; no physical or hard real-time claim. B final
acceptance has not been inferred. The unchanged S1/S2/S3 scientific choices require Primary decision;
no new geometry/scenario/profile/adapter, frozen campaign, CT, telemetry or hardware progression.

**Stop: V0.3_C_VERIFIED_PENDING_USER_ACCEPTANCE_AND_SCENARIO_DECISION.**

---

# Current handoff — V0.3-C Engineering Review complete

**V0.3_C_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION_AND_SCENARIO_APPROVAL.**
Finalized 30 October 2026, branch `codex/apex-workbench-v0-3-c`. Independent **PASS WITH CONDITIONS**
at exact implementation `8cff10bca8475f0992221d2cebf8862414210056`; base B Verification delivery
`ccd19549a9b3e25d1a5bd2c037a27090eda8dccf`. This delivery changes documentation only after review.
B final user acceptance remains pending; this task does not record it or approve new scenarios.

Compact primary actions/status, native-time cursor, read-only play/pause/seek/step, stored XY,
central descriptions for the three actual adapters/five lab cases, and pairwise two-to-four-run
comparison are implemented. Exact timestamps, source/sample identities, units and partial/terminal
meanings remain explicit. No interpolation, inferred hold, new XY, dynamics or group qualification.
Configuration/provenance/raw data/notes stay accessible on demand; archives stay read-only.

[WORK](apex_workbench_v0_3_c/WORK.md), [machine record](apex_workbench_v0_3_c/work_record.json),
[final independent review](reviews/apex_workbench_v0_3_c/iteration_2/REVIEW.md),
[review machine record](reviews/apex_workbench_v0_3_c/iteration_2/review_record.json).
Initial `c57603e` FAIL and its six B/C metadata fault reproductions are preserved verbatim in
[iteration 1](reviews/apex_workbench_v0_3_c/iteration_1/REVIEW.md). One substantive correction
validates additive presentation metadata and contains malformed-data exceptions while preserving
raw/provenance/export access and literal bytes. R1 is independently closed; no blocker remains.

Separate results, never aggregated: initial focused Workbench directory 276 passes; final implementer
correction selection 47 passes; final independent metadata/Q probe 26 passes; independent affected
47-test invocation **45 passes / 2 AppTest deadline failures**. The same two original assertion bodies
pass in one supplemental bounded probe (120 s/render, 420 s overall cap, not hit). This does not turn
the failed invocation into 47 passes or demonstrate compliance with its 45/60 s deadlines.

**N1 remains material and nonblocking for Engineering Review:** one Q-selection AppTest render took
89.886 s. Cause unresolved. Separately authorized formal Verification must retain/reconcile this
evidence, declare a bounded UI harness/deadline policy and assess the long render. No responsiveness
or real-time guarantee, new acceptance threshold or installed harness policy follows from review.

All 56 scientific dependencies, original app.py/plots.py, workers/readers and launcher remain unchanged.
Original qualification: 17 retained references, four accepted conditional pairs, all 345 files unchanged.
Independent preservation also checks tracked bytes, historical result size/mtime, symlink targets and
initial failed evidence. Actual launcher/browser startup, reuse, owned shutdown and native replay
observations remain recorded in WORK; no user server was stopped. Environment versions rechecked
unchanged on 30 October. No full formal suite or 17-trajectory/new racing campaign ran in this task.

[Racing proposals](apex_workbench_v0_3_c/RACING_SCENARIO_PROPOSALS.md) cover five families with three
priorities; [S1/S2/S3](apex_workbench_v0_3_c/SCIENTIFIC_DECISIONS.md) require Primary scientific review.
Historical conservative G and accepted Performance P remain distinct. No new scenario is executable.
Roadmap and ADR-177 record the bounded delivery. Evidence is under
`results/apex_workbench_v03c_work_20261029/` and `results/apex_workbench_v03c_review_20261029/`.

Next gates require separate authorization: formal Verification (including N1 disposition) and Primary
scenario contract approval before implementation/execution. Do not start new racing runs, CT/Safety/
hardware work, generic archive profiles or the next major stage automatically.

**Stop: V0.3_C_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION_AND_SCENARIO_APPROVAL.**

---

# Current handoff — V0.3-B formal functional Verification

**V0.3_B_VERIFIED_PENDING_USER_ACCEPTANCE.** Recorded 29 October 2026. **PASS.**
Verified exact implementation `ca3ef9605df3472001302dbf70c0e2815c020d1c`; clean tested
review-delivery descendant `95e068d759bebe5fa8116de38c6705e775c1d253`, branch
`codex/apex-workbench-v0-3-b`. All 435 non-documentation files, including source/tests/launcher,
match the reviewed revision. Containing delivery changes only Verification/handoff docs; exact SHA/URL
supplied after push. User acceptance remains pending; no later MVP stage is authorized here.

[Formal Verification report](reviews/apex_workbench_v0_3_b/VERIFICATION.md),
[machine record](reviews/apex_workbench_v0_3_b/verification_record.json).
One fresh combined `tests/` + `tools/apex_workbench/tests/` invocation: **1,040 passed, 17 skipped,
zero failures/errors**, exit 0, 681.59 s. Split: 777 repository + 263 Workbench passes. All 17 skips are
separately gated G2; no gate variables enabled. Four supplemental late-epoch/Q-anchor/archive-key
probes pass; a separate actual Plotly state/control/diagnostic payload+SI-axis probe passes. These
are distinct invocations, with no inherited or aggregated main-suite count. No harness failure/retry.

Home/Run/Inspect/Compare, nominal owned execution/reopening, original 17 archive discovery, aliases,
conflicting source keys, actual telemetry/references/diagnostics, candidate/qualified labels,
quarantine, read-only archives, append-only notes, lifecycle/SIGKILL/cancellation and evidence semantics
pass. Original V0.1 CLI/function/owned-worker parity and V0.2 independent canonical-runner parity pass.
Actual launcher default 8501 startup from different cwd, correct primary workspace, loopback HTTP/browser
opening, reuse, owned shutdown, unrelated/legacy-server conflict and disposable missing-env errors pass.
Legacy app remains byte-identical and serves separately. No user-owned process was stopped.

Actual production qualification consumer revalidates 17 original references and all four accepted
BASE/treatment pairs: candidates without Q, qualified synthetic only with exact applicable Q.
Four copied checksum/missing/source/environment faults reject. All 56 accepted scientific files match
V0.2 `4897686e79c13757d5ef5b4373b44d4cab99b5bf`; canonical source/configs/dependencies unchanged.
All 345 qualification files retain full before/after hashes; Q checksum is unchanged (full SHA-256 in the machine record).
All 973 preexisting tracked files stayed unchanged during execution, 34,287 old result files retain
size/mtime, 856 symlink targets unchanged. Lease released; no workers/servers remain; port 8501 free.
Evidence: `results/apex_workbench_v03b_verification_20261029/` (fresh logs/JUnit/scripts/hash manifests).
No 17-trajectory campaign, frozen research campaign, parameter/criteria/inventory change or hardware work.

No blocking finding. Nonblocking N1: Streamlit logs an inspect_channels default/session-state warning
on source switching; true displayed values/units and no application errors/exceptions are confirmed.
Source preserved, warning retained in channels.log. Mac/accepted numerical environment only; soft
worker containment, raw-time/two-run views, approved archives and view-only archive notes remain.
No physical validation, real-time certification or unsupported controller capability follows.

Recommend user acceptance within the reviewed engineering/finite synthetic scope. No unresolved
scientific decision remains. Multi-run, replay, CT studies, hardware telemetry and the next MVP stage
require separate authorization.

**Stop: V0.3_B_VERIFIED_PENDING_USER_ACCEPTANCE.**

---

# Current handoff — V0.3-B Engineering Workspace and independent review

**V0.3_B_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION.** Recorded 29 October 2026. **PASS.**
Exact reviewed source: `ca3ef9605df3472001302dbf70c0e2815c020d1c`.
Branch `codex/apex-workbench-v0-3-b`, from design `03055a183be0f5d3691714103588d5b263748128`.
Containing delivery changes only documentation; exact SHA/URL supplied after push.

Primary one-click launcher opens Home / Run / Inspect / Compare around the accepted engine.
Actual archived qualification sources are discovered in place read-only; copied executions dedup,
conflicting archive paths retain distinct stable keys. Configuration/effective parameters, actual
telemetry/references/diagnostics, summaries, raw coverage, source/environment, logs and verified export
are accessible. Notes are optional and append-only for owned runs. Comparisons bind classification
and display to evidence/qualification anchors and withhold stale labels/plots. Legacy app.py is intact.
See [WORK](apex_workbench_v0_3_b/WORK.md), [machine record](apex_workbench_v0_3_b/work_record.json),
[final independent review](reviews/apex_workbench_v0_3_b/iteration_3/REVIEW.md) and ADR-176.

Focused implementation evidence: initial directory **254 passed**, followed by final corrected new-view
file **24 passed**. These are separate invocations, not added counts. The prior239 backend/legacy
cases retain unchanged dependencies; affected new presentation is retested. Original V0.1 entry-point/
owned-worker parity, V0.2 canonical-runner parity, lifecycle/cancellation/integrity passed. Actual
launcher start/reuse/owned shutdown, port/missing-env errors and legacy-server refusal passed.

Separate-context final review on ca3ef960: **20 passed, zero failures/errors/skips**, all findings
closed. Two prior failed reviews are retained verbatim (889c808 and f6a8660), with their raw failures
and reviewer harness errors. Two authorized bounded correction iterations fixed stale comparison
epochs, untrusted identity bridges, archive-path key collisions and cyclic metadata handling.

All56 accepted source hashes match V0.2 `4897686e79c13757d5ef5b4373b44d4cab99b5bf`. Canonical
models/controllers/integrators/configs/dependencies/criteria/profiles and legacy UI/readers/workers are
unchanged. Production Q audit/final reviewer validates actual17 references and four accepted pairs;
Q checksum unchanged. Historical30,389 result files retain size/mtime; reviewer confirms full actual-Q
before/after hashes equal. No campaign rerun. Logs/scripts/JUnit: `results/apex_workbench_v03b_work_20261029/`.

Limits: two-run/raw native time only; approved local archives, view-only archive notes, manual owned
refresh; no replay, new metric/controller/physical telemetry/Safety authority or research/hardware work.
macOS/accepted numerical environment only. Complete formal suite is deferred. A separate user-owned
launcher appeared during independent smoke; it was preserved, and that smoke's partial coverage is
explicitly distinct from the complete implementation launcher evidence.

Next gate: separately authorized exact-revision formal functional Verification. The subsequent roadmap
extension is pairwise multi-run/common-time inspection after applicable gates, with no automatic start.
No unresolved scientific decision or blocking engineering finding remains. No final user acceptance.

**Stop: V0.3_B_ENGINEERING_REVIEW_COMPLETE_PENDING_VERIFICATION.**

---

# Current handoff — V0.3-A engineering MVP design

**V0.3_ENGINEERING_MVP_DESIGN_COMPLETE_PENDING_REVIEW.** Recorded 29 October 2026.
Primary explicitly accepts V0.2's verified finite synthetic scope and directs an engineering-first
Workbench; learning remains secondary. Accepted scientific source `4897686e79c13757d5ef5b4373b44d4cab99b5bf`,
final Verification delivery/design parent `0f74afb9121ee6834509e82f17153b539a59b828` remain unchanged.
Design branch `codex/apex-workbench-v0-3-a-design`; containing documentation commit SHA/URL supplied
after push. Older pending-acceptance text below remains historical, not the current Primary decision.

Six compact documents: [capability/source audit](apex_workbench_v0_3_a/ENGINEERING_CAPABILITY_AUDIT.md),
[MVP scope/gaps](apex_workbench_v0_3_a/MVP_SCOPE_AND_GAPS.md),
[control-analysis backlog](apex_workbench_v0_3_a/CONTROL_ANALYSIS_BACKLOG.md),
[two-phase roadmap](apex_workbench_v0_3_a/MVP_ROADMAP.md),
[five acceptance scenarios](apex_workbench_v0_3_a/ACCEPTANCE_SCENARIOS.md),
[decisions and concrete next task](apex_workbench_v0_3_a/DECISIONS_AND_NEXT_TASK.md). Proposed ADR-175.

Audit includes actual UI/backend, canonical plant/tire/LQR/NMPC/TVLQR/async/fixed-handoff interfaces,
retained exports and current clean CT/Safety/detached FC1 worktrees plus Efficiency branch evidence.
Local research heads matched direct remote reads. No research branch was merged or executed.
Exact source/status/evidence distinctions are in the audit ledger: frozen Performance acceptance is
not silently transferred to current optional G1 instrumentation; CT L2B/S1-A remain unverified;
F clock allowance and physical Perception/Embedded producer contracts remain unresolved.

Key gaps: engineering discovery/catalog, accepted Q runs outside the UI's fixed history root,
two-run-only comparison, no synchronized inspection/replay/import, limited archive/figure workflows,
and stale qualification/product-stage copy. Important constraint: app.py/plots.py are among the
56 qualification dependencies; simple edits invalidate current-source applicability.

**Recommended next WORK:** M1 Engineering Workspace & Run Inspection, using a thin additive primary
presentation/catalog and the existing launcher/backend. Preserve all 56 files, capture new UI source
in full provenance, expose Q source runs read-only, show actual existing metrics/references/limits,
keep notes optional, and make two-run comparison primary. No new controller, metric mathematics,
telemetry/Safety authority, model or source-inventory relaxation. New presentation requires its own
focused checks, independent Engineering Review and applicable exact-revision Verification.

Phase I then adds pairwise multi-run/common-time inspection, known-software recorded replay and one
explicit legacy failure/archive profile plus useful exports. Phase II retains deeper C/F-gated analysis,
reviewed controller adapters and future read-only physical monitoring. Scientific decision examples
are separate future triggers; no new scientific assumption blocks the recommended M1 scope.

**Static checks only:** 56 accepted source hashes and prior Verification evidence hashes matched;
source/interface/assets, links, scope and preservation inspected. The earlier 1,016-pass/17-skip
result is inherited, not rerun. Static evidence under `results/apex_workbench_v03a_audit_20261029/`.
No project module import, application/launcher run, scientific test/collection, simulation, benchmark,
campaign, hardware work or implementation occurred. Canonical sources, accepted evidence, frozen
profiles and research checkouts remain preserved. No automatic M1 implementation is authorized.

**Stop: V0.3_ENGINEERING_MVP_DESIGN_COMPLETE_PENDING_REVIEW.**

---

# Current handoff — V0.2-E formal functional Verification

**V0.2_VERIFIED_PENDING_USER_ACCEPTANCE.** Recorded 29 October 2026. **PASS.**
Verified exact source `4897686e79c13757d5ef5b4373b44d4cab99b5bf`; tested clean documentation-only
descendant / accepted qualification report `cd4da167166af63d758f715ede166a0e6a73b76a`.
Branch `codex/apex-workbench-v0-2-c`. Contract `0cc7e4f626311aec05977bd3beda40c346fa4214` unchanged.
The containing documentation commit leaves implementation/test identities intact; its exact SHA/URL
is supplied after push. Primary explicitly accepted the finite V0.2-D qualification in this task.

[Formal Verification report](reviews/apex_workbench_v0_2_e/VERIFICATION.md),
[machine evidence record](reviews/apex_workbench_v0_2_e/verification_record.json).

One fresh combined invocation of `tests/` and `tools/apex_workbench/tests/`: **1,016 passed,
17 skipped, 0 failures/errors**, exit 0, 673.24 s. Split: 777 repository passes and 239 Workbench
passes. All 17 skips are the separately gated G2 protocol; no gate variables were enabled. The
run completed at 100%; no inherited or combined-across-runs count is used. V0.1 original-entry-point
and owned-worker parity for both accepted modes, V0.2 independent canonical-runner parity, lifecycle,
SIGKILL lease recovery, cancellation, integrity, controlled comparison and invalidation tests pass.

The actual accepted qualification was consumed read-only, not rerun: all 17 source manifests and
artifacts remain valid; all five cases retain numerical qualification. All four real pairs remain
controlled candidates without the record and become qualified synthetic comparisons when it is
selected. Four disposable checksum/missing-artifact/source/environment fault probes reject. Original
evidence stayed unchanged. The launcher passed actual default-port startup from an unrelated cwd,
server reuse, HTTP/browser-opener availability, owned shutdown and bounded error-branch checks.

Raw evidence: `results/apex_workbench_v02e_verification_20261029/`, including exact commands,
suite log/JUnit, environment/source/test hashes, qualification audit, launcher logs and preservation.
Only authorized report/handoff documentation is delivered; generated files remain ignored.
All 56 reviewed source hashes match. All 953 preexisting tracked files were byte-identical after
functional checks; all 28,139 historical result files retain size/mtime and remain present. No
canonical, configuration, dependency, threshold, frozen-profile or historical evidence change.
This is not a complete historical content rehash/backup claim. All verified workers/owned server
terminated, execution lease released and port 8501 available.

**No unresolved blocking finding. Recommend final user acceptance within the accepted finite
synthetic scope.** Native Accelerate SINGLE is API-verified; exact active native thread counts are
not observed. Resource guards remain sampled/soft. Launcher executable/server/opener behavior was
observed; no human visual/Finder acceptance is claimed. Synthetic/linear/ideal-steering and sampled
interpretation limits persist; no physical, hardware, continuous-time safety, actuator-feasibility,
hard-real-time or unsupported-controller conclusion follows. No qualification or frozen research
campaign was repeated. User acceptance and V0.3 remain separately controlled decisions.

**Stop: V0.2_VERIFIED_PENDING_USER_ACCEPTANCE.**

---

# Current handoff — V0.2-D one-shot numerical qualification

**V0.2_QUALIFICATION_COMPLETE_PENDING_SCIENTIFIC_REVIEW.** Recorded 29 October 2026.
Exactly one authorized campaign completed: **17/17 distinct executions, 3,700 plant intervals,
8.5 simulated seconds, exit 0**, no retries or supplementary trajectories. Reviewed source:
`4897686e79c13757d5ef5b4373b44d4cab99b5bf`; clean execution checkout/review delivery:
`6c6c169e483072c48866335aeb82439e24139920`, branch `codex/apex-workbench-v0-2-c`.
The containing report commit changes documentation only; its exact SHA/URL is supplied after push.

[Scientific qualification report and tables](apex_workbench_v0_2_d/QUALIFICATION.md),
[machine report/evidence bindings](apex_workbench_v0_2_d/execution_record.json).

All five finite cases pass all componentwise convergence/contraction checks on the accepted three
grids and remain inside the accepted sampled window. All four BASE/treatment pairs satisfy the
0.0001 rad/s yaw-separation requirement; observed peaks [rad/s]: Iz 0.008904428222327412,
steering 0.03336394365255693, Cf 0.010852414470119351, Cr 0.006275476007459452.
The inertia signal is transient despite nearly equal terminal yaw rates. No pair was inconclusive.
Both the fresh BASE repeat and independent canonical reference have byte-identical state/control/
diagnostic CSVs. The published record and all referenced artifacts were revalidated; the production
comparison reader classifies all four as qualified synthetic comparisons. Original run summaries
remain immutable and distinct from the later qualification assessment.

Exact raw evidence: `results/apex_workbench_qualifications/v0_2_reviewed_20261029/`;
published `qualification/qualification.json` and `qualification/commit.json` under that directory.
Preflight, sole command/stdout/stderr/exit, consumption and preservation records:
`results/apex_workbench_v02d_reporting_20261029/`. The machine report records all 17 execution
identities and manifest hashes. Generated measurement/qualification files remain ignored, outside Git.

All 56 reviewed source hashes and accepted contracts match. No implementation, canonical equation,
parameter, threshold, filter, frozen profile or historical evidence changed. All 951 preexisting
tracked files were byte-identical immediately after execution; all 27,782 historical result files
retain size/mtime and remain present. This is not a historical content-rehash/backup claim.
Preflight sandbox/process-inspection and Accelerate enumeration reporting issues are retained;
neither launched a campaign nor changed dependencies or safeguards. Native API reported SINGLE;
empty threadpool enumeration does not measure exact active BLAS threads. All owners terminated and
the execution lease is released. No regression/model reruns or formal Verification were performed.

**Stop for Primary scientific review.** This is finite synthetic numerical/comparison qualification
with sampled interpretation, not physical validation, continuous-time safety, actuator feasibility,
hard-real-time performance or controller capability. No further execution, formal Verification or
V0.3 is authorized by completion of this one-shot task.

---

# Current handoff — V0.2-C qualification preparation delivery

**V0.2_QUALIFICATION_READY_PENDING_EXECUTION_AUTHORIZATION.** Recorded 29 October 2026.
Independent software Engineering Review: **PASS** on exact source
`4897686e79c13757d5ef5b4373b44d4cab99b5bf`, branch `codex/apex-workbench-v0-2-c`.
Unchanged accepted contract: `0cc7e4f626311aec05977bd3beda40c346fa4214`.
The containing documentation delivery leaves all reviewed source hashes unchanged; its exact SHA/URL
is supplied after push. This is not human approval, numerical qualification or formal Verification.

[C1–C3 closure, implementation and limits](apex_workbench_v0_2_c/WORK.md),
[machine evidence record](apex_workbench_v0_2_c/work_record.json),
[final independent review](reviews/apex_workbench_v0_2_c/iteration_2/REVIEW.md),
[unexecuted exact campaign command](apex_workbench_v0_2_c/EXECUTION_PROPOSAL.md).

C1–C3 pass: complete versioned source identity; applied-input/native-track alias consistency;
independent integration coverage/process outcome/evidence/comparison semantics. Qualification-only
refinements, integer ticks, pure accepted-criteria evaluation, manifest-bound publication/applicability
and the fixed serialized 17-slot coordinator are prepared. No case, criterion or canonical equation
changed. Scientific qualification evidence cannot be created from software-test/interactive fixtures.

The first independent review failed Q1 on candidate `a6917a00c2ac48e69d3a28ca4e7c9fbf6d964052`:
17 paths could contain a copied execution. The bounded correction rejects duplicate captured run IDs,
verified worker PID/birth identities and manifests before calculations. The original failed review,
probe and raw evidence are preserved. One substantive correction and two exact-SHA reviews were used.
The separate reviewer ran 99 reader/calculation checks on the first candidate, then 40 affected tests
and five admission probes on the corrected source, with no new reviewer workers or qualification data.

WORK results remain separate: 224 initial Workbench passes; 149 affected passes; then 148 passes/one
inconsistent mathematical fixture, followed by its one passing correction; final Q1 checks: 40 passed.
The fixture correction changed no criterion. Reviewer harness-only setup errors are retained separately.
Raw logs/artifacts: `results/apex_workbench_v02c_work_20261029/`. No merged clean-total claim is made.
V0.1 original-entry-point parity and lifecycle/integrity passes remain scoped WORK evidence.

All 56 required source paths match reviewed Git blobs. Canonical source/scripts/configs/core tests,
accepted A2 contracts, dependencies, launcher and old review evidence remain unchanged. All 23,278
preexisting result files retain size/mtime; no historical content-rehash/backup claim follows.
No real qualification record, all-case/grid campaign, full Verification, new physics/controller or
hardware work ran. Real positive publication/applicability, numerical convergence, repeatability and
yaw separation remain for the separately authorized campaign. Physical validity is not established.

**Stop before scientific execution.** Next gate: separate authorization of the documented fixed
17-trajectory numerical qualification command against the exact reviewed source. Retain negative,
partial and inconclusive evidence; no tuning, automatic retry or extra sweeps. Formal Verification
requires its own authorization.

---

# Current handoff — V0.2-B independent Engineering Review

Recorded 29 October 2026.
**ENGINEERING_REVIEW_COMPLETE_PENDING_DECISION — PASS WITH CONDITIONS.** Reviewed exact implementation
`895ecddf55754e94d5dbf53d5aca01f91f013a05` on `codex/apex-workbench-v0-2-b`.
Review docs branch: `codex/apex-workbench-v0-2-b-review`. Containing documentation commit is the
review delivery; exact SHA/URL is reported after push. No implementation corrections were made.
[Revision-specific review/conditions](reviews/apex_workbench_v0_2_b/REVIEW.md),
[reproduction and limitations](reviews/apex_workbench_v0_2_b/REPRODUCTION.md),
[review evidence record](reviews/apex_workbench_v0_2_b/review_record.json).

Fresh separate reviewer context inspected scientific/source/data contracts and metadata probes
without numerical imports. Root independently reproduced **127 lab+V0.1 Workbench passes**, exit0,
and a new literal canonical reference: state/control/diagnostic bytes and all 101 XY samples agree.
Fifteen general metadata probes passed; root confirmed the independent context's hardening findings.
WORK's mixed 301-case coverage and initial failures were inspected as historical evidence, not counted
as fresh review results. Full local evidence: `results/apex_workbench_v02b_review_20261028/`.

No blocking nominal model/case/timing defect found. C1 conditional: copied/rebound records can omit
SimulationRunner source identity and remain candidates; require complete versioned dependency inventory
before qualification. Genuine records contain the hash. C2 nonblocking: duplicate diagnostic a_cmd
can disagree with applied inputs after copied summaries/anchors are rebound. C3 nonblocking: reader
rejects a modeled cancelled process with retained full integration horizon; no live race was tested.
Ordinary unchanged-anchor corruption is rejected. These are explicit producer/schema or failure-display
conditions, not evidence of false genuine output or a checksum/authentication bypass.

All accepted cases/components/guards/criteria and V0.1 paths remain intact. Numerical/physical
qualification is unavailable. Nominal-only execution and deferred refinement admission/qualification
records require a separately authorized preparation stage before the 17-trajectory campaign.
No refinement trajectories, sweeps, formal Verification, scientific changes or hardware work ran.
Tracked implementation and historical scientific evidence remain unchanged. Finder `.DS_Store` changes
since the older WORK baseline were inspected separately and left untouched; they are filesystem-view
metadata, not numerical evidence. No content-rehash/backup or physical-validity claim follows.

**Stop for the user's/Engineering Orchestrator's decision.** Proposed corrections and qualification
preparation need a narrowly scoped WORK authorization; this review does not implement or launch them.

---

# Current handoff — Workbench V0.2-B Vehicle Dynamics Laboratory

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 28 October 2026. Accepted scientific contract/base:
`0cc7e4f626311aec05977bd3beda40c346fa4214`. Branch `codex/apex-workbench-v0-2-b`.
Containing implementation commit is the delivery revision; exact SHA/URL is reported after push.
[Review-ready implementation/evidence](apex_workbench_v0_2_b/WORK.md),
[machine record](apex_workbench_v0_2_b/work_record.json),
[current launch/use instructions](../tools/apex_workbench/README.md). ADR-173 records the boundary.

Implemented five finite BASE/IZ_HIGH/STEER_HIGH/CF_HIGH/CR_HIGH cases, strict versioned snapshots,
immutable canonical plant/composition, common seed and integer-tick prescribed step through existing
SimulationRunner. Genuine retained state/control/diagnostic/XY plots and full effective provenance
are available. Four BASE/treatment pairs become controlled candidates only. Configuration, execution,
evidence, numerics, sampled model window, excitation and comparison stay distinct; no physical or
qualified-synthetic claim. Ownership/resource/native/atomic-publication/integrity safeguards remain.
Original V0.1 entry points/defaults/scientific outputs and legacy classifications are preserved.

Fresh focused software results: initial lab 44 passed/2 failed; combined 297 passed/1 failed; final
affected **50 passed/zero failures or errors**, covering all 49 final lab tests plus the failed legacy
UI regression. Distinct applicable coverage: 49 lab+78 existing Workbench+174 canonical=301 checks
across retained invocations, not one 301-pass run. Earlier failures were corrected and retained:
CSV plot float precision, a test selector, and legacy comparison chart count. Remaining passes apply
to unchanged behavior; final changes reran affected lab/UI checks. Ruff/format/whitespace and static
preservation/document checks pass. Full logs: `results/apex_workbench_v02b_work_20261028/`.

Independent nominal canonical-runner byte parity passes for every state/control/diagnostic row;
canonical XY samples match. All five configurations/components and immediate analytical oracles
pass; refinement scheduling was unit-checked without physics. Nominal BASE/STEER software smokes
include real owned workers and actual form submission; other treatments have no new full-trajectory
qualification claim. Fake/missing qualification/evidence is rejected. No 17-trajectory campaign or
full-suite Verification was run; previous V0.1 acceptance counts are not used as fresh results.

All canonical source/original scripts/core tests/configuration/dependencies/launcher, accepted
contract files and old reports are unchanged. Before snapshot: 910 tracked files; 19,100 of 19,101
preexisting result files retain size/mtime. Only `results/.DS_Store` filesystem-view metadata changed
and is left as observed; scientific result files are unchanged. Detailed hashes/limits are in the
machine record. No unresolved
scientific question was found. Nominal admission only; refinement execution/qualification records
remain a separately authorized stage, using the unchanged provisional criteria.

**Stop for independent Engineering Review.** No self-approval, automatic qualification/Verification,
new parameter values, NMPC/async/control-performance, hardware or reopened frozen research work.

---

# Current handoff — Workbench V0.2-A2 parameter/timing/validity contract

**V0.2_PARAMETER_CONTRACT_PENDING_SCIENTIFIC_ACCEPTANCE.** Recorded 28 October 2026.
Inspected design/source pin: `d975a1141ae94d836b31d0ed8457870fbe9c98b6`.
Branch: `codex/apex-workbench-v0-2-a-design`. The containing documentation commit is the delivery
revision; exact SHA/URL is supplied after normal push. D1–D5 are approved by the user; numerical
cases, timing thresholds and interpretation filters are proposals for Primary APEX acceptance.

[Five proposed cases/full snapshots/analytical expectations](apex_workbench_v0_2_a/PROPOSED_CASES.md),
[numerical grid and bounded qualification plan](apex_workbench_v0_2_a/NUMERICAL_CONTRACT.md),
[distinct validity axes](apex_workbench_v0_2_a/VALIDITY_CONTRACT.md),
[versioned implementation/test contract](apex_workbench_v0_2_a/IMPLEMENTATION_CONTRACT.md),
[only unresolved scientific decisions](apex_workbench_v0_2_a/DECISION_SUMMARY.md).
ADR-172 records approved policy and pending numerical assumptions separately.

Shared nominal synthetic case: m=2 kg, Iz=0.025 kg m², Cf/Cr=45 N/rad. Four single-factor treatments:
Iz=0.030, step delta=0.025 instead of 0.020 rad, Cf=54, or Cr=54. Common canonical seed [2,0,0,0,0,0],
a_cmd=0, onset=0.100 s, horizon=0.500 s. Fixed existing radius-5-m spline/geometry and linear/no-allocator
composition. No mass family or general slider range in the minimum first release. Scalar equations
establish initial admissibility, schedule load positivity and conditional immediate body responses;
rear stiffness initially has zero effect at zero rear slip. No full-path validity is claimed.

Proposed nominal 5 ms grid, 2.5/1.25 ms qualification grids, componentwise tolerances/contraction,
yaw-signal separation and sampled slip/utilization/corridor filters await acceptance. Planned future
workload: 15 grid trajectories +1 baseline repeat +1 independent direct-runner reference=17 short
lab trajectories. None executed. Numerical qualification, physical limitations, compatibility,
evidence validity and process completion stay separate; no physical or hard real-time validation.

Only five new contract documents, the design index/four concise supersession notes, appended ADR
and this prepended handoff change. A1 audit and old ADR/handoff remain historical. Static document,
literal-table/scalar arithmetic and preservation checks only, logged at
`/private/tmp/apex-workbench-v02a2-contract-20261028/static_checks.json`.
Before snapshot: 905 tracked files, 19,101 historical results (size/mtime). No project/numerical import,
pytest/collection, simulation, sweep, launcher, source/test/configuration/dependency/frozen-result
change or new evidence-based performance claim. Previous V0.1 counts are not newly executed checks.
Static checks pass: 213 local links/anchors, 25 Markdown tables/fences, all five 17-field snapshots,
single-factor differences, analytical table and tick/workload arithmetic. All 47 audited source hashes
match; 898 preexisting tracked files are byte-unchanged, and historical result size/mtime is unchanged.
The seven changed preexisting paths are authorized documentation; previous handoff/ADR text is retained.

**Stop here.** Primary acceptance/amendment of the proposed numerical contract, then separately
authorize V0.2-B implementation and its execution scope. No automatic next stage or reopened frozen
Performance/Efficiency/Safety/VIS, NMPC/async, CT-style or hardware work.

---

# Current handoff — Workbench V0.2-A design and capability audit

**V0.2_DESIGN_COMPLETE_PENDING_SCIENTIFIC_REVIEW.** Recorded 28 October 2026.
Audit baseline/V0.1 delivery: `c26782da2a9b94187a070ed5d9f72106a093d27e`.
Accepted V0.1 implementation: `77d018b11bbbfc39ab81d98c9bef70e90ab82725`.
Design branch: `codex/apex-workbench-v0-2-a-design`. Containing documentation commit is the delivery
revision; exact SHA/URL is reported after push. No implementation or numerical execution authorized.

[Design index and scientific decisions](apex_workbench_v0_2_a/README.md),
[parameter capability matrix](apex_workbench_v0_2_a/PARAMETER_CAPABILITY_MATRIX.md),
[adapter architecture](apex_workbench_v0_2_a/ADAPTER_DESIGN.md),
[three experiment designs](apex_workbench_v0_2_a/LEARNING_EXPERIMENTS.md),
[staged implementation/regression plan](apex_workbench_v0_2_a/IMPLEMENTATION_PLAN.md),
[source/preservation audit](apex_workbench_v0_2_a/audit_record.json). ADR-171 is proposed, not accepted.

Minimum proposed path: new open-loop lab using immutable canonical parameters, DynamicBicycle and
existing SimulationRunner, inside the V0.1 protections. Expose reviewed mass/inertia/axle-stiffness
cases, independent initial vx/vy/r and held constant/step schedules. Geometry/friction/tire/threshold/
limit choices remain fixed initially. No missing canonical equation or new simulation engine is needed.
Original V0.1 adapters retain exact default paths/output parity. The new runner clock has distinct
integer-grid/terminal-control semantics; do not silently claim legacy byte identity.

Scientific decisions pending: permitted synthetic case/envelope contract and independent parameter
meaning; geometry coupling; initial-state/input/validity policy; new lab clock/export contract; and
lab-only controlled single-factor comparison semantics. Linear versus combined-grip tires are audited
separately. No measured parameter, new numeric range, empirical result or physical guarantee invented.

Only design/audit documents, appended proposed ADR and this prepended handoff changed. Static source,
reference/link/JSON/whitespace and preservation checks only; no pytest collection, model import/run,
simulation, parameter sweep, formal Verification or launcher execution. Prior V0.1 855 passes/17 gated
skips are historical, not new V0.2 evidence. V0.1 implementation/launcher, canonical science, frozen
configurations and historical results remain unchanged.

**Stop here:** scientific parameter-contract review, then separately authorize the next implementation
stage. No automatic B1, NMPC/async/hardware, V0.2 feature code or reopened frozen work.

---

# Current handoff — APEX Workbench V0.1 verified

**V0.1_VERIFIED_PENDING_USER_ACCEPTANCE.** Repository stage: **VERIFIED_AWAITING_ACCEPTANCE**.
Recorded 28 October 2026. Branch `codex/apex-workbench-v0-1`.
Exact reviewed/tested implementation: `77d018b11bbbfc39ab81d98c9bef70e90ab82725`.
The containing final delivery commit changes documentation/evidence records only; exact SHA/URL
is reported after push. Implementation/tests/configuration/dependencies match the verified revision.

[Final separate-context Engineering Review](reviews/apex_workbench_v0_1_stabilization/REVIEW.md),
[Verification scope/result](reviews/apex_workbench_v0_1_stabilization/VERIFICATION.md),
[machine record](reviews/apex_workbench_v0_1_stabilization/verification.json).
R1–R6, C-R2/C-R6 and launcher: PASS. Three substantive corrective cycles completed. Failed candidate
reviews and raw negative evidence remain unchanged. Review used a separate agent context with fresh
probes; no named external Secondary approval or Primary scientific acceptance is claimed. The explicit
user delegation supplied authority for functional Verification after technical PASS; no extra named
human gate was invented.

Fresh complete applicable acceptance suite: **855 passed, 17 skipped, zero failures/errors**, exit 0,
667.18 s. Includes all 78 Workbench tests, original/full-worker dynamic/LQR parity and existing
repository unit/integration/regression checks. All skips are separately gated frozen Profile1 G2
cases requiring independent authorization/revision/allowance/B0 root; they remain NOT RUN, not passed.
No old result is counted as newly executed. Final-pin launcher smoke, syntax/Ruff/format/links and
artifact/preservation audits pass. Owned processes/server stopped.

Ten original supervised manifests verified in full: seven completed, one interrupted, two cancelled;
negative/partial outcomes remain distinct from successful science. All 896 tracked files stayed
byte-identical during Verification; all 14,100 pre-existing results retain size/mtime. Canonical
science, frozen configurations/profiles, dependencies and historical evidence are unchanged.
Full logs/fixtures: `results/apex_workbench_stabilization_20261028/verification-77d018b/`.

Workbench enables existing open-loop dynamic and fixed LQR/PI runs, allowlisted input changes, real
retained plots, classified comparisons and append-only learning notes. Launch with the root command
icon. Synthetic/fixed physics, perfect state and ideal modeled timing remain explicit; no new
NMPC/async adapter, identification, hardware control, physical safety validation or V0.2 was added.

**Next required decision: user acceptance. Stop here.** Final scientific direction/acceptance remains
with the user/Primary; this delivery authorizes no new scientific campaign or follow-on feature.

---

# Current handoff — Workbench stabilization cycle 3 candidate

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 28 October 2026. Corrective base
`ca5c72fd255bd2b9511d891485087dc3174b9aea`, branch `codex/apex-workbench-v0-1`.
Containing commit binds final corrective source; exact SHA is reported after push.

Cycle-2 independent technical review closed the lifecycle blockers but retained an R6 receipt gap:
root-run deletion of manifest-listed execution.json rendered eight charts without warning. The
[failed cycle-2 review](reviews/apex_workbench_v0_1_stabilization/CYCLE2_REVIEW.md) preserves that result.
Cycle 3 checks presence/containment of every manifest-listed file before selected-record display or
comparison, while retaining selected-content hash checks. Real-copy receipt-deletion regression added.

Fresh complete Workbench selection: **78 passed** in 49.96 s, including all lifecycle/UI/integrity
regressions and original/full-worker dynamic/LQR parity. The unchanged 148 scientific-unit passes
remain applicable WORK evidence. No canonical science/config/profile/dependency or historical result
change. [Resolution](../tools/apex_workbench/STABILIZATION.md),
[machine record](../tools/apex_workbench/stabilization_record.json).

This is the third and final permitted substantive correction cycle. Next: separate-context technical
review of this exact SHA. If PASS, the user's explicit delegation permits complete functional
Verification; governance contains no additional named-human authorization requirement for that
already-delegated gate. Do not claim named external Secondary approval or Primary scientific/user
acceptance. Preserve earlier conservative gate interpretations in historical handoffs; this records
the current authorization assessment. Any remaining blocker requires a decision, not a fourth cycle.

---

# Current handoff — Workbench stabilization cycle 2 candidate

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 28 October 2026. Corrective base
`aeedf18e0df9b40ef7294ba15fc73e19b0d5884b`, branch `codex/apex-workbench-v0-1`.
The containing commit binds cycle-2 tested source; exact delivery SHA is reported after push.

The separate-context technical review of cycle 1 failed on malformed legacy-status admission and
an unchecked in-lock status reread. [Historical cycle-1 result](reviews/apex_workbench_v0_1_stabilization/CYCLE1_REVIEW.md)
and its raw negative probes are preserved. Cycle 2 checks owners independently of UI/evidence fields,
fails closed on unreadable identifiable lifecycle records, and validates status again inside the lock.
Four real sleeping legacy-command sentinels and an interleaved status replacement cover the gaps.

Fresh complete Workbench selection: **77 passed**, including original/full-worker dynamic/LQR parity
and all R1–R6/C-R2/C-R6 regressions. **148 existing scientific unit passes are applicable, reused**;
no scientific/dependency/assertion changes. No full regression or formal Verification run.
[Resolution and evidence](../tools/apex_workbench/STABILIZATION.md),
[machine record](../tools/apex_workbench/stabilization_record.json).
One of three substantive correction cycles remains if needed. Next: exact-cycle-2 separate-context
technical review, then the required designated Engineering Review decision. No Secondary/Primary
approval is claimed. No canonical science/profile/historical evidence change.

---

# Current handoff — Delegated Workbench V0.1 stabilization candidate

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 28 October 2026. Baseline
`5acdf4ff4db927bfaf3828b8714dfe39619a5db8`, branch `codex/apex-workbench-v0-1`.
Containing corrective commit binds the tested source hashes; exact delivery SHA is reported after push.

[Resolution/evidence](../tools/apex_workbench/STABILIZATION.md),
[machine record](../tools/apex_workbench/stabilization_record.json).
C-R2: validate/quarantine malformed retained metadata and selected-read races without repair.
C-R6: distinguish optional absent output from missing manifest-listed/required exports; selected
UI/comparison fail visibly. R1: wait for lease release before recovery assertion, retaining live
worker admission rejection. Legacy active-owner admission checks remain independent of UI selection.
Launcher: reusable-address pre-bind and accurate bind-error diagnostics; original identity checks remain.

First combined selection: 218 passes/two new fixture assertion failures. Only those two test bodies
changed; affected rerun passes 2/2. All 220 current distinct cases are covered (72 Workbench/148
existing scientific unit cases), with 218 applicable passes explicitly reused. Original/full-worker
parity passes. Actual launcher smoke passes, owned server stopped. Full negative logs preserved in
`results/apex_workbench_stabilization_20261028/`. No canonical science/config/profile/dependency or
historical evidence change. No full acceptance/regression or new scientific campaign run.

Next: separate-context technical review of this exact committed candidate, then apply the repository's
designated Engineering Review decision gate. Such technical review does not impersonate Secondary
approval. Delegated routine correction iterations continue if bounded defects are found; formal
Verification remains subject to required external review authority.

---

# Current handoff — Workbench V0.1 corrective Engineering Review

**ENGINEERING_REVIEW_COMPLETE_PENDING_DECISION. Decision: FAIL.** Recorded 28 October 2026,
Africa/Cairo. Reviewed exact `219b9358409fa73fc59f24a7755da66771883e6b` on
`codex/apex-workbench-v0-1` in a detached local clone; delivery starts from launcher descendant
`b49844c85b53ab3b77572156f4824689e7f80405`. The containing commit is review documentation only;
its exact delivery SHA/URL is reported after push.

[Review matrix and blocking findings](reviews/apex_workbench_v0_1_corrections/REVIEW.md),
[reproduction](reviews/apex_workbench_v0_1_corrections/REPRODUCTION.md),
[machine-readable observations/hashes](reviews/apex_workbench_v0_1_corrections/evidence.json).
R1 PASS WITH CONDITIONS; R2 FAIL; R3/R4/R5 PASS; R6 FAIL. Pinned launcher separately PASS WITH
CONDITIONS. Incomplete selected request metadata crashes the app; deletion of manifest-listed
geometry silently removes geometry without warning. No implementation/test/launcher fix was made.

Fresh combined selection: **116 passed, 1 failed, zero setup errors/skips** (48 Workbench passes,
one R1 immediate-recovery assertion failure; all 68 selected Frenet/baseline/runner tests pass).
Original-entry-point/full-worker parity passes freshly. Historical 18 shared-fixture setup errors
did not recur. The R1 negative is retained; later conservative recovery and an unsuspended-worker
SIGKILL probe support an exit/lease-release synchronization explanation. This is not a clean test
acceptance claim. Readers reproduce both blocking defects using unresealed disposable copies.

Pinned launcher: actual unrelated-directory startup/health/browser, busy-port rejection, missing
environment and owned server shutdown observed. Smoke harness exit 1 from immediate non-reuse
rebind is retained; follow-up confirms no server, refused connections and SO_REUSEADDR availability.
Later launcher changes at b49844c were outside the reviewed pin. Logs/fixtures remain under
`results/apex_workbench_correction_review_20261027/`; its start-date name is retained. An additional
clone-local UI run found after the interaction gap is unattributed, untouched and excluded from
controlled review evidence.

All original tracked files were unchanged before review docs; all 13,376 pre-existing result files
retain size/mtime. Canonical/scientific source, frozen profiles and old reviews/results were not
modified. No dependency install, full regression, NMPC, async, hardware or resource-exhaustion
campaign. This same-chat technical audit is not personnel-independent Secondary approval.

**Next recommended gate:** separately authorize narrow corrective WORK for C-R2/C-R6 and the R1
regression synchronization; review the new exact SHA before separately authorizing Verification.
The corrected V0.1 is not currently eligible for formal Verification. Stop pending the user/
Engineering Orchestrator decision; no V0.2 or additional experiment is authorized by this handoff.

---

# Current handoff — Updated Workbench launch file

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 27 October 2026. Launcher-only follow-up to
`219b9358409fa73fc59f24a7755da66771883e6b` on `codex/apex-workbench-v0-1`.
The containing commit is the delivery revision; exact SHA/URL is reported after push.

Updated executable `Launch_APEX_Workbench.command` to reopen this checkout's already-running
Workbench on repeated clicks. Verify the actual loopback listening PID, user, working directory
and app path; do not reuse another checkout/application based on a generic health response.
Fresh startup still uses the configured tool environment, readiness wait and default browser.
Loopback health checks bypass proxies. psutil is already a Workbench dependency; no new package.
README describes first-launch Terminal ownership versus repeat-click browser reopening.

Checks: zsh/embedded Python syntax; actual launch from `/private/tmp`; second click reuses the
same server PID and returns successfully; Chrome shows the corrected Workbench; path-with-spaces/
relative-app matching and foreign-owner/checkout rejection checks; owned Control-C shutdown;
whitespace/links and original tracked-file preservation. Logs: `results/apex_workbench_launcher_update_20261027/`.
No experiment, numerical suite, backend correction, historical evidence or failed review changed.
Owned test server stopped. The R1–R6 candidate still requires its new Engineering Review.

---

# Current handoff — Workbench V0.1 R1–R6 corrections

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 27 October 2026. Explicit corrective WORK baseline
`5495781d461236d1e562e1280e594a0e8dc43e20`, branch `codex/apex-workbench-v0-1`.
The containing delivery commit binds the tested source hashes; exact SHA/URL is reported after
push. The original failed review and supporting evidence remain unchanged. No self-approval,
formal Verification, V0.2, new adapter/parameter/dependency or canonical scientific change.

[Resolution matrix, tests, retained failures and limits](../tools/apex_workbench/CORRECTIONS.md),
[source/environment/commands/preservation record](../tools/apex_workbench/correction_record.json).
ADR-170 records the corrective ownership/publication/evidence boundaries.

R1: worker inherits execution lease, independently guards supervisor loss/cancellation/limits,
verifies process birth/command/role/run identity before signalling, and conservatively reconciles
stale corrected records. R2/R3: atomic initial record and append-only complete note publication.
R4: controlled/illustrative/invalid comparison over verified scientific/composition/geometry/
timing/environment/schema identity, with explicit varied inputs and doc-only Git revisions allowed.
R5: immutable scientific receipt, separate evidence validity, final manifest anchor published last.
R6: selected-artifact hashes checked before telemetry ingestion; changed data quarantined.

Final Workbench selection: **49 passed**, including real supervisor SIGKILL/lease/recovery,
PID-reuse rejection, two-session publication, note interruption/concurrency, comparison/UI,
manifest failure and tampered-file cases. Original-entry-point and full-worker dynamic/LQR
states/controls/summaries retain byte parity. **68 scientific unit passes** from the preceding
combined invocation remain applicable: canonical sources/scripts/tests/fixtures/environment are
unchanged. That invocation's 18 dependent fixture setup errors and earlier sampler interruption/
test import failure remain in retained logs; corrected completion/lease handling and tests passed.
No unchanged scientific selection was unnecessarily repeated. Full logs/raw runs:
`results/apex_workbench_corrections_20261027/`.

Ruff/format, whitespace, links and source/preservation checks passed. All 11,892 pre-existing
result files retain size/mtime (not a complete content rehash or backup); canonical files,
failed review and frozen evidence match their original hashes. Existing user-owned web server
is preserved; no owned test worker/supervisor remains. Full regression/resource-exhaustion,
NMPC/async/measured latency, VIS-2, Efficiency and hardware remain unexecuted.

Next: new Engineering Review of the exact correction revision and evidence, followed only by
an explicitly selected formal Verification gate. Candidate resolution of R1–R6 is not acceptance.

---

# Current handoff — Workbench V0.1 Engineering Review

**ENGINEERING_REVIEW_COMPLETE_PENDING_DECISION. Decision: FAIL.** Recorded 27 October 2026.
Exact reviewed pin: `a0b4a98b14f53469735ca4dd9f7a93a7b0651860`. Original checkout clean at
launcher descendant `a8e96ee95b99088bafb8ef2cb7a4d13f76c7905f`; its three-file difference was
reported before review. Launcher is excluded. Pinned tracked source and all eight delivery
manifest hashes match in a detached local clone; only its tooling environment symlink is untracked.
Review branch: `codex/apex-workbench-v0-1`. Containing commit is the review delivery revision;
exact SHA/URL is reported after push.

[Engineering Review Report](reviews/apex_workbench_v0_1/REVIEW.md),
[commands and reproduction](reviews/apex_workbench_v0_1/REPRODUCTION.md),
[machine-readable observations](reviews/apex_workbench_v0_1/evidence.json).

Fresh pinned checks: 85 passed (17 Workbench + 68 selected Frenet/baseline/runner), including
both original-entry-point parity checks. Five bounded review probes reproduced six defects:
R1/P1 orphan survives supervisor death while lock releases and stale RUNNING cannot cancel;
R2 initial request/status visibility race; R3 incomplete note JSON visibility; R4 incompatible
comparison provenance accepted; R5 hash failure leaves completed/error-null evidence state;
R6 altered CSV plotted without checksum warning. All owned test processes were stopped;
raw failure/status/log evidence remains in `results/apex_workbench_review_20261027/`.

No implementation, canonical test, model/controller/solver, configuration or frozen evidence
was changed. Original 11,775 result files retain size/mtime (not a full content rehash/backup).
Only this handoff, review documents/evidence and a syntax-equivalent review-only harness are
added for delivery. Review is from the implementing Codex chat, not external Secondary approval.
No full regression, resource-exhaustion campaign, NMPC/async/latency, VIS-2, Efficiency, hardware,
V0.2 or correction ran. Stop for the user/Engineering/Primary decision: separately authorize
R1–R6 correction, review the corrected SHA, then select a separate formal Verification gate.

---

# Current handoff — Workbench double-click launcher

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 27 October 2026. Authorized launcher-only follow-up
on `codex/apex-workbench-v0-1`, base `a0b4a98b14f53469735ca4dd9f7a93a7b0651860`.
The containing commit is the delivery revision; exact SHA/URL is reported after push.

Added executable [`Launch_APEX_Workbench.command`](../Launch_APEX_Workbench.command) at the
repository root and documented double-click use in the Workbench README. It resolves its own
location, uses the existing separate environment, starts only the loopback web server, waits
for readiness and opens the default browser. It reports missing setup/startup failures and
retains the Terminal window during use. Control-C stops the owned server.

Scoped checks: zsh and embedded Python syntax; actual launch from `/private/tmp`; automatic
browser opening with the APEX Workbench page confirmed; Control-C teardown; unchanged hashes
for 333 scientific source/configuration files; whitespace/link checks. Smoke log and check
record: `results/apex_workbench_launcher_20261027/`. No simulation or numerical test suite ran;
this change does not alter application/scientific logic or historical validation records.
Stop for Engineering Review; no additional scientific work is authorized.

---

# Current handoff — APEX Workbench V0.1 local tooling

**WORK_COMPLETE_PENDING_REVIEW.** Recorded 27 October 2026. Separately authorized local
Workbench assignment; base `37b3f19a5d58f9a76cfd9dee5cb5bf4352edc980`, isolated branch
`codex/apex-workbench-v0-1`. The containing delivery commit binds the tested tool-source hashes;
exact SHA/URL is reported after push. Earlier Workbench/VIS-2 deferrals remain historical;
VIS-2, VIS ingestion acceptance, frozen Performance and Efficiency work are not reopened.

[Launch and Engineering Understanding Notes](../tools/apex_workbench/README.md),
[capability matrix](../tools/apex_workbench/CAPABILITY_MATRIX.md),
[focused validation](../tools/apex_workbench/VALIDATION.md),
[machine-readable record/source hashes](../tools/apex_workbench/validation_record.json).

Added isolated Streamlit/Plotly UI, strict input contract, original dynamic-demo/LQR entry-point
adapters, bounded sequential subprocess execution/cancellation, retained logs/provenance,
real CSV/XY plots, append-only learning notes and two-run overlays. Vehicle constants, tire law,
controller weights and timing composition remain read-only. Core environment/source unchanged.
Architecture/tooling decision: ADR-169; roadmap receives a separately scoped tooling entry.

Focused evidence: initial 16 Workbench tests + 127 applicable existing unit tests passed;
final UI test passed again after its metadata caption, and final inherited-lock/cancellation plus
new guard/disk test passed (17 distinct current Workbench tests covered). Both adapters produced
byte-identical original-entry-point CSV/JSON outputs. Live Chrome UI executed the dynamic 10 s,
LQR disturbed 12 s and nominal 1 s cases, plotted actual output, persisted notes through reload,
and overlaid the two LQR runs. Ruff/format, whitespace/link and preservation checks passed.
Full local logs/screenshots/failure fixtures: `results/apex_workbench_delivery_20261027/`.
All original tracked hashes outside these authorized docs match; 11,677 original result files
retain size/mtime (not a complete content rehash or backup). Three fresh UI runs remain under
`results/apex_workbench/`, each with request/status/logs/CSV/environment/artifact hashes.

No canonical model/controller/profile or frozen artifact was changed. No NMPC/async campaign,
latency benchmark, VIS-2, scientific tuning or hardware work ran. Full integration/regression and
formal verification remain deferred pending review. The owned preview server is stopped after
checks; README contains the exact launch command. Next action: Engineering Review of this exact
WORK delivery and an explicit decision on verification or later adapters. No automatic continuation.

---

# Current handoff — F-C3 one-shot clock-only attempt

**ONE_SHOT_ATTEMPT_COMPLETE_PENDING_REVIEW. WORK_COMPLETE_PENDING_REVIEW.** Recorded 27 October 2026.
Primary F-C3 authorized one attempt after strict preflight; all ten gates passed. Documentation
revision b53d92f8284e5f1c87c86b05916ea3019bba859f; executable revision remains
c99b9dfdc981cb13ccd2e5ff53af98a3b568f70a in the exact clean detached checkout.

[Execution report](task007f/profile1/clock_only_execution_report.md),
[machine-readable results and exact artifact hashes](task007f/profile1/clock_only_execution_record.json).
The containing documentation commit is the delivery revision; exact SHA/URL is reported after push.

Exactly one literal invocation, no retry: exit codes 0/0; one call, 3000 complete spans,
6002 endpoints per clock, zero faults/missing/open spans or negative residuals; export hash matches.
Observer validity is incomplete and clock allowance unresolved. No allowance calculated or approved.
Whole literal invocation 0.833299333 s; max sampled child RSS 42,385,408 bytes across five samples;
worker output 1,757,731 bytes. These are soft sampled observations, not hard resource/timing bounds.

Runtime/source/import/owner/disk gates passed. Actual parent/child import trails contain no numerical
or foreign research imports. One own-output guard disappeared during a non-atomic cleanup observation;
retain the raw unavailable-owner row and supervision gap. No remaining guards or partial exports.
Raw output/envelope, hashes and actual supervisory source are preserved under ignored results.
Historical tracked/source/profile/frozen refs and original 11,646 results metadata were preserved;
only this handoff and two new execution documents are changed for delivery. Detached G1 stays clean.

No numerical controller, optimizer, vehicle simulation, test suite, other 43 G2 workers, Phase B,
warm reconstruction or tuning ran. One-shot authorization is consumed. Stop for Engineering/Primary
review of the raw mechanics, unresolved observer status and supervision gap; no automatic continuation.

---

# Current handoff — F-PROFILE-1 G1 code creation

**WORK_COMPLETE_PENDING_REVIEW. CODE_CREATED_NOT_EXECUTED.** Recorded 26 October 2026.
Authorized base `83f360b2a96e8f6d9fe429d2cc2e5447da2f47c8`, branch `research/efficiency`.
The explicit human G1 assignment authorizes only the accepted ten source/test paths and
approved documentation. Historical authorization-preparation records below remain intact.

[Implementation handoff](task007f/profile1/g1_implementation_handoff.md),
[static evidence/source hashes/test inventory](task007f/profile1/g1_static_validation.json),
[reproducible source projection audit](task007f/profile1/g1_source_projection_audit.md).
The containing delivery commit binds these source bytes; final SHA/URL is reported after push.

Authored bounded scalar recorder, opt-in source hooks and isolated research launcher; OFF
default, unchanged legacy timer/consumer, exact 22-span graph and separate construction/startup/
recurring/clock populations. Original numerical outcome and observer/export validity remain
separate. Fault stops grant no authority or physical stopping guarantee. Tests are written only.

Static checks: ten AST parses/full Ruff checks, twelve API signatures, nineteen accepted anchors,
OFF/ON projection equality for six modules, exact parity selectors, preservation and whitespace.
All 21 original Efficiency documents and all nonallowlisted original file hashes match; 11,646
results files retain size/mtime metadata (not a content rehash/backup). Frozen E4/tag/profile stay
unchanged; independent Safety and CT-1 worktrees are untouched. No new experiment output.

**NO NUMERICAL TESTS, PROFILING OR BENCHMARKS EXECUTED**. No project imports or pytest collection.
G2 parity/clock/fault/resource/censoring/observer checks, the reviewed allowance and exact protocol
selection remain unexecuted. Secondary must review this exact code/test revision; Primary must
separately authorize G2. No automatic 44-worker campaign or Phase B, tuning or native solver work.

---

# Current handoff — F-PROFILE-1 bounded G1 authorization preparation

**PROPOSED — NOT IMPLEMENTED. WORK_COMPLETE_PENDING_REVIEW.** Documentation only, 23 October 2026.
Base/accepted Phase A delivery `ff34bd36897c4ed00b850a2d0255132bdebac5fd`, `research/efficiency`.
Human-supplied Primary decision accepts Phase A with conditions; exact decision date unspecified.
No G1 code or G2 execution is authorized. Original F0/Phase A statuses/evidence remain historical.

[G1 code authorization request](task007f/profile1/g1_implementation_authorization_request.md),
[recorder API](task007f/profile1/g1_recorder_api.json),
[future source allowlist](task007f/profile1/g1_source_change_manifest.json),
[exact parity paths](task007f/profile1/g1_parity_field_allowlist.json),
[failure/overflow semantics](task007f/profile1/g1_failure_and_overflow_contract.json),
[G2 entry gates](task007f/profile1/g1_verification_entry_gates.json),
[static preflight](task007f/profile1/g1_preflight_validation.json).

Final proposal: worker-local scalar-only recorder, explicit OFF default, 22 unchanged recurring
spans, eight separate construction nodes, full preparation/dispatch envelope and bounded sidecar.
Ten future runtime/test paths are allowlisted; all 19 accepted anchors reinspected. Numerical data,
warm state, packets/gains/RK4 and controlled authority remain strict; 98 explicit duration leaf paths
and 14 individually observed IPOPT timing keys are separated. Host computational_deadline_exceeded
must satisfy its original per-build timing predicate; actual physical misses remain exact.

Original numerical outcome and observer validity are separate. Ordinary observer faults cannot
enter solver/planner exception handlers; finish active original work then stop at existing reporting
boundary without fallback/grant. Clock publication tail and partial evidence remain explicit.
Proposed G2: 44 fresh sequential workers, independent 10-minute allocation, own disk/RAM/owner guards;
no Phase B budget borrowed. If clock allowance unresolved, authorize only one clock worker then pause.
No numerical tolerance or negligible-overhead threshold invented. All counts/budgets await review.

Phase B still blocked by missing historical full pre-call X/U/slacks/reset lineage and unfrozen IDs.
No new capture, reconstruction or packet substitution. Later fresh capture/cold-panel amendment
requires a separate assignment. Frozen Performance/main/tag/manifest unchanged. Independent Safety
head observed `9f0cbe0f0f48a1e2a62716957bbab79fe2b5b1b4`; no Safety edits or application permission inferred.
Only documentation/schema/hash/reference/preservation checks run; no runtime imports, tests/collection,
solver construction, simulation, calibration, profiling or benchmarks. Final containing commit SHA/URL
is supplied after scoped normal commit/push. Next is Engineering Review and an explicit G1 instruction.

---

# Current handoff — F0 acceptance overlay and F-PROFILE-1 Phase A specification

**WORK_COMPLETE_PENDING_REVIEW — documentation/specification only, 22 October 2026.**
Inspected/base revision `eaa0a3398515a21f30a850de59a0b44c775fad4d`, branch `research/efficiency`.
Primary's human-supplied **APPROVED WITH CONDITIONS** F0 decision is now recorded separately in
[the acceptance overlay](task007f/f0/primary_acceptance.json), bound to that exact F0 delivery.
Original F0 pending-review labels/evidence remain byte-for-byte historical records; the new
Phase A specification still requires Engineering Review. Exact Primary decision date was not supplied.

[Phase A spec](F_PROFILE_1_PHASE_A_SPEC.md),
[instrumentation contract](task007f/profile1/instrumentation_contract.json),
[parity/observer requirements](task007f/profile1/parity_and_observer_checks.json),
[Phase B readiness](task007f/profile1/phase_b_readiness.json),
[review gates](task007f/profile1/review_gates.json),
[scoped static validation](task007f/profile1/validation.json).

Future B0/B1/B2 pristine/OFF/ON checks require exact controlled zero/injected numerical, packet,
RK4 and authority parity; measured wall equality is not required. Full-call and dispatch-envelope
CPU/wall accounting preserve all legacy timing fields; readiness mapping and observer budgets are
explicit review decisions. No timing data feed authority or silently change A scheduling.

Read-only inspection found 622 controlled-A and 620 measured-A causal captures, but no full
pre-call optimizer X/U/slacks/reset lineage in the inspected files. Exact diagnostic IDs/geometry
criteria and faithful warm-state recovery remain blockers; a labelled cold-panel amendment needs
explicit review. Conditional Phase B remains 10x2-second workers + 10x12 contexts, sequential SINGLE,
20-minute host ceiling with RAM/disk/owner guards. No Phase A implementation/execution or Phase B
measurement is authorized. S0/S1 remain independent; feasible proposal, accepted authority and
application permission are separate. Floors/peak thresholds/grid-cost policies are deferred until
scientifically required. Archive copies are reported by the human handoff; restore qualification is separate.

Only documentation/JSON/structure/reference/hash/whitespace/preservation checks are performed;
no numerical tests, solver construction, simulation, profiling or benchmarks. Frozen A refs/profile,
source/tests/configuration/dependencies and historical scientific evidence remain unchanged.
Existing research/efficiency occupies the original checkout; Safety has its own clean worktree.
No second same-branch worktree or merge to main. Final delivery supplies the containing commit SHA/URL.
Next: Secondary Engineering Review of this specification, then explicit scoped authorization only.

---

# Current handoff — Task007F-0 revised preservation and Efficiency specification

**WORK_COMPLETE_PENDING_REVIEW.** Base/E4 acceptance `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
Frozen remote branch `release/performance-synthetic-v1` and annotated tag `performance-synthetic-v1`
resolve exactly to E4. Active exact-ref GitHub rulesets 25418055/ 25418590 restrict updates, deletion
and force pushes with empty bypass lists. Tag object `76d9eaa65af02efb0263916adc75d5247a0e778f`.
Development branch `research/efficiency` created from E4; main remains integration/default.
Specification delivery SHA/URL follow normal commit/push; no circular self-hash.

[Spec](TASK007F0_EFFICIENCY_SPEC.md), [Git restoration guide](TASK007F0_GIT_REFERENCES.md),
[metrics](task007f/f0/metrics_and_gates.json), [profiling plan](task007f/f0/profiling_protocol.json),
[grid audit](task007f/f0/temporal_grid_audit.md), [matrix](task007f/f0/experiment_matrix.json),
[resource/review gates](task007f/f0/resource_and_review_gates.json),
[Git evidence](task007f/f0/git_preservation.json), [checks](task007f/f0/validation.json).

Lexicographic validity → authority/reliability → compute → acceptable performance; Pareto metrics.
Primary metrics: preparation CPU seconds per simulated second and p95 full-preparation wall latency. Research
thresholds remain provisional. G1 first proposed grid after profiling: 88→68 variables; matched
25 ms RK4 work remains 32 substeps and gain work follows H, not N. Uniform scalar dt, time-aligned
warm starts, cost/slack weighting, first/inter-stage slew timing and intermediate validity need
review before coding. Error floors, peak thresholds and exact profiling contexts remain explicit
approval prerequisites. No C70 scheduling/grid combination in the first grid experiment.

**Checks only:** static JSON/links/source/hash, candidate arithmetic, Git refs/protections, historical
preservation and whitespace. All 294 scientific hashes and eight vehicle/Planning/dependency
bindings match; manifest remains `5299adca29d5c5bd383252cd2c299a392dd6872dc6bb72d1a4dd7ecfb8dd1ebf`.
E3's 750 passes are inherited, not rerun. No controller/default/fixture/test changes, numerical tests,
profiling, simulation, exporter repair or Safety implementation. Raw histories untouched; 11,646
size/mtime records are not a full-content archive backup. Independent content-hashed backup remains
separate authorization. Recommend isolated worktree/checkout for future Efficiency. Stop after F0;
Engineering Review must authorize any implementation or experiment.

---

# Current handoff — Task007E-4 Primary acceptance record

**WORK_COMPLETE_PENDING_REVIEW — documentation/status delivery.** Primary APEX already accepted
**APEX Performance Synthetic v1**, Architecture A, on **2026-10-17**, under **Recommendation B**.
This delivery records the granted bounded synthetic acceptance; it does not reconsider it.

[Acceptance overlay](task007e/e4/primary_acceptance.json), schema `apex-primary-acceptance/1.0.0`,
is authoritative for the subsequent decision. Exact verified revision
`e603672b209985f11ed26b6f44d3949ffd5675c5`; E3 delivery/start
`ecbbc5cdb6d182557dfdd0bca7caa215cc1355c9`. Original manifest SHA256 remains
`5299adca29d5c5bd383252cd2c299a392dd6872dc6bb72d1a4dd7ecfb8dd1ebf`.
Its historical frozen/pending flags remain untouched. No controller, configuration, dependency,
fixture, test, runtime-loading, production-default or Git-tag change.

**Checks:** JSON/schema, immutable Git/reference/hash identity, inherited 750-pass E3 suite
identity, preservation, links, changed-file scope and whitespace. No numerical-suite repeat,
simulation, measurement or exporter repair. [Validation](task007e/e4/validation.json).
**Limits retained:** no guaranteed availability/recovery or reserve rescue; fallback [1,3] m/s
and center corridor with incomplete application-time/domain-transition coverage; no standstill
braking, independent watchdog or continuous swept-body safety. Synthetic parameters, incomplete
measured C70 package, no unseen-track or embedded certification. Durable raw-archive retention
and versioned pre-hardware gates remain obligations.

[Report](TASK007E4_PERFORMANCE_ACCEPTANCE.md); ADR-164 records acceptance, roadmap marks
Efficiency specification next only with separate authorization, shared Safety pending, and
Workbench/VIS-2 deferred. C70 remains experimental, not a Performance replacement. Full immutable
provenance references are in the overlay; delivery SHA/verified URL follow commit/push.
Stop after E4 for Engineering Review. No subsequent implementation or experiment authorized.

---

# Current handoff — Task007E-3 formal synthetic Performance verification

**VERIFIED_AWAITING_ACCEPTANCE. Recommendation B:** recommend freeze with documented
nonblocking synthetic limitations. Primary acceptance/freeze remains pending and was not executed.
Exact reviewed/tested revision `e603672b209985f11ed26b6f44d3949ffd5675c5`;
this containing delivery is verification documentation only. Scientific worker remains `8dbd1c5`,
with frozen executable ancestor `c699057` and later offline VIS report `d55f203`.

**Fresh checks:** one full suite, **750 passed / 0 failed/error/skipped**, 633.76 s;
716 unit + 31 integration + 3 regression. SINGLE initialized before imports; sampled process
thread counts [1]. Existing E2 validator passed: 294 source hashes, 31 references, ten rejection
checks, plus independent source/configuration review. Ruff lint/format passed. All proposal flags
and manifest SHA256 remain unchanged; formal verification is recorded separately.

**Evidence:** three valid long packages, two recovered parity packages and four contract fixtures
revalidated; 90 long-run, 54 parity and seven original failed-parity files content-hash checked.
All 85 run/lap/sector metrics and eight common-window rows reproduced exactly; eight figures
preserved. No new scientific run, replay or measurement. Full logs are local under
`results/task007e/e3/formal_e603672/`, hashes in the committed verification record.

**C70:** retained 485 releases / 455 accepts / 30 misses, eight terminal; packet 477 expires
48.670 s at vx=5.960492971 m/s, zero reserve, invalid fallback. Export subsequently failed;
final package/summary and some runtime observations remain absent. Nonblocking for bounded A,
but complete VIS package acceptance remains blocked. No exporter repair or invented telemetry.

**Limits:** no guaranteed trajectory availability/recovery, incomplete asynchronous delayed
fallback coverage, no continuous swept-body safety, standstill braking or hardware watchdog.
Independent historical IPOPT/linear-solver build identity remains unavailable. Architecture A's
observed laps do not prove fallback recovery or hard-real-time capability. No new correctness
blocker demonstrated. Historical failures and evidence are preserved.

[Report](TASK007E3_PERFORMANCE_VERIFICATION.md), [verification](task007e/e3/verification.json),
[recommendation](task007e/e3/freeze_recommendation.json),
[limitations and hardware gates](task007e/e3/remaining_limitations.json).
Delivery SHA/verified GitHub URL supplied after commit/push; no self-embedded commit hash.
**Next:** Engineering handoff to Primary APEX for explicit acceptance decision. No profile freeze,
production change, exporter repair, Efficiency, Workbench or next task authorized. Stop after E3.

---

# Current handoff — Task007E-2 proposed synthetic Performance manifest

**WORK_COMPLETE_PENDING_REVIEW.**
**PROPOSED SYNTHETIC APEX PERFORMANCE PROFILE — AWAITING PRIMARY ACCEPTANCE.**
Preparation base `835eefb0aafe2f982a0ba05847d4e731079ff52d`; scientific worker
`8dbd1c5fbc09781411fc762e04f9c2c5cf2d99ae`, executable ancestor `c699057`, remain
separate from this delivery. No new controller/model run, solver call or numerical constructor.

[Manifest](../configs/performance/apex_performance_synthetic_v1.json), schema
`apex-performance-profile/1.0.0`, binds Architecture A, original predictor/variable handoff,
N8/dt0.1/four substeps, exact Q/R/W/scales, terminal schedule, primal warm start, IPOPT options,
TVLQR, limits, vehicle/Planning/dependency hashes and E-1 fallback restrictions. It is inert;
no runtime loader/default or profile freeze. VIS delay pattern, 5 ms codriver delay and two-crossing
80 s protocol are evaluation conditions, not promoted defaults.

**Evidence:** controlled A full lap 31.171900 s; measured A1 31.317756 s, no observed fallback.
C70 controlled 31.172038 s; measured censored at 48.670 s, 30 misses/eight terminal, no full lap,
incomplete export preserved. Two remaining measured cases remain unexecuted.
**Checks:** static source/recorded-configuration equality, 294 scientific source hashes,
31 artifact references, schema/status/type checks and ten negative manifest/evidence checks;
Ruff and scoped documentation/preservation checks. Zero pytest/simulation executions.
Prior CX/VIS checks are inherited with applicability limits, not newly executed or summed.
**Limits:** no availability/recovery/deadline/swept-body/hardware guarantee. Fallback [1,3] and
center corridor admission is sampled, not a continuously invariant safety domain. Separate
IPOPT/linear-solver build identity was not recorded; locked CasADi and explicit options are bound.
Vehicle footprint/identification remain unavailable. Versioned hardware gates are future work.

[Report](TASK007E2_PERFORMANCE_MANIFEST.md), [validation](task007e/e2/manifest_validation.json),
[evidence](task007e/e2/evidence_links.json). Delivery SHA/verified URL follow commit and push.
Recommend Engineering Review for authorization of E-3 exact-revision formal checks and limitation
acceptance. No E-3 execution, Performance freeze, Efficiency or new racing work authorized here.
ADR-163 unchanged. Stop for review.

---

# Current handoff — Task007E-1 shared fallback/availability audit

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW`; source/evidence audit only, starting
`529459090021d06a869378e72e4abec6e7f00d3d`. No new tests, model/controller execution,
simulation, replay, source/default/fixture change or exporter repair.
**Finding:** async fallback admission and each idle fallback computation require vx in [1,3] m/s
and center inside the local corridor. Default baseline targets centerline/2 m/s with scheduled
linear LQR and PI. Independent command/model/RK4 checks add physical validity guards.
The admission rectangle is not a nonlinear recovery or continuous-invariance guarantee.
**Availability:** warning/critical reserve labels are diagnostic; no reserve-triggered rescue.
A can exhaust after delay/failure/rejection/busy episodes, although retained VIS A runs completed
without fallback. Prior 2 m/s straight-fixture exhaustion test is not a racing A failure.
Pending old commands retain provenance; no separate application-time baseline eligibility gate.
Plant checks precede subsequent motion, but no continuous corridor or safe-stop guarantee exists.
**C70 reconciliation:** 485 releases, 455 accepted, 30 misses; eight terminal misses exhaust
packet 477 at 48.670 s, reserve zero, vx=5.960492971 m/s. Invalid admission breaks before baseline
invocation; no baseline-mode state/control or post-stop motion recorded. Packet 485 completion
remains censored. Later NumPy-bool export failure is separate, preserved and unrepaired.
**Coverage:** 284 selected historical cases in 13 modules are a subset of CX's 709 prior passes,
not new executions. Exact source/test/dependency/fixture applicability checked; four retained
VIS traces reconciled. Delayed async fallback transitions, full nonlinear recovery and hardware
safety remain unverified. No new demonstrated invalid-model propagation or packet-authority
defect established; no proof of all-fault correctness is claimed.
**Delivery:** [audit](TASK007E1_FALLBACK_DOMAIN_AUDIT.md),
[domain register](task007e/e1/fallback_domain_register.json),
[safeguards/verification](task007e/e1/safeguard_verification_matrix.json), this prepend only.
Exact delivery SHA and verified GitHub URL follow commit/push. ADR-163 remains unchanged.
**Recommendation:** Engineering Review may authorize E-2 exact synthetic A manifest preparation
with explicit availability/fallback/safety limitations. No E-2/E-3 work or freeze occurred.
Formal verification, Primary acceptance, hardware safeguards, Efficiency and Workbench remain
separate gates. Stop here.

---

# Current handoff — Task007E-0 VIS-1 closure audit

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW`. Primary-directed campaign closure preserves
the VIS-1L scientific stop; no formal acceptance or Performance freeze. Architecture A remains
the intended synthetic Performance configuration; C70 remains experimental for future Efficiency.
**Audited revision:** `d55f203aac1a04be598ebce4c38be51a4883e0ba`. Scientific workers used
`8dbd1c5fbc09781411fc762e04f9c2c5cf2d99ae`, executable-identical to `c699057`; later offline
report tools belong to d55f203. E0 changes documentation/audit records only.
**Case accounting:** controlled A/C70 and measured A1 complete one lap each
(31.171900/31.172038/31.317756 s); measured C70 is censored at 48.670 s with no complete lap.
C70/2 and A2 remain unexecuted. Controlled lap difference is below crossing-bracket resolution.
**C70:** 485 releases, 455 accepted, 30 misses; 22 recoveries and eight terminal misses.
Packet 477 expires at 48.670 s with zero native endpoint reserve; 478–484 are discarded late,
485 completion remains unobserved. Existing fallback domain excludes terminal vx=5.960493 m/s.
Prior prose used the 48.665 s speed as endpoint; the new report records this small timestamp
erratum without rewriting evidence. Underlying host cause remains undetermined.
**Separate defect:** nested NumPy bool in offline event export; raw/segments/contexts/analysis
preserved, package/summary incomplete, actual thread and exact forecast observations unavailable.
No repair or failed-package certification.
**Audit:** existing source/fixture hashes match; four trace/chronology/lap/count audits, three
complete long packages, two parity packages and four contract fixtures pass read-only checks.
90 long-run, 54 recovered parity, seven original failed-parity files and compact inventories
rehash correctly; seven existing numerical reproductions match. No new tests or simulations.
**Applicability:** CX 709 prior passes support unchanged components only; VIS 414 prerequisites
and VIS-1L 41 unique focused passes are inherited with overlap explicit. Formal VIS/current
acceptance regression, failed-export disposition and exact Performance-manifest checks remain.
**Delivery:** [closure](TASK007E0_VIS1_CLOSURE.md),
[evidence](task007e/e0/evidence_matrix.json),
[verification applicability](task007e/e0/verification_applicability.json), ADR-163 and this prepend.
Exact delivery SHA/URL follow successful commit/push; this is not a scientific-source revision.
**Next boundary:** Engineering Review, then only separately authorized E-1 fallback-domain
audit. No E-1/E-2/E-3 execution, exporter fix, further campaign, Efficiency, Workbench work or
Performance freeze. All historical reports/raw evidence remain preserved.

---

# Current handoff — Task007D-VIS / VIS-1L scientific stop

**Stage/status:** **BLOCKED — partial WORK; Engineering Review required.** Four of six authorized
long runs executed in order; controlled A/C70 and measured A1 complete their pipelines and one
full lap each. Measured C70/1 stops at 48.670 s after eight consecutive missed handoffs exhaust
packet 477. Initial partial traversal only; no full-lap time. Remaining C70/2 and A2 NOT EXECUTED.
**Scientific source:** clean main `8dbd1c5fbc09781411fc762e04f9c2c5cf2d99ae`, executable-identical to
`c6990572045e61ee443dc715de9e8c44396e5b41`. All 294 prior source/test/dependency hashes preserved.
No existing runtime, export, research script, fixture, controller mathematics or default changed.
**Outcomes:** controlled full laps A 31.171900 s / C70 31.172038 s; measured A 31.317756 s.
C70 measured: 30/485 missed deadlines, 22 followed by observed recovery and eight unresolved
recoveries; 455 accepted. Packet 485 completion/discard remains unobserved at the physical stop.
Zero recorded boundary/solver/model/chronology failures, slack about 9.092e-11 m, but terminal
native reserve is zero. Last raw reserve event was 5 ms; these different endpoints are explicit.
**Export failure:** fallback-event nested NumPy boolean raises TypeError in CSV JSON-cell writing.
Raw/segments/485 release contexts/analysis preserved; summary and complete package missing.
Three valid apex-run packages, three observed thread lists [1], forecasts 622/622,620/620,620/620.
Failed worker's actual thread list, exact forecast count and wall/RSS summary remain unavailable.
No repair, replacement export or additional worker launched. Workbench ingestion still pending.
**Checks:** accepted 414 prerequisite cases reused with source/fixture/environment applicability;
30 fresh existing export tests plus 11 new offline-report tests pass. Initial new-test pandas
setup failure corrected, log retained; no assertion relaxation. Ruff passes three added files.
Seven numerical report outputs reproduce exactly; eight figures reviewed. Full suite deferred to VIS-4.
**Delivery:** new offline report/figures modules, focused tests, [results](TASK007D_VIS1L_RESULTS.md),
[reproduction](TASK007D_VIS1L_REPRODUCTION.md), [compact evidence](task007d/vis/vis1l/verification.json)
and this prepend. Raw evidence remains in `results/task007d/vis/vis1r_c699057/`.
Exact delivery SHA and verified GitHub URL follow commit/push; scientific and report revisions differ.
**Next review:** assess C70 reserve failure and separately authorize bounded exporter recovery if
appropriate. VIS-2 not ready; no automatic remaining runs, retuning, UI, B/C80, Efficiency,
production promotion or Performance freeze. Historical VIS-1/1R and Task007 evidence preserved.

---

# Current handoff — Task007D-VIS / VIS-1R prerequisite recovery

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW` — bounded recovery only. Exactly one fresh
2 s A recovery and one fresh 2 s C70 completed; no long run, VIS-2/3/4 or Efficiency work.
**Tested revision:** clean main `c6990572045e61ee443dc715de9e8c44396e5b41` for both workers.
No executable, test, fixture or core changes. Delivery adds this prepend, the
[recovery report](TASK007D_VIS1R_RECOVERY.md) and [compact evidence](task007d/vis/vis1r/verification.json);
its exact commit SHA/verified URL follow push.
**Prerequisites:** 30 fresh adapter/serialization tests pass (15.41 s); 384 unaffected earlier
cases reused after source/dependency/environment/fixture audit. All 13 VIS Python files pass
Ruff lint/format. Full regression remains deferred to separately authorized VIS-4.
**Complete workers:** A and C70 exit 0, each passes all 19 exact C3 comparison groups,
19/19 release forecasts to NMPC inputs and independent 19/19 saved-JSON forecast checks.
Actual observed process thread counts [1], Accelerate SINGLE configured. Raw, segments,
release contexts, summary, analysis and complete apex-run packages are present and validated.
Source unchanged during both workers; no scientific/chronology gate issue. Minimum center
clearance 0.437314 m both; minimum reserve A 0.667 s / C70 0.635 s; C70 imposed-history misses 0/19.
**Correction/preservation:** Original failed A attempt and all historical evidence remain intact.
Previous prose counted 20 comparison groups; retained/current JSON contain 19, all passing.
No physical outcome changed. An audit setup inventory oversight was resolved before launch;
no new scientific/test failure or runtime repair. Full hash and preservation records retained.
**Limitations:** No complete lap or new measured campaign; no performance superiority claim.
Host durations do not control this imposed-delay run. Native observations are bounded samples,
not embedded real-time certification. Workbench ingestion/final interface acceptance is pending.
**Next review:** Recommend resuming the previously specified six-run VIS-1 campaign after explicit
Engineering Review authorization under the unchanged protocol. This recovery does not launch it.
No automatic VIS-2/3/4, new track, UI, retuning, production promotion or Performance freeze.

---

# Current handoff — Task007D-VIS / VIS-1 WORK and Workbench addendum

**Stage/status:** **BLOCKED — partial WORK, Engineering Review required.** The requested
`WORK_COMPLETE_PENDING_REVIEW` exit is not achieved. No long run or new measured campaign began.
**Revision:** Base main `d55d7b299217d6b62efc90cb525c2493224a7cca`; run source and corrected
export delivery source are separately hashed in [evidence](task007d/vis/vis1/evidence/verification.json).
Exact delivery SHA/URL follow commit and push. Core, fixtures and historical research scripts are unchanged.
**Files:** New scripts/task007dvis/, strict launcher, test_vis_exports.py;
[results](TASK007D_VIS1_RESULTS.md), [reproduction](TASK007D_VIS1_REPRODUCTION.md),
[apex-run/0.1.0](APEX_RUN_INTERFACE_0_1_0.md), compact evidence/four packages, ADR-162 and this prepend.
**Tests:** 410 prerequisite passes before simulation; final affected adapter suite 30 passes
(414 distinct applicable cases including unchanged prerequisites), zero test failures/skips.
Scoped Ruff lint/format pass on 13 files. Full numerical regression remains deferred to VIS-4.
**Execution:** Initial pre-simulation comparison rejected JSON [] versus live (); corrected and
focused-tested without changing values. Sole physical parity_A run completed 2 s and matches all
20 retained C3 comparisons exactly, including states, controls, packets, NMPC inputs and RK4 segments.
It then failed exporting NumPy arrays in detached release contexts. Raw/segments and failure logs retained.
**Stop/missing evidence:** Writer corrected and tested, but no racing rerun. Release contexts,
observed native thread counts and worker timer/summary were not saved; do not invent them or claim a
complete worker pass. C70 parity and all six long runs are NOT EXECUTED. Launcher remains blocked.
Saved A trace has zero boundary/solver/chronology failures, minimum center clearance 0.437314 m,
slack 9.09e-11 m and reserve 0.667 s; no full lap or A/C70 performance conclusion.
**Addendum:** Four retained-evidence candidate packages pass adapter validation, including C70
miss/old authority, censored request tail and empty channels. Source identity/partial event ordering,
provenance, nulls, coverage and hashes are explicit. Workbench ingestion/final acceptance pending;
no UI or request observer. No paired figures generated without paired scientific evidence.
**Next review:** Review failed prerequisite/export correction and authorize its continuation if
appropriate; do not bypass source/predecessor gates or silently add a parity rerun. No VIS-2/3,
new track, B/C80, retuning, production promotion, Performance freeze or Efficiency work.

---

# Current handoff — Task007D-VIS / VIS-0

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW` — planning/documentation only. VIS-1–4 remain
unstarted; no controller, scheduler, predictor, fixture, test or UI implementation is authorized
by this delivery. A remains the reference/intended synthetic Performance direction; C70 is experimental.
**Revision:** Audited clean main `f072052cd4481df6d987deb6d8d721f1b1b99cb2`; underlying scientific
source `935e98b7af6c2fda8458551f1fbcbddb3bf8932d`. Exact delivery SHA/URL follow commit and push.
**Files:** [Protocol](TASK007D_VIS_PROTOCOL.md), [reuse audit](TASK007D_VIS_REUSE_AUDIT.md),
[Workbench schema proposal](TASK007D_VIS_WORKBENCH_CONTRACT_PROPOSAL.md) and this prepend only.
**Proposal:** Per authorized track, two 2 s parity runs plus six long runs: one controlled A/C70
pair and two fresh measured pairs with opposite orders; 5 ms imposed codriver throughout.
Two seam crossings obtain one complete lap after the initial rolling partial traversal; 80 s cap.
Controlled planner pattern 35/55/45/ 25 ms is inherited from C3, explicitly synthetic. Estimate
18–30 minutes of long runs and 1.5 GiB allocated disk per track; these are extrapolations.
**Reuse/gaps:** Runtime already supports A/C70 and laps. Need later research-only worker, lap-aware
gate/window/export adapters; current short gate accepts duration only, final crossing state may be
available only in recorded step brackets. Holdout needs fixture-specific GP anchor/path adaptation
and independent corridor/intersection checks. No core repair or new track was made.
**Checks:** Source/API/CLI/test paths, local Markdown links/structure, fixture/source hashes,
diff/changed-file scope and preservation audit. All 629 other baseline tracked files and all
11,362 prior raw-result size/mtime entries remain unchanged; old handoff retained verbatim below.
**Deferred:** All pytest/Ruff execution, simulations, measured runs, fixture generation, plots/video
and broad verification. Existing CX 709-pass verification is inherited, not a VIS test run.
**Open decisions:** Review matrix/resources and measurement policy, then authorize a bounded VIS-1
implementation. Workbench schema remains proposed: request-tail coverage and optional channels
need its separate review; no UI work or inter-chat messaging occurred. External five-document
package links are not established. Holdout generation/racing requires successful VIS-1 review and
separate VIS-2 authorization. No architecture promotion, Performance freeze or Efficiency work.

---

# Current handoff — Task007D-CX formal VERIFICATION

**Stage/status:** `VERIFIED_AWAITING_ACCEPTANCE` — Studies 1 and 2 only.
**Reviewed scientific revision:** `935e98b7af6c2fda8458551f1fbcbddb3bf8932d`, clean main at start.
This delivery changes verification documentation only; exact delivery SHA and verified GitHub URL
are supplied after push. The reviewed executable code, assertions, fixtures and scientific evidence
remain unchanged. See [formal report](TASK007D_CX_VERIFICATION.md) and
[manifest](task007d/cx/formal/verification.json).

**Tests:** Full suite once: **709 passed, 0 failed/errors/skipped, 597.59 s**; 31 integration,
3 regression and 675 unit cases. Includes **226 focused cases across 13 relevant modules**, all
13 CX tests. Ruff check/format pass on eight CX Python files. Full verbose log, all phase durations
and JUnit retained at results/task007d/cx/formal_935e98b/; compact per-test totals committed.
**Evidence:** Current-source retained C1 packet replay matches the reviewed reuse audit exactly.
All **51 rebuilt table files and ten figures are byte-identical**. Independent raw audit reproduces
all timing distributions/counts, 602 causal-match records, 13 misses/recoveries and retained
120.735/337.787 ms tails. No new measured experiment or scientific run was launched.
**Preservation:** All 627 reviewed tracked files unchanged through testing/audit; all 11,283 prior
raw size/mtime records preserved, with relevant raw SHA256 matches. Core/configuration/fixtures
also match pre-WORK revision 77ba86f. Historical handoff/evidence remain intact.
**Discrepancies:** Historical WORK metadata counted 14 focused files; its command lists 13.
A temporary audit reader assumed a fixed-only field existed in variable A; optional-schema reading
was corrected in a separate local reader. Original reader/error log preserved. Sandbox font-cache
warnings produced no figure difference. No reviewed test/scientific failure or code remediation.
**Files:** This handoff; TASK007D_CX_VERIFICATION.md; docs/task007d/cx/formal/verification.json
and test_durations.csv. No modifications to the reviewed results, scripts, tests or historical data.
**Conclusion/next decision:** WORK conclusions reproduce; no production winner or Performance
freeze is established. Primary APEX acceptance remains pending. Study 3, full-lap research,
Efficiency, B/lightweight reinvestigation and later phases remain unexecuted and unauthorized.
Stop after this documentation commit/push; no outstanding Studies 1–2 verification check remains.

---

# Current handoff — Task007D-CX Studies 1–2

**Stage/status:** `WORK_COMPLETE_PENDING_REVIEW`. Studies 1–2 only; no Study 3, final
architecture selection, Performance freeze or Efficiency work.
**Revision:** Experimental core/base `77ba86f28e24d2780d01b5b0058e5405dde3d6ec` on main;
existing runtime/fixtures remain unchanged. Per-worker source/environment hashes and final WORK
hashes are in [provenance](task007d/cx/tables/provenance.json) and
[verification](task007d/cx/verification.json). Delivery SHA/verified GitHub URL follow commit/push.

**Files:** New scripts/task007dcx/, launcher and focused test; supplied specification preserved
as TASK007D_CX_SPEC.txt; [protocol](TASK007D_CX_CLOSURE.md),
[39-section results](TASK007D_CX_RESULTS.md), [reproduction](TASK007D_CX_REPRODUCTION.md),
compact tables/ten figures; this handoff, ADR-161 and roadmap. No controller/scheduler edits.
**Gates/tests:** 225 prerequisite focused passes before experiments; final 13 CX analysis cases
pass; Ruff check/format pass on eight new Python files. All 32 fresh runs pass scientific gates,
602/602 causal runtime A forecasts match NMPC inputs, observed process threads [1]. Complete
regression/acceptance intentionally deferred to formal VERIFICATION on the reviewed revision.
**Experiments:** Two fresh variable-A jitter histories; two retained C70 histories reused after
exact causal replay (85/87 source hashes match; accepted urgent-bookkeeping differences inactive).
Ten fresh 2 s gamma2 measured repetitions EACH A/C70/C80, sequential SINGLE; codriver delay
imposed 5 ms. All outliers retained. No rejected/censored handoff or physical/model/solver failure.
**Findings/failures:** Fixed C70 suppresses matched jitter to numerical scale. Actual fixed misses:
C70 10/189 (5.29%), C80 3/185 (1.62%); max preparation 120.735/337.787 ms. All 13 recover;
minimum recorded reserve 0.501/0.304 s versus A 0.655 s. Mean steering TV and all six tracking
RMS improve, but heading TV/peak worsen and C70 has a worse lateral outlier. Intermediate
portable test setup failed on a missing fixture diagnostic; original log retained, fixture
corrected, no runtime/scientific repair or experiment rerun.
**Artifacts:** docs/task007d/cx/ compact evidence; ignored raw/logs results/task007d/cx/.
Prior historical tracked evidence and raw files preserved; user spec renamed without byte changes.
**Next review:** Recommend D, INSUFFICIENT EVIDENCE — DO NOT FREEZE TIMING ARCHITECTURE.
Review C70 quality/response versus C80 miss reliability/tail cost; strict unique-winner Study 3
trigger is not decisively met. Decide formal verification and any separately authorized Study 3.
No automatic next work; A remains reference/default, C experimental, B unused.

---

# Current handoff — workflow efficiency update

**Stage/status:** `VERIFIED_AWAITING_ACCEPTANCE` — documentation-only single-stage delivery.
**Base revision:** `44e0471680bb22ea1ee790173d1f2481a905f386` on `main`.
The checked documentation diff belongs to the delivery commit; its exact SHA and verified GitHub
URL are reported after commit/push. No numerical implementation revision has changed.

**Files:** `AGENTS.md`, `README.md`, this handoff, [workflow guide](CODEX_VERIFICATION_WORKFLOW.md)
and [test guide](CODEX_TEST_GUIDE.md).
**Gates/checks passed:** Documentation consistency, 17 local links, 45 referenced test files and
example node, Markdown formatting, exact five-file scope and `git diff --check`. All 543 other
tracked files retain their SHA256; all 11,046 prior raw-evidence size/mtime records are unchanged.
Original scientific/Git instructions and the historical handoff are retained verbatim.
**Not executed:** pytest, Ruff (no Python changes), NMPC simulations or scientific experiments;
none is required for this documentation-only assignment. Prior Task007D-C numerical verification
remains historical evidence, not a new pass. See its [verification record](task007d/c/amended/verification.json).
**Experiments/failures:** No new experiments; no scientific finding or failed case altered.
**Artifacts:** The two guides above; local check log `/private/tmp/apex-workflow-doc-checks.log`.
**Next decision:** Engineering Orchestrator acceptance of the workflow policy. No subsequent
controller task, experiment or formal numerical verification is authorized by this delivery.

## Compact convention for future handoffs

Prepend one compact current entry; preserve previous entries as history. Use these fields and
link detailed reports instead of copying logs or full scientific conclusions:

| Field | Required content |
|---|---|
| Stage/status | WORK / ENGINEERING REVIEW / VERIFICATION; `WORK_COMPLETE_PENDING_REVIEW` or `VERIFIED_AWAITING_ACCEPTANCE` when applicable, with explicit scope. Report incomplete/blocked gates honestly. |
| Revision | Exact reviewed/tested Git SHA; for precommit WORK checks, base SHA and tested diff/source hashes. Supply delivery SHA, branch and verified commit URL in the final handoff after push. |
| Files | Authorized modified files and separately identified preexisting changes. |
| Scientific gates | Required gates passed, failed or pending; documentation-only scope when applicable. |
| Tests | Commands, counts and log links for executed checks; applicable inherited results with provenance; checks not executed and why. |
| Experiments | Completed, failed, censored or blocked runs and coverage; execution is not scientific acceptance. |
| Failures | Known failures, blockers and stop-gate dispositions; never omit unfavorable outcomes. |
| Artifacts | Compact report/evidence paths and retained raw/log locations. |
| Next review | The exact decision/instruction needed; no automatic next-stage or next-task authorization. |

See the [workflow guide](CODEX_VERIFICATION_WORKFLOW.md) for revision/reuse rules and
the [test guide](CODEX_TEST_GUIDE.md) for focused selections. Standing commit/push and all
scientific stop rules remain binding.

---

# Historical handoffs (retained verbatim)

# APEX handoff — Task007D-C amended fixed-handoff pilot complete; stop for review

Read TASK007D_C_FIXED_HANDOFF.md, the current 36-section TASK007D_C_RESULTS.md and
TASK007D_C_REPRODUCTION.md. Original blocked C0 findings remain verbatim beneath the amended
documents and below this handoff. Baseline main c56e5095105cd1c70649127e246c48ee70c26428.
Final delivery SHA/URL is in Git history and the final response; normal commit/push is authorized.

Primary-approved fixed-only urgent gating is implemented. An off-grid completion at .255 s
leaves urgent demand latched until .260, targeting .330 at +70 ms. Original 155 ms delay means
.330 MISS and .415 late discard, with no cancellation/overlap; startup exhaustion at .400 retains
baseline fallback. The separate 35 ms urgent solve is ready .295 and accepts .330. Latency is
95 ms planner-busy +5 ms grid wait +70 ms offset =170 ms trigger-to-accepted authority. Nominal
priority and repeated-demand coalescing are explicit. Every fixed release/acceptance is on the
global 10 ms grid. Previously pending old-packet commands retain their own application/authority.

`AsyncConfig.fixed_handoff_offset=None` preserves variable default A and old serialized packets.
Fixed mode requires A only, finite 10–100 ms grid-aligned offset, original 100 Hz TVLQR. It uses
unchanged A prediction with the prescribed offset and starts the nominal packet at that target.
Early completed commitments are retained individually until deadline, including overlap of ready
packets caused by urgent release; this does not permit overlapping solves. Late work stays busy,
misses permanently, then discards at completion. The rolling estimator still observes readiness.

C0 initially passed 92 focused tests before racing; expanded final focused set passes 140.
Full regression: **696 passed in 649.73 s (10 min 49.73 s)**. Ruff check/format passes (16 files). First full run's 2/695 failures exposed
legacy offline-reader compatibility with the optional metadata; minimal parser repair and explicit
old/new round-trip coverage resolve it. Initial failure log is retained. Legacy variable physical
fingerprints and all mathematical assertions remain unchanged.

Predeclared nine fresh sequential SINGLE two-second runs completed, all pilot gates clear.
Observed worker threads [1], CPU/wall 0.989–0.997. Every offline release forecast matches the
runtime NMPC state and preceding input exactly (171/171). No new measured repetition campaign.
Historical N8 ECDF n=1543: mean 55.950 ms, p95 = 68.836, max 184.045; exceedance at 50/60/70/80 ms
80.493/22.100/2.787/.324%. This is descriptive Mac evidence, not a real-time guarantee.

C1: 30 ms steady versus 23/47/61/39 ms jitter, all before 70 ms. Accepted times/IDs match, but
physical states do not match bitwise. Offline unchanged-plant replay proves the first .123 s
readiness splits the .120–.125 RK4 interval; first state difference .125, feedback .130,
forecast/packet2 .200. Max yaw-rate difference 6.93e-9 rad/s; common-grid differences remain.
C2: packet 4 missed .470, discarded .475, never used; old plan 3 continues until plan 5 .570.
Reserve min 0.605 s; lateral tracking RMS/steering TV worsen modestly, retained in the report.

C3 gamma 2.0/1.8: variable versus fixed 70/80 under identical 35/55/45/ 25 ms readiness and 5 ms driver.
All 76 fixed C3 commitments accepted; no unexpected misses, boundary/slack/model/solver/fallback
or chronology gate. All six tracking RMS values improve, but peak heading error worsens. At 70 ms,
steering TV falls 22.2%/6.36%; 80 ms increases gamma 1.8 steering TV 2.45%. Actual heading TV rises
for both offsets/demands. Minimum recorded clearance stays 0.437314 m at the common initial state;
no clearance improvement or swept-body guarantee. Minimum reserve variable/70/80 is 0.667/0.635/0.625 s.
Variable authority latency 35–55 ms versus 70/80 ms; TVLQR continues throughout waiting.
C3 changes forecast target AND scheduler, so scheduling alone cannot explain the differences.

Recommend 70 ms as leading bounded-test candidate with 80 ms reliability comparator, not a
production choice. Review completed-commitment storage and mixed outcomes, then separately
authorize bounded measured deadline feasibility / matched variable C1 jitter control if useful.
No larger campaign or B comparison is launched. A remains default; B experimental;
P0/P1a/P1b unselected; C opt-in research only. No controller freeze, identification, LMPC,
adaptive codriver, opponent or energy work began.

Nine reviewed scientific figures, per-state metrics, protocol, ECDF, cycle/segment CSV and
provenance: docs/task007d/c/amended/. Raw archives remain ignored in results/task007d/c/amended/.
All 10,928 prior result size/mtime records and all 76 prior Task007D raw SHA256 values are unchanged; 452 of 460 old tracked files remain byte-identical, with only the eight authorized existing source/document files changed.

**STOP AFTER TASK007D-C. Await Secondary APEX / Engineering Orchestrator review.**

---

# Historical original C0 handoff (retained verbatim)

# APEX handoff — Task007D-C BLOCKED at C0 urgent-grid contract; stop for review

Read TASK007D_C_FIXED_HANDOFF.md, the 36-section TASK007D_C_RESULTS.md and
TASK007D_C_REPRODUCTION.md. Started on clean main
3564bb394c7f49cf430d6f0f976bea153a5da822. No runtime source, predictor, packet schema,
controller mathematics or production defaults changed. Delivery SHA/URL is in Git history and
the final response under the standing commit-and-push workflow.

C0 reproduced an explicit assignment stop gate with the existing isolated StraightPlanner,
straight chart and real NumPy plant: plan 1 releases at 0.100 s, an urgent request latches at
0.160 s while busy, and completion at 0.255 s immediately launches urgent plan 2. Every eligible
10–100 ms grid-aligned offset retains the 5 ms phase error; +70 ms gives target 0.325 s.
Existing immediate urgent release, exact release-plus-offset takeover and global 10 ms alignment
cannot all hold. A late fixed deadline would not cancel the running solve, so discarding its
result at completion does not remove the urgent-release conflict.

No workaround was applied: no rounding, deferred/suppressed urgent work, cancellation or parallel
solve. C0 fixed-mode implementation/tests remain incomplete; ECDF selection, C1 jitter, C2 miss,
C3 racing comparisons and all nine figures are NOT EXECUTED. Full regression is deferred because
it includes NMPC/multilap integration and C0 must clear before those simulations. This is not a
negative finding about fixed scheduling's physical performance; no such comparison occurred.

Verification: 68 focused tests passed (4 new conflict tests plus 64 retained), including the
unchanged pre-D2 default-A fingerprints. Scoped Ruff lint/format passed. Compact C0 provenance,
all-offset grid arithmetic and preservation evidence are under docs/task007d/c/. Ignored raw
unit-fixture chronology is under results/task007d/c/c0_urgent_grid/. All 451 other preexisting
tracked files, all 10,926 prior result size/mtime records and all 74 D3/D4/D5/D-P raw hashes
remain unchanged. Existing negative outcomes and figures remain preserved.

Required Engineering Orchestrator decision: revise the off-grid urgent contract. One candidate
for explicit approval is fixed-mode-only queued urgent release on the next global driver tick,
with pending solve/busy rules preserved. This changes urgent latency by up to one tick and was
NOT selected or implemented. Alternatively revise the exact-offset or grid-alignment condition.
After that review, resume C0 before C1–C3; no deadline candidate is selected yet.

A remains default; B experimental; P0/P1a/P1b not selected. C is not implemented in this blocked
delivery. No System Identification, LMPC, adaptive codriver, opponent/energy work or final profile
freeze began. **STOP AT C0. Task007D-C remains BLOCKED. Await Engineering Orchestrator review.**

---

# APEX handoff — Task007D-P offline prediction study complete; stop for review

Read TASK007D_LIGHTWEIGHT_PREDICTION_STUDY.md and compact docs/task007d/p/ (three figures,
per-state/input tables, benchmarks and provenance). Started on clean main
b1ab2205b1de0ff7a425de7adf68f7a1a376fbc3. Delivery SHA/URL is in the final report and Git
history under the standing commit-and-push workflow. No production code or old study changed.

A/P0/P1a/P1b/P2 were evaluated on 190 retained release contexts: 152 D4 and 38 supplementary
D3 gamma2, keeping A/B-controlled histories separate. All 950 forecasts are comparable; zero
failures, target exclusions or predicted center-boundary crossings. A/P2 reproduce 380/380
retained state/control outputs exactly. There are 170 node targets and 20 interior targets
(the first two releases per history); truth remains 180 recorded events and 10 labeled RK4
reconstructions. No new physical simulation or solver run occurred.

P1b uses existing TVLQR RK4 Jacobians and stored four-state gains in [e_y,e_psi,vy,r] order,
with constant speed/progress errors. It is an ideal unsaturated error approximation, omitting
nominal-flow defect, known-input forcing and delay/cross-coupling; it is not a validated
six-state predictor. All lightweight methods include causal committed-input replay and feasible
ideal future feedback, but their state/input pair is not guaranteed jointly dynamics-consistent.

Five fresh sequential SINGLE predictor-only workers measured 960 warm calls per method.
Median wall ms: A 7.394, P0 4.319, P1a 4.303, P1b 4.607, P2 8.986. Complete costs include
preceding-input preview and domain checks. P1b also needs 10.838 ms cold Jacobian compilation;
context matrix evaluation remains in each warm call. Observed worker threads [1], batch
CPU/wall about 0.999. Historical total preparation is about 61–67 ms; the 2.8–4.7 ms savings
are modest, not a controlled measurement of total preparation improvement.

Lightweight accuracy is substantially worse. R4_A lateral RMS A/P0/P1a/P1b/P2 is
0.000245/0.009417/0.009621/0.007084/0.000129 m. P1b yaw RMS is 1.26042 rad/s, versus
0.125324 A and 0.086552 P2. P1a sometimes improves P0 but does not dominate; later releases
remain weak. Near R4_B's clearance excursion, P1a/P1b lateral errors reach centimetre scale.
D5's retained B minimum clearance 0.102185 m and 0.022185 m remaining synthetic margin are
unchanged. Offline prediction accuracy does not establish closed-loop safety.

Verification: 89 focused tests (27 new, 62 retained) passed; scoped Ruff lint/format passed.
Three PNGs regenerate identically within the same environment and were visually reviewed.
Numerical exports reproduce byte-for-byte. All 430 other preexisting tracked files are
unchanged, as are all 61 D3/D4 file hashes and 10,912 prior result size/mtime records. Only
ignored results/.DS_Store metadata changed during the task; it is neither evidence nor staged.
Raw D-P results stay ignored; compact review artifacts only are committed.

Recommendation: none of P0/P1a/P1b for immediate closed-loop testing or Architecture C
integration. P1a is the simplest candidate for a separately authorized offline consistency
investigation if desired; do not silently invent missing dynamics. Keep A default and B
experimental. **STOP AFTER D-P. Task007D remains incomplete. Await Engineering Orchestrator
review. No Architecture C, production integration or further campaign is authorized.**

---

# APEX handoff — Task007D-D5 offline forensics complete; stop for review

Read TASK007D_D5_CAUSAL_REVIEW.md and compact docs/task007d/d5/. D5 analyzes retained D4
records only: no new forecast, solver/plant execution, campaign or controller/runtime edit.
Started on clean main feb7c706f3f4b16d2a50240f151070b57e9cf50e. Delivery SHA/URL is in the
final report and Git history under the standing commit-and-push workflow.

R4 minima reproduce exactly: A 0.22866129128417373 m at 1.865 s, s=11.454454794338089 m;
B 0.10218470460178081 m at 1.890 s, s=11.537880251173657 m. Both are right-limited in the
synthetic long_straight, with constant 0.55 m half-widths. B leaves 0.022184704601780805 m
beyond the unchanged 0.08 m margin. At B's minimum time the gap is -0.129529941 m; nominal
position contributes -0.129652013 m, tracking difference +0.000122072 m. At matched progress
the gap remains approximately -0.127621029 m. Width/progress alone do not explain the loss.
Nominal starts inherit the diverging physical states: this algebra does not prove a unique
upstream cause or a newly unsafe packet. Plan 18 inherits an already large lateral gap.

First chain verified: identical release context at 0.100 s, differing predicted x0/previous
input and optimized packet 1, acceptance at 0.160 s, acceleration split at 0.175 s, state
split at 0.180 s. Steering stays identical until the packet-6 request at 0.700 s applies at
0.715 s; subsequent heading/lateral separation grows. Full NLP/warm-start/internal forecast
traces are unavailable, so causal attribution to a single release remains unresolved.

Low-latency release 2 dominates aggregate A squared errors. Later B heading/lateral RMS
worsens in R1/R2/R3 on both host histories. Worst added absolute errors across those histories:
0.00229321 rad/s yaw, 0.000140944 rad heading, 0.0000128980 m lateral. These are above roundoff
but small absolute errors; ratios alone do not justify predictor changes. Unknown future
latency cannot explain zero-latency R1; held-curvature approximation/error cancellation is
a hypothesis, not an established cause. The large R4 clearance loss is a separate risk.

Verification: 15 focused offline tests pass; scoped Ruff lint/format pass. Export is byte-
reproducible. All 1,400 driver references, 152 handoff residuals and 152 retained active
forecast inputs match exactly; no chronology issue. All 40 D4 files retain SHA-256, all
10,913 prior results retain size/mtime, all other 417 prior tracked files are unchanged.
No raw archives committed. Existing D4 scientific gates remain clear; synthetic recorded
clearance does not certify continuous-time body safety or physical vehicle validity.

Recommendation: retain A default and B experimental. A separately authorized bounded C
investigation is scientifically reasonable, including legacy A to isolate fixed-handoff
effects. Do not select B automatically. A common-release checkpoint with full optimizer and
tracker traces is the minimum next diagnostic for causal attribution; it was not executed.
**STOP AFTER D5. Task007D remains incomplete. Await Engineering Orchestrator review.**

---

# APEX handoff — Task007D-D4 complete; stop for review

D4 ran exactly eight sequential SINGLE synthetic N8/gamma2 pilots, two seconds each:
A/B at planner/codriver delays 35/0, 35/5, 60/5 and 60/15 ms. Reused D3 35/15 ms evidence
without rerunning it. Read TASK007D_AB_TIMING_SENSITIVITY.md and docs/task007d/d4/.
Only pilot CLI/worker delay plumbing and offline analysis/tests were extended; all src/
modules, controller mathematics, estimator, scheduler and production defaults are unchanged.

There are 152 new comparable release contexts: 38 pending due-now, 114 future-pending,
zero no-pending. All active shadow forecasts exactly reproduce runtime NMPC inputs;
no forecast failures or missing targets. Existing isolated no-pending tests still pass.
All six aggregate RMS errors improve in every regime and both host histories, including
when the first runtime release is excluded. Thus aggregate benefit is not restricted to
15 ms driver latency or skipped ticks. This does not establish per-release superiority.

Important adverse findings: low-latency heading/lateral errors worsen on most later releases;
release 2 dominates their aggregate A squared error. An explicitly post hoc releases 3–19
check reveals RMS deterioration in several low-latency channels. R4-B minimum center
clearance falls to 0.102185 m from A's 0.228661 m, leaving only 0.022185 m above the frozen
0.08 m tracking margin, despite improved tracking RMS. No gate triggered, but this material
clearance loss must not be hidden by the favorable prediction averages.

All runs have common recorded coverage 0–1.995 s, 19 accepted handoffs, zero rejected packets,
boundary observations, solver/model failures, exhaustion or fallback; slack <9.1e-11 m.
Planner misses are zero; driver busy ticks are 0 for 0/5 ms and 100 for 15 ms. Readiness/target
mismatch is 18 ms (35 ms planner) or 43 ms (60 ms planner) initially, then zero. Accepted
handoff continuity and aligned prediction errors remain separate. First state divergences
occur at 0.145/0.150/0.170/0.180 s for R1–R4, after accepted packet authority and application.

Verification: 133 focused tests passed in 7.94 s (17 new plus 116 retained), scoped Ruff checks
passed, and repeat export is byte-identical. Raw evidence (~10 MiB) stays ignored under
results/task007d/d4; compact per-state/phase/timestamp data and source hashes are committed.
D3 and all historical evidence remain preserved. Started on clean main
784e86ff0aceb5f779b475fdfb6cf7d0d94912ec; delivery SHA is in the final report/Git history.

Recommendation: keep B as a research candidate, not yet the selected Architecture C predictor.
Authorize a separate bounded causal audit of low-latency release 2/3 regressions and R4-B
clearance loss before any refinement or adoption. **STOP AFTER D4.** Task007D is incomplete;
no Architecture C, production-default change, full lap or measured campaign is authorized.

---

# APEX handoff — Task007D-D3 complete; stop for review

D3 adds opt-in detached release capture and offline same-target A/B scoring. Architecture A
remains the default. No predictor, controller, plant, event scheduling or packet-authority
policy changed. Read `TASK007D_AB_PILOT.md` and compact `docs/task007d/d3` evidence.

Four sequential SINGLE imposed-delay pilots (gamma 2.0 and 1.8, A/B, 2s each) passed the
scientific stop gate. Fixed planner 35 ms/driver 15 ms gives 19 comparable pending releases per
run (76 total); no forecast failures or excluded targets. Offline active forecasts exactly
match runtime NMPC inputs. B reduces all per-state RMS values on each separate host history,
including about 47% yaw rate and 69% heading/lateral-offset error. Worst vx error can increase;
this is short synthetic pending-heavy evidence, not a universal or physical-validation claim.

Common physical coverage is 0–1.995 s. Zero observed boundary crossings, solver/model failures,
handoff rejections or authority issues; max slack <9.1e-11 m, reserve >=0.67 s. Imposed driver
latency causes 100 busy ticks per run; planner busy misses are zero. First forecast difference
is at 0.1 s, handoff 0.135 s, applied acceleration split 0.155 s, first state split 0.16 s. Timing and
per-state handoff-continuity diagnostics are separate from aligned target prediction errors.
Each run has 18 recorded targets and one labelled RK4 reconstruction, with zero bracket closure.

Verification: 116 focused tests passed in 7.40 s; scoped Ruff check/format passed. Capture on/off
preserves exact physical/solver/event/RK4 channels; old default-A fingerprints remain valid.
An initial gamma 1.8 fixture-path failure occurred before simulation and is preserved separately
from the successful retry. Raw ~4.8MiB is retained under results/task007d/d3; only compact
review evidence is committed. No prior B/C/C-R evidence was modified.

D3 started from clean main b27c0465f3cb1a13ad20152c17bcfadb37c2a8c4. Delivery SHA/URL is in
the final report and Git history under the standing commit-and-push workflow.
Recommend review followed by a separately authorized short A/B timing/coverage matrix,
including no-pending cases. **STOP: Task007D is not complete. Do not start Architecture C,
full racing or measured repetitions without the next Engineering Orchestrator instruction.**

---

# APEX handoff — Task007D-D2 complete; stop for review

Updated 2026-10-09. D2 integrates the existing committed-prefix predictor into
`AsyncRunner`/`TrajectoryPlanner` behind `AsyncConfig.committed_prefix_prediction=False`.
Only a real boolean is accepted. Explicit True enables Architecture B with the same
estimated target and variable-availability handoff; Architecture A remains the default.
Normal/urgent releases capture applied input, last application and any pending request/time
after the current codriver tick/skip. New same-time zero-latency work stays pending.
Startup, event ordering, model/RK4, packet acceptance, fallback and NMPC remain unchanged.

Read `TASK007D_COMMITTED_PREFIX_CONTRACT.md` for the D2 interface, telemetry and verification.
The existing readiness-state mismatch is not an aligned handoff error. Incompatible B
planner signatures fail explicitly; legacy planners still work when B is disabled.

Verification: 101 focused tests passed in 4.51s (16 D2 plus all 85 D1/related tests).
Default/explicitly disabled A exactly match the pre-D2 physical/chronology/solver-input
fingerprints. B capture, pending/zero-latency/urgent order, causal inputs, repeatability,
startup and buffer-authority cases pass. Scoped Ruff check/format passed. No measured
campaign was active before testing; no laps, benchmark repetitions or old-result exports ran.

Standing GitHub workflow is now in AGENTS.md: commit and push authorized verified work,
preserving unrelated changes; report SHA/branch/URL only after successful push verification.
This supersedes older commit-permission notes below. D2 started on clean main at
`4a7026eac13e2a5d976a0dfb2a6756dfa5de6afb`; delivery commit identity is in the final D2 report
and Git history. No force push or history rewrite is authorized.

STOP for Engineering Orchestrator review. Task007D is not complete; Architecture C and major
timing experiments remain excluded. Recommend a separately bounded review/validation plan
for A/B before any fixed-handoff implementation. Prior handoffs are retained below.

---

# APEX handoff — Task007D-D1 complete; stop for review

Updated 2026-10-09. Only D1 is implemented and verified. Task007D is not complete.
`ActuationPredictor.predict` now accepts optional immutable `CommittedControlPrefix`
release-known actuator state. It replays the one already-pending application with the
existing elapsed-time steering clamp, skips busy forecast ticks, then resumes causal
ideal-timing TVLQR forecasting on the release-active packet. At the target, due committed
applications precede return; same-time new feedback follows handoff and is excluded.

Read `TASK007D_COMMITTED_PREFIX_CONTRACT.md` for fields, capture phase, endpoint semantics,
causal limits and proposed later integration. `TASK007D_CURRENT_TIMING_AUDIT.md` remains
the pre-D1 audit. No AsyncRunner/planner wiring, Architecture B/C activation, fixed handoff,
model, cost, horizon, solver, packet, buffer, default or prior-result change was made.

Verified: 85 focused tests passed (37 new committed-prefix cases plus existing tracker,
async chronology and diagnostic timing cases); scoped Ruff check/format passed. Exact
pre-D1 golden outputs pass; four short comparisons against unchanged AsyncRunner pass.
No active measured campaign was found before testing; no laps or benchmarks were run.
Preexisting work remains in this dirty tree. Do not commit unrelated changes.

Next: Engineering Orchestrator review, then a separately authorized D2 opt-in integration
capturing applied/pending command state at planner release. Do not implement it automatically.
The accepted review candidate remains N8/dt0.1s/lambda0/gamma2 with frozen weights and TVLQR;
production defaults remain unchanged. Earlier C1–C4 handoff is retained verbatim below.

---

# APEX handoff — Task007C C1–C4 ready for final review

Updated2026-10-08. Task007C C1–C4 is COMPLETE and stopped for user review. Scientific experiments, reports,
physical-chronology checks and the inventory are complete. No experiment worker or measured
campaign remains active. No further implementation is authorized before this review.

## Start here

- `TASK007C_RESUMED_RESULTS.md`: original48-section scientific report, four-axis comparison,
  recommendation and bounded provisional operating-point evidence.
- `TASK007C_ARTIFACT_INDEX.md`: verified absolute links to reports, dashboards, sector zooms,
  physics plots, measured distributions, failures and raw evidence.
- `TASK007C_RESUMED_REPRODUCTION.md`: exact executable commands and finite-history rules.
- `TASK007C_MEASURED_RESULTS.md`: every measured run, outcome, coverage and distribution.
- `TASK007C_SUSTAINED_CONFIRMATION.md`: exact N6/N8 parity and24 separately reported lap segments.

Current user brief: attachment `6fa32293-b32a-4ccb-9110-ac5a34e1787d/Pasted text.txt`.
Original detailed brief/48-section requirement: `f3aef931-588b-4af1-be06-3450fc5a54cf/Pasted text.txt`.
Original Task007C gate-stop reports are historical; Task007C-R passed, and C1–C4 have now run.
Do not restart the grids or reopen the old gate as if this work were still unexecuted.

## Recommendation for review, not a production change

Retain alpha_vy=alpha_r=1, lambda0, dt0.1s and frozen100Hz TVLQR. Extend horizon only.
N8/gamma2 is the stronger current end-to-end review candidate: five measured completions,
heading TV8.179–8.417rad, tracking ey RMS1.261–1.307mm, measured planner mean55.52–56.47ms,
p95 68.15–69.57ms, planner demand0.554–0.560core-s/s. Minimum measured reserve0.570s.
No observed boundary/solver/fallback failure in those five runs. Occasional deadline misses
and frequent smaller steering corrections remain; do not claim perfect smoothness or a
hard-real-time guarantee. The demonstrated gamma2 point is not a certified continuous envelope.
Adjacent controlled N8 gamma1.8/1.9 results support review; N8 gamma2.1/2.2 lacks measured evidence.

N6 is the smaller broadly promising mathematical extension, but one of five measured gamma2
runs exhausted its trajectory. Its five gamma2.2 completions cannot erase that failure.
Gamma2.2 N6 also worsens on the third smooth sustained lap. Keep it as upper stress evidence,
not the fastest automatic envelope selection. All production defaults remain unchanged.

## Completed evidence

- C1:16 baseline fixed/smooth cells at gamma1.5–2.2 plus6 informative lambda2 screens.
- C2:36 initial grid cells plus4 follow-ups. Half-vy and weakened yaw costs are not robust.
- C3:18 primary horizon cells plus gamma1.9 and gamma2.2 supplemental coverage.
- C4:30 static-weight cells; nonmonotonic, chronology-dependent effects; no justified gate.
- Gamma2 retained-history matrix:25 records, including the rejected half-vy and lambda4 cases.
- Gamma2.1 matrix:15 records; gamma2.2:7 records (N6 five histories, N4 fixed/smooth stress).
- Fresh measured:20 records, five per gamma2 N4/N6/N8 and gamma2.2 N6. N4/N8 gamma2 and N6
  gamma2.2 each complete5/5; N6 gamma2 completes4/5. No unfavorable run is discarded.
- Eight sustained cases all complete three crossings without boundary/solver/fallback/deadline
  failures. First crossing starts at s_abs=1m; only the next TWO are complete geometric laps.
- Exact fixed N6/N8 repeats pass across physical/NLP channels; candidate control offsets use6(N+1).
- Four0.8s zero/injected checks pass physical chronology. Injection150ms planner/ 25ms driver
  yields4 planner/53 driver misses each, moving physics and application staleness.
- Native backend audits observe max1 process thread, N6/N8 CPU/wall0.9970/0.9993.
- Internal physics and measured worst-case dashboards/phase portraits exported and inspected.
- 533 full regression tests passed before later diagnostics;13 ablation tests,27 DARE checks,
  three current physics/extraction tests and Ruff checks passed. Runtime mathematics unchanged
  since those checks. `regression.log`, `focused_tests.log`, `physics_tests.log` retain evidence.

The measured all-formulation common prefix is1–97.042m because N6 failed before technical
entry. Do not compare its shorter whole-record TV with completed rolling segments. Common
progress tables and whole-record failure counts are separate. No finite trace is extended.

## Retained failures and causal check

Five formulation boundary rejections remain: baseline2.2 fixed (44 samples), combined(.25,.25)
fixed (159), zero-yaw smooth (62), half-vy E (59), lambda4 F (100). The latter two have unsafe
nominals, material slack and local position error below0.010m; no solver/deadline failure.
All are hash-bound in `reviewed_failures.json`; do not measure the rejected alpha/lambda variants.

Measured N6 gamma2 repetition00 stops at18.756621s outside the baseline fallback domain.
Pending plan182 succeeds in13 iterations but uses593.021ms wall versus118.649ms CPU; its
availability18.793021s exceeds the old trajectory end. Physics advances3.1085m during the
observed pending interval.5 planner/6 driver misses, no boundary or solver failure.
The wall/CPU gap's OS cause is unresolved; never discard it as a presumed external outlier.

Replaying that exact recorded history reproduces N6's physical and NLP channels exactly.
Transferred N8 remains valid until driver trace exhaustion18.760s, with0.196621s reserve and
no fallback. It is censored before the replacement completes, not a completed recovery test.
`measured_n6_failure_replay_parity.json` and `trace_measured_n6_exhaustion.json` retain evidence.
No invented driver tail or new fixed-handoff architecture was introduced.

## Preservation and finalization

155 formulation records, baseline parity and four latency cases total160 raw cases. The final
auditor PASSED and verified current runtime against case hashes, configurations/fixtures/native mode,
original B/C/CR hashes (675/293/1907 files), and event-level held commands, nonoverlap,
timestamped references and rate constraints. `provenance.json` inventories results/source/docs.
The previous disk interruption affected derived exports; raw evidence was verified and exports
regenerated. No prior results were deleted. Last checked free space was about7GiB.

Only approved alpha weights and compatible terminal construction change runtime mathematics
relative to resumption. Earlier task changes were already present in this dirty checkout.
Do not revert preexisting changes or commit without a new request.

## Deferred work: stop here

Review the48-section report and the horizon-only recommendation before further implementation.
No adaptive codriver, LMPC, Planning redesign, online SI, energy or opponents are authorized.
After formulation review, compare current variable availability, committed-control-prefix MPC
and fixed future30/40/50ms handoffs on the10ms codriver grid; document-only so far.

AFTER ONLINE SI IS IMPLEMENTED AND ACCEPTED: update the workbench for identified parameters,
spatial maps, uncertainty, residuals, nominal/identified predictions, learned grip and lap
comparisons. Then study estimation cost/scheduling/rate, asynchronous model adoption delay,
HIL/bench execution where available, sensor/actuator latency, missed updates and uncertainty
response. This mandatory future checkpoint remains in `PROJECT_ROADMAP.md`; do not implement it now.

## WB-M1 frozen controller laboratory

`WORK_COMPLETE_PENDING_REVIEW`. Open `Launch_APEX_Workbench_M1.command`.
See [WB-M1 notes](workbench_m1_lab/README.md) for setup, first session and
the single 5 s smoke. Focused independent checks used the matching accepted
prefix and original journals. Manual full-lap execution is exposed within
the scratch bounds and remains unexecuted for this assignment. Pi admission,
physical deployment, SID and new controller research remain outside scope.

## WB-M2 controller microscopes

`WORK_COMPLETE_PENDING_REVIEW`. Use `Launch_APEX_Workbench_M1.command` in the
existing isolated Workbench checkout. The [laboratory notes](workbench_m1_lab/README.md#wb-m2-controller-microscopes)
cover the microscopes, weights, comparison and two 3 s smoke runs. Exact-mode
observations matched the accepted prefix. The two runs used 25.367 s worker
wall. The final lab-only diagnostics containment change was verified without
a further solve. The protected M1 release and historical policy remain intact.

## WB-M3 interactive robustness laboratory

`WORK_COMPLETE_PENDING_REVIEW`. Use the existing Workbench launcher.
[WB-M3 notes](workbench_m1_lab/README.md#wb-m3-robustness-experiments) describe
the high-DPI trace correction, treatment controls, the three developer runs
and prefix comparison limits. The exact baseline was reused from WB-M2.
The rejected timing experiment remains a stopped prefix. No further numerical
run, full-lap exercise, Pi benchmarking or SIRL execution was performed.

## WB-SID offline identification

`WORK_COMPLETE_PENDING_REVIEW`. Run the existing Workbench launcher and open
[System Identification](workbench_sid/README.md). The three bounded smoke cases
demonstrate noise-free stiffness recovery, weak low-slip identifiability, and
noisy independent validation. The frozen M1 wheel, tag, Workbench history, and
prior execution policies remain available. Physical SID and deployment remain
outside this delivery.
