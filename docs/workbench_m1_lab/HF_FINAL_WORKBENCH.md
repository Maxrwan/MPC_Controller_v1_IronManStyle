# Workbench continuation after HF-FINAL

The continued campaign now provides independently verified C2-FINAL and
matched V2 full-lap journals, with sample-aligned commands and prediction
telemetry for Workbench replay integration. The headless evidence reader
can reconstruct the archived lap without advancing the simulation.
[Paired scientific result](HF_FINAL_CLOSURE.md) ·
[Archived journals and readback](hf_final_continued/README.md)

The standalone experiment uses the headless M1 Workbench host, the original
independent V2 plant, the pinned SlipX connector and an additive campaign
runner. This delivery changes no interactive Workbench source.

| Capability | Current state and reusable entry point |
| --- | --- |
| Frozen controller with V2 plant | Existing M1 launcher, scoped synthetic execution and native-time replay. The independent V2 plant is in the M1 assets. The HF-FINAL composition pairs it to the historical gamma-1 reference for a control only if the SlipX full lap completes. |
| Selectable double-track physics | Headless. The HF-FINAL plant factory exposes C2-FINAL, C2-OPEN and C2-SPOOL as independent Mode A plants. The ordinary Workbench worker still selects V2. A UI plant selector, per-experiment parameter form and plant-specific guards remain to be integrated. |
| Stock actuator research | Headless HF-W1 Mode B uses the upstream drivetrain, ESC, battery and continuous steering dynamics. Its scenario CLI, raw actuator logs and verification remain available. Pair this path with explicit non-exact-native characterization. |
| Configuration and provenance | The loaded L2 register records quantities, units, all effective fields, integrator and treatment. The readback verifies that only the four intended parameter groups and differential differ from the historical baseline. Decisions and source limits are in the parameter register. |
| Simulation and retained replay | Original Workbench execution/playback, native receipts and V2 comparison remain available. HF-FINAL has a standalone deterministic reader for archived C1 and SlipX journals. Interactive binding/import of those journals is outstanding. |
| Vehicle dynamics and prediction | Headless evidence includes four wheel forces, loads and combined grip, geometric versus relaxed slips, yaw-moment terms and matched nominal versus actual traces. Workbench already shows V2 tracking and committed trajectory replay. Four-contact panels and easy comparison at common time/progress remain outstanding. |
| Objective inspection | Existing WB-M2 solver/expression, NMPC preview and TVLQR steering diagnostics, experimental weight controls and WB-M3 plant/prediction/delay treatments. HF-FINAL retains original solver inspection data, so future SlipX runs can reuse those panels. |
| System identification | Existing offline SID applied-input replay, bounded parameter fits, identifiability screens and held-out validation. Future integration with measured or new SlipX traces needs input semantics and independent validation. |
| SIRL | Frozen M1 has disabled-by-default advisory channels and separate research modules. The Workbench baseline keeps them disabled. A scoped UI and replay workflow for evaluating them has not been implemented. |

[Workbench launcher, controls and Mode A/B setup](README.md) ·
[Offline SID](../workbench_sid/README.md) ·
[HF-FINAL parameter register](HF_FINAL_PARAMETERS.md) ·
[HF-FINAL result and reproduction](HF_FINAL_RESULT.md)

Keep independent plant and controller parameter selections and identify each
in the scenario and journal. A first Workbench integration can bind the
headless SlipX journals to the existing replay and objective inspector before
attaching a live double-track worker or exposing parameter editing. The
retained spool case provides a useful failed stress example.

The 3.5 kg reference, numerical screens and fixed RK4/adaptive feasibility
discussion are historical research. Vehicle-specific numerical work should
start from measured APEX geometry and justified tire properties.
[HF-W2](HF_W2_RESULT.md) · [HF-W3 numerical study](HF_W3_NUMERICS.md)
