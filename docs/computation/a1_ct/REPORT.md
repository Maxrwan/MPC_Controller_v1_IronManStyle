# A1-CT sustained racing and local tracking analysis

Numerical source `3352ee0bde3a3a022dedc4011fab30807b58a91d`. Accepted A1-JIT base `c4976f8b94eb28d651d95522d8dc8afdb42a6097`. Physics V2 and all 467 accepted scientific bindings are intact. The experimental releases, recorder and analysis are isolated. CT-1 methodology is read from `d284c41ec774e41db2accc92d71a0285f7816a9a`. Its earlier model-dependent certificates require a new applicability assessment.

## Disposition

All eight nominal cases and both prospectively selected disturbance attempts were consumed once. At 10 Hz, A and B completed a lap. C and C-JIT stopped at the same release on the strict predicted-slack gate. All four 5 Hz cases completed. The local results support 5 Hz as a candidate fallback frequency for synthetic validation of the original A architecture. B, C and C-JIT did not meet their prospective non-inferiority screen against A wherever a full-lap comparison was available. B at both frequencies and C/C-JIT at 5 Hz exceeded both a tracking RMS allowance and the missed-renewal-rate allowance. The C/C-JIT 10 Hz comparison against A is censored at their matched scientific stop. Hardware timing, timing-informed closed-loop behavior and Primary acceptance remain open.

The common conditions were the gamma-2 geometric reference, one frozen V2 plant, exact historical initial state and zero preceding command, 8 × 0.1 s MPC grid with four RK4 substeps, ≤5 ms plant integration, 100 Hz TVLQR, 60 ms logical planner availability and 5 ms codriver application. The 100/200 ms renewal periods leave prediction and application grid settings unchanged. Startup occurs while drive is gated. The 60 ms delay leaves margin for an off-grid urgent renewal at 10 Hz. Mac time is measured separately and does not advance simulated time.

## Nominal cases

| Case | Status | Lap or observed stop (s) | Mean / max speed (m/s) | Lateral RMS / peak (m) | Heading RMS / peak (rad) | Peak tire utilization | Accepted / missed per second |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A10 | lap | 31.164 | 4.941 / 5.967 | 0.0206 / 0.0930 | 0.0640 / 0.2025 | 0.8738 | 9.979 / 0.000 |
| B10 | lap | 31.194 | 4.939 / 5.967 | 0.0323 / 0.2192 | 0.0796 / 0.3268 | 0.8719 | 9.970 / 0.064 |
| C10 | stopped prefix | 28.360 | 4.874 / 5.969 | 0.0556 / 0.3490 | 0.1275 / 0.6883 | 0.9819 | 9.979 / 0.282 |
| C-JIT10 | stopped prefix | 28.360 | 4.874 / 5.969 | 0.0556 / 0.3490 | 0.1275 / 0.6883 | 0.9819 | 9.979 / 0.282 |
| A5 | lap | 31.139 | 4.945 / 5.967 | 0.0249 / 0.1376 | 0.0711 / 0.2713 | 0.8994 | 5.042 / 0.000 |
| C-JIT5 | lap | 31.458 | 4.904 / 5.967 | 0.0537 / 0.3713 | 0.0979 / 0.4301 | 0.9105 | 5.150 / 0.159 |
| B5 | lap | 31.225 | 4.933 / 5.967 | 0.0312 / 0.1448 | 0.0850 / 0.3603 | 0.9042 | 5.060 / 0.224 |
| C5 | lap | 31.458 | 4.904 / 5.967 | 0.0537 / 0.3713 | 0.0979 / 0.4301 | 0.9105 | 5.150 / 0.159 |

The complete [machine-readable results](analysis.json) give velocity and yaw tracking relative to the geometric reference and the active packet, command extrema, tracker and application steering clamps, tire margin, continuity, reserve, releases, fallbacks and solver/admission diagnostics. Counts exclude gated startup from the renewal population. RMS against the reference is time-weighted. The common prefix RMS in paired tables is spatially weighted by uniform progress samples.

The historical nominal-only failure at 23.118 m is a separate event. The present B uses tracking-error correction. All eight cases include the original failure section. The new stop is near 138.375 m. At 28.360 s plan 284 was prepared during an off-period release at 10 Hz. Both optimizers solved to the original NLP feasibility requirement, but the solutions used about 37 mm of constrained slack, far above the 1 µm scientific admission limit for this campaign. Neither candidate was published. The distinct local state and slack values are retained. This is a scientific stop, not evidence of an IPOPT convergence failure or a physical boundary crossing.

## Architecture and frequency comparison

