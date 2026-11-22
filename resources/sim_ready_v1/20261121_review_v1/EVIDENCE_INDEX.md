# Evidence index

**Status: VERIFIED — source/artifact identification and current byte hashes.** Historical test results remain historical; proposed contracts remain unapproved. Date: 21 November 2026, Africa/Cairo. No tests/numerical imports or runtime activation occurred.

## Evidence layers and exact paths

- Current metadata: [current_environment_observations.json](current_environment_observations.json), including selected installed METADATA/Python/IPOPT headers read from the stopped sidecar; [levine_static_observations.json](levine_static_observations.json) verifies installed Humble map/track and baked MPC export bytes without launching them. [current_engine_source_observations.json](current_engine_source_observations.json) verifies all four stopped Humble engine source files against the preserved Phase 5 copies.
- Machine inventory: [SIM_DEPENDENCY_INVENTORY.json](SIM_DEPENDENCY_INVENTORY.json). Current installed metadata, build-time freeze/locks and historical loaded BLAS pools are separate fields.
- Full artifact manifest: [evidence_manifest.json](evidence_manifest.json); table below gives the same complete paths/hashes. W1 WORK source is90e20cbe7abeed3d08c8f55d26886dd28ae75b19; executable producer ise577f2c00bde2092f6bd1bd403b72aa9ca10713a. No new upstream-tip or acceptance claim.
- Preservation: [source_preservation_before.json](source_preservation_before.json) and [handoff_validation.json](handoff_validation.json). No production or historical artifact was changed. Final check rehashes the protected source/config/report set; it does not claim a second full bag audit.

## What Simulation provides / what remains unverified

Simulation provides exact local paths and byte hashes, current stopped-container identity/static reads, and the existing test/clearance/clock evidence. This package deliberately references originals rather than creating a misleading new producer release. Loaded native backends/threads, live source clocks, complete W1 admission, physical CG/clearance/actuator mapping and termination enforcement remain unverified or blocked as the topic documents specify.

## What Control must decide or supply

Confirm authoritative delivery/acceptance, approve the new Linux/Levine/source/runtime contract and provide separate software/numerical permissions. Supply missing raw review/gate evidence if needed; consumed W1 allowances do not reopen. Planning/Safety must disposition clearance. See [CONTROL_DECISIONS_REQUIRED.md](CONTROL_DECISIONS_REQUIRED.md).

## Eventually required tests

First, approved documentation/identity/stdlib contract checks. After separate permission, native admission and bounded new numerical cases, then later live observation. This handoff ran only document/hash/static checks; it did not rerun historical tests.

## Complete source/evidence ledger

