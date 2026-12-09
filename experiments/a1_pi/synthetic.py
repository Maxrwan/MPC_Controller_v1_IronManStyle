"""Opt-in short segments; only the fixed C smoke is currently executable by CLI."""

import json

import numpy as np
from physics_refinement_v2.evidence import ExecutionEvidence, atomic_json, reconcile

from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.models.errors import ModelValidationError
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.physics_v2.plant import DynamicBicycleV2
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from apex.simulation.diagnostic_timing import DiagnosticTiming
from experiments.a1.predictors import Candidate, PlannerAdapter
from experiments.a1.runtime import wire
from experiments.a1_pi.benchmark import BackendClock
from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant, PredictionFreePlanner
from experiments.a1_pi.preparation import controller
from experiments.a1_pi.support import write


def measured_timing(path, configuration, required_source):
    """No fabricated samples, distribution-to-trace conversion, cycling or extrapolation."""
    d = json.loads(path.read_text())
    if (
        d.get("schema") != "apex.a1-pi.complete-timing/1"
        or d.get("configuration") != configuration
        or d.get("source_revision") != required_source
        or not d.get("hardware_identity", "").startswith("Raspberry Pi")
        or not d.get("complete_preparation_including_gains", False)
    ):
        raise ValueError("A genuine source-bound complete Pi timing trace is required")
    return DiagnosticTiming("replay", tuple(d["planner_delay_s"]), tuple(d["codriver_delay_s"]))


