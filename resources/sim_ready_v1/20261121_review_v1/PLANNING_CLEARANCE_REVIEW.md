# Levine physical-clearance and model review

**Status: VERIFIED adverse evidence from preserved Phase 1/2 audits; BLOCKED for clearance/driving approval; REQUIRES APPROVAL for a new modeled demonstration scope.**21 November 2026. No trajectory, vehicle model, margin or safety limit was changed.

## Exact source and evidence paths

- `docs/PATH_PLANNING_PHASE1_VALIDATION.md`, `docs/path_planning_phase1/validation.json`.
- `docs/PATH_PLANNING_PHASE2_ADAPTER_REPORT.md`, **`docs/path_planning_phase2/audit.json`**, `clearance_regions.csv`, `clearance_regions.png` in that directory. The JSON contains full threshold-crossing brackets and worst coordinates.
- `scripts/humble/audit_planning_adapter.py`, `tools/planning_adapter/regions.py` implement the prior audit; neither was executed now.
-Original`external/path_planning/out/run_perception_levine/t6/feasibility_report.json` and T5 metadata; separate`references/levine/{normalized_v1,constant_1mps_v1}/adapter_manifest.json`.
- `apex_ws/src/f1tenth_gym_ros/launch/humble_simulator.launch.py`; inspected engine copies`runs/mpc_phase5/engine_sources/{f110_env,base_classes,dynamic_models}.py`.
- `apex_ws/src/apex_sim_integration/config/integration.yaml`; `apex_ws/src/pure_pursuit_ground_truth/config/pure_pursuit.yaml`; Phase 7B.4 spec. Exact hashes:[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md).

## Previously verified clearance findings

Phase 2 used12,555 centerline-progress seed samples, spacing approximately0.005m, refined threshold crossings to1e-6m brackets, the existing installed map and unchanged racing geometry. Minimum sampled Frenet-center corridor clearance **0.248413619m**; minimum sampled map body-corner clearance **0.094315118m**. There are **52 body-corner samples below the intended0.10m buffer**. These tests were not rerun in this documentation task.

| Region | Failed claim | Approximate centerline progress interval[m] | Minimum sampled clearance[m] | Worst racing-line center map XY[m] |
|---|---|---|---:|---|
|R1|0.25m Frenet-valid **center** clearance|49.338902–49.359576|0.248413619|(-13.1548448,0.3247773)|
|R2|0.10m **rear-right corner** physical-map buffer|44.433342–44.554326|0.095096792|(-14.2332819,4.7753428)|
|R3|0.10m **front-right corner** physical-map buffer|43.862230–43.997047|0.094315118|(-14.2029227,5.3484210)|

Intervals here are rounded for review; use the exact start/end brackets in`audit.json`/CSV for reproduction. The listed XY is the racing-line center, **not the failed corner's coordinate**. R1 is a coordinate-corridor margin failure and is not itself proof of physical wall penetration. R2/R3 are shortfalls in the intended buffer, not a claim of collision. Sampling and corner distance alone do not certify full swept-body, edge/interior, tracking-error or continuous collision safety.

## Why producer17/17 is not a physical certificate

The original T6 report says17/17, but binds expected CRLF CSV SHA`2ae9ced0...` and synthetic assumptions:0.30m wheelbase,0.25m center margin, steer0.4 rad, steer rate1 rad/s, friction mu1, acceleration2/braking3 m/s², speed0.5–6 m/s. It permits5 mm wall tolerance and row-spacing tolerance0.0001m. The R1 strict0.25m deficit is about1.59 mm, explaining why a tolerant sampled producer gate can pass while a stricter continuous margin claim fails.

The original margin reasoning uses0.15m half-width +0.10m buffer. Simulator collision body is**0.31m wide ×0.58m long**: half-width0.155m, and length/orientation adds normal extent in corners. Even a parallel-wall0.10m body buffer needs0.255m center distance before tracking/localization reserve. Do not simply relabel0.25m as full-car safe clearance or use centerline corridor width as a physical boundary certificate. Virtual closures/Frenet clipping are distinct from actual walls.

