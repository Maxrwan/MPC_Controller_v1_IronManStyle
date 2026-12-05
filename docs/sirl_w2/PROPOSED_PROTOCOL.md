# SIRL-W2 proposed numerical protocol — NOT AUTHORIZED TO EXECUTE

This is a prospective review proposal, not a budget allocation or campaign launch. W2 WORK
permits mathematical/software tests and retained-data analysis only. W1's shared ledger remains
at 1807.435470 s  / 13 attempts; it is neither reset nor available automatically for W2.

## Single scenario and initial gate

Propose the same gamma-1 track/target with a single, uniform **synthetic plant friction
coefficient mu=0.25**, nominal predictor/TVLQR/backup mu=1.0, and all cornering stiffnesses
nominal. This replaces the W1 plant-stiffness perturbation for a separately identified W2
scenario; it does not add a second mismatch or support a mismatch-isolation claim. Reduced
available grip is physically relevant to velocity adaptation. These values are synthetic,
not identified wet-road/vehicle measurements. No mismatch search is proposed.

Prescribe tangential bounds +0.65/-0.85 m/s², lateral planning bound 1.90 m/s² and aggregate
combined planning envelope 0.8*mu*g=1.962 m/s², using the existing synthetic g=9.81 m/s².
The unchanged original gamma-1 contour must pass strict loader and continuous W2 admission
before any execution. Static contour feasibility does not establish actual command-domain,
native chronology, baseline completion or learning headroom. In particular, a lower-grip plant
can reject nominal-controller longitudinal commands; such a failure stops the scenario.
Do not retune the controller, friction, speed or learner to rescue it.

After separate numerical authorization, at most two short section pilots may check the fixed
case with the existing 8 m approach, 18–31 m score, exit past 35 m and existing preview/hold
conditions. They are health pilots, not full-lap learning evidence. Then obtain two complete
baseline laps. Proceed only if all independent health gates pass and the two full recordings
produce a repeatable nonzero demand signal. If no excessive demand is established, report a
scientific no-op/stop; do not lower the 0.8 utilization trigger to force a demonstration.

## Modes and comparisons

Use original gamma-1 reference as immutable target in all modes; report its lateral tracking
error separately from requested and realized speed. Controller, replay schedule, source pin,
initial state, plant and solver configuration remain matched across comparisons.

1. Disabled: two original-reference full laps (the scenario baseline).
2. Lateral-only: two full laps with the retained W1-B update 3 lateral weights and original
   velocity. This is re-evaluation at the new plant, not inheritance of its W1 efficacy.
3. Velocity-only: one QP proposal from the two disabled baselines, then two full candidate
   laps with lateral weights zero. No automatic further update.
4. Combined sequential: freeze W1-B lateral weights, form one velocity proposal from the two
   lateral-only recordings, then two full candidate laps. No simultaneous lateral re-learning.
5. Where signal/admission gates permit, two full laps each for a uniform slowdown control
   on each corresponding geometry. Choose the scalar from equal predicted reference travel
   time `integral(q/v ds)` to the targeted candidate, then admit the actual serialized control.
   Report actual lap-time discrepancy; if >1%, label the comparison unmatched and make no
   targeted-versus-uniform superiority claim. This is an evaluation control, not another learner.

Historical W1-B evidence is reusable for software identities, original behavior, retained
weights/packages and the demonstrated absence of a gamma-1 grip trigger. It cannot replace
new lower-grip baseline/repeatability evidence. Reuse W1's real-controller worker mechanics
only after review authorizes an explicit W2 request/reference route; its frozen controller and
runtime authority must stay unchanged. There is no W2 racing launcher in this WORK delivery.

## Prospective acceptance and stops

Retain every W1 scientific gate: valid native applications and holds, replay scope proof,
modeled planner/codriver deadlines, command freshness/domain, successful preparation/solve,
no fallback, corridor/slack and geometry limits, complete spatial coverage and seam discrepancy
<=1 mm. Error repeatability <=0.1 mm RMS and utilization repeatability <=0.03 at proposed
trigger stations are prerequisite. Reference-only admission never retains an iteration.

For velocity candidates, propose all of:

- Target RMS at least 10% lower than the corresponding geometry baseline, and absolute
  reduction >max(0.1 mm, twice measured scatter); peak/P95 deterioration <=5%.
- High-demand-region utilization P95 reduced by at least 10%, no peak increase beyond 0.01,
  and no increase in time at utilization >=0.98. Retain force/domain checks independently.
- At least 25% fewer stations jointly exceeding the declared error and utilization thresholds.
- Actual speed no greater than the original and previous accepted contour; per-update squared
  reduction <=0.25 m²/s²; minimum reference speed 0.5 m/s. Complete delivered profile certified.
- Lap-time penalty <=5%, minimum center clearance loss <=5 mm, and the existing 10% steering
  and spatial-error-variation nondegradation restrictions. Report actual realized velocities;
  reference order does not guarantee identical realized speed order pointwise.

These proposed numbers need Primary approval before freezing. A software certificate does not
guarantee that the joint tracking/demand criteria can be met. Preserve every rejected candidate
and previous retained reference; stop on genuine failure, unresolved repeatability or insufficient
demand. No threshold/spacing/gain/regularization rescue, second discrepancy or broad tuning study.

Keep offline scientific disposition separate from every measured host event and real-time
compliance. Record all >10 ms codriver and >100 ms preparation events with available components;
an overrun still fails observed real-time compliance. Keep the 25% P95 deterioration review flag
and computational promotion disposition separate. No physical deployment authority.

## Proposed resource ceiling and review boundary

Request, but do not allocate, a new separately authorized W2 ledger capped at **3600 s and
14 attempts total** (two optional section pilots plus twelve full trials). These are ceilings,
not execution targets. Per trial retain 900 s wall/720 s CPU/768 MiB RSS/256 MiB output and
the 1 GiB free-disk floor; serial SINGLE native configuration and no competing measurements.
Measure throughput in the first authorized representative run and decline later stages if the
remaining budget cannot cover their minimal comparisons. No scheduling benchmark or extra
frequency/mismatch study. Software checks and illustrative QP plots do not consume or mutate
the W1 numerical ledger.

At most one velocity update per geometry is proposed initially. Frozen-reference independent
validation, additional iterations, independent Verification and Workbench integration require
later authorization. Stop this implementation at WORK_COMPLETE_PENDING_REVIEW.
