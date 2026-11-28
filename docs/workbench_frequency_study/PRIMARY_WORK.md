# Current Primary scope amendment

Use the current codex/workbench-v2-ui implementation as the starting point. Create a separate experimental branch named codex/workbench-frequency-study.

Prioritize making the frequency selector and latency profiles operational so I can personally experiment with the controller through Workbench.

Keep the existing Workbench, frozen scientific source and SIM-READY-V1 unchanged. The Pi performance investigation is being handled separately and its findings will be provided when available.

---

# Attached study proposal (scope subject to the amendment above)

# PRIMARY APEX — PI5-PERF-02 Planner Frequency and Closed-Loop Viability Study

**Decision: PROPOSED FOLLOW-ON WORK — EXECUTE AFTER PI5-PERF-01 REVIEW AND PRIMARY AUTHORIZATION**

## 1. Objective

Determine the most suitable NMPC release frequency for APEX given the computational capabilities of Raspberry Pi 5, while maintaining satisfactory tracking performance, physical feasibility, stability and robustness.

Do not assume that achieving the original 10 Hz NMPC frequency is necessary. Establish the appropriate operating frequency through controlled experimentation and scientific analysis.

## 2. Preserve existing deliveries

Preserve:

- Performance Synthetic V1.
- SIM-READY-V1 and the Simulation team's existing handoff.
- Original Raspberry Pi 5 benchmark evidence.
- Existing qualified Workbench configurations and historical experiments.

Use a separate, source-isolated experimental Workbench configuration. Do not modify frozen scientific source in place.

## 3. Configurable NMPC frequency in APEX Workbench

Extend the existing Workbench interface to expose **NMPC Release Frequency (Hz)** as a selectable experimental parameter.

Provide four options:

- **10 Hz — Original baseline**
- **5 Hz**
- **4 Hz**
- **3 Hz**

All user-facing settings, plots, comparison tables and experiment summaries should describe the selected frequency in Hz.

Internally, derive the corresponding release interval from the selected frequency using `1 / frequency_hz`.

Inspect `AsyncConfig.planner_dt` and its associated scheduling, configuration admission and Workbench execution mechanisms.

Pay particular attention to 3 Hz, which does not align exactly with the 100 Hz tracking grid. Preserve explicit event chronology and report the effective scheduling behavior. Do not silently round 3 Hz to another frequency.

The selected frequency must affect genuine NMPC release scheduling, not merely the displayed configuration.

Keep unchanged:

- NMPC prediction timestep of 0.1 seconds.
- Prediction horizon N=8, corresponding to 0.8 seconds.
- Vehicle and tire models.
- RK4 integration fidelity.
- Objective function and constraints.
- TVLQR gain formulation and 100 Hz calculation frequency.
- Solver settings and warm-start policy.
- Delay prediction semantics.
- Packet authority, validation and application semantics.

Do not introduce a simplified experimental controller.

Explicitly distinguish nominal NMPC release frequency, actual preparation frequency and accepted trajectory frequency.

## 4. Configurable computational latency

Support two initial experimental latency profiles:

**Profile A — Controlled Workbench latency**

Use the existing controlled Workbench latency configuration to isolate the scientific effect of changing NMPC frequency.

**Profile B — Raspberry Pi 5 representative latency**

Use the retained Pi 5 preparation timing observations to construct reproducible latency replay sequences.

Preserve chronological timing correlations where possible.

Distinguish imposed simulation-time availability from actual host computation time. Document the limitations of replaying measured preparation delays under different planner frequencies.

Do not assume preparation latency remains independent of planner frequency or delay-estimator behavior.

## 5. Initial experimental matrix

| Experiment | NMPC frequency | Latency profile |
|---|---:|---|
| A1 | 10 Hz | Controlled |
| A2 | 5 Hz | Controlled |
| A3 | 4 Hz | Controlled |
| A4 | 3 Hz | Controlled |
| B1 | 10 Hz | Pi 5 representative |
| B2 | 5 Hz | Pi 5 representative |
| B3 | 4 Hz | Pi 5 representative |
| B4 | 3 Hz | Pi 5 representative |

Use matched initial conditions, track, vehicle parameters and reference trajectory.

Make all eight combinations available for independent experimentation within Workbench.

Begin with short exploratory screening experiments. Progress promising configurations to full-lap and repeated-lap studies rather than automatically launching an unnecessarily expensive campaign.

