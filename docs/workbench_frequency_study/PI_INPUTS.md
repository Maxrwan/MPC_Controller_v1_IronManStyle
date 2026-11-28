# Retained Pi5 latency inputs — read-only audit

Primary supplied `/Users/marwansaber/Grad_proj/The_Project_PREP/pi5_results` during WORK.
Selected original capture: `run-20261128T193742Z-hOs9LP`, COMPLETE, `self_check=false`.
The earlier `run-20261128T193702Z-zJNUb2` is a self-check and is excluded as a timing source.
No original file was changed and no Pi computation or performance investigation was performed.
The machine audit retains every original file hash and verifies preservation.

| Observation window | Recurring samples | Original plans.json SHA-256 |
|---|---:|---|
| straight | 8 | `bb19fcb7e2c31a7fcfa0456dcf1940b1e5e638d99e3e00702e3e4cdb660079fa` |
| high_curvature | 7 | `cdc9ad23bd382479c04401555114463e2caa82b9d07ed20664d4cf00937f1329` |
| curvature_transition | 8 | `990dd448fc385649f562003673d52b91257db171767268ad6b7ac92f09af8a9d` |

`prepare_wall_s` is the outer perf_counter duration around `delegate.prepare` in the captured
producer `worker.py` (its hash matches the run configuration). It includes full native prediction,
preview, optimizer, gain/packet preparation and lightweight solver-statistics capture inside that
call; event/file logging after the elapsed stamp is excluded. It is not `solve_time` alone. All
66 recorded vendored file hashes match frozen `48adbdf64d492592d15e23c917aca71fa58aa8a5`.
Producer reference is `e577f2c00bde2092f6bd1bd403b72aa9ca10713a`. Captured resolved parameters
retain N=8, prediction dt=0.1 s, substeps=4, TVLQR dt=0.01 s and Architecture A.

Three local packages in `results/apex_workbench_frequency_study/latency_profiles/` embed the
original plan JSON bytes and hashes plus support-file/producer/science provenance. Version 2
projects the exact `prepare_wall_s` column in append order, explicitly excludes only the leading
startup row, and rejects reordered/gapped plan IDs or hidden dropped recurring samples. Failed
preparations would remain entries; no success-only filtering, averaging or favorable selection.

The windows each observe only two simulated seconds with 7–8 recurring calls. The UI therefore
labels and captures the explicit cyclic-extension choice for longer finite experiments: original
order repeats into the existing 8,001-entry timing budget. Such repeated delays are synthetic
inputs, not additional Pi observations. Unchecking repetition enables strict finite replay and
retains exhaustion as a failure. The source case is separately selectable; the default is the
first declared window, straight, not a scientifically selected best or worst window.

The host log identifies Raspberry Pi 5 Model B; the worker records Linux/aarch64 and its numerical
environment. Artifact hashes preserve the provided evidence, not independent hardware provenance
or a qualification of those libraries. Original Pi codriver latency was measured; this Workbench
profile intentionally keeps the approved controlled 5 ms codriver. Launch-index replay is not
wall-clock replay or a new-frequency/thermal/load model. The benchmark starts differ from the
Workbench's s_abs=1 m experiment; timing observations are not pose-conditioned. Correlation is
retained within observed sequences, not established across synthetic cycle boundaries.

Separate Pi performance findings, frequency viability, perturbation robustness, numerical accuracy,
stability, hardware readiness and Performance/SIM-READY adoption remain outside this input audit.
