# Rapid physical SID readiness

**SID_READY_AWAITING_PHYSICAL_DATA_AND_PRIMARY_ACCEPTANCE** applies to the offline software and the documented common-grid intake. Vehicle actuation, data quality and the initial operating envelope require owner evidence and separate authorization.

Start with the [field procedure](FIELD.md), [parameter register and measurement sheet](PARAMETERS.md), then [import, fit, validation and configuration](OFFLINE.md). [Engineering review and focused evidence](VERIFICATION.md) records scope and residual limitations.

## Source pins

| Role | Revision and source |
| --- | --- |
| Frozen primary APEX, ASAP Preview with TVLQR | [apex-control-m1-v1.0.1](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/11ee315b0653213df494230d1fab8b28829b5550), commit `11ee315b0653213df494230d1fab8b28829b5550`, annotated tag object `1b76d4a59bb0285ca27ed260770b5a9ff4b5c227`. `src/apex/control/m1/{factory,profile}.py` pins model, reference, graph and native seal. |
| Prediction model and registry | M1 uses `configs/vehicles/physics_refinement_v2.json` and `apex_shared_synthetic_v1.json` at the frozen commit above. Historical [V2 synthetic acceptance](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/b8d3324fd0135022ab5cc4ea2ad8aba5432061b0/docs/physics_refinement_v2/acceptance_20261207) binds scientific source `2d8697ed5ccb0decc8ec02979328808ae48e1c74`. Main `48adbdf64d492592d15e23c917aca71fa58aa8a5` records the earlier Performance Synthetic v1. |
| Unified Workbench and offline estimator | Base [33ed81ee0de78fe45488b498181fa878aaf437a2](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/33ed81ee0de78fe45488b498181fa878aaf437a2). SID code, test and README were identical to the original SID delivery `4ced26de43ff9df9bddebe8d11a2c97120e968fa`. Uses the included frozen wheel and independent V2 plant. |
| Standalone Lite 0.1.0 | [Recipient guide and package sources](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/0bbac41e9067ca12ceb60d812c8e1e123c312321/packaging/apex_lite), package revision `0bbac41e9067ca12ceb60d812c8e1e123c312321`, runtime `453c1a469973e2e2b672f93215a279977082c437`; archive SHA-256 `54109d1a7e375cfa92776e468a83d0ba6fa66c5e387f5d76cd8d3b02b6b78c32`. |
| Perception/ESP bridge recording contract | [Owner source](https://github.com/FatmaAshraf23/grad-perception/tree/917fe1ee0825c7b73b8e37257d357b04d040368e) `917fe1ee0825c7b73b8e37257d357b04d040368e`, pinned by Lite release. Deployed readiness remains unverified. |
| Reused planning | [Hybrid Phase 0 checklist, schedule and handoff](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/tree/1f09a1a686cf0f74b94d69cb9bd8435886092bcf/docs/apex_hybrid_phase0) at `1f09a1a686cf0f74b94d69cb9bd8435886092bcf`. Hybrid implementation is independent. |

## Capability and gaps

| Area | Implemented and disposition |
| --- | --- |
| Maneuvers and synthesis | Lite `src/apex/lite/sid.py` replays named or timestamped requests and records commands/state. Workbench `sid/maneuvers.py` generates V2 synthetic truth, held inputs and optional noise/bias. |
| Import and preprocessing | Lite already ships `bin/apex-lite-export-sid` for JSONL plus independently calibrated input CSV. Workbench `sid/data.py` validates declared frames/units, original stamps, ordered complete holds, initialization and channel masks. Clock calibration, actual input measurement, chart survey and independent state provenance remain upstream. Raw JSONL alone is insufficient. |
| Estimation and comparison | Workbench `sid/{model,estimate,execution}.py` provides bounded output-error fitting, a local normalized sensitivity SVD with bound/weak-direction diagnostics, and initial-versus-fitted replay on separate whole runs. Uncertainty scales are inputs. Statistical confidence intervals are unavailable. |
| Reporting and UI | Existing System Identification UI handles uploads, fit controls, plots and experimental JSON export. The isolated change fixes a shared-prefix reporting error that truncated later channels when earlier channels were sparse. Data and optimizer interfaces are unchanged. |
| Configuration | Workbench exports candidate values, hashes, bounds and metrics. The reviewed field-by-field mapping generates separately versioned draft registries and Lite configuration; Primary releases any operational profile. An M1-derived physical profile requires new admission of a matched graph and native artifacts. |

The first physical deliverables are the laden survey, truthful stop and expiry evidence, signed road-wheel calibration, independent rolling speed/yaw, and signed straight-drive, neutral and braking characterization. With defensible synchronized applied inputs and lateral observations, add a pilot rolling doublet and the minimal separate training and validation collection. The Lite field track can progress under its own release while physical V2 fitting remains pending.