| ID | Exact project-relative source path | SHA-256 |
|---|---|---|
| E001 | [apex_ws/src/apex_sim_integration/config/integration.yaml](../../../apex_ws/src/apex_sim_integration/config/integration.yaml) | `5c8b1fd09c763da72c929b22f6af5793c0968e5339fa836b3ef1545c8b6447a9` |
| E002 | [apex_ws/src/f1tenth_gym_ros/config/sim.yaml](../../../apex_ws/src/f1tenth_gym_ros/config/sim.yaml) | `663d8d30fa2b2c4cd04d1d8f57c5bd09f0e5b16de998665a07c47e75cfa16259` |
| E003 | [apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/__init__.py](../../../apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/__init__.py) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| E004 | [apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/gym_bridge.py](../../../apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/gym_bridge.py) | `770a3528382b7ea30ca5c098626a412581618b122851338a99bb93e251538564` |
| E005 | [apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/step_truth.py](../../../apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/step_truth.py) | `4976ad74ff5cd8cc09220eac0d19e70c3b418c669d6da55332c03ccab193cd8f` |
| E006 | [apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/truth_ros.py](../../../apex_ws/src/f1tenth_gym_ros/f1tenth_gym_ros/truth_ros.py) | `058e062bad6d4da1091b00c9c009e9a7987d9efc6c8a0b953796408bb3741fe5` |
| E007 | [apex_ws/src/f1tenth_gym_ros/launch/humble_simulator.launch.py](../../../apex_ws/src/f1tenth_gym_ros/launch/humble_simulator.launch.py) | `68d483d43eaaaa0dfa6598aaa16591b7b7259a7853718f0be4e6ca25ce669ef5` |
| E008 | [apex_ws/src/f1tenth_gym_ros/maps/Spielberg_map.png](../../../apex_ws/src/f1tenth_gym_ros/maps/Spielberg_map.png) | `3378ea1da231e00b4c41015311f7f3a63fb62420d8c54aaa23b6d1ca7c947e56` |
| E009 | [apex_ws/src/f1tenth_gym_ros/maps/Spielberg_map.yaml](../../../apex_ws/src/f1tenth_gym_ros/maps/Spielberg_map.yaml) | `86c0eb7546bb035ee6e0173eddc8a2953f8c079944acd28374856f8cc245f6f1` |
| E010 | [apex_ws/src/f1tenth_gym_ros/maps/levine.png](../../../apex_ws/src/f1tenth_gym_ros/maps/levine.png) | `f5983fdc8e1a2395f533502a582089d0c0b76835523f4d21a00982da4af2b29e` |
| E011 | [apex_ws/src/f1tenth_gym_ros/maps/levine.yaml](../../../apex_ws/src/f1tenth_gym_ros/maps/levine.yaml) | `6c422686da9fdc28ace3613aae31520102225516c2f09aea51b6aedce383c1fe` |
| E012 | [apex_ws/src/f1tenth_gym_ros/package.xml](../../../apex_ws/src/f1tenth_gym_ros/package.xml) | `9f5b4ba3856cf4db0edd105d50ade68dc57dcac2bb55eaf9032b80e904b40b78` |
| E013 | [apex_ws/src/grad_perception/apex_track/apex_track/__init__.py](../../../apex_ws/src/grad_perception/apex_track/apex_track/__init__.py) | `5924a6756d1ca612ef06e48a7fac62ed2ee1354e24b04f621370b8b8a4385de3` |
| E014 | [apex_ws/src/grad_perception/apex_track/apex_track/boundaries.py](../../../apex_ws/src/grad_perception/apex_track/apex_track/boundaries.py) | `91fa0a543bddc8c683480b98c17a48121444009eacc403ebea01c9052ee0485c` |
| E015 | [apex_ws/src/grad_perception/apex_track/apex_track/boundary_io.py](../../../apex_ws/src/grad_perception/apex_track/apex_track/boundary_io.py) | `756668965a4903e73b3d06ccb89953505feb95a4c78e340bc15886a601bb043d` |
| E016 | [apex_ws/src/grad_perception/apex_track/apex_track/frenet.py](../../../apex_ws/src/grad_perception/apex_track/apex_track/frenet.py) | `4038790d2264a453af2dde02bf2020302b9169d57a348179d5f2d2072618f1e6` |
| E017 | [apex_ws/src/grad_perception/apex_track/apex_track/track.py](../../../apex_ws/src/grad_perception/apex_track/apex_track/track.py) | `c3685d0d4d53b3fb61502b06882972347eaaef877d484ad37e48725f8e7b0e07` |
| E018 | [apex_ws/src/grad_perception/apex_track/apex_track/vectors.py](../../../apex_ws/src/grad_perception/apex_track/apex_track/vectors.py) | `30dae5bbbe2a27c6ea925c51c8ac62b8aebfef87f9b5ee1075ed85687ec93d31` |
| E019 | [apex_ws/src/grad_perception/apex_track/tracks/levine/boundaries.csv](../../../apex_ws/src/grad_perception/apex_track/tracks/levine/boundaries.csv) | `29e75858630831e674df3310450ca3539a5ee8d86504d1314f29d63183229992` |
| E020 | [apex_ws/src/grad_perception/apex_track/tracks/levine/centerline.csv](../../../apex_ws/src/grad_perception/apex_track/tracks/levine/centerline.csv) | `6aa0863d872b94de2300a7e9aa7906b4c40d0e619109cecd40edc475a669f246` |
| E021 | [apex_ws/src/grad_perception/apex_track/tracks/levine/test_vectors.csv](../../../apex_ws/src/grad_perception/apex_track/tracks/levine/test_vectors.csv) | `d3105bcd2b5130f56c30f63f5e27dce50ee94ad36d388547af0b35f81ea3fa95` |
| E022 | [apex_ws/src/grad_perception/apex_track/tracks/levine/track.yaml](../../../apex_ws/src/grad_perception/apex_track/tracks/levine/track.yaml) | `10ea2a66012166a1e134b41f4c87b17d91bde98e589a2377ccfc618b99fe3555` |
| E023 | [apex_ws/src/pure_pursuit_ground_truth/config/pure_pursuit.yaml](../../../apex_ws/src/pure_pursuit_ground_truth/config/pure_pursuit.yaml) | `962a86279c9fb3b30958236db1fc21e261587c2e1c334af4de11f07d2f68fc29` |
| E024 | [docker/humble/Dockerfile](../../../docker/humble/Dockerfile) | `23a9da9e395ed777fdec1544b93ef41668496751ed7ce1ba13fc07f89aadfafe` |
| E025 | [docker/humble/compose.yaml](../../../docker/humble/compose.yaml) | `1f147c3d3d643e9ffb943638a6f9b7d0a1a01502e840040ae9c053b6e3acb82d` |
| E026 | [docker/humble/dependencies.lock](../../../docker/humble/dependencies.lock) | `da75c88397c323a8840ab457c700915114d49ecce42600adad77d8772ab308e2` |
| E027 | [docker/mpc/Dockerfile](../../../docker/mpc/Dockerfile) | `d4c7177b13cb49bb568056d5964431307a33005340d1489f2b6bf0e02967acb3` |
| E028 | [docker/mpc/compose.yaml](../../../docker/mpc/compose.yaml) | `ea13f952919c7d3022aabb1cec96edfd4cae2e71118df1b4c95262254e3664f2` |
| E029 | [docker/mpc/requirements-linux-arm64.lock](../../../docker/mpc/requirements-linux-arm64.lock) | `bdd1a8b6bb645e2a3fc2cc990eadf668edd06728a84341d6bd229d279b8a2fab` |
| E030 | [docker/mpc/wheel_sources.json](../../../docker/mpc/wheel_sources.json) | `ccc134821f69ba6c4a3fdc2f85ce0055c95441ead4d47755ccca3e321876268e` |
| E031 | [docker/mpc_phase6/compose.override.yaml](../../../docker/mpc_phase6/compose.override.yaml) | `24dd127e527945c315d5346b1cb414fff419d3c0757e0c568601d95ae7b41071` |
| E032 | [docs/MPC_DOCKER_SIDECAR_SETUP.md](../../../docs/MPC_DOCKER_SIDECAR_SETUP.md) | `f1c88af6f01a9aae4e2717f50fd0322e9d3a3dd2aa0a1e486b494ebd7c7176dc` |
| E033 | [docs/MPC_PHASE4_SOLVER_AND_TRUTH_REPORT.md](../../../docs/MPC_PHASE4_SOLVER_AND_TRUTH_REPORT.md) | `59e485608b67031fd39e6e7250cff28bcff197e8ec5292925c8693719420b7e2` |
| E034 | [docs/MPC_PHASE5_TRUTH_PUBLICATION_REPORT.md](../../../docs/MPC_PHASE5_TRUTH_PUBLICATION_REPORT.md) | `7670bf34bc65b468ff14b2c53698fff3fad43fa6a0ace44c75452788c4d514ea` |
| E035 | [docs/MPC_PHASE6_STATE_HANDOFF_REPORT.md](../../../docs/MPC_PHASE6_STATE_HANDOFF_REPORT.md) | `888804df4aeccf1b939e37609331f50205e9141c1fae10d082d5e0ab3b8ade68` |
| E036 | [docs/MPC_PHASE7A_SHADOW_RUNNER_REPORT.md](../../../docs/MPC_PHASE7A_SHADOW_RUNNER_REPORT.md) | `165f5adc07e36fd1573f4ad4d05510f902cb0f627743762cbb04d7b7c8a7fd0e` |
| E037 | [docs/MPC_PHASE7B2_W1_SOURCE_INTEGRATION_PLAN.md](../../../docs/MPC_PHASE7B2_W1_SOURCE_INTEGRATION_PLAN.md) | `2b2d01d5a80c412c8d935bc333aba70330537375e86ffa82c01da8e998ad651e` |
| E038 | [docs/MPC_PHASE7B3_TIMING_AND_INTERFACE_REPORT.md](../../../docs/MPC_PHASE7B3_TIMING_AND_INTERFACE_REPORT.md) | `f48aceb370a6347ab04f905bac16a53db1368e972f4ba6394304bc8d04a64990` |
| E039 | [docs/MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md](../../../docs/MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC.md) | `ce957f6f8bdf27d53f67bd5dc4bd21235ebefbcfd13fb24acd336ffa4c103765` |
| E040 | [docs/MPC_PHASE7B_CONTROL_RECONCILIATION.md](../../../docs/MPC_PHASE7B_CONTROL_RECONCILIATION.md) | `c2ad0e17c57313600152d91bb35dd491f14be05a709dcd16c06df2c51d42e3a0` |
| E041 | [docs/PATH_PLANNING_PHASE1_VALIDATION.md](../../../docs/PATH_PLANNING_PHASE1_VALIDATION.md) | `dc1165ff972bb82f79baa9506e16b504a632a51a9e74b161b2ca7099a4330f7b` |
| E042 | [docs/PATH_PLANNING_PHASE2_ADAPTER_REPORT.md](../../../docs/PATH_PLANNING_PHASE2_ADAPTER_REPORT.md) | `370ce9e3a639eacabf65f8222a459095576d9c814c081aec1e1629d897b9776e` |
| E043 | [docs/SIMULATOR_TIMING_RESOLUTION.md](../../../docs/SIMULATOR_TIMING_RESOLUTION.md) | `0e14a32434c5ab68c348633d9710601ab7297f844cce3c008b0cdca8766a525a` |
| E044 | [docs/mpc_phase5/STEP_TRUTH_V2_CONTRACT.md](../../../docs/mpc_phase5/STEP_TRUTH_V2_CONTRACT.md) | `88a232d41a98203a159aa2e13fe0a1d94c8d1a36179eeaa68b33acef8dc69b1e` |
| E045 | [docs/mpc_phase6/STATE_HANDOFF_V1_CONTRACT.md](../../../docs/mpc_phase6/STATE_HANDOFF_V1_CONTRACT.md) | `81e4a1119dee03da8644c30ca08e9a28d35bd8a75d02e5eb6e112e9cac741706` |
| E046 | [docs/path_planning_phase1/validation.json](../../../docs/path_planning_phase1/validation.json) | `01467c828861353e29c4a8cd55833f49d9f5a01109bef52ed2cdbc86ae5ab124` |
| E047 | [docs/path_planning_phase2/audit.json](../../../docs/path_planning_phase2/audit.json) | `3c6967678bb15cfac406b37e3d90c387d4b9460516638d1cc3591e935c9a229f` |
| E048 | [docs/path_planning_phase2/clearance_regions.csv](../../../docs/path_planning_phase2/clearance_regions.csv) | `2d0f9dbccfff15669053a3738f0049bc121744e723f25531bc65166ba833fa20` |
| E049 | [docs/path_planning_phase2/clearance_regions.png](../../../docs/path_planning_phase2/clearance_regions.png) | `9d013b72c49f04d0438d7060cbf29399e1f07a21e9a3c12e65a23e7f34d451f3` |
| E050 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/docs/pre_sid/preintegration/LOCAL_INTERFACE.md](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/docs/pre_sid/preintegration/LOCAL_INTERFACE.md) | `3a5cb162a02a1f8f75c58238883dbc09171e2e217280d657063466021f578851` |
| E051 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/docs/pre_sid/preintegration/PREINTEGRATION_PLAN.md](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/docs/pre_sid/preintegration/PREINTEGRATION_PLAN.md) | `fc9a0e771680b41a80eff1af07600d2f63485d5e7411ba948ee7554838f3157b` |
| E052 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/docs/pre_sid/preintegration/WORK.md](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/docs/pre_sid/preintegration/WORK.md) | `13f5617b92522677ac57abcd3ac6cf3ab9324aa746aab22785a4dde3e5f463b6` |
| E053 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/local.py](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/local.py) | `dda7d415a9474c2c47f3e5a58962a3c2e84966dbb06d228709b5626f88e11c6c` |
| E054 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/profile.py](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/profile.py) | `b4cb3411e586df225775b08a8bfa5414e6b73741e9bbae594ce5d639e4cdd093` |
| E055 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/records.py](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/records.py) | `3224967ca26d3bc37af14e08a0308e25e59f00dfeb22b4395f3c7c97ac8c5d66` |
| E056 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/session.py](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/session.py) | `c52205678b8cffa67d3a685cb1be5c9fd0aa31922f37cad5444a4b2e4dc6e924` |
| E057 | [external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/validation.py](../../../external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/validation.py) | `5e20e706da76281e499fa0010ccfefb2770796e07c601e8a19c5cad29270c2ef` |
| E058 | [external/mpc_source/src/apex/control/trajectory/tracker.py](../../../external/mpc_source/src/apex/control/trajectory/tracker.py) | `ffa5d9968650c97411121ba3dedd89a5de04a1a9ce832c50efa351763567ef27` |
| E059 | [external/mpc_source/src/apex/state.py](../../../external/mpc_source/src/apex/state.py) | `b2b16555f8ae83f041ee821906305accc56010b643bb3fa514f90a8a17e66862` |
| E060 | [external/path_planning/out/run_perception_levine/t5/planning_reference.csv](../../../external/path_planning/out/run_perception_levine/t5/planning_reference.csv) | `010b7ba2f297ca2c8043db33586a0bb0f991f29d28b4f6bb5109ee9636576f50` |
| E061 | [external/path_planning/out/run_perception_levine/t5/planning_reference_meta.json](../../../external/path_planning/out/run_perception_levine/t5/planning_reference_meta.json) | `1ba6fbde404100a77452e7bade6c446d485ecbc979026307d7f88a76a03f2242` |
| E062 | [external/path_planning/out/run_perception_levine/t6/feasibility_report.json](../../../external/path_planning/out/run_perception_levine/t6/feasibility_report.json) | `60037a6355322d5221e62cec4c75607f32f0d8184e5eaa049e8604d3442ff260` |
| E063 | [external/path_planning/t5_reference/loader.py](../../../external/path_planning/t5_reference/loader.py) | `f9b816cde511ad0d6f619cf43678f206b08220b2aadc18c16fd4f94ff8e049c4` |
| E064 | [references/levine/README.md](../../../references/levine/README.md) | `9ebdefd6968744237c552a1bec7c4ebfbd811fa3c3eed4371ffe2369514f5c8d` |
| E065 | [runs/mpc_docker_sidecar/installed_geometry_check/comparison.json](../../../runs/mpc_docker_sidecar/installed_geometry_check/comparison.json) | `d09e18a68c972d1a5fa869b854d006eaac33ab40d0f8707040ad23a8ef48db07` |
| E066 | [runs/mpc_docker_sidecar/output/phase7a/accepted-v1/integration/summary.json](../../../runs/mpc_docker_sidecar/output/phase7a/accepted-v1/integration/summary.json) | `1b846c0046e9bfd08853f1ddd38528d971b8aa581a2315f781e343a16386c034` |
| E067 | [runs/mpc_docker_sidecar/output/validation-v2/environment.json](../../../runs/mpc_docker_sidecar/output/validation-v2/environment.json) | `f872a31d2b1d54a900f4af73a96212667c45e854a7a0eaf411ebfe81131417c4` |
| E068 | [runs/mpc_docker_sidecar/output/validation-v2/tests.xml](../../../runs/mpc_docker_sidecar/output/validation-v2/tests.xml) | `2d6808b8d215e82e0eb2e6e63f1a2359939a3cbaf663407ef8bbbfe50a73ba46` |
| E069 | [runs/mpc_phase5/engine_sources/base_classes.py](../../../runs/mpc_phase5/engine_sources/base_classes.py) | `8f198397851c5eebfa27562b8d56222e4cc4731eac92344a5128695ffd3b53f6` |
| E070 | [runs/mpc_phase5/engine_sources/dynamic_models.py](../../../runs/mpc_phase5/engine_sources/dynamic_models.py) | `e9bebc447179163c11d536228c29a5cc155b6d9916f06e5ad2358259d03af6f6` |
| E071 | [runs/mpc_phase5/engine_sources/f110_env.py](../../../runs/mpc_phase5/engine_sources/f110_env.py) | `81d0e7c5ab310ec2fadc376bf2b629dec8c33597c78cd211f11791bedb626436` |
| E072 | [runs/mpc_phase5/engine_sources/laser_models.py](../../../runs/mpc_phase5/engine_sources/laser_models.py) | `0130b9d354972fe2876666d6c0b801e9562e694d7f8011d63badd8471f605730` |
| E073 | [runs/mpc_phase7b2/sidecar_environment.json](../../../runs/mpc_phase7b2/sidecar_environment.json) | `e4b5e34104f2611da3cd63dc376d7d446c6170df9cfbb11c011cf940a08fa824` |
| E074 | [runs/mpc_phase7b2/static_audit.json](../../../runs/mpc_phase7b2/static_audit.json) | `71100b628b0d86093282889b183921331adee48e2b8371504fd1ce372becdff2` |
| E075 | [runs/mpc_phase7b3/accepted-v1/summary.json](../../../runs/mpc_phase7b3/accepted-v1/summary.json) | `fff77b60b61296e9d9a605b9a8a20d9e04be4750f2c1c14b5ee9022b7d0fa591` |
| E076 | [runs/mpc_phase7b3/accepted-v1/tests.json](../../../runs/mpc_phase7b3/accepted-v1/tests.json) | `bcdd7e028fd2d5538657eb34c3e40cd6a33f68017dbd1a5f4e859e8d28a9db7f` |
| E077 | [runs/mpc_phase7b4/decision_register.json](../../../runs/mpc_phase7b4/decision_register.json) | `b5d5c835680b706ba4de8f18ff9470dc900b01073cdfd369a8aa9389f3872aec` |
| E078 | [runs/path_planning_phase2/humble_tests.xml](../../../runs/path_planning_phase2/humble_tests.xml) | `06737daa008eb4a265680e0a0f855ba4c12687951fea1907d53907fb2d78715a` |
| E079 | [runs/path_planning_phase2/installed_export/apex_track/__init__.py](../../../runs/path_planning_phase2/installed_export/apex_track/__init__.py) | `5924a6756d1ca612ef06e48a7fac62ed2ee1354e24b04f621370b8b8a4385de3` |
| E080 | [runs/path_planning_phase2/installed_export/apex_track/boundaries.py](../../../runs/path_planning_phase2/installed_export/apex_track/boundaries.py) | `91fa0a543bddc8c683480b98c17a48121444009eacc403ebea01c9052ee0485c` |
| E081 | [runs/path_planning_phase2/installed_export/apex_track/boundary_io.py](../../../runs/path_planning_phase2/installed_export/apex_track/boundary_io.py) | `756668965a4903e73b3d06ccb89953505feb95a4c78e340bc15886a601bb043d` |
| E082 | [runs/path_planning_phase2/installed_export/apex_track/frenet.py](../../../runs/path_planning_phase2/installed_export/apex_track/frenet.py) | `4038790d2264a453af2dde02bf2020302b9169d57a348179d5f2d2072618f1e6` |
| E083 | [runs/path_planning_phase2/installed_export/apex_track/track.py](../../../runs/path_planning_phase2/installed_export/apex_track/track.py) | `c3685d0d4d53b3fb61502b06882972347eaaef877d484ad37e48725f8e7b0e07` |
| E084 | [runs/path_planning_phase2/installed_export/apex_track/vectors.py](../../../runs/path_planning_phase2/installed_export/apex_track/vectors.py) | `30dae5bbbe2a27c6ea925c51c8ac62b8aebfef87f9b5ee1075ed85687ec93d31` |
| E085 | [runs/path_planning_phase2/installed_export/levine/boundaries.csv](../../../runs/path_planning_phase2/installed_export/levine/boundaries.csv) | `29e75858630831e674df3310450ca3539a5ee8d86504d1314f29d63183229992` |
| E086 | [runs/path_planning_phase2/installed_export/levine/centerline.csv](../../../runs/path_planning_phase2/installed_export/levine/centerline.csv) | `6aa0863d872b94de2300a7e9aa7906b4c40d0e619109cecd40edc475a669f246` |
| E087 | [runs/path_planning_phase2/installed_export/levine/test_vectors.csv](../../../runs/path_planning_phase2/installed_export/levine/test_vectors.csv) | `d3105bcd2b5130f56c30f63f5e27dce50ee94ad36d388547af0b35f81ea3fa95` |
| E088 | [runs/path_planning_phase2/installed_export/levine/track.yaml](../../../runs/path_planning_phase2/installed_export/levine/track.yaml) | `10ea2a66012166a1e134b41f4c87b17d91bde98e589a2377ccfc618b99fe3555` |
| E089 | [runs/path_planning_phase2/installed_geometry_oracle.json](../../../runs/path_planning_phase2/installed_geometry_oracle.json) | `6e66086619abd79d4870cf5c73e6d8c5ba33264d0ba7e876216b657f6da63a2b` |
| E090 | [runs/path_planning_phase2/mpc_tests.xml](../../../runs/path_planning_phase2/mpc_tests.xml) | `cc5f837cffc113b7afac02e1d79e72ae34ca3cb66d64605ecaf86f6235746efb` |
| E091 | [tools/mpc_contract/__init__.py](../../../tools/mpc_contract/__init__.py) | `7a1811df2078c43fc04d1855e2c91112bf6a49941b9e4cccf021c78824a74210` |
| E092 | [tools/mpc_contract/core.py](../../../tools/mpc_contract/core.py) | `d2582301cad5bb58db7b659c68c864f7d8127e586bbfd72b012eae1cea28b2cb` |
| E093 | [tools/mpc_contract/experiments.py](../../../tools/mpc_contract/experiments.py) | `16330a07f02ab28c8eb6bbcb9d3780124fb7522c7fddebd9df39ff1c107a86cb` |
| E094 | [tools/mpc_contract/fixtures.py](../../../tools/mpc_contract/fixtures.py) | `04e7d3c0e322965db7cc995acf9df2ce5d90f795e8ac7d023dc3e74c2946095b` |
| E095 | [tools/mpc_contract/isolation.py](../../../tools/mpc_contract/isolation.py) | `ae7d492e5ae9e3376c88111f374c08978724877cba2203622e71fc2eea71bd17` |
| E096 | [tools/mpc_contract/shadow.py](../../../tools/mpc_contract/shadow.py) | `892c3f2c712ba63b2c60f291936d0288e6d13899d8ebbad8b6ecace339ad6a4f` |
| E097 | [tools/mpc_handoff/__init__.py](../../../tools/mpc_handoff/__init__.py) | `5bdca1532ea620a5935cb84ea79747a9f62770458d0ef9d1f9875bea2ab1718c` |
| E098 | [tools/mpc_handoff/core.py](../../../tools/mpc_handoff/core.py) | `58d798c13d77317968e31c44947b5d1fcfe53be8f09f9905da1673c4b7dce143` |
| E099 | [tools/mpc_handoff/fixtures.py](../../../tools/mpc_handoff/fixtures.py) | `74c7bd696c52ae1f19ba57edf3a773912c87a402361c36d3e66e40970a834feb` |
| E100 | [tools/mpc_handoff/offline.py](../../../tools/mpc_handoff/offline.py) | `75674f68c2f3bd91948f8ff878ad4d4dc76636a291ecd042c017c5d2312f1271` |
| E101 | [tools/mpc_handoff/protocol.py](../../../tools/mpc_handoff/protocol.py) | `94346a8a0fbe43db64657adf20c4a3f884a857ab61782a80b0c73b3e6d85b471` |
| E102 | [tools/mpc_handoff/replay.py](../../../tools/mpc_handoff/replay.py) | `d51d54f20157366a06b9a7ad5f15523fbb52c7a4c2b175d5ab0f365041c48ff9` |
| E103 | [tools/mpc_handoff/ros_consumer.py](../../../tools/mpc_handoff/ros_consumer.py) | `a6b436989ee73dde414dcdb3138cd8bea07d6502f28a9736b0fd63bf72f8dd7e` |
| E104 | [tools/mpc_handoff/runtime.py](../../../tools/mpc_handoff/runtime.py) | `503c5b4494f4c573fa1d674dd903c9f843fd85fd8937d0c4cf5d9da1224e6947` |
| E105 | [tools/mpc_handoff/transport.py](../../../tools/mpc_handoff/transport.py) | `3f3ee82ec73535edfc23de33eb433f4f66e3aa465747cb4dae0f38e6e7209e16` |
| E106 | [tools/planning_adapter/README.md](../../../tools/planning_adapter/README.md) | `a9b06d3adc00eae82b747e4e2cfdad93b0db05a36686521831f39777bd400c62` |
| E107 | [tools/planning_adapter/__init__.py](../../../tools/planning_adapter/__init__.py) | `f6168b6792c3347b1fd844d88bd3dd0356c8eb55b56cf5fdc2dc485e1d16322d` |
| E108 | [tools/planning_adapter/derive.py](../../../tools/planning_adapter/derive.py) | `f3e5c86f397522304dcc1c7e7cbcba977d1cda93f1ec673a22f44baae8cd8d63` |
| E109 | [tools/planning_adapter/reference.py](../../../tools/planning_adapter/reference.py) | `3ee40b11cfc04948edfafc1b5e701b443d1b36a93365583f590000bbbc058969` |
| E110 | [tools/planning_adapter/regions.py](../../../tools/planning_adapter/regions.py) | `87408d3ca42508e0df903b1dbdc6e6c1134ecc9a517158d367484847256cc428` |
| E111 | [tools/planning_adapter/track.py](../../../tools/planning_adapter/track.py) | `80f1db46c83077b0894ef66f76c55191c5275654b982d5ea628bffcb4298a328` |
