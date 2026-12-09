"""One short, prospectively bounded matched segment; no implicit retry."""

import json
from dataclasses import asdict
from time import monotonic, perf_counter

import numpy as np
from physics_refinement_v2.evidence import atomic_json, reconcile

from apex.models.errors import ModelValidationError
from apex.physics_v2.plant import DynamicBicycleV2
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from apex.simulation.diagnostic_timing import DiagnosticTiming
from experiments.a1.runtime import capture_meter, constraint_labels, provenance, wire
from experiments.a1_ext.authority import DOC, ROOT, plan, verify
from experiments.a1_ext.pipeline import DiagnosticBuffer, Evidence, Pipeline
from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant


def execute(segment, variant, folder, native):
    p = plan()
    start = perf_counter()
    snapshots = json.loads((ROOT / "docs/computation/a1_pi/fixtures/snapshots.json").read_text())[
        "snapshots"
    ]
    snapshot = next(s for s in snapshots if s["id"] == segment)
    initial = np.array(snapshot["release"]["context"]["state"], copy=True)
    authority = AuthoritativeState(initial)
    evidence = Evidence(
        folder,
        dict(
            segment=segment,
            variant=variant,
            initial=initial,
            snapshot_sha256=__import__("hashlib")
            .sha256(json.dumps(snapshot, sort_keys=True).encode())
            .hexdigest(),
            source=verify(),
            plan=json.loads((DOC / "PLAN.json").read_text()),
            context=(
                "Fresh gated-startup segment at retained release state; not historical continuation"
            ),
        ),
    )
    pipeline = Pipeline(variant, p["point"], authority, evidence)
    c, track = pipeline.controller, pipeline.track
    evidence.append(
        "configuration",
        dict(
            parameters=asdict(c.parameters),
            config=asdict(c.config),
            solver_options=c.solver.options,
            bounds={k: wire(getattr(c.problem, k)) for k in ("lbx", "ubx", "lbg", "ubg")},
            constraint_labels=constraint_labels(c.problem),
            native=provenance(native),
        ),
    )

    class CheckedPlant(DynamicBicycleV2):
        def diagnostics(self, state, command):
            d = super().diagnostics(state, command)
            g = track.sample(state[4] % track.length)
            if (
                not -g.right_width < state[5] < g.left_width
                or max(d.front_combined_utilization, d.rear_combined_utilization) > 1 + 1e-9
            ):
                raise ModelValidationError("Unchanged A1 physical scientific stop")
            return d

    class NoFallback:
        def compute_control(self, *args, **kwargs):
            raise ValueError("Unexpected fallback scientific stop")

    plant = ObservedPlant(
        CheckedPlant(c.parameters, track, tire_physics=c.problem.model.tire_physics), authority
    )
    timing = DiagnosticTiming(
        "replay", (p["imposed_preparation_delay_s"],) * 12, (p["imposed_tracker_delay_s"],) * 100
    )
    config = AsyncConfig(
        planner_dt=p["planner_period_s"],
        tracker_dt=p["tracker_period_s"],
        plant_dt=p["plant_max_step_s"],
        duration=p["duration_s"],
        laps=1,
        latency_mode="injected",
        injected_delay=p["imposed_preparation_delay_s"],
        codriver_delay=p["imposed_tracker_delay_s"],
    )
    error = None
    raw = None
    checked = None
    try:
        with capture_meter() as first:
            runner = AsyncRunner(
                plant,
                pipeline,
                pipeline.tracker,
                track,
                config,
                timing=timing,
                strict_model_handoffs=True,
                stop_after_laps=False,
                release_observer=lambda context: pipeline.observe(
                    context, pipeline.tracker.previous, first
                ),
            )
            runner.buffer = DiagnosticBuffer()
            runner.fallback = NoFallback()

            def observe(kind, payload):
                evidence.append(kind, payload)
                if kind == "handoff":
                    pipeline.handoff(payload["event"], runner.buffer)
                    if not payload["event"]["accepted"]:
                        raise ValueError(
                            "Rejected handoff scientific stop: " + payload["event"]["reason"]
                        )

            runner.execution_observer = observe
            evidence.append("cold_setup", dict(wall_s=perf_counter() - start))
            try:
                raw = runner.run(initial)
            finally:
                atomic_json(folder / "export_boundary.json", dict(monotonic_start_s=monotonic()))
        atomic_json(folder / "raw.json", raw)
        checked = reconcile(folder, raw)
        atomic_json(folder / "evidence_reconciliation.json", checked)
        if not checked["passed"]:
            raise RuntimeError("Raw history/evidence reconciliation failed")
    except BaseException as exception:
        error = dict(type=type(exception).__name__, reason=str(exception))
        if not (folder / "export_boundary.json").exists():
            atomic_json(folder / "export_boundary.json", dict(monotonic_start_s=monotonic()))
        evidence.append("failure", error)
    complete = bool(
        raw is not None
        and checked
        and checked["passed"]
        and raw["failure"] is None
        and raw["stop_reason"] == "duration"
        and abs(raw["end_time"] - p["duration_s"]) < 1e-10
        and raw["startup_packet_accepted"]
        and len(raw["handoffs"]) >= 2
        and all(h["accepted"] for h in raw["handoffs"])
        and not raw["fallbacks"]
        and not raw["misses"]
        and not raw["codriver_misses"]
        and error is None
    )
    evidence.append(
        "post_run_instrumentation",
        dict(
            preparations=pipeline.preparations,
            clipping=pipeline.clipping,
            alignments=getattr(pipeline.inner, "alignments", []),
            handoff_diagnostics=pipeline.handoff_diagnostics,
        ),
    )
    status = evidence.finish(
        "runner_returned" if error is None else "worker_failed",
        reconciled=bool(checked and checked["passed"]),
        error=error,
    )
    atomic_json(
        folder / "summary.json",
        dict(
            segment=segment,
            variant=variant,
            pass_gate=complete,
            error=error,
            evidence_status=status,
            stop_reason=None if raw is None else raw["stop_reason"],
            end_time=0.0 if raw is None else raw["end_time"],
            native_threads=__import__("psutil").Process().num_threads(),
            interpretation=(
                "Development-machine screening; fixed timing, not Raspberry Pi evidence."
            ),
        ),
    )
    if error and error["type"] not in ("ValueError", "ModelValidationError"):
        raise RuntimeError("Shared implementation/evidence integrity stop: " + str(error))
    return 0 if complete else 2
