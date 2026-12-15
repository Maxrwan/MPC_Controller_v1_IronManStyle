# Comparative Pi runner readiness

Assignment 1 delivers source, hardware safeguards and focused software
checks. The target proposal is inactive. Assignment 2 must pin a final
plan and issue the matching source-bound grant. No final distribution
archive exists in this assignment.

## Operator flow for Assignment 2

With the verified ARM64 Python 3.12.14 environment installed, the proposed
single command from the prepared checkout is

```sh
python3.12 experiments/a1_closure/prepi_launcher.py
```

The entry point sets repository import paths and native thread limits before
loading numerical modules. The packaged peer file PRIMARY_AUTHORIZATION.json,
outside the Git checkout, must come from Primary. It binds the exact source
and plan digest, one-use campaign identity, installation mode, permitted
optional previous campaign, and named departmental workload processes with
exact command tokens. The operator does not author the file.

The Pi preparation environment needs 64-bit Raspberry Pi OS, Python
3.12.14 and the hashes in [requirements.lock](../../a1_pi/requirements.lock).
Under the later approved package setup, platform wheels can be installed
into the prepared environment with

```sh
python3.12 -m pip install --only-binary=:all: --require-hashes -r docs/computation/a1_pi/requirements.lock
```

The target needs an ARM64 C compiler and linker available as `cc`, and
read access to `vcgencmd` and the standard system telemetry paths. The
launcher handles strict flags and backend installation. Temporary mode
is the default proposed grant. An optional persistent grant must identify
the desired mode and any previous installation explicitly.

The launcher verifies the inactive/final plan state, git source, 467
bindings, hardware identity, pinned packages, retained fixtures, available
resources and workload inventory. It installs once per distinct graph,
loads and checks each in two fresh processes, then runs the idle windows.
The operator starts the independently approved departmental workload and
confirms once. The runner resolves the recorded workload signatures to
actual live PIDs. It retains separate idle and departmental results and
returns a CAMPAIGN-results.tar.gz archive and its SHA-256 receipt. Send
that archive and the companion archived.json receipt to Primary. The
archive contains the per-architecture and phase outcomes, environment
and workload observations, build and parity receipts, replay records,
and the per-file hashes. A failed reserve build, artifact
check or replay records its own outcome. A-JIT uses the separately admitted
shared graph and its existing scheduling and preparation.

Both 12 s windows include retained measured progress past 25.090 m. A
healthy replay tracks an externally recorded history. An application,
handoff or deadline stop records the observed prefix only. Applied outputs
do not drive a virtual plant or any physical actuator.

For reserve replay, the live estimator uses the existing 150 ms initial
estimate, rolling median of five successful preparations and 40 ms
margin. Measure from release through the coordinator's actual commitment,
including anchor lookup, preparation, transfer and acceptance. Use this
observation only for subsequent releases, with no injected completion
duration. Physical references start at their prospective timestamps and
the coordinator publishes an overdue candidate only as a rejection.
Results include visibility, commitment, deadline slack, observed release
and activation intervals, optimizer, admission and gain timers, trajectory
reserve, tracker skips and the hardware/workload records.

## Proposed protections

- One build per required graph and up to 5,400 s of shared compiler/link
  time per graph, with 5,520 s whole installation worker allowance.
- 8 GiB free before claiming the target campaign. Maintain at least 1 GiB
  of available RAM and storage. Bound the campaign to 1 GiB of workspace
  output and reserve space for its archive. Check the worker's private
  process tree during each numerical phase.
- Sample the Pi temperature and firmware throttle flags every five seconds
  outside the tracker and planner. Stop at 80 °C, current or newly latched
  undervoltage, 15 s of continuing firmware cap/throttle, or invalid
  required telemetry. Record current and historical flag bits and sampled
  per-core frequency where the kernel exports it. A pre-existing historical
  flag alone does not constitute an active fault.
- Hold existing single-thread numerical policy. Keep process resource
  sampling and workload identity verification. A hardware or monitor fault
  stops campaign dispatch. A candidate rejection stops only that candidate.
- Keep shell, compiler and linker invocation blocked in every load and
  replay process. Use the same immutable graph with numeric first bounds
  per reserve request.

[Raspberry Pi firmware telemetry reference](https://www.raspberrypi.com/documentation/computers/os.html) ·
[CasADi generated native functions](https://web.casadi.org/docs/)

Temporary is the default proposed authorization mode. All generated
source, object, library, serialized backend and caches stay in a
campaign-owned directory. Archive compact evidence and verify archive
members before removing that directory. Persistent reuse requires explicit
opt-in and a separately named earlier campaign. Keep the validated C,
library, serialization, and identity manifest at their existing location.
A missing or corrupt manifest, payload or incompatible scientific identity,
ABI, dependency, solver setting or source blocks reuse. Both fresh
loading checks remain required for a reused installation.

For an interrupted run, leave the workspace and partial data in place.
After the original coordinator and its recorded process groups have
exited, the later packaged launcher supports

```sh
python3.12 experiments/a1_closure/prepi_launcher.py recover APPROVED_CAMPAIGN_ID
```

Recovery validates ownership, archives available evidence, verifies the
archive, and removes only the campaign-owned temporary build data. It
does not resume a consumed experiment or admit interrupted artifacts.
If the archive cannot be successfully verified, free storage outside
the campaign or return the entire unchanged directory to Primary. Neither
mode requires elevated privileges or changes to system cooling, power,
swap or unrelated files.

## Remaining Assignment 2 inputs

Review the exact local receipts. Select the final source revision, launcher
distribution layout, eligible architectures, target resource limits and actual
approved department workloads. Provide the pinned target Python environment
and nonprivileged access to the toolchain and firmware telemetry. Package
the approved source and traces with checksums and issue the final matching
grant only when ready to execute. Record real target data separately from the
Mac fixture measurements and synthetic disturbance evidence.
