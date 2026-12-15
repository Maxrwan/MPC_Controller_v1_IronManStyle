# Milestone 1 consolidation plan

**Preparation only.** Use the accepted Supervisor integration as the baseline. Both A-JIT and
time-aware ASAP-R-JIT are locally eligible. The later comparative target package supersedes the
earlier single-candidate comparative plan while retaining the separately sealed A-JIT-only
distribution. The two candidates have different runtime and NLP contracts. Primary controls
target authorization, architecture selection, port authorization and final acceptance.
[Comparative delivery](prepi_assignment2/REPORT.md) · [Target readback and decision gates](../../m1_preconsolidation/PI_RESULTS.md)

## Source identities and integration boundaries

| Source and exact identity | Entry point and dependency | Port disposition |
| --- | --- | --- |
| Physics V2 executable `2d8697ed5ccb0decc8ec02979328808ae48e1c74`, acceptance checkpoint `b8d3324fd0135022ab5cc4ea2ad8aba5432061b0` | `src/apex/physics_v2/{plant,symbolic,tire,reference,composition}.py`, `src/apex/control/mpc/{problem,controller,admission}.py`, `src/apex/control/trajectory/{planner,tracker,packet}.py`; bind the 467-source map and original reference/configuration identities. | Reuse in place. Instantiate independent plant and symbolic prediction separately, with an injected solver backend. Retain strict admission and reference binding, and keep runtime paths outside the freeze. [V2 release](../../physics_refinement_v2/verification_20261206/RELEASE_IDENTITY.json) |
| A-JIT stand-alone executable `7c46ecf4715eaeb6f2306b6c913a005ede699e1a`; comparative delivery `02e032d78bd918bbd406cc3ce72308a81a2bb85a`, package executable `7a42a93b77c607cc3c2d0c38bfd6c677e313d3d8` | `experiments/a1_closure/trial.py::run_predictive`, `experiments/a1_pi/preparation.py::controller`, `ActuationPredictor`, `TrajectoryBuffer`, `RollingDelay`, `UrgentReplan`; target-only coordinator in `target_replay.py`. Shared/unrestricted graph. | Port the fixed 200 ms schedule with urgent rules, measured availability and active-packet trim/admission. Keep the nonlinear predictor and release-time actual held input. The replay loop, synthetic fixture and legacy local fallback are historical scaffolding. |
| Time-aware ASAP-R executable `0aba1d637484ab7c46f4316aa05a513bec7c35d2`, verified scientific delivery `8cc34362f6cefe1fc0a1739ce1eaee11270a87aa`, native local qualification `dccb5f69e99396fb8774e51cfa798b71a710aefd`; same comparative delivery and package executable | `continual.py::ContinualRunner`, `steering_time.py::preceding_step`, `prepi_timing.py::LiveStitch`, `stitch.py::Timeline,DensePacket,DenseGains`, `reserve.py::ReservedProblem`, `prepi_parity.py::first_bound` under `experiments/a1_closure/`. | Port the reserved graph and per-request first row with guaranteed restore, original nominal dense packet/gain provenance, future commit, late rejection and separate physical activation gate. The left-limit nominal command anchors the NLP. The actual latch separately anchors physical steering, tracker and authority. Do not use A-JIT's trim protocol for this branch. [Local verification](prepi_assignment1/REPORT.md) |
| Persistent solver at comparative package executable `7a42a93b77c607cc3c2d0c38bfd6c677e313d3d8` | `persistent.py::{numeric_identity,signatures,load}`, `prepi_build.py::install`, `qualification.py::load_checks` and `prepi_parity.py::parity`. Bind generated graph, numerical bounds/options, C, library and serialized payload, dependencies, platform/ABI and signatures. | Reuse install/load gates and solver injection once for the selected graph. Shared uses strict O2, reserve strict O1 as qualified. Target files are temporary and Mac native payloads are platform-specific. A production installation is separately admitted. Qualify missing, wrong or corrupt seals and compiler-blocked loading. Keep warm starts, gains and prior commands session-owned. |
| Preintegration W1 `19073ddb318d136f88b0fe45ca122da48fa0e535` | `src/apex/preintegration/{session,profile,local,records,validation}.py`; `ControlSession` covers prepare/complete/offer/propose/application checking/reset/close. W1 uses historical Performance Synthetic V1, exact same-time local feedback and caller-asserted application. | Port lifecycle/token ownership, typed records and invalidation behavior. Reuse a single authoritative scheduler/buffer and use current confirmed native-latch history. W1's local assumptions, profile, runner and application assertions cannot authorize physical readiness. [W1 interface](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/19073ddb318d136f88b0fe45ca122da48fa0e535/docs/pre_sid/preintegration/LOCAL_INTERFACE.md) |
| Simulation resources SIM-READY-V1 `840df0c0d31173791c7f22ded70e2763ef8dcf34`, SIM-READY-V2 `4d8b20612aeae8b7cad642028dcb76bee4b3c6b4` | V1 `src/apex/sim_ready/module.py::ControlModule`, `runtime.py`; V2 `src/apex/sim_ready/v2/{control,wire,transport,runtime,actuator,gym_adapter,gym_conversion}.py`, schemas and exact-native history. V2 package is an integration iteration with the frozen Performance V1 scientific profile and a narrow Physics V2 admission backport. | Reuse message/evidence schemas, monotonic event order, source admission, external transport and exact-native fixtures where compatible. Keep the historical V1 simulation profile at **50 Hz genuine feedback, 100 Hz tracker calculation, 50 Hz application**. The separately scoped V2 smoke uses genuine 100 Hz feedback/application. Both differ from qualifying a physical estimate stream. A Gym steering/speed target, translated command or completed interval average cannot assert an instant native latch. [V1 handoff](../../sim_ready/FINAL_HANDOFF.md) · [V2 application-history decision](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/4d8b20612aeae8b7cad642028dcb76bee4b3c6b4/docs/sim_ready/v2/corrective/APPLICATION_HISTORY_PROPOSAL.md) |
| Supervisor/Backup/launch `dc7dab9ed5161d861269c12b28b0bda1ad02ad01`; Supervisor base `641a5e13df5bbee9491f107593ec309a43b7488b`, Backup base `a491d611f0c6fca70c2f3297f8c75fc0a5691a2e` | `src/apex/supervision/{adapter,ros_port,native,startup,vehicle_profile,diagnostics,observations}.py`; cumulative patches define Supervisor node/selection and Backup `GapPlanner`/`Recovery`. Use current shared profile digest `40a75496b1f112cca0c5ef07575c0eb680e47d552edcdc581c9dc81e9996793a`. | Bind the selected incumbent to the existing port. Use original estimates at **100 Hz** directly for TVLQR and eligible 100 Hz nominal proposals. Supervisor forwards original eligible proposals callback-first with an independent 50 Hz watchdog/state publication. Embedded alone publishes `/drive`, applies expiry and returns exact native latches. Department owners separately apply or verify the current cumulative patches against their exact bases. End-to-end ROS and physical commissioning remain open. [Control port](../../control_supervisor_integration/CONTRACT.md) · [Launch handoff](../../standstill_launch/HANDOFF.md) |
| SIRL development `8945c2a6a69de5a601a5def86886068f3afd16c5` (common historical ancestor `48adbdf64d492592d15e23c917aca71fa58aa8a5`) | `experiments/sirl/{basis,reference,amendment}.py`, `velocity/prepare.py` and `velocity/reference.py`, `w2a/route.py`, `acceleration/{adapters,integration,channels,session,runner}.py`. `NominalProvider`, `compose_with_reference`, `ReferenceComposer` and `LearningSession` need an actual host factory and authoritative observation/execution ports. | Port advisory exporters and lineage/admission behind channel-specific capability gates. Lateral geometry and velocity precede acceleration; the acceleration shadow velocity proposal is disposable. Reject stale identity or basis; reset acceleration accumulation when nominal geometry/velocity changes. Initialize all learning disabled, keep exact nominal identity at startup/reset, and allow only admitted atomic reference changes after separate authorization. Historical acceleration checks address the backend only. [SIRL delivery](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/8945c2a6a69de5a601a5def86886068f3afd16c5/docs/sirl_w2_b1/WORK.md) |