def run_segment(
    configuration,
    out,
    *,
    point="CE5",
    initial=None,
    duration=0.65,
    planner_dt=0.2,
    tracker_delay=0.0,
    timing=None,
):
    """Fresh segment factory for the proposed contract; not an authorization gate."""
    c, track, default_initial = controller(point)
    c.solver = IpoptSolver(c.problem, {"ipopt.warm_start_init_point": "yes"})
    initial = default_initial if initial is None else np.array(initial, copy=True)
    authority = AuthoritativeState(initial)
    (out / "evidence").mkdir(exist_ok=False)
    evidence = ExecutionEvidence(
        out / "evidence",
        dict(
            configuration=configuration,
            point=point,
            initial=initial,
            duration=duration,
            timing="controlled injected, independent of host wall"
            if timing is None
            else "explicit recorded timing replay",
        ),
    )
    current = {"plan_id": None}

    class RawBackend(BackendClock):
        def __call__(self, **kwargs):
            try:
                return super().__call__(**kwargs)
            finally:
                evidence.append(
                    "original_backend", dict(plan_id=current["plan_id"], record=self.last)
                )

    c.solver.backend = RawBackend(c.solver.backend)

    def optimizer(pid, time, diagnostics):
        evidence.append(
            "optimizer_output",
            dict(
                plan_id=pid,
                release_time=time,
                diagnostics=diagnostics,
                admitted_decision=None if c.solution is None else wire(c.problem.pack(*c.solution)),
            ),
        )

    if configuration == "C":
        inner = PredictionFreePlanner(c, track, authority, optimizer_observer=optimizer)
    else:
        inner = TrajectoryPlanner(c, track, optimizer_observer=optimizer)
    adapter = None
    if configuration == "B":
        adapter = PlannerAdapter(Candidate("C", c.problem.model, track))
        inner.predictor = adapter
    if configuration not in "ABC" or len(configuration) != 1:
        raise ValueError("Unknown configuration")

    class GatePlanner:
        def prepare(self, pid, *args, **kwargs):
            if pid >= 10:
                raise ValueError("Minimal segment preparation cap exceeded")
            current["plan_id"] = pid
            packet, event = inner.prepare(pid, *args, **kwargs)
            evidence.append(
                "preparation",
                dict(event=event, packet=None if packet is None else packet.as_dict()),
            )
            slack = event.get("max_slack")
            if (
                packet is None
                or not event.get("success")
                or slack is None
                or not np.isfinite(slack)
                or slack > (1e-5 if point == "CE5" else 1e-6)
            ):
                raise ValueError("Unchanged optimizer/admission/slack scientific stop")
            return packet, event

    class CheckedPlant(DynamicBicycleV2):
        def diagnostics(self, state, command):
            d = super().diagnostics(state, command)
            g = track.sample(state[4] % track.length)
            if (
                not -g.right_width < state[5] < g.left_width
                or max(d.front_combined_utilization, d.rear_combined_utilization) > 1 + 1e-9
            ):
                raise ModelValidationError("Existing physical scientific stop")
            return d

    p = c.parameters
    plant = CheckedPlant(p, track, tire_physics=c.problem.model.tire_physics)
    plant = ObservedPlant(plant, authority)
    tracker = TrajectoryTracker(
        p,
        c.problem.lbx[c.problem.nx : c.problem.nx + 2],
        c.problem.ubx[c.problem.nx : c.problem.nx + 2],
    )
    runner = AsyncRunner(
        plant,
        GatePlanner(),
        tracker,
        track,
        AsyncConfig(
            planner_dt=planner_dt,
            duration=duration,
            laps=1,
            latency_mode="injected",
            injected_delay=0.060,
            codriver_delay=tracker_delay,
        ),
        timing=timing,
        strict_model_handoffs=True,
        stop_after_laps=False,
        release_observer=None
        if adapter is None
        else lambda context: adapter.bind(context, tracker.previous),
    )

    class NoFallback:
        def compute_control(self, *args, **kwargs):
            raise ValueError("Unexpected fallback scientific stop")

    runner.fallback = NoFallback()

    def observe(kind, payload):
        evidence.append(kind, payload)
        if kind == "handoff" and not payload["event"]["accepted"]:
            raise ValueError("Rejected handoff scientific stop: " + payload["event"]["reason"])

    runner.execution_observer = observe
    try:
        raw = runner.run(initial)
        atomic_json(evidence.folder / "raw.json", raw)
        checked = reconcile(evidence.folder, raw)
        atomic_json(evidence.folder / "evidence_reconciliation.json", checked)
        if not checked["passed"]:
            raise ValueError("Raw/evidence reconciliation failed")
    except BaseException as error:
        evidence.finish("worker_failed", error=repr(error))
        raise
    evidence.finish("runner_returned", reconciled=True)
    alignments = inner.alignments if configuration == "C" else []
    write(out / "alignments.json", alignments)
    controls = raw["controls"]
    summary = dict(
        pass_gate=raw["failure"] is None
        and raw["stop_reason"] == "duration"
        and all(h["accepted"] for h in raw["handoffs"])
        and len(raw["handoffs"]) >= 2
        and not raw["fallbacks"],
        scope="One C smoke only; no comparative qualification or Pi cost claim.",
        stop_reason=raw["stop_reason"],
        failure=raw["failure"],
        end_time=raw["end_time"],
        preparations=len(raw["plans"]),
        handoffs=raw["handoffs"],
        alignments=alignments,
        planner_misses=raw["misses"],
        codriver_misses=raw["codriver_misses"],
        fallbacks=raw["fallbacks"],
        correction_saturation_or_rate_clamp_count=sum(
            abs(r["nominal_delta"] + r["delta_correction"] - r["requested_delta"]) > 1e-10
            or abs(r["nominal_a_cmd"] + r["acceleration_correction"] - r["requested_a_cmd"]) > 1e-10
            for r in controls
        ),
        latency=[
            dict(
                plan_id=p["plan_id"],
                release_time=p["release_time"],
                solution_ready_time=p["completion_time"],
                actual_handoff_time=next(
                    (h["time"] for h in raw["handoffs"] if h["plan_id"] == p["plan_id"]), None
                ),
                measured_preparation_s=p["planner_total_time"],
            )
            for p in raw["plans"]
        ],
    )
    write(out / "segment_summary.json", summary)
    return summary


def smoke(out):
    return run_segment("C", out)
