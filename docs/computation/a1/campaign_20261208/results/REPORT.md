# A1 numerical evidence — pending independent Engineering Review

Neither B nor C qualifies under the approved two-operating-point adoption policy. Five cases completed both reconciled crossings; G2G10-B stopped once at the unchanged continuity gate. No case was retried. No production predictor is selected.

Exact executable: `8c293fc793a0c215f41a8b8147a8fa22a2bf9d24`. Dispatch delivery: `7736b79888aa28f05ad3461b31a9f252829280bb`. Accepted Physics V2 science remains `2d8697ed5ccb0decc8ec02979328808ae48e1c74`; all467 bindings are preserved.

## Native whole-run results

Costs are against experimentally instrumented A. They include required capture, private copies, validation, input preview, NLP/admission and gains, excluding explicitly timed evidence spans. These are descriptive host observations, not production savings, Pi timing or WCET. Native stages retain in-span recording overhead; exclusive backend and full cold/evidence clocks are separate in analysis.json.

| Case | Gate / laps | Complete mean wall/CPU [ms] | p95 wall/CPU [ms] | ey / heading / vx tracking RMS [SI] | Original step4 ey RMS [m] | Mean iterations |
|---|---|---|---|---|---|---|
| CE5-A | PASS / 2 | 58.9737 / 58.9377 | 72.4884 / 72.4646 | 0.00296034 / 0.00333619 / 0.013436 | 0.0016019 | 8.44724 |
| CE5-B | PASS / 2 | 54.3178 / 54.2887 | 66.9433 / 66.8706 | 0.00322299 / 0.0034867 / 0.0109975 | 0.00234432 | 8.44389 |
| CE5-C | PASS / 2 | 54.1946 / 54.128 | 66.7194 / 66.6874 | 0.0030285 / 0.00345078 / 0.013482 | 0.00181714 | 8.44724 |
| G2G10-A | PASS / 2 | 65.7886 / 65.761 | 79.2043 / 79.179 | 0.0210686 / 0.0652835 / 0.351097 | 0.0180099 | 12.0833 |
| G2G10-B | STOP / 0 | 67.0692 / 67.0525 | 78.2082 / 78.184 | 0.0349696 / 0.0586555 / 0.257019 | 0.0231562 | 13.9149 |
| G2G10-C | PASS / 2 | 63.1795 / 63.1513 | 76.7042 / 76.6762 | 0.0302959 / 0.0736242 / 0.356943 | 0.0269992 | 12.1786 |

Tracking units are m, rad, m/s respectively; heading errors are wrapped. G2G10-B values cover only its4.555s failed prefix and are not a matched full-lap comparison. Whole, lap1, lap2, median/max/p05/p95 and all sector/first-later/delay/target-kind/uncontaminated strata are retained in analysis.json.

## Complete strategy findings

- CE5-B: **SCIENTIFICALLY_VALID_ADOPTION_CRITERIA_FAILED**. Complete mean wall/CPU changed -7.895% / -7.888%; selected prediction RMS changed +46.346%.
- CE5-C: **SCIENTIFICALLY_VALID_ADOPTION_CRITERIA_FAILED**. Complete mean wall/CPU changed -8.104% / -8.161%; selected prediction RMS changed +13.437%.
- G2G10-B: **HARD_SCIENTIFIC_REJECTION**. Failed continuity; no full-lap adoption comparison is available.
- G2G10-C: **SCIENTIFICALLY_VALID_ADOPTION_CRITERIA_FAILED**. Complete mean wall/CPU changed -3.966% / -3.968%; selected prediction RMS changed +49.913%.

B discards the measured release error when sampling the active nominal state. At gamma-2, its rejected packet had physical-minus-nominal heading error **-0.2007293781rad**, beyond the unchanged0.20rad limit, at4.555s. The other five continuity channels remained within their envelopes; actual force/corridor observations before the stop did not indicate a physical-domain breach. The failed NLP packet, all raw answers, admitted decisions and histories are retained. This is a strategy/handoff failure, not proof of global physical infeasibility.

C retains current all-six state error and passed both physical cases. It improved several handoff channels relative to B on common A contexts, but remained much less accurate than A in multiple channels. Conservative complete preparation improved about8.1%, while its selected prediction RMS degraded about13.4%. At gamma-2 the complete mean improvement was about4.0%, below5%; lateral tracking RMS degraded about43.8% and selected prediction RMS about49.9%. It also introduced two deferred urgent releases and two busy triggers versus zero for A. Thus useful point-specific compute savings do not establish global adoption.

Both B/C use different known-pending input treatment from A and ideal zero unknown future tracker latency. The comparison concerns complete predictor strategies. The data do not isolate state approximation from preceding-input effects, or prove a unique cause of downstream tracking differences. No extra ablation or predictor change was made.

## Matched A-source handoff/input RMS

Each row uses identical recorded release contexts within its point:596 conservative and623 gamma-2. All source-case populations, including the failed B prefix as supplementary evidence, remain in paired.jsonl and paired_population_rms.csv. Error is forecast minus recorded truth at the intended target; heading is wrapped. Actual readiness/acceptance offsets and interpolation brackets remain separate.