Use the SCRATCH/RETAINED evidence model. Avoid elaborate authorization and documentation requirements for every exploratory run within the approved sandbox.

## 6. Scientific evaluation

Compare the configurations using:

### Tracking performance

- RMS and maximum lateral tracking error.
- RMS and maximum heading error.
- Velocity tracking error.
- Perturbation recovery.
- Lap completion and lap time.

### Physical feasibility

- Tire-force utilization.
- Combined-grip constraints.
- Corridor clearance.
- Constraint activity and slack.
- Input magnitude and steering-rate compliance.
- Command smoothness.

### Asynchronous architecture

- Nominal and effective NMPC frequencies.
- Busy release misses.
- Accepted and rejected trajectory handoffs.
- Active trajectory age and remaining reserve.
- Urgent replanning.
- Prediction accuracy.
- Fallback, inhibition and termination events.

### Computational performance

- Complete preparation duration.
- IPOPT solve duration.
- Prediction, preview and gain-preparation duration.
- TVLQR computation time.
- Computational deadline exceedances.
- Estimated computational utilization and available headroom, with assumptions stated explicitly.

Predefine scientific comparison criteria using the existing accepted baseline and applicable constraints.

Successful execution without software errors is necessary but insufficient for scientific acceptance.

## 7. Workbench visualization

Reuse existing Workbench capabilities wherever possible.

Enable practical comparison of the four frequencies through:

- Track and vehicle trajectory visualization.
- NMPC predictions versus actual plant motion.
- Tracking error plots.
- Steering and longitudinal command plots.
- Tire utilization and constraint activity.
- Planner release, completion and handoff timelines.
- Trajectory reserve and packet age.
- Comparative performance summaries.

Clearly display the selected NMPC frequency and latency profile for every experiment.

Prioritize usability and engineering experimentation over unnecessary infrastructure development.

## 8. Robustness and advanced control theory

For promising configurations, perform a small predetermined set of matched perturbation-recovery experiments.

Investigate:

- Lateral displacement disturbances.
- Heading disturbances.
- Velocity disturbances.
- Computational delay variability.
- Consecutive missed NMPC releases.

Reuse existing `research/control-theory-ct1` assets where applicable.

Prepare the controller and retained experimental data for subsequent advanced control-system analysis, including:

- Fixed-progress Poincaré sections.
- Empirical return maps.
- Repeated-lap convergence.
- Perturbation contraction.
- Local orbital stability.
- Delay sensitivity.
- Numerical return-map Jacobians and Floquet analysis, where mathematically justified.

Account for the complete relevant closed-loop state, including controller memory, active and pending trajectories, delay estimates and scheduling phases.

Do not claim formal stability from finite empirical observations alone. Distinguish deterministic periodic behavior from variable-delay robustness experiments.

## 9. Conditional development paths

### Path A — Reduced NMPC frequency proves scientifically viable

Select the most suitable frequency based on tracking, robustness, feasibility and computational requirements.

Retain the existing mathematical formulation wherever possible.

Use the PI5-PERF-01 findings to propose only the implementation optimizations necessary to provide sufficient computational margin.

Prepare a bounded Raspberry Pi 5 validation protocol for the selected candidate.

### Path B — Reduced NMPC frequency proves scientifically insufficient

Identify the physical, numerical or architectural mechanisms responsible for performance degradation.

Use the PI5-PERF-01 investigation to prioritize implementation-level computational improvements.

If implementation optimization is insufficient, propose carefully justified configuration changes, potentially including:

- Prediction horizon and discretization.
- Objective-function weights.
- Numerical solver configuration.
- Prediction and tracking architecture.

Evaluate the mathematical implications and validation requirements of each proposed change.

Do not silently implement consequential formulation changes or sacrifice physical fidelity for computational speed.

## 10. Deliverables and stopping conditions

Deliver:

1. A usable Workbench frequency selector supporting 10, 5, 4 and 3 Hz.
2. Configurable controlled and Pi 5 representative latency profiles.
3. Exploratory comparison results and relevant plots.
4. Scientific assessment of each tested frequency.
5. Recommended operating frequency and justification.
6. Recommendation for Path A or Path B.
7. A minimal subsequent Pi 5 validation plan.
8. An advanced control theory analysis plan.

Preserve the established WORK → Engineering Review → Verification workflow for any configuration ultimately proposed for adoption.

Do not modify the active Simulation handoff, declare hardware readiness or promote an experimental configuration into a frozen release.

Stop at WORK_COMPLETE_PENDING_REVIEW.
