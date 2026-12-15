# Departmental standstill launch handoff

These cumulative patches supersede the previous departmental patch pair for
this integration. The original patches and evidence are retained. Apply
each cumulative patch once, directly to a clean copy at the specified
original revision.

| Department | Original revision | Patch |
| --- | --- | --- |
| Mohamed · Supervisor | `641a5e13df5bbee9491f107593ec309a43b7488b` | [Cumulative Supervisor patch](supervisor-641a5e1-cumulative.patch) |
| Fayrouz · Backup | `a491d611f0c6fca70c2f3297f8c75fc0a5691a2e` | [Cumulative Backup patch](backup-a491d61-cumulative.patch) |

Set `APEX_CONTROL` to this Control delivery checkout and `SUPERVISOR` and
`BACKUP` to the respective clean owner checkouts. Run the checks before
applying either patch.

```sh
set -e
test "$(git -C "$SUPERVISOR" rev-parse HEAD)" = 641a5e13df5bbee9491f107593ec309a43b7488b
test "$(git -C "$BACKUP" rev-parse HEAD)" = a491d611f0c6fca70c2f3297f8c75fc0a5691a2e
test -z "$(git -C "$SUPERVISOR" status --porcelain)"
test -z "$(git -C "$BACKUP" status --porcelain)"
supervisor_patch="$APEX_CONTROL/docs/standstill_launch/supervisor-641a5e1-cumulative.patch"
backup_patch="$APEX_CONTROL/docs/standstill_launch/backup-a491d61-cumulative.patch"
git -C "$SUPERVISOR" apply --check "$supervisor_patch"
git -C "$BACKUP" apply --check "$backup_patch"
git -C "$SUPERVISOR" apply "$supervisor_patch"
git -C "$BACKUP" apply "$backup_patch"
export PYTHONPATH="$APEX_CONTROL/src:${PYTHONPATH:-}"
export APEX_VEHICLE_PROFILE="$APEX_CONTROL/configs/vehicles/apex_shared_synthetic_v1.json"
export APEX_VEHICLE_PROFILE_SHA256=40a75496b1f112cca0c5ef07575c0eb680e47d552edcdc581c9dc81e9996793a
```

1. **Mohamed and Fayrouz** review and apply both patches with the same
   shared-profile digest, configured producer identity and real sensor
   frames. Confirm original stamps, grant delivery and revocation,
   watchdog behavior and lease expiry under the target ROS executors.
2. **Localization and Planning** validate original 100 Hz physical state
   estimates, comparable clocks, track and frame agreement, start
   alignment, obstacle status and configured fault flags. The final
   Control port subscribes directly to original estimates and retains
   100 Hz tracking and eligible nominal publication.
3. **Embedded** owns native command translation, actual startup latch and
   acknowledgements, the actuator-readiness lease, last physically
   applied steering and physical command-expiry enforcement. Confirm
   the independent signed speed stream, kill behavior, safe braking and
   handling of delayed or pending inputs across authority changes.
4. **Operator and safety owners** bind access to the service and
   authoritative topics. Once an authorized commissioning setup is
   ready, the operator can enable launch with the Supervisor launch
   parameter and issue the single explicit service request shown in the
   patched README. Confirm the launch envelope against the identified
   vehicle and documented stopping conditions before physical operation.

The software delivery uses synthetic limits. Primary acceptance and
departmental commissioning decisions precede target activation.

[Startup and rate contract](CONTRACT.md) · [Focused verification](VERIFICATION.md)
