# Computational architecture closure correspondence

## Immutable inputs

A1-CT starts at `d9e5925aebe31671007b768863bf23ee60b16059`.
The separate Pi retry at `a975523c7e5a88f6fbdfc4b6424f3c0ca6a9b135` prepares
a target experiment. The prior Primary record supplies 155 ms mean recurring
C and 171.4 ms maximum on Pi. Its operator's 430 s build observation is
compilation-only. No genuine native Pi recurring latency is available in
this checkout. Historical A1-CT used 60 ms imposed availability. C/C-JIT
shared a scientific stop at 10 Hz and C-JIT at 5 Hz missed the disturbance
recovery screen. A at 5 Hz is the local reference. See
[A1-CT retained report](../a1_ct/REPORT.md),
[A1-EXT](../a1_ext/REPORT.md) and
[historical A1](../a1/campaign_20261208/results/REPORT.md).

## Figure 1 and Algorithm 3 applied to APEX

| Published element | APEX correspondence and intended change |
| --- | --- |
| Measured, gated first OCP | Existing MPC state equality and tracker prepositioning under `AsyncRunner` |
| Future stitching time measured from preparation start | Proposed fixed 200 ms lead, using the physical event clock |
| Nominal state sampled from current committed plan | For ASAP, keep an immutable time-indexed chain of committed prefixes and future suffixes. Sample the segment covering the future instant. |
| Direct stitch at availability, future activation | Commit only after solver/admission/gain checks and before or at deadline. Preserve the original timestamp and prefix. Check the physical state at activation using established continuous-handoff and model gates. |
| Immediate next calculation | Completion and commitment release one new preparation even while the preceding candidate is still future-dated. No second optimizer in flight. |
| Higher-rate tracking | Preserve `TrajectoryTracker` at 100 Hz, rate clamping, applied-input chronology and actual-state authority. |
| Application-specific emergency disposition | Block candidate and expose rejected/late evidence and authority status. Preserve prior authority only through its validity/reserve. No new emergency controller. |

At the stitch, the preceding nominal command comes from the left side with
the original zero-order input hold. The optimizer's increment limits apply
against that command. A fractional stitch uses a time-continuous nominal
interpolant consistent with the frozen RK4 prediction at its nodes, including
curvature and absolute progress. Heading comparisons are wrapped. The
preserved APEX tracker and physical-state gates apply independently of
nominal continuity. Input, derivative and gain changes remain separate
observations. [Dirckx et al., §§ III-D–E, Figure 1 and Algorithm 3](https://arxiv.org/html/2402.06263v2#S3.SS4).

The historical nominal-only A1 B shares nominal state sampling. It uses
the currently active packet, preceding applied/committed input semantics
and fixed-rate release with variable handoff. The A1 error-corrected
predictor adds measured error. The progress-aligned implementation starts
from measured solve state and clips at availability. Task007D-C/CX retains
explicit future deadlines, but uses forecast A, a fixed release policy
and separate due-time authority. These paths cannot supply ASAP's
completion-triggered future reference. See
[ASAP equivalence assessment](../a1_pi/asap_assessment/ASSESSMENT.md),
[fixed handoff](../../TASK007D_C_FIXED_HANDOFF.md),
[CX verification](../../TASK007D_CX_VERIFICATION.md) and
[Performance V1 acceptance](../../TASK007E4_PERFORMANCE_ACCEPTANCE.md).

A-JIT uses the original `TrajectoryPlanner`, `ActuationPredictor` including
its 5 ms propagation, rolling estimate, urgent logic and variable handoff.
NMPC release stays nominally every 200 ms. ASAP-R adds a separate nominal
bound/constraint wrapper around `MPCProblem`. The unchanged V2 symbolic
tire diagnostics supply the accepted axle forces and load transfer.
For each interval the same held input applies at its initial node, the
16 RK4 stage states and the interval endpoint on the left. At an internal
node both adjacent input sides are therefore checked. Evaluate squared axle
force margin against the axle loads and accepted friction. Apply the nominal
box and increment reductions without changing the tracker actuator bounds.
The synthetic tightening borrows the principle of retaining input and
handling margin. No disturbance set or error tube is characterized.
[Wischnewski et al.](https://doi.org/10.1080/00423114.2021.1943461).

## Prospective gates

Qualify persistent loading on the shared unrestricted graph first. It
blocks all lap dispatch. A failure consumes its build identity and stops
the investigation for Primary. There is no alternate loader campaign.
Build each required graph once with the reviewed flags and a 300 s
watchdog. Compare the five IPOPT oracles and complete preparation in
two fresh processes per graph with compiler and linker launches blocked.
A-JIT and ASAP-JIT are eligible to share an identical graph. Additional
constraints require a distinct artifact for ASAP-R. Normal startup loads
only an installed platform-specific artifact with verified identities.

The proposed logical conditions are common 150 ms preparation availability,
200 ms ASAP stitching lead, 5 ms codriver application and the original
100 Hz tracker. The 150 ms choice uses the genuine Pi C measurement as an
order-of-magnitude anchor and grants 50 ms of logical stitching headroom.
It is neither a measured Pi C-JIT latency nor a load proof. Availability
must be imposed on the simulation clock and never advanced by host
computation. Maximum simulated duration is 40 s per case as in A1-CT.
Retain the A1-CT hard stops and common quality comparisons. For ASAP-R
report the pace cost separately from reserve, tracking and recovery.
