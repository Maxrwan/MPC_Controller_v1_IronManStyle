# Backup control and shared configuration handoff

> Use the [standstill launch handoff](../standstill_launch/HANDOFF.md) for
> the superseding cumulative patch pair and current profile digest. The
> sequence below is retained with the original Backup evidence.

**Engineering Review PASS · Verification VERIFIED_AWAITING_ACCEPTANCE**

The Control delivery extends accepted revision
`99407fc1b19c55761f75811c0f1107984bffc192`. This handoff completes the
synthetic interface and leaves architecture selection and the
Milestone 1 runtime port with Primary.

## Exact patch application

Apply each patch from the root of a clean copy at its pinned revision.
The cumulative Supervisor patch already incorporates the previously
accepted Control–Supervisor patch. Apply it directly to Mohamed's
original revision.

| Repository and exact base | Patch |
| --- | --- |
| Supervisor `641a5e13df5bbee9491f107593ec309a43b7488b` | [Cumulative Supervisor patch](supervisor-641a5e1-cumulative.patch) |
| Backup `a491d611f0c6fca70c2f3297f8c75fc0a5691a2e` on `ros_backup` | [Backup patch](backup-a491d61.patch) |

```sh
git -C "$SUPERVISOR" apply --check "$APEX_CONTROL/docs/backup_control_shared/supervisor-641a5e1-cumulative.patch"
git -C "$SUPERVISOR" apply "$APEX_CONTROL/docs/backup_control_shared/supervisor-641a5e1-cumulative.patch"
git -C "$BACKUP" apply --check "$APEX_CONTROL/docs/backup_control_shared/backup-a491d61.patch"
git -C "$BACKUP" apply "$APEX_CONTROL/docs/backup_control_shared/backup-a491d61.patch"
```

Set the shared profile path and digest for both processes, then use the
launch examples in the patched READMEs once the owners authorize ROS
integration. The Control source and stdlib-only shared modules are
available via the `src` path in the same checkout.

```sh
export APEX_VEHICLE_PROFILE="$APEX_CONTROL/configs/vehicles/apex_shared_synthetic_v1.json"
export APEX_VEHICLE_PROFILE_SHA256=9da4bcb4bbbb40f4248eeee6ec3898d53c54b387eb7cc4f2b1afc1e97e47bd95
export PYTHONPATH="$APEX_CONTROL/src:$SUPERVISOR:$BACKUP/apex_backup"
python -m pytest -q "$SUPERVISOR/test" \
  "$APEX_CONTROL/tests/unit/test_control_supervision.py" \
  "$APEX_CONTROL/docs/backup_control_shared/test_backup_supervisor.py"
```

[Shared contract and parameter inventory](CONTRACT.md) · [Verification](VERIFICATION.md)

## Outstanding owner responsibilities

- **Mohamed** Review the cumulative patch, confirm the paired Backup
  health/proposal topics on the selected ROS executors, and exercise source
  changes with actual acknowledged latches and original timestamps. Keep the
  accepted state, readiness and watchdog behavior.
- **Fayrouz** Review the forward-only patch with the real scan, frame,
  geometry assumptions and independent wheel-speed stream. Confirm
  reference behavior and operating margins once physical geometry and
  sensor characteristics are identified.
- **Fatma** Confirm the scanner and speed topics, original timestamps,
  clock, frame transforms and wheel-speed validity under localization loss
  and slip. Planning retains the existing LIMITED and return-reference
  responsibilities.
- **Embedded** Issue exact native application acknowledgements for both
  drivers. Agree on native force/mass translation, braking semantics, safe
  hold, rate checks at the latch, stale or pending command handling,
  independent expiry and ESTOP. Establish physical brake effectiveness and
  input observability. The exact physical launch mechanism below 0.5 m/s
  still needs a named owner and authorization.

## Minimal selected-controller port

1. Verify the selected nominal model and tracker against the shared profile
   before enabling publication. Keep the incumbent graph, policy,
   validation gates and warm starts.
2. Feed the authentic estimator and confirmed contiguous native history
   into its existing proposal path. Route the already-admitted nominal
   output through the accepted Control adapter, using the original lease.
3. Deploy the reviewed Backup and Supervisor patches together on the
   pinned interface. Confirm clock/measurement bindings and prove
   application-boundary rate and lease enforcement before physical enablement.