The normalized/constant1mps derivative manifests explicitly say offline-only, producer_validated_release=false, driving_approved=false. No inherited T6 release or physical safety approval exists. Lower speed does not fix the unchanged geometric footprint deficits.

## Model, initial alignment and speed policy

| Issue | Existing evidence | Owner disposition required |
|---|---|---|
| Simulator/default model versus synthetic MPC | Earlier inspected engine defaults:mass3.74 kg,wheelbase0.15875+0.17145=0.3302m,steer±0.4189 rad,steer-rate±3.2 rad/s. Older bench uses synthetic mass2 kg,wheelbase0.30m,steer±0.4 rad,rate1 rad/s. Native/grip/CG equivalence is not established | Simulation+Control agree independent physical/prediction models and configuration identity; Safety defines acceptable limits. Do not transplant parameters silently |
| Reference point | Truth labels engine_model_origin; physical_CG_verified=false. Rendered/base_link/rear-axle-style frame is not a measured CG calibration | Simulation+Control agree source/model transforms; physical calibration belongs to vehicle owners |
| Spawn alignment | Humble spawn(0,0,yaw0). Racing row0(-0.025,-0.668774)m,0.669241110m away. At spawn projected s≈0.025m, line target(0,-0.668987415)m | Planning+Simulation+Control+Safety agree initial alignment/transition. No pose reset, automatic merge or rolling launch is approved |
| Body-vx model domain | Selected dynamic model requires forward vx≥0.5 m/s (bench upper6). Stopped/0.30 m/s inputs cannot be forced into domain | Control owns valid model/start/handoff policy; Safety/Simulation must approve any future motion |
| Existing command cap | Old integration gate`max_speed:0.3`, default`enable_drive:false`,`contract_confirmed:false`; unchanged. Independent PP has target0.30 and separate max_speed0.50; bridge is not a universal0.30 limiter | Preserve every existing safety setting. Review scope must not treat PP ceiling/engine limits as permission to bypass gate cap |
| Reference speed | Original5.22712–6 m/s has about9.806765 m/s² geometric lateral demand in saved audit. Separate1mps candidate lowers that screen to0.358575 m/s² but leaves geometry unchanged | Planning/Control agree new composition/reference semantics; numeric screen/older solver success is not physical acceptance |

## What Simulation will provide

Exact map/geometry/reference artifacts and byte hashes, actual source/default model and rendering/body distinctions, configured spawn, preserved Phase 2 adverse evidence and annotated plot. On separately approved scope it can provide a bounded independent model fixture with declared state/reference/CG/model identity; this is not simulator-derived truth or live rolling start.

## What Planning must supply

1. A written disposition of **R1/R2/R3**, the actual0.58×0.31m footprint, physical/virtual boundaries and strict-versus-tolerant margin semantics.
2. An owner-issued versioned corrected reference if required, or an explicitly reviewed alternate requirement through Safety—not an informal waiver. Preserve old release/data/failures and supply new CSV+metadata+checksums+provenance.
3. Full-body/swept-path clearance evidence with agreed tracking-error/model/uncertainty reserve, including corners, seam, virtual closures and continuous interpolation; specify the exact vehicle model/configuration hash (currently null in producer assumptions).
4. Speed-profile/vehicle-limit agreement and an initial alignment/transition proposal. Do not resolve spawn mismatch by undocumented reset or automatic line shift.

## What Control/Safety must decide; unverified items

Control must accept the exact Levine provider/corridor/margin contract for a new independent **numerical** case without claiming physical approval. Safety must define physical clearance/reserve/start requirements and disposition unresolved cap/domain conflict. Full footprint/CG/model/actuator equivalence, physical safe stop and driving readiness remain unverified. No department approval has been received in this package.

## Eventually required tests

Planning-owned corrected-reference integrity, seam/interpolation, strict margin and full-body/swept-envelope checks; Control-owned model-domain/constraint tests on approved reference/model identities; Simulation-owned source/frame/spawn verification; later separately approved stationary timing and eventual command-gated test prerequisites. Keep the current adverse samples and all producer/derivative versions; do not rerun numerical planning/MPC now to manufacture acceptance.
