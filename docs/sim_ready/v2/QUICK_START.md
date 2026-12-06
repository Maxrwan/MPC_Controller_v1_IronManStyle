# Simulation Integration Quick Start

## Contents and prerequisites

The archive contains `source/src/apex`, all pinned configuration/Levine resources, schemas,
examples, tools, editable docs/PDFs and validation evidence. Numerical binaries are **not included**.
The available admitted runtime is Linux ARM64 CPython3.12.14 image
`sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3`,
transferred separately as `apex-pi-compute-v0-image.tar`. Exact versions/RECORD/native identities
are enforced by `source/configs/sim_ready/linux_arm64_py31214.json` and runtime admission.
Do not `pip install` into ROS or assume image names establish native identity. Linux AMD64 under
WSL2 is a missing target, not a selectable qualified configuration. See LIMITATIONS.md.

## Verify and unpack

```sh
shasum -a 256 APEX_CONTROL_SIM_READY_V2.tar.gz
# Compare with the separately delivered archive digest before extracting.
tar -xzf APEX_CONTROL_SIM_READY_V2.tar.gz
cd APEX_CONTROL_SIM_READY_V2
shasum -a 256 -c CHECKSUMS.sha256
```

Retain the independently supplied `manifest.json` SHA256. Its source export digest is the trust
anchor supplied as --source-manifest-sha; do not replace it using untrusted colocated metadata.
All `EXACT_REVISION` and `SOURCE_EXPORT_SHA256` below are the manifest's exact identities.

## Portable scripted connection check

On the repository's existing Python3.12 environment with pinned dependencies:

```sh
VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=source/scripts:source/src \
  python3 source/examples/sim_ready/v2/scripted_session.py --output /tmp/apex-v2-scripted-new
```

This is 31 genuine-grid sample/application events with scripted preparation packets and no physics
or solver. It validates the public sequence, not numerical tracking. Python3.10 can use the stdlib
client alone; the full numerical module still requires the admitted Python3.12 environment.
The complete valid/invalid example messages are under `source/examples/sim_ready/v2/messages/`.

## Admitted native preflight

Load the separately delivered immutable image, then use the bounded supervisor:

```sh
docker load --input /path/to/apex-pi-compute-v0-image.tar
python3 source/scripts/sim_ready/v2/launch.py \
  --source "$PWD/source" --manifest-sha SOURCE_EXPORT_SHA256 \
  --revision EXACT_REVISION --output /tmp/apex-v2-native-preflight-new
```

This hashes installed distributions, loads pinned native libraries, observes one-thread execution,
checks symbolic composition with optimizer construction denied, then runs the scripted public example.
No image pull, rebuild, dependency installation or genuine solve occurs. Inspect supervisor.json,
worker/result.json and worker.log. An incompatible AMD64 image must fail; never disable admission.
The assignment's genuine2s allowance is separately claimed and consumed only as recorded in VALIDATION.md.
Do not rerun a successful/failed smoke without new explicit authorization. Preflight is reproducible.

## AF_UNIX sidecar service and ROS client

Create private shared socket and fresh evidence directories. Run the service with the exact image
and source mounted read-only. This command opens the service; initialization requests genuinely
construct/solve the controller, so actual Simulation motion/startup/runtime gates must be established
before sending them. The ARM64 command is a supported-source procedure, not AMD64 qualification.

```sh
mkdir -m 700 /tmp/apex-v2-ipc
mkdir /tmp/apex-v2-service-evidence
docker run --rm --name apex-v2-service --network none --cpus 1 \
  --memory 1g --memory-swap 1g --pids-limit 128 --read-only \
  --tmpfs /tmp:rw,size=64m -e PYTHONHASHSEED=0 -e PYTHONDONTWRITEBYTECODE=1 \
  --mount "type=bind,src=$PWD/source,dst=/source,readonly" \
  --mount type=bind,src=/tmp/apex-v2-ipc,dst=/ipc \
  --mount type=bind,src=/tmp/apex-v2-service-evidence,dst=/diagnostics \
  --workdir /source --entrypoint python \
  sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3 \
  -P -S scripts/sim_ready/v2/server.py --revision EXACT_REVISION \
  --source-manifest-sha SOURCE_EXPORT_SHA256 --socket /ipc/control.sock \
  --output /diagnostics/run
```

The service uses a30s per-message timeout, 180s connection lifetime and50000-request cap. Deterministic
host execution can be slower than simulation time; these are resource guards, not real-time claims.
Use the bounded supervisor for qualification runs. The external owner must supervise service lifetime,
stop physics on disconnection/inhibition and confirm cleanup; do not detach an unowned worker.

The ROS Python3.10 process needs only these stdlib-compatible files: v2/wire.py, transport.py,
actuator.py and the bridge example. With `source/src` on PYTHONPATH, importing these files does not
import NumPy/SciPy/CasADi. `ROSControlBridge` takes an actual characterized native latch adapter:

```python
from apex.sim_ready.v2.transport import Client
client = Client('/tmp/apex-v2-ipc/control.sock')
print(client.call('identity'))
# Owner supplies the exact schema messages and actual latch operation:
# load_reference -> initialize -> actual preposition/report -> enable
# At each authentic100Hz event: step -> actual latch/report -> advance physics.
client.call('close', 'OWNER_ENDED_NO_MORE_PHYSICS')
client.close()
```

`examples/sim_ready/v2/ros_client.py` contains the reusable complete lifecycle bridge. It makes no
ROS subscription assumptions, no pose-to-CG guesses and no target-speed conversion. The owner
connects authentic estimator and clock callbacks to it. Actual Gym/ROS execution is untested.

## Repository export and packaging

From a committed reviewed V2 checkout, after focused verification:

```sh
python3 -P -S scripts/sim_ready/v2/export.py --revision EXACT_REVISION \
  --destination /tmp/apex-v2-source-new
python3 -P -S scripts/sim_ready/v2/bundle.py --revision EXACT_REVISION \
  --destination /tmp/apex-v2-package-new
```

Both reject dirty tracked or unauthorized source. Preexisting unrelated exports are excluded from
source membership. Review final archive and manifest digests separately from native admission.

See [optional reference/velocity progression and recorded replay](PROGRESSION.md). Constant1m/s
is the initial required benchmark; compliant spatially varying body-vx profiles use the same API.
Reference speed does not impose an actuator cap. Subsequent Simulation evidence must include
exact engine/source/vehicle/launch identities and original physics/application histories.
