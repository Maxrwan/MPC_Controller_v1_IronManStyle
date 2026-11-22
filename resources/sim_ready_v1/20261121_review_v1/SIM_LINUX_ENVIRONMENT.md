# Linux/Docker environment handoff

**Status: VERIFIED for the scoped static observations below; BLOCKED for W1 Linux admission.**21 November 2026. No fresh executable/native import/thread qualification was run.

## Exact sources and evidence

- Current selected Docker/image/file observations:[current_environment_observations.json](current_environment_observations.json).
- Structured inventory:[SIM_DEPENDENCY_INVENTORY.json](SIM_DEPENDENCY_INVENTORY.json), including29 lock declarations and the30-entry build-time freeze.
- Recipes:`docker/mpc/{Dockerfile,compose.yaml,requirements-linux-arm64.lock,wheel_sources.json}`; `docker/humble/{Dockerfile,compose.yaml,dependencies.lock}`; `docker/mpc_phase6/compose.override.yaml`.
- Earlier measured process/library evidence:`runs/mpc_docker_sidecar/output/validation-v2/environment.json`, `runs/mpc_docker_sidecar/output/phase7a/accepted-v1/integration/summary.json`.
- Earlier isolated metadata:`runs/mpc_phase7b2/sidecar_environment.json`; reports:`docs/{MPC_DOCKER_SIDECAR_SETUP,MPC_PHASE7B2_W1_SOURCE_INTEGRATION_PLAN,MPC_PHASE7B4_PORT_AND_RUNTIME_SPEC}.md`.
- Authoritative admission:`external/control_w1/90e20cbe7abeed3d08c8f55d26886dd28ae75b19/src/apex/preintegration/profile.py` and its `docs/pre_sid/preintegration/LOCAL_INTERFACE.md`.

Every source's current SHA-256 is in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). No credential/environment dump is included.

## Current observed facts

| Observation | Value | Scope |
|---|---|---|
| Docker daemon guest | Linux/aarch64, kernel`6.12.54-linuxkit`; Docker Desktop, server28.5.2 | Read-only daemon metadata, not a real-time scheduling guarantee |
| VM allocation reported now |4 CPUs;4,109,787,136 bytes total memory | Configuration observation only; no resource change or performance inference |
| All existing containers |7, all exited | No ROS, solver or transport process was started by this handoff |
| Sidecar |`apex-mpc-mpc-1`, image`apex-mpc:py312-arm64-v1`, Linux/arm64 | Image architecture verified with image inspect |
| Sidecar local image ID |`sha256:a43d0d9209faebf5edd6175ccbd6546faf0873167cb5e180bef5042a87fe930a` | Local image ID; not mislabelled as a registry digest |
| Sidecar resources/policy |1 CPU,1 GiB memory,128 PIDs; read-only root; default sleep; diagnostics bind only | Current container metadata agrees with base Compose; no ROS/actuator capability added |
| Sidecar Python header |`3.12.16` | `/usr/local/include/python3.12/patchlevel.h` read now; previous executable probe agrees; executable not rerun |
| NumPy/SciPy/CasADi |`2.5.3` / `1.18.1` / `3.8.1` | Current installed `.dist-info/METADATA` read from stopped sidecar, hashed; imports not rerun |
| IPOPT bundled header |`3.14.19` | `/usr/local/lib/python3.12/site-packages/casadi/include/coin-or/IpoptConfig.h`; does not prove current loaded plugin/linear solver version |
| Thread environment |OPENBLAS/OMP/MKL/BLIS/NUMEXPR/VECLIB limits configured as1 | Environment settings are not proof of loaded native thread behavior |
| Humble image |`apex-humble:humble-arm64-stage2`, Linux/arm64 | Actual image ID in observations JSON; `sim` and`visualization` currently stopped |

The selected METADATA paths are `/usr/local/lib/python3.12/site-packages/{numpy-2.5.3,scipy-1.18.1,casadi-3.8.1}.dist-info/METADATA`. Docker archive reads neither started a process nor extracted files into the project. Fresh Humble interpreter/apt package versions were not executed/probed: its recipe targets ROS2Humble, Ubuntu22.04, Python3.10; previously observed Python3.10.12 and recorded apt NumPy1.21.5/SciPy1.8.0 remain **historical dependency records**.

## Previously verified runtime evidence — not current probes

The saved validation environment reported IPOPT plugin available, one process OS thread and two loaded pthread OpenBLAS pools:

| Saved loaded library | Version | Threads then |
|---|---|---:|
|`numpy.libs/libscipy_openblas64_-f552eb69.so`|`0.3.34.106.0`|1|
|`scipy.libs/libscipy_openblas-b7e2810b.so`|`0.3.31.dev`|1|

Phase 7A worker records corroborate one OS thread/one thread per pool for those workers. The recorded architecture string is`neoversen1`; it is a backend report, not evidence of Mac physical CPU identity. These two pools do not establish which BLAS/linear-solver libraries IPOPT itself actually used. Full loaded native-library inventory/RECORD/linkage and actual thread behavior remain future admission checks.

Earlier sidecar report:241 automated passes +6 actual optimizations. Later Phase 7A:334 regressions and10 successful native calls including deliberately unusable delayed results. They used the older synthetic N4 bench; none is a new W1/Linux/Levine acceptance test. No historical test was rerun.

## Environment separation and deployment

Humble uses Python3.10/rclpy and a source bind`/workspace/apex`, with named volumes at`/humble_ws/{build,install,log}`. MPC uses separate Python3.12 and baked source at`/workspace/apex`; only host`runs/mpc_docker_sidecar/output` binds writable to`/diagnostics`. It joins`apex-humble-x11` with DNS alias`mpc`; Phase 6 uses input-only TCP8766 with no host port published. The optional phase6 overlay is prepared, not treated as deployed. Later code staging in diagnostics is not automatic image replacement.

`external/mpc_source/pyproject.toml` declares Python`>=3.12,<3.15`, but W1's exact admission is stricter. No MPC dependency may be installed into the working ROS interpreter by implication. Root Docker/default devcontainer configuration targets inherited Foxy; it is not the Humble/sidecar target.

## Unverified / blocked

Original W1 admission requires Darwin/Python3.12.14, supported Accelerate SINGLE, fresh isolated startup, exact source/ancestry/import paths, unchanged locked distributions and RECORD/native proofs, plus software/experiment gates. The current Linux target does not pass that literal admission. Earlier metadata additionally found ruff absent and pip25.0.1 outside upstream uv.lock. The current copied build freeze still records pip25.0.1/no ruff, but it is not a new exhaustive current distribution scan. No check was bypassed, removed or relaxed.

## Simulation will provide

Current static inventory/metadata/hashes, exact existing lock/wheel sources, preserved original image and separately prepared setup observations after authorization. The current resource allocation is disclosed, not proposed as a timing fix.

## Control must decide or supply

Approve a **new strict target policy and new source-owned revision**, retaining original Darwin admission. Decide exact Python/OpenBLAS/IPOPT/linear-solver/native file requirements; lock treatment of pip/ruff; per-worker bootstrap; source ancestry/allowlist and raw gate evidence; bounded new qualification allowances. Neither gamma2 approval nor older Linux solver compatibility approves Levine composition.

## Eventually required tests

Owner-approved stdlib metadata/hash/negative admission tests first; later isolated native RECORD/import/backend/actual-thread verification in every worker under separate permission. Construction and new bounded portability/numerical tests come only after those gates. Never rerun consumed W1 G0/G1/smoke or replace the working image as a review shortcut.
