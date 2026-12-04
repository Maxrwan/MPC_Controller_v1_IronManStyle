# PHYSICS-REFINEMENT-V2

Current corrective delivery: [bounded corrective WORK](corrective/WORK.md) and
[independent review handoff](corrective/REVIEW_HANDOFF.md). Primary accepts the
mathematical direction; initial-progress restoration is implemented/tested, with
replacement execution explicitly disabled pending independent review and Primary
authorization. The historical88ddfe3 delivery and failed evidence below are retained.

**WORK_COMPLETE_PENDING_REVIEW.** The revised mathematical/implementation
candidate is delivered with bounded synthetic evidence. A retained zero-progress
startup validity stop blocks full-lap adoption/qualification; it was not retried.

Start with [WORK.md](WORK.md) for exact disposition and remaining review gates.

- [Authoritative mathematical reference](FORMULATION.md)
- [Predeclared validation protocol](VALIDATION_PROTOCOL.md)
- [Historical scientific evidence index](EVIDENCE_INDEX.md) and
  [inspected source identities](historical_sources.json)
- [Deferred physical modeling register](DEFERRED_MODELS.md)
- [Pipeline audit and Simulation change/test contract](INTEGRATION.md)
- [Machine-readable retained results](validation_record.json)
- [Delivery checks and tested source hashes](delivery_checks.json)

The candidate uses independently implemented full front-force rotation and a
reduced Magic Formula/friction-circle hybrid, preserving external a_cmd=net body
tire force/m. Axle shapes and physical parameters are synthetic/configurable.
N8,dt0.1s,RK4x4,IPOPT/options/weights,100Hz TVLQR and asynchronous authority stay
fixed.5Hz is experimental; no Pi, external50Hz endpoint, hardware or stability
qualification follows.

## Experimental Workbench entry points

`apex.physics_v2.composition.compose` is the one explicit V2 composition shared
by the experimental runner and intended future Workbench/Pi integration. It
constructs a separate NumPy plant and symbolic prediction model; passing V2
configuration to a legacy class is rejected. The existing GUI worktree/presets
remain frozen. Its required new-preset integration is precisely listed in
INTEGRATION.md; it is not claimed already switched to V2.

All runs require the repository environment and Mac Accelerate SINGLE setup.
The launcher establishes it before numerical imports, checks conflicting guard
owners and disk space, serializes one case, and applies a wall timeout. It never
runs a matrix or retries. Example commands illustrate the API, **not permission
to resume the blocked full-lap program**:

```sh
PYTHONPATH=scripts:src .venv/bin/python -m physics_refinement_v2.run --timeout 180 \
  reference --output results/physics_refinement_v2/NEW_OFFLINE_CACHE

PYTHONPATH=scripts:src .venv/bin/python -m physics_refinement_v2.run --timeout 180 \
  case --mode measured --duration 2 --hz 5 --enriched \
  --cache results/physics_refinement_v2/NEW_OFFLINE_CACHE/cache.json \
  --output results/physics_refinement_v2/NEW_AUTHORIZED_CASE
```

Never reuse an output directory or old cache after source/config/reference
changes. Cache binding includes exact interpolation, parameters, tire/model
version, relevant source/dependency hashes and preprocessing settings. The final
current cache is in `results/physics_refinement_v2/reference_final/cache.json`;
earlier caches remain retained as earlier identities, not current admission.
Preprocessing executes before motion in the forward model's valid speed domain.

Only after all numerical workers have exited, render retained evidence:

```sh
MPLCONFIGDIR=/private/tmp/apex-matplotlib PYTHONPATH=scripts:src \
  .venv/bin/python -m physics_refinement_v2.report
PYTHONPATH=scripts:src .venv/bin/python -m physics_refinement_v2.audit
```

`raw.json` holds states, controls, preparations, packets and chronology;
`physics_telemetry.json` distinguishes wheel forces, projected front/body forces,
actual body ax/ay, normal loads, sideslip and force residuals. Timings include
full native preparation and validated tracker calls; complete worker CPU/wall/RSS
and observed thread counts are retained. The report produces model-comparison
and bounded-window plots and an artifact hash index. The audit reconciles the final closed logs and
exact retained application/completion timestamps after report exit; it performs
no new forecast, solve or physical propagation.

![Synthetic model/rotation comparisons](model_comparison.png)

![Bounded asynchronous windows](bounded_windows.png)

## Review boundary

Resolve optimizer roundoff versus strict s_abs admission explicitly, test the
chosen policy, and authorize remaining matched full-lap/recovery/mismatch checks
on the reviewed revision. Do not change launch progress or clamp a failed packet
to bypass the stop. Broad formal regression, GUI/new source-profile admission,
external Simulation and Pi packaging remain obligations before their respective
claims. No accepted frozen release, live hardware or external engine was changed.
