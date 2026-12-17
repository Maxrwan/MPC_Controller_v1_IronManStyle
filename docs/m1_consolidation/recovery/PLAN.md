# M1 startup recovery protocol

Baseline 7bdcfe2dd49144c31646fc62922108984946c12b. The first activation
at 159.461482 ms compares nominal progress zero with plant progress 0.626803 m.
The gap persists at about 0.54 m before reversal. Offline reconstruction from
30 admitted seeds reproduces 423 proposals, including the 12 cut leases.
At 4.09 s the error already exceeds 0.084 m before the 4.095 s omission.
At nominal progress 21.735 m the failed trace has 0.183 m lateral error
versus 0.039 m in the nearest historical nominal sample. Unmatched states
and schedules preclude isolating cancellation or solver effects from that pair.

Hypothesis — assigning a release snapshot to the future startup stitch
puts the nominal trajectory behind the plant through curvature changes.
Forecast once from original feedback to that stitch with existing V2 prediction
and observed holds, extrapolating the last native pair. No recurring reanchor.
Keep the 4 m/s initial state and zero hold, 143 ms startup visibility, original
logical sequence, production Pi delay initialization, expiries and all gates.
No diagnostic run. Use one corrected installed lap via the unchanged supervisor
with the original receipt debited. No replacement for a scientific failure.

Check startup progress alignment against the old 0.626803 m gap and compare
tracking at common progress through 22.19 m. Require the entire unchanged
accept.py contract including all activation bounds, physical checks, admission,
slack, authority, acknowledgements and lap/RMS limits. Preserve every outcome.
This exposure cannot establish general robustness or target admission.
