"""Causal measured-preparation simulation. No actual concurrent wall-clock claims."""

from time import perf_counter

from physics_refinement_v2.evidence import reconcile

from apex.control.trajectory.prediction import RollingDelay
from apex.state import STATE_NAMES
from experiments.a1.runtime import Evidence, inputs
from experiments.a1_ct.run import CheckedPlant, Planner
from experiments.a1_ext.authority import write
from experiments.a1_pi.handoff import AuthoritativeState, ObservedPlant

from . import continual, steering_time
from .analysis import case_metrics
from .persistent import load
from .pi_profile import A, tracker_for
from .prepi_contract import require
from .qualification import configured_controller
from .steering_time import TimeAwareRunner
from .tracking_recovery import install_preview
from .trial import run_predictive


class MeasuredPlanner(Planner):
    def prepare(self, *args, **kwargs):
        packet, event = super().prepare(*args, **kwargs)
        event["instrumented_planner_s"] = event["planner_total_time"]
        event["planner_total_time"] = event["solution_ready_wall_s"]
        return packet, event


class MeasuredPreview(TimeAwareRunner):
    def release(self):
        self.begin = perf_counter()
        self.journal = self.evidence.evidence_wall
        super().release()

    def measured_duration(self):
        return perf_counter() - self.begin - (self.evidence.evidence_wall - self.journal)


def run(method, artifact, seal, folder, settings, duration=40.0):
    c, track, initial = configured_controller("shared")
    c.solver = load(c.problem, artifact, seal)
    evidence = Evidence(folder, dict(method=method, settings=settings))
    authority = AuthoritativeState(initial)
    planner = MeasuredPlanner(c, track, "A", authority, evidence, method)
    tracker = tracker_for(c)
    plant = ObservedPlant(CheckedPlant(c, track, method, authority, planner, evidence), authority)
    estimator = RollingDelay(settings["initial"], settings["window"])
    write(
        folder / "configuration.json",
        dict(
            settings=settings,
            actual_control_lower=tracker.lower,
            actual_control_upper=tracker.upper,
            nominal_reserve=None,
        ),
    )
    if method == A:
        raw = run_predictive(
            initial,
            plant,
            planner,
            tracker,
            track,
            evidence,
            None,
            measured=estimator,
            duration=duration,
        )
    else:
        old = steering_time.MARGIN_S, continual.DURATION
        try:
            steering_time.MARGIN_S = settings["margin"]
            continual.DURATION = duration
            runner = MeasuredPreview(
                plant, planner, tracker, track, evidence, nominal_rate_scale=0.9
            )
            runner.latency = estimator
            install_preview(runner, 0.2)
            raw = runner.run(initial)
        finally:
            steering_time.MARGIN_S, continual.DURATION = old
    write(folder / "raw.json", raw)
    checked = reconcile(folder, raw)
    write(folder / "reconciliation.json", checked)
    require(checked["passed"], "journal disagreement")
    evidence.finish(raw["stop_reason"], reconciled=True)
    metrics, _ = case_metrics(folder, inputs("G2G10")[3], c.problem.model, c.parameters)
    plans = [p for p in raw["plans"] if not p["startup"]]
    metrics.update(
        journal_s=evidence.evidence_wall,
        planner_cpu_per_sim_s=sum(p["solution_ready_cpu_s"] for p in plans) / raw["end_time"]
        if raw["end_time"]
        else None,
        projection_changes=sum(
            abs(r["requested_delta"] - r.get("ungoverned_request", r["requested_delta"])) > 1e-8
            for r in raw["controls"]
        ),
    )
    write(folder / "metrics.json", metrics)
    require(
        raw["startup_packet_accepted"]
        and not raw["failure"]
        and not raw["fallbacks"]
        and not raw["codriver_misses"]
        and all(r["accepted"] for r in raw["handoffs"])
        and len(raw["handoffs"]) >= 3,
        "failed trajectory authority or insufficient renewals",
    )
    if duration == 40:
        require(
            raw["stop_reason"] == "target_laps" and len(raw["lap_times"]) == 1,
            "nominal lap incomplete",
        )
    states = raw["states"]
    write(
        folder / "trace.json",
        dict(
            times_s=[r["time"] for r in states],
            states=[[r[k] for k in STATE_NAMES] for r in states],
        ),
    )
    return len(raw["handoffs"]), list(estimator.samples)
