# APEX Raspberry Pi 5 comparative qualification

Fatma, extract the archive into its own folder and open a terminal there.
Use the existing pinned ARM64 Python 3.12.14 environment. Once Primary
supplies the approved `PRIMARY_AUTHORIZATION.json`, place that file beside
`launch.sh` and run

```sh
./launch.sh
```

The launcher verifies the transferred files and source, checks the device
and the pinned environment, installs and qualifies each native solver, and
runs each eligible architecture once while idle. It then prompts you to
start the approved departmental workload and press Enter once. A build may
take up to 90 minutes per graph. The terminal shows the current architecture,
build elapsed time, hardware monitoring, and each outcome. Individual
outcomes and any incomplete observations are in the archive.

This benchmark replays recorded synthetic states and measures actual
computation and scheduling on the Pi. Replayed controls stay inside the
benchmark. Return the printed `*-results.tar.gz` and its `archived.json`
SHA-256 receipt. Temporary native artifacts are removed after the verified
archive is saved.

## Before authorization

`AUTHORIZATION_REQUEST.json` is the request for Primary. Primary supplies
the separate execution grant after approving the actual departmental
process signatures. For a read-only device and environment check, run
`./launch.sh check` while idle. The benchmark needs 8 GiB free disk,
1 GiB available RAM, Git, `cc`, and readable `vcgencmd` and kernel telemetry.

If the existing environment is active, the launcher uses it. Otherwise it
tries `python3.12` on PATH. To point at a known interpreter, set
`APEX_PI_PYTHON` to its absolute path. If dependencies are missing, use an
isolated Python 3.12.14 environment with the approved ARM64 wheels. The
benchmark launcher checks versions and leaves the existing environment
untouched. Install only into that separate environment if needed.

```sh
"$APEX_PI_PYTHON" -m pip install --only-binary=:all: --require-hashes --no-index \
  --find-links /absolute/path/to/approved/arm64-wheels   -r repository/docs/computation/a1_pi/requirements.lock
```

## If Primary needs a workload signature

With the representative departmental workload already running, identify its
PID using the normal departmental process tools. Choose one stable,
non-sensitive command argument that uniquely identifies it, such as the
actual script path for a Python process. Select its zero-based argument
index in the process command line. Argument 0 is the executable. Run

```sh
./launch.sh workload LABEL PID ARGUMENT_INDEX
```

Replace the three placeholders with the real label, PID and index. Return
the JSON containing `label`, `process_name` and the selected full
`argv_token` to Primary. Repeat for each independently launched process that
the approved condition requires. The helper reads only the selected process
and emits one argument. Primary issues the final grant. The workload can be
stopped normally after collection and restarted at the benchmark prompt.

## If the benchmark is interrupted

Keep the campaign workspace and partial records. After its processes have
exited, run

```sh
./launch.sh recover apex-pi5-compare-20261215-r01
```

Recovery verifies ownership and archives available records before removing
the temporary build tree. It does not restart the campaign. If verification
or archiving fails, send Primary the error and keep the original workspace.
