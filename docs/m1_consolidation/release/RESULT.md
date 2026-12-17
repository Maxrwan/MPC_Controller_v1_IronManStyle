# M1 finalization attempt

**M1_FINALIZATION_BLOCKED_SYNTHETIC_ACCEPTANCE.** The standalone wheel passed
package checks and genuinely executed the installed controller. The nominal
closed-loop lap stopped on a consequential activation-continuity failure. The
candidate is unfrozen and no M1 tag was created.

- Candidate source `bde2369bcb0a663eaa3a0d296c5ebecbe4706425` and [standalone wheel](apex_control-1.0.0-py3-none-any.whl), SHA-256 `5affcd4ef2ea70c6837959a7013683b06c6287696655da1320b729a8911a3bb1`. [Content manifest](identity.json) · [Delivery hashes](SHA256SUMS) · [Install and Pi payload retrieval](INSTALL.md)
- Basis is the accepted [selected architecture and CR-NIQ evidence](../README.md), [controller and configuration](../REGISTER.md), [departmental responsibilities](../INTERFACES.md), and [implementation map](../IMPLEMENTATION.md). The original CR-NIQ `CONSEQUENTIAL_ROBUSTNESS_DEFICIT` stands. The prior Pi result remains measured-delay synthetic evidence separate from idle replay timing.

## Integrated synthetic attempt

The actual installed library ran with an explicitly injected, preinstalled
CasADi 3.8.1 IPOPT backend (no JIT) in CPython 3.12.14 on Darwin arm64.
Dependencies were copied from the existing verified local environment into a
clean standalone installation, without sharing repository paths or editable
configuration. The [environment manifest](local-dependencies.json) records
the copied package versions and payload-map hashes. Startup sets supported
thread-limit environment variables and uses threadpoolctl. In this Mac
worker that tool enumerated no pools, so effective native thread count was
unobserved. There is no real-time claim.

The independent frozen V2 plant started in domain at 4.0 m/s and advanced
causally through the simulated preparation delays at event-clipped steps
of at most 5 ms. The frozen synthetic geometry and preserved speed polynomial
supply G2G10. Startup visibility was 143 ms. Recurring logical visibility
cycled the retained 143/164/136/167/152/146/161/138 ms schedule with the Pi
calibrated production estimator. Real optimizer/worker computation was
measured on the host separately and never determined logical visibility.
The fixture fed original 100 Hz simulated estimates to installed Control,
paired proposals through an explicit synthetic selector, and acknowledged
actual ideal endpoint latches at the 5 ms application event. A proposal cut
by an immutable stitch expired as specified. The plant held the preceding
authentic command in those sampled intervals. No operational Supervisor or
Embedded qualification is inferred.

| Observed outcome | Result |
|---|---|
| Stop | 4.390 s, 22.190162 m of a 154.763455 m nominal lap |
| Refused plan | Plan 29, committed at 4.374 s for its original 4.390 s stitch |
| Failed gate | Lateral activation error +0.198539 m, against the accepted absolute 0.150 m limit |
| Other activation errors | −0.219244 m/s, +0.142513 m/s, −0.682528 rad/s, +0.100119 rad, +0.360078 m in canonical order before lateral. All stayed inside their respective limits. |
| Authority and applications | 30 prepared candidates, 29 visible completions and commitments, 28 activations, 423 proposals and selections, 411 exact-native applications, 12 intentional stitch-lease cancellations. Plan 30 remained in flight and censored. |
| Sampled physical prefix | 0.279373 m minimum CG clearance, 0.898601 maximum axle utilization, 1.0 rad/s maximum elapsed-latch steering slew within roundoff |
| Preparation and budget | 2.211206 s total measured preparation across 30 attempts within the worker. The single supervised worker consumed 18.392767 of 300 wall-clock seconds. |

No full-lap quality metric exists for this prefix. No ordinary implementation
or packaging defect was demonstrated to explain the continuity failure. The
older benchmark timing, application semantics and startup state differ and do
not provide a causal attribution. No replacement attempt, controller change,
native compilation, target campaign or retuning followed the stop.
[Retained journal](journal.jsonl.gz) · [One-use claim](claim.json) · [Worker receipt](receipt.json) · [Original failure log](worker.log)

## Review and verification

Independent Engineering Review passed the candidate package and prospective
harness and confirmed the scientific failure on readback. Focused package
Verification checked all wheel records, installed imports, asset integrity,
wrong-host native refusal and exact disabled-SIRL nominal identity. The
clean install check caught a missing speed-polynomial asset before any
numerical claim. The package was corrected using its exact frozen digest.
The 69 previously verified C2 implementation tests remain applicable to
unchanged code. Current focused regression results are in the
[handoff](../../CODEX_HANDOFF.md). Read-only verification reconciled every
proposal disposition, checked completion chronology and prepared steering
bounds, all 467 frozen bindings and both protected tag identities.

The returned Pi manifest and seal are verified. The actual linked installation
payload remains unavailable locally and consolidated Pi admission was not
attempted. The retrieval procedure uses only the existing artifact.
[Native scope and retrieval](INSTALL.md#retrieve-the-existing-pi-artifact)

## Project boundary

Standalone wheel construction and source/evidence handoff are complete.
Synthetic acceptance requires a disposition of the failed continuity gate
before freeze. The current authorization does not open further trials.
The planned post-M1 Workbench break remains isolated from this candidate.
The [SID plan](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/6dd4f7201956133a52a41047829ed8921e6fd52c/docs/m1_preconsolidation/SID_PLAN.md)
and [C1 milestone boundaries](../BLUEPRINT.md#remaining-obligations) remain the
future route for physical identification and grip, real departmental and
end-to-end ROS/Embedded timing, steering/braking characterization, swept
footprint, coupled low-speed launch/stop, missed-stitch continuation,
SIRL efficacy and defensive multi-vehicle operation.
