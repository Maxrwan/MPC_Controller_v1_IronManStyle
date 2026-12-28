# APEX Lite software verification

Implementation revision `a68ad05110e461d86c7c5f4150fbb19398976eef`.
Engineering Review independently traced the Perception and ESP code and
rechecked the implementation after corrections to forward target admission,
reference identity, pre-transmit freshness, publication-based slew,
terminal logging, and SID input provenance. Demonstration tolerances were
committed in `64c93a7` before running the cases.

## Representative closed-loop cases

Both fixtures start at rest. The circle has a 3 m CG reference radius and
starts 0.10 m off the path and 0.12 rad off the reference heading. An independent
kinematic plant runs at 200 Hz and Lite evaluates at 100 Hz. The archived
measurements below are software-model results, in SI units.

| Metric | 4 m straight | One circle from offset |
| --- | ---: | ---: |
| First crossing of 0.20 m/s (s) | 0.400 | 0.560 |
| Completion time (s) | 4.875 | 19.850 |
| Completion progress (m) | 4.00326 | 18.85328 |
| Peak cross-track magnitude (m) | 0 | 0.10000 |
| Settled maximum cross-track magnitude (m) | 0 | 0.00102 |
| Settled maximum speed error (m/s) | 0.03197 | 0.00379 |
| Proposals before the simulator terminal sample | 488 | 1,985 |

All prospective tolerances passed. The terminal state was fed back through the
same Lite command source, which issued `reference_complete` and produced no
further command. All proposals met steering and longitudinal magnitude and
steering-rate limits. The demonstration adapter converts the native effort to
the existing kinematic simulator's derivative convention at the plant
boundary. No model weights, data or simulator code changed. Zero, injected
25 ms and measured computation tests used the existing latency scheduler.
The injected case held the preceding command as the plant moved, skipped two
releases in the first solve, and accrued 0.010 m of progress before application.

## Functional coverage and interfaces

The focused verification suite passed **93 tests**, including 27 Lite cases
and 66 existing planning-reference, kinematic unit and kinematic integration
cases. Lite cases cover valid standstill startup, heading and steering sign,
native command arithmetic and float32 bounds, open and periodic progression,
separate SID replay and recording, manual parsing and expiry, independent
process exclusion, stale/invalid/inhibited feedback, ROS publisher contention,
readiness timeout, scheduled deadline and transmit-time slew checks.

The pinned Perception repository's own non-ROS command-link suite passed
**16 tests** against its software ESP model. A separate probe with selection
metadata suppressed confirmed no spontaneous arming, explicit operator
arming, standalone 0.1 rad and 0.5 m/s² native output, native latch
with `EXTERNAL` and null correlation, and modeled watchdog disarm after
publication ceased. Lite decoded the actual bridge latch format and a
software-generated actuator-status message. That fixture did not represent
a genuine hardware interlock. The pinned Workbench loader accepted converted
software data with its exact integer nanosecond timestamps and unavailable
observations retained as missing.

ROS 2 and target endpoints were unavailable in this verification
environment. The interface evidence covers the actual bridge link code,
publisher-schema source and message-level validation. It does not cover DDS
delivery, Linux ARM/Pi timing, firmware testing on the physical board or
vehicle operation.

## Reproduction and preservation

From the source checkout using its development environment:

```sh
PYTHONPATH=src python -m pytest -q -s tests/apex_lite \
    tests/unit/test_planning_reference.py tests/unit/test_kinematic.py \
    tests/integration/test_kinematic_track.py
ruff check src/apex/lite tests/apex_lite
```

The runtime and example bundle can be used with a sourced ROS 2 workspace and
the required Perception message package. All four entry point help pages
loaded from the extracted bundle with a standard-library-only Python process.
The bundle contains no numerical controller tooling or external binaries.

The diff against frozen M1 is restricted to the Lite sources, examples and
tests, plus documentation and handoff entries. Main, the integration branch
and the M1, Performance Synthetic and Physics Refinement tags were checked
against their pinned remote revisions. No branches were merged and no external
departmental repository was changed.
