# M1 Simulation SDK delivery and verification

**SDK packaged. Levine Gate A numerical acceptance blocked.** The authorized
Control SDK adds an initialization-only `apex.m1-simulation-sdk/levine-1`
composition with the approved Gym-derived vehicle and unchanged M1 1.0.1 runtime.
The package includes the original wheel, one `apex_sim.py` entry point, exact
vehicle and Levine assets, locked native dependencies, install/verification scripts,
an independent plant example and the read-only-intake-derived Simulation launcher
patch. [SDK instructions](../../tools/m1_simulation_sdk/README.md) ·
[Composition and provenance](../../tools/m1_simulation_sdk/composition.json)

## Software verification

- On native Darwin ARM64 and emulated Linux AMD64 CPython 3.12, clean offline
  installation of the extracted candidate passed archive digests, wheel-file
  readback, pinned solver binary checks and `pip check`. Both reproduced graph
  SHA-256 `5eb78e76379f0a77540ee9ef311c747828660b52b55688f8c8b0d03b23acbd2f`,
  bounds SHA-256 `10d4fe3e5aa36b87e8d69b6f437a50c86181ea2949c42d365cba79234feaa4b1`,
  and 88/123/386 variables/parameters/constraints. These checks used no optimizer.
  Linux image digest `sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`.
- All 21 focused tests passed in `tests/unit/test_m1_simulation_sdk.py` and
  `tests/unit/test_m1_control.py`. Coverage includes frozen admission and
  chronology, Levine vehicle/reference integrity, framed IPC, typed delayed
  Localization fixtures, skipped-event containment, stale/replay rejection,
  reset and modified asset detection. The pinned external patch passed
  `git apply --check` against a source-exact a888fb5 staging copy.
- Independent Engineering Review verified the source and archive correspondence,
  frozen wheel and configuration, preflight, compatibility patch and episode
  evidence. Simulation and Planning were read-only throughout. The report
  distinguishes synthetic plant receipts from live Gym/ROS and physical actuation.
- The tested implementation source was `d09a6620bf7c85bb882abdaee8af3d2ade417787`.
  The candidate ZIP SHA-256 was
  `44b8ecc17beab1f8c0b97c7fb13d961fc066db292cbe6d3e53ab44106da1a177`.
  The delivery revision adds documentation and raw evidence. Packaged runtime
  members and configuration match the tested ZIP byte-for-byte.

## Sole numerical execution

```sh
.venv/bin/python -EBs example.py --seconds 1.0 --output /tmp/apex-sdk-evidence
```

Native Darwin ARM64, CPython 3.12.14 and the locked CasADi 3.8.1 IPOPT backend.
The running packaged worker received genuine 100 Hz CG ground truth from the
independently integrated Simulation NumPy V2 fixture. The external fixture
projected the actual managed Bridge rolling pose and latched the native pair from
each permit. No live Gym, ROS or hardware process participated.

| Evidence | Observed |
|---|---|
| Logical time | Absolute origin 10,000,000 ns. Containment at 763,000,000 ns, 0.753 s elapsed of a requested 1.000 s. |
| Event accounting | 274 ordered IPC calls, 159 ticks, 158 positive intervals of at most 5 ms, 76 genuine 100 Hz state samples. Exact activations at 169,461,482, 312,461,482, 479,000,000 and 653,500,000 ns. |
| Offers and applications | 60 offers. 57 exact permit/latch/ack chains, two stitch-related cancellations and one pending selection at containment. Last native receipt at 755,000,000 ns. External containment prevented the pending application at 765,000,000 ns. |
| Observed limits | Steering −0.014736 to +0.032157 rad, elapsed slew maximum 1.0 rad/s, native longitudinal −0.231261 to −0.032586 m/s², sampled forward speed 0.916094 to 1.000000 m/s. |
| Plan 5 | Released at 596,000,000 ns with a committed warm seed. Its preparation completed on the host and returned `Maximum_Iterations_Exceeded`. Frozen M1 processed the failed result at the 763,000,000 ns logical availability boundary. Plan 4 was still active. Plan 5's scheduled 779,000,000 ns stitch was never reached. |
| Expenditure | One execution out of two. Preparation wall sums to 1.332567 s and process CPU to 1.111001 s. Approximate outer wall through the failed tick was 12.7 s from journal file timestamps. Cleanup and exact aggregate process wall were not independently timed. The bounded runner's wall watchdog, socket timeouts and cleanup bound kept the attempt within the 120 s allowance. |

The deterministic single-thread mode was set before numerical imports and checked
for recognized native pools. No pools were enumerated on the Darwin smoke host.
The per-preparation CPU/wall observations are retained without claiming complete
native-library thread enumeration or real-time performance. The failure occurred
during numerical preparation within the original cap, before the scheduled stitch,
with no missed logical event. Further numerical work stopped at that scientific
gate. The result does not identify a feasible alternative or justify adjusting
the numerical caps, vehicle data, reference or schedule.

[Raw endpoint journal](verification/levine-native-journal.jsonl.gz) ·
[Raw worker log](verification/levine-native-worker.log) ·
[Reconciled quantities and raw digests](verification/levine-native-reconciliation.json)

## Integration disposition

The software and archive are available for experimental integration and inspection.
A successful one-second Levine run, live Gym/ROS and authoritative Localization
control remain unqualified. The global-only worker has no operation for local
reference adoption. The supplied patch preserves the existing Gym native latch,
guards and clock path and declines active-local modes. Obstacle invalidation,
source expiry and immutable local-preview admission remain outside this release.
