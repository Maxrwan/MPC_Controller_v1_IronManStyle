# Bounded Hybrid exact-native software fixture

These prospective cases instantiate the repository's [reduced plan](../../docs/apex_hybrid_phase0/REDUCED_VERIFICATION_PLAN.md). The separate deterministic contract tests cover failures and authority behavior outside these moving cases. This runner does not assign physical handoff or deployment limits.

## Source and clock identity

Pin controller graph and assets through the frozen M1 profile on both stock and candidate paths. Use the independent NumPy V2 plant source with its matching parameters except for the single specified adverse case. Use one standalone local IPOPT solver per run with warm-start initialization and the accepted M1 nonlinear formulation and gains. The runner journals the executable commit, asset hashes, library identity, plant parameters and limits before use. This fixture does not exercise the production Pi solver.

Use integer-nanosecond simulation time, original 100 Hz state samples, a 5 ms logical sample-to-application delay and event-clipped plant steps of at most 5 ms. Startup preparation becomes visible after 143 ms and ordinary completions use the retained M1 cycle 143/164/136/167/152/146/161/138 ms. Pending receipt application precedes original feedback, worker completion, coordinator service and eligible proposal publication at a coincident stamp. Run genuine solves serially. Measured preparation wall time and process-thread observations are recorded alongside the logical readiness schedule and do not drive it. The fixed clock represents intervening plant motion, delayed preparation and skipped opportunities. It does not demonstrate onboard scheduling or realtime deadlines.

Use the exact-native simulation port with distinct estimator, single nominal session, governing external selection and independent plant endpoint. Only the endpoint changes the held input and generates the application receipt. Lease cuts cause a skipped application and the previous native hold persists. Start with a confirmed neutral hold and unchanged Planning identity. This is a rolling fixture. The established Supervisor launch, Backup, Embedded and physical authority paths are outside this runner.

## Prospective cases

| Order | Exposure | Bound and purpose |
| --- | --- | --- |
| 1 | Stock M1 | 1.20 s from 6.0 m unwrapped progress and 4.25 m/s. Get rolling-start and ordinary renewal reference on the part of the main straight with no expected Hybrid exit. |
| 2 | Hybrid already dynamic | Repeat the identical clock, initialization, plant and Planning segments for 1.20 s. Require byte-identical logical event digests for states, releases, anchors, optimizer decisions and gains, completion status, activations, eligible proposals, expired applications and held native outputs. Fresh session IDs and measured wall-time fields are excluded from the digest. |
| 3 | Matched Hybrid | At most 8.50 s from 0.0 m and 2.90 m/s. G2G10 gives a fast approach, right hairpin and natural speed recovery. Its speed target around 22–24 m is approximately 2.28–2.31 m/s, while the retained M1 recovery plant reached 2.478 m/s on this region. The case must supply Lite-to-dynamic, dynamic-to-Lite and Lite-to-dynamic applications and a subsequent ordinary renewal. These expectations are hypotheses before execution, including command compatibility on Lite's passage. |
| 4 | Plant mismatch plus late work | Same 8.50 s rolling segment with only front axle cornering stiffness scaled by 0.95 in the independent plant. The small, single perturbation is synthetic and isolates a plausible lateral plant mismatch without changing the vehicle's controller model. Make the first genuine Lite-origin startup result visible 20 ms after its own immutable stitch. A solved late result must remain unactivated and Lite must continue to latch eligible output on receipt. Require the same later transfer/renewal coverage. |

The synthetic fixture uses entry 3.30 m/s, exit 2.85 m/s and elective dwell 0.150 s, plus the frozen isolated M1 steering/force envelope. Lite uses the frozen vehicle's geometry, 0.70 m lookahead, 2 s⁻¹ speed feedback, a 3.90 m/s target cap and a 4.20 m/s eligibility ceiling within the configured synthetic reference coverage. The signed synthetic stopping-distance screen uses a 1.5 m/s² assumed deceleration and the fixture tracker and application delays. It is a progress-window screen. Additional Lite gates are in the runner and logged before execution. The 0.40 rad isolated steering box applies only in the original M1 fixture. It is not the limit of the departmental steering interface.

## Conjunctive checks

- One original proposal at most per 10 ms slot. Each applied output is selected under the unchanged external Control identity and matches an unexpired proposal and original state sample. No wrong-generation application, allowance after expiry or stale plan authority. Preserve skipped and pending events. Native application gaps after initialization and at terminal must stay within 35 ms.
- Common command box is ±0.40 rad and −3 to +2 m/s², with elapsed-latch steering slew at most 1 rad/s. Across each first switched application require steering change at most 0.02 rad and native acceleration change at most 0.70 m/s². These are fixture checks only. A switched application must occur within one 10 ms source slot plus 5 ms logical application offset of the switch.
- Retain authentic activation observations, exact-time plant discrepancies and original packet reserve. M1's six continuity component bounds and 0.050 s minimum activation reserve apply. Record active plan chronology and reject the intentionally delayed result before publication.
- Peak Planning error across matched and mismatch cases must remain within 0.22 m lateral, 0.35 rad heading and 3.10 m/s speed. The speed allowance includes intentional local Lite capping against the unchanged racing profile. Require at least 0.15 m sampled center clearance and bounded model force utilization. These are prospective synthetic scope limits and do not establish footprint or measured grip.
- Require Lite → dynamic → Lite → dynamic exactly once per repeated exposure. The observed speed-direction crossing to switch limit is 0.50 s and 0.70 s for the first delayed passage only. Report eligibility and first application separately. Reach at least 28 m and retain at least 0.50 s terminal dynamic time following the last switch, including an admitted ordinary renewal.

Run four cases serially once in the listed order on an explicitly reviewed revision. A failed case retains its full journal and partial summary, stops later cases and remains a failed case. Do not retry for fixture tuning under this plan. A setup error retains the campaign prefix. The output directory must be new.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=src \
  python tools/hybrid/verify.py /path/to/new/hybrid-verification
```