| Point/method | vx [m/s] | vy [m/s] | r [rad/s] | heading [rad] | s_abs [m] | ey [m] | delta [rad] | a_cmd [m/s²] |
|---|---|---|---|---|---|---|---|---|
| CE5/A | 0.000270117 | 3.36341e-05 | 0.000504688 | 9.48635e-05 | 1.51023e-05 | 1.30052e-05 | 0.000175326 | 0.000272009 |
| CE5/B | 0.000200541 | 0.00240552 | 0.0306283 | 0.00433183 | 0.000829318 | 0.0006969 | 0.00618961 | 0.000157558 |
| CE5/C | 0.000252336 | 0.00113019 | 0.012473 | 0.00133749 | 0.000498127 | 0.000449651 | 0.00219901 | 0.000199133 |
| G2G10/A | 0.000435337 | 0.000429809 | 0.00901301 | 0.000271654 | 3.46942e-05 | 2.27796e-05 | 0.00281368 | 0.000117304 |
| G2G10/B | 0.00322112 | 0.00856703 | 0.0825984 | 0.0153611 | 0.00143035 | 0.00206382 | 0.012699 | 0.00299108 |
| G2G10/C | 0.00161615 | 0.00535691 | 0.0465854 | 0.0063077 | 0.001251 | 0.00161798 | 0.00555298 | 0.00119238 |

## Predictor costs on the same A-source contexts

| Point/method | Mean wall/CPU [ms] | p95 wall/CPU [ms] |
|---|---|---|
| CE5/A | 13.4864 / 13.4793 | 18.6886 / 18.6792 |
| CE5/B | 8.7866 / 8.77976 | 11.9667 / 11.9573 |
| CE5/C | 8.7962 / 8.78853 | 12.0729 / 12.0722 |
| G2G10/A | 10.1233 / 10.1181 | 13.1817 / 13.1723 |
| G2G10/B | 7.17914 / 7.17551 | 9.70173 / 9.7027 |
| G2G10/C | 7.17477 / 7.17196 | 9.64699 / 9.6464 |

The prospective25% predictor and5% complete mean improvements,10% degradation limits,90% positive-margin retention, no-additional-event and coverage/sample-count rules are unchanged. Each criterion is exported individually in criteria.csv. No near-zero error floor, unavailable-metric substitution, favorable intersection or retrospective threshold change was used.

## Prediction coverage, events and physical observations

Original accepted startup plan0 is included. The scalar uses actual-minus-original-nominal node4 at original origin+0.4s, not acceptance time or renumbered trimmed nodes. All available original nodes/all six channels, including rejected/pending packet status, are in the supplementary all-prepared CSVs. No extrapolated or terminal-substituted truth is used. This is realized closed-loop prediction including replanning/tracking.

| Case | Prepared / accepted / eligible4 | Exclusions | 8-bin counts | min center clearance / reserve | urgent immediate/deferred; busy; planner/tracker misses |
|---|---|---|---|---|---|
| CE5-A | 597 / 597 / 595 | {'post_termination_or_unrecorded_target': 2} | [66, 100, 64, 70, 64, 90, 70, 71] | 0.329118m / 0.545s | 0/0; 0; 0/0 |
| CE5-B | 597 / 597 / 595 | {'post_termination_or_unrecorded_target': 2} | [66, 100, 64, 70, 64, 90, 70, 71] | 0.330574m / 0.545s | 0/0; 0; 0/0 |
| CE5-C | 597 / 597 / 595 | {'post_termination_or_unrecorded_target': 2} | [66, 100, 64, 70, 64, 90, 70, 71] | 0.329188m / 0.545s | 0/0; 0; 0/0 |
| G2G10-A | 624 / 624 / 620 | {'post_termination_or_unrecorded_target': 4} | [66, 102, 68, 72, 68, 92, 78, 74] | 0.328344m / 0.667s | 0/0; 0; 0/0 |
| G2G10-B | 47 / 46 / 42 | {'post_termination_or_unrecorded_target': 4, 'rejected_packet': 1} | [31, 11, 0, 0, 0, 0, 0, 0] | 0.370543m / 0.667s | 1/0; 0; 0/0 |
| G2G10-C | 627 / 626 / 623 | {'pending_packet': 1, 'post_termination_or_unrecorded_target': 3} | [66, 103, 68, 72, 67, 96, 76, 75] | 0.328122m / 0.667s | 0/2; 2; 0/0 |

All cases retained one observed native thread. Original/admitted float64 decisions, solver quality, state/control/slack and original NLP stage/node constraint activity, tire utilization, force balance, axle loads, domain/input/rate observations and lap/sector histories are retained in the raw and analysis archives. Center clearance is not swept-body safety.

One paired pass produced **9249 forecasts**. Campaign wall was 1601.981s of5700s; shared replay/analysis/export charged 557.473s of1200s before supplementary reporting. Original run output was 1,126,167,563bytes of3GiB. The final resource/retention manifest includes copied archives, added reporting and the remaining analysis ledger. No hardware, physical SID, real-time, stability, deployment, GUI or integration claim is made.

![Mean compute](compute.png)

![Tracking and accepted original-node4 errors](tracking_prediction.png)

![Six-channel matched handoff RMS](six_channel_handoff.png)

Presentation-only reconciliation: figures use consistent method colors, explicit SI units and a partial STOP label for G2G10-B. Original producer figures are preserved; numerical analysis is unchanged.
