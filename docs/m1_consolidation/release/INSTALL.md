# APEX Control 1.0.0

This wheel installs the selected synthetic ASAP Preview controller. [Final mathematics and configuration](../CONTROLLER.md) · [Public interfaces and authority](../INTERFACES.md) · [Component ownership and runtime entry points](../IMPLEMENTATION.md)

## Install

Use a clean CPython 3.12 environment with compatible binary packages. Check the
wheel against the published SHA-256 first. The wheel metadata pins dependencies.
Use a suitable binary wheelhouse for offline installation.

```sh
python3.12 -m venv apex-control-env
apex-control-env/bin/python -m pip install --only-binary=:all: ./apex_control-1.0.0-py3-none-any.whl
```

Install the same wheel with the `[sirl]` extra for the optional advisory tooling.
Lateral, velocity and acceleration remain disabled. The wheel does not require
Git, a research checkout, Simulation, ROS, a compiler or evidence archives.
The ROS node and departmental message packages are external when the ROS port is used.

Set the supported single-thread numerical settings before imports and initialize
the native session before starting worker or transport threads. Pass the actual
monotonic clock-domain reading and agreed producer identities.

```python
from apex.control.m1.assets import installed_assets
from apex.control.m1.factory import open_session

session = open_session(
    installed_assets(), qualified_artifact_directory,
    frame=agreed_frame, clock=agreed_clock,
    latch_producer=embedded_producer,
    history_capacity=128, now_ns=owner_clock_ns(),
)
```

Use `SessionRosPort` in a serialized ROS owner loop or `AsyncPreparation` with
the host's clock, service timers and wakeup. Use `compose` for separately
authorized synthetic execution with an explicitly injected backend. The native
entry point fails closed on platform, seal or dependency mismatch.

## Retrieve the existing Pi artifact

From the **original campaign user's Raspberry Pi account**, copy the manifest,
generated C, linked library and serialized solver from
`~/.local/share/apex-pi5/shared-v2/`, plus sibling `shared-v2.sha256`. These
read-only collection commands require no optimizer activity.

```sh
cd "$HOME/.local/share/apex-pi5"
cat shared-v2.sha256
tar -czf /tmp/apex-m1-qualified-shared-v2.tar.gz \
  shared-v2.sha256 shared-v2/artifact.json \
  shared-v2/apex_closureHeOppC.c \
  shared-v2/tmp_casadi_compiler_shelltu7zJx.so \
  shared-v2/ipopt.casadi
```

Expected manifest and seal are
`8a1adc04c3f75d43b22284e4962c59eab0a0366f0bbe8c9433846507d6ef3c76`.
Bind every payload byte count and SHA-256 to [the returned, unedited installation manifest](pi-artifact.json).
Extract to an immutable installation directory and pass its `shared-v2` path
to `open_session` on an ABI-compatible Pi environment. The original ABI is
Linux aarch64 `6.18.60+rpt-rpi-2712`, glibc 2.41, CPython 3.12.14, little-endian
64-bit, with the dependency binaries recorded in the manifest. Preserve the
original seal and artifacts. The return archive supplies the installation receipt
and prior parity evidence. This release has had no access to the target payload
or to a compatible Pi environment for actual admission through the consolidated
loader. No rerun or rebuild is needed to retrieve the files.
