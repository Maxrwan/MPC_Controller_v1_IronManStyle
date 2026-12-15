# Engineering Review and Verification

**Engineering Review PASS · VERIFIED_AWAITING_ACCEPTANCE**

| Identity | Revision or SHA-256 |
| --- | --- |
| Accepted Control foundation | `0aec3d838ee58578923ec9db7d8ee79a23c2e9c6` |
| Original Supervisor | `641a5e13df5bbee9491f107593ec309a43b7488b` |
| Original Backup | `a491d611f0c6fca70c2f3297f8c75fc0a5691a2e` |
| Supervisor cumulative patch | `5261b0ec3dbb797e5e5e6843146340c94d1fd9288ef1782feeedeb9dc2f42833` |
| Backup cumulative patch | `3563624ed7e528d9509a63cd8168fd67ad5d7f0e1754e212e99bd47cbfffef9b` |
| Updated shared synthetic profile | `40a75496b1f112cca0c5ef07575c0eb680e47d552edcdc581c9dc81e9996793a` |
| Architecture Closure Pi distribution | `b466b52ed99d042092c3bb2d0b4b78f06a2e1ba0005b0d1ba4855b0684807036` |
| Comparative Pi qualification distribution | `e11a0cc53152d590b470ff716fac43dfabed89475b84d7f442671c1d62b65ebb` |

## Review

- The seven existing states and the normal RECOVERY decision path remain
  intact. The launch grant qualifies a source only inside STANDBY.
  Command selection, its bounded lease and the confirmed native latch
  remain separate. Nominal takeover uses original admitted Control
  health, the existing clean dwell and steering compatibility with the
  last acknowledged selected Backup proposal.
- Backup launch uses the same gap geometry, obstacle checks, steering
  anchor and longitudinal feedback as ordinary Recovery. The new speed
  cap is limited to a live launch grant. The actual selected proposal
  retains its original stamp and frame. Tagged proposals lose eligibility
  outside the grant.
- The source review traced travel and time limits, expiry, loss of sensor
  validity, kill priority and manual rearm through selection output.
  Control consumes original feedback directly. Supervisor callback
  forwarding and its separate periodic 50 Hz watchdog and state timer
  retain their original timing roles.

## Focused verification

- Both patches passed `git apply --check` and applied to clean exports of
  their exact original commits.
- **148 tests passed** across the patched Supervisor suite, Control port
  and combined in-memory transport fixture. The fixture instantiated
  both patched ROS wrappers and exercised unauthorized STANDBY, rejected
  and authorized requests, zero-speed launch, effort bounds, the nominal
  dwell and steering gate, observed-travel and time cutoffs, missing
  grant responses, blocked LiDAR, active faults, kill and rearm. It also
  exercised existing reactive Backup, native input handoff, SAFE_STOP,
  ESTOP and 100 Hz nominal callback forwarding.
- The held-input scalar fixture starts at zero speed and applies the
  selected native longitudinal proposal over each 10 ms interval. It
  reached 0.5 m/s at **0.75 s** and selected nominal at **1.76 s**,
  after **0.852 m** of observed travel. The test provides an explicitly
  synthetic Embedded acknowledgment for each commanded input.
- The Control callback fixture delivered 100 distinct original samples
  spaced by 10 ms and checked every timestamp and sequence at the adapter
  boundary. Shared and departmental modules parsed using Python 3.10
  grammar. Both existing nominal configurations matched the shared
  profile in a construction-only check.
- Recomputed all **467** Physics V2 execution-source hashes, the five
  shared profile source hashes and both Pi archive SHA-256 fingerprints.
  All matched the retained identities. Physics V2 and historical
  performance tags remain at their established targets.

ROS executor behavior and on-vehicle timing, actuator interlock,
application acknowledgements, watchdog enforcement and physical stop
distance require departmental commissioning. The scalar test covers
launch authority and timing logic with original software components.
No racing campaign, native build, Raspberry Pi workload or vehicle
operation was dispatched.

[Contract](CONTRACT.md) · [Departmental patch sequence](HANDOFF.md)
