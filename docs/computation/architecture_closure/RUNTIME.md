# Continuous ASAP and controlled local qualification

A-JIT uses the frozen variable-release asynchronous runner, original nonlinear
predictor and rolling delay estimator. The only numerical-backend substitution
is installation-time compilation and sealed startup loading of the same NLP.
ASAP-JIT uses the same artifact. ASAP-R-JIT uses the same runtime with its
individually qualified reserve graph only if the single authorized recovery
attempt qualifies it.

| Event clock | Controlled local condition |
| --- | --- |
| Logical preparation | 150 ms after release, including planning and gains |
| ASAP stitch | 200 ms after the preparation starts |
| A nominal release | 200 ms, with accepted urgent-replanning behavior |
| Tracker and command application | 100 Hz, 5 ms logical application delay |
| Plant | Existing V2, at most 5 ms per integration step |
| Attempt extent | First lap, scientific stop, or 40 simulated seconds |

The tracker holds the preceding physically applied command until the pending
request reaches its application time. On an event tie, the pending application
is serviced before completion, scheduled activation, or a new tracker request.
Startup uses the common measured state with the existing launch hold. Future
ASAP requests use the latest committed reference covering the future stitch
time and the old nominal command's left limit. Fractional states use the
incumbent RK4 derivative and shooting-interval curvature with the same 25 ms
substep ceiling. Exact nodes keep admitted state values. Commands and gains
retain the published timestamps and zero-order hold indexing. The derivative
and applied steering still have their own time-dependent continuity behavior.

Raw optimizer requests, responses and admitted records are journaled before
dependent work. ASAP journals future commitment and physical activation
separately. A control denial, application fault, or optimizer or packet
rejection is a scientific stop. A fixed-release miss remains an observed
scheduling outcome. Partial journals retain their last confirmed physical
checkpoint and do not substitute an in-flight operation for a completed one.

The comparison reuses the A1-CT pace, tracking and missed-renewal tolerances
in its prospective protocol. The reserve variant's pace is recorded as an
experimental cost. A passing full-lap disposition requires the uncensored
common experiment and all hard domain and authority checks.