| Pair | Common measured progress (m) | Lateral RMS from → to (m) | Outcome |
| --- | ---: | ---: | --- |
| A5 vs. A10 | 154.74 | 0.0185 → 0.0221 | descriptive frequency comparison |
| B5 vs. B10 | 154.74 | 0.0281 → 0.0275 | descriptive frequency comparison |
| C5 vs. C10 | 138.35 | 0.0520 → 0.0460 | descriptive frequency comparison |
| C-JIT5 vs. C-JIT10 | 138.35 | 0.0520 → 0.0460 | descriptive frequency comparison |
| B5 vs. A5 | 154.74 | 0.0221 → 0.0275 | screen failed |
| C5 vs. A5 | 154.75 | 0.0221 → 0.0440 | screen failed |
| C-JIT5 vs. A5 | 154.75 | 0.0221 → 0.0440 | screen failed |
| C-JIT5 vs. C5 | 154.75 | 0.0440 → 0.0440 | met screening limits |
| B10 vs. A10 | 154.74 | 0.0185 → 0.0281 | screen failed |
| C10 vs. A10 | 138.35 | 0.0185 → 0.0520 | inconclusive incomplete nominal comparison |
| C-JIT10 vs. A10 | 138.35 | 0.0185 → 0.0520 | inconclusive incomplete nominal comparison |
| C-JIT10 vs. C10 | 138.35 | 0.0520 → 0.0520 | inconclusive incomplete nominal comparison |

For C-JIT, the frozen mathematical graph and native oracle checks passed at both frequencies and in the disturbed worker. All C/C-JIT comparisons use the available shared spatial prefix. Plan outcomes and iterations are compared only where logical release times match. At 10 Hz the common failure class, site and logical instant persist despite accumulated numerical differences. At 5 Hz, the matched nominal pairs completed the same experiment. At the actual common application times, maximum steering differences were 5.1e-9 rad at 5 Hz and 5.4e-6 rad on the 10 Hz prefix. Maximum acceleration differences were 5.5e-10 and 1.9e-3 m/s² respectively. No common tick changed its active packet identity. No matched solve changed its active inequality set at the diagnostic 1e-6 tolerance. A larger step in a progress-matched held-command comparison can come from sampling opposite sides of an application edge; the exact-clock measurements control that effect.

| C-JIT comparison | State RMS differences vx / vy / r / heading / lateral (SI) | Different IPOPT status / iterations on matching plan times | Unmatched release types |
| --- | --- | ---: | ---: |
| 10 | 0.00000740 / 0.00000772 / 0.00001932 / 0.00000417 / 0.00000166 | 0 / 1 | 0 |
| 5 | 0.00000000 / 0.00000000 / 0.00000000 / 0.00000000 / 0.00000000 | 0 / 0 | 0 |

## Host computation