## Smallest ordered port sequence

1. **Before selection, finish evidence intake only.** Analyze both Pi outcomes independently,
   propose a timing-informed closed-loop protocol and obtain Primary authority for candidate-level
   validation. Primary then decides selection, operating reference/schedule and port scope.
   Preserve the exact nominal points and both package seals, with no dual-runtime default.
2. **Pin a single additive composition.** Start from the accepted Supervisor/standstill Control
   baseline and bind Physics V2 plus the chosen native solver install/load contract. Reuse the
   accepted shared profile. Verify the source/graph/options, exact artifact ABI and oracle/parity
   before planner activity. Gate on current profile equality and fail startup on artifact mismatch.
3. **Install one coordinator and its lifecycle.** Use W1 lifecycle invariants with the selected
   incumbent. A-JIT retains one active packet and the ordinary queue/trim path. ASAP-R-JIT needs
   its committed timeline as the future authority source, retains one actual active packet and
   advances estimator/launches next preparation only under the accepted completion contract.
   Serialize one owner of warm starts, active generation and pending jobs. A failed completion
   cannot supersede held valid authority or extend its expiry. Reset or close invalidates old tokens,
   generations, gains, queued proposals and unaccepted application work. Re-entry requires independently
   fresh state and confirmed history. Retain valid background readiness during Backup as allowed by
   the accepted port. Confirm exact candidate policy for rejecting stale pending application before
   interfacing it with Embedded.
4. **Connect the accepted transports and evidence.** Bind `ControlAdapter` to the selected
   coordinator using original estimate IDs, exact held-history intervals and monotonic timestamps.
   Separate desired, rate-limited, proposed, selected, translated, latched and observed records.
   Preserve source/session/plan linkage and lease semantics through Backup, re-entry and stop.
   Keep optional telemetry off the authority path. Reuse exact-native Simulation adapters and
   keep historical timing profiles separate; a translated-only endpoint requires a separate
   scientific history decision. Verify the integrated authority and native application boundary
   using the actual departmental components from exact pinned references.
5. **Attach disabled SIRL and verify baseline identity.** Bind shared parent/basis and candidate
   lineage, dispatcher disabled on construction/reset, with no change to authoritative reference
   or command in the disabled case. Reuse compatible exporter and admission tests. Later learning
   needs Primary authorization and an authoritative experiment/execution port.
6. **Verify the one integrated candidate.** Repin the reviewed port and run only the approved
   cases in the [synthetic matrix](../../m1_preconsolidation/SYNTHETIC_VERIFICATION.md).
   Independent application enforcement, timing, physical SID and commissioning remain their own
   gates. Supervisor functionality stays closed unless the port demonstrates a defect requiring
   review. Workbench and development-branch merges are outside this plan.