| Case | First solution ready (ms) | Recurring solution ready mean / p95 (ms) | IPOPT mean (ms) | Gains mean (ms) | Clip mean (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| A10 | 133.81 | 71.10 / 92.69 | 40.60 | 7.13 | — |
| B10 | 92.03 | 75.05 / 98.65 | 43.02 | 7.65 | — |
| C10 | 92.27 | 68.07 / 98.66 | 46.21 | 7.80 | 0.51 |
| C-JIT10 | 53.85 | 31.66 / 37.94 | 12.41 | 6.79 | 0.46 |
| A5 | 92.87 | 71.53 / 85.97 | 40.13 | 7.52 | — |
| C-JIT5 | 55.36 | 30.47 / 33.76 | 11.60 | 6.69 | 0.44 |
| B5 | 91.63 | 66.20 / 79.54 | 38.44 | 6.65 | — |
| C5 | 110.08 | 57.79 / 69.56 | 38.75 | 6.74 | 0.43 |

The first solution-ready record includes the startup solve. All recurring timing, iteration and envelope values in the nominal summary are the prepared runner-history population. The two C/C-JIT 10 Hz final unpublished preparations are outside that population. Both used 14 iterations and met original optimizer feasibility. C spent 68.77 ms solution-ready and 48.33 ms in IPOPT. C-JIT spent 33.07 ms and 13.90 ms respectively. The separate [terminal and exact-clock readback](parity_readback.json) binds both results, their admitted slack and the actual applied-command chronology. Recurring costs exclude known evidence serialization and distinguish required prediction or state copying, solving, gain generation and handoff clipping. The native build is reported separately. This sequential Mac run uses deterministic logical delays and does not establish target latency or real-time qualification.

| Native worker | Compile (s) | Link (s) | IPOPT/JIT initialization including compiler (s) |
| --- | ---: | ---: | ---: |
| C-JIT10 | 73.304 | 0.301 | 75.015 |
| C-JIT5 | 67.564 | 0.180 | 68.834 |
| C-JIT5-D | 66.740 | 0.262 | 68.138 |

## Riccati candidate and finite-time dynamics

TVLQR uses `[e_y, e_psi, vy, r]` lateral error, steering input and a terminal DARE. The analysis uses the actual 10 ms frozen-preview RK4 Jacobian with two substeps. It reconstructs the finite Riccati recursion on the original full gain grid and checks the stored gains and independent Bellman identity. C and C-JIT are sampled using their recorded original-to-active suffix offset. Acceleration feedback is the separate proportional longitudinal law and progress is unforced directly. The lateral quadratic form and full idealized feedback map answer distinct questions. [Finite-horizon LQR derivation](https://ee363.stanford.edu/archive/lectures/dlqr.pdf), [trajectory LQR](https://underactuated.csail.mit.edu/lqr.html).

At each handoff the same physical state is evaluated against both references. The reference contribution holds the old weighting, and the Riccati contribution then changes the weight at the new error. Between same-authority ticks the readback records physical, moving-reference and weight contributions separately. The common fixed-weight squared norm uses CT-1's SI scales `[0.5, 0.5, 1, 0.1, 0.75, 0.1]` in canonical order. Recoveries relative to the pre-handoff fixed-weight level are censored at new authority. The energy observations include the real nonlinear plant, packet changes, clipping and delays.

| Case | Bellman max residual | Minimum lateral P eigenvalue | V increase within authority (%) | V increases at handoffs / events | Max normalized 50 ms gain |
| --- | ---: | ---: | ---: | ---: | ---: |
| A10 | 3.64e-12 | 1.719 | 90.6 | 1 / 311 | 1.654 |
| B10 | 3.64e-12 | 1.710 | 82.1 | 35 / 311 | 1.654 |
| C10 | 3.64e-12 | 1.701 | 78.9 | 47 / 283 | 1.909 |
| C-JIT10 | 5.46e-12 | 1.701 | 78.9 | 47 / 283 | 1.909 |
| A5 | 3.64e-12 | 1.744 | 82.5 | 0 / 157 | 1.655 |
| C-JIT5 | 2.73e-12 | 1.731 | 71.4 | 38 / 162 | 1.654 |
| B5 | 3.64e-12 | 1.714 | 74.0 | 20 / 158 | 1.655 |
| C5 | 2.73e-12 | 1.731 | 71.4 | 38 / 162 | 1.654 |

All reported transition products stay within the same original and active packet segment. The full six-state product incorporates actual lateral gains and speed feedback and uses the normalized induced 2-norm. The retained anchors contain full and lateral controllability SVDs, AD and qualified central derivatives. The separate per-packet profiles contain frozen-time eigenvalue radii and normalized transition products. Stencils at s = 0 are censored because central differences leave the canonical progress domain. High singular values indicate finite-time amplification in the specified error norm. Local linearization excludes delayed, rate-clamped or saturated implementation dynamics. Frozen-time eigenvalues and the empirical quadratic history do not establish global, hybrid or orbital stability. Energy rose in roughly 71–91% of same-authority 10 ms pairs, while renewal often reduced it. The worst nominal 50 ms normalized gain was 1.91 near 134.11 m in the two stopped 10 Hz cases. Heading and lateral errors dominate that direction, with lateral velocity contributing. It occurred about 4.3 m before the shared slack stop, which is an association in this sample. The comparable 5 Hz peaks were about 1.65. Full frozen radii of 1 at these anchors reflect the locally unforced progress channel and coexist with finite-time amplification.

## Matched perturbation

Only the A/C-JIT 5 Hz nominal pair met the proposed hard-health and location requirements when disturbance cases were selected. Each disturbance is a single +0.025 m lateral Frenet displacement at an off-codriver-grid instant of the continuous run, with its existing controller history. Both nominal trajectories cross the target near 23.118 m. Recovery uses each run's own unperturbed state at equal progress, a 0.010 m lateral and 0.02 rad heading band held for 0.30 s and a 2 s opportunity.

| Run | Injection progress (m) | Peak excess lateral (m) | Peak excess heading (rad) | Recovery time (s) | Grip utilization max |
| --- | ---: | ---: | ---: | ---: | ---: |
| A5-D | 23.129 | 0.0250 | 0.0391 | 1.390 | 0.6969 |
| C-JIT5-D | 23.106 | 0.0416 | 0.1264 | — | 0.6850 |

A recovered after 1.390 s. C-JIT did not enter and remain within both bands in the 2 s observation window. The C-JIT disturbance produced about 42 mm peak lateral and 0.126 rad peak heading excess, compared with about 25 mm and 0.039 rad for A. The full-lap completion of C-JIT5-D is separate from this unsuccessful recovery criterion. The observed recovery is local to this perturbation and these retained conditions. The archive carries integrated error, sign changes above 0.1 mm, margin, timing and authority state. No second same-direction crossing at an interior section was collected in a single run, so the Poincaré-inspired return analysis is inapplicable. Physical operating margin, regional stability and disturbance tolerance remain unqualified.

## Evidence and reuse

The [protocol](PROTOCOL.md) predates execution. Keep the two 10 Hz failed prefixes and the original failed offline readback alongside the corrected analysis. The first readback allowed a central derivative stencil to cross the canonical s = 0 boundary. The corrected reader censors that stencil and leaves every simulation output and decision untouched. Report plots are in [figures](figures). The single retained archive contains original and derived data with member hashes.

Simulation phase elapsed time was 987.42 s including the three native builds, with 10 one-use claims. Review [Verification](VERIFICATION.md) for readback checks, source identity and limits.

The results narrow the next decision to an architecture and frequency supported by the local evidence and the separately collected Raspberry Pi data. This study qualifies neither physical operation nor operational adoption.
