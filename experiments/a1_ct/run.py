"""A1-CT sustained worker around the unchanged asynchronous runner."""

import json
from dataclasses import asdict
from time import perf_counter, process_time
from types import SimpleNamespace

import numpy as np
import psutil
from physics_refinement_v2.evidence import atomic_json, reconcile

from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.models.errors import ModelValidationError
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.physics_v2.plant import DynamicBicycleV2
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from experiments.a1.predictors import Candidate, PlannerAdapter
from experiments.a1.runtime import Evidence, capture_meter, provenance
from experiments.a1_ext.jit import JITUnavailable, make_solver
from experiments.a1_ext.pipeline import ClockedPacket
from experiments.a1_ext.target_jit import graph_digest, validate_oracles
from experiments.a1_pi.benchmark import BackendClock
from experiments.a1_pi.handoff import (
    AuthoritativeState,
    EligiblePacket,
    ObservedPlant,
    PredictionFreePlanner,
)
from experiments.a1_pi.preparation import controller

from .contract import (
    APPLY,
    CONTINUITY_LIMITS,
    DELAY,
    DURATION,
    LIMITS,
    ROOT,
    TRACKER,
    Blocked,
    diagnostic,
    require,
)


def simulation_config(hz, disturbance=None):
    return AsyncConfig(
        planner_dt=1 / hz,
        tracker_dt=TRACKER,
        plant_dt=0.005,
        duration=DURATION,
        laps=1,
        latency_mode="injected",
        injected_delay=DELAY,
        codriver_delay=APPLY,
        **(
            {}
            if disturbance is None
            else dict(
                disturbance_time=disturbance["time_s"],
                disturbance_ey=0.025,
                disturbance_heading=0.0,
            )
        ),
    )


class OriginalOptimizer(BackendClock):
    """Use benchmark timing boundary and serialize one float64 copy of requests/answers."""

    def __init__(self, backend, evidence, planner):
        super().__init__(backend)
        self.evidence, self.planner = evidence, planner
        self.evidence_wall_s = self.evidence_cpu_s = 0.0

    def __call__(self, **kwargs):
        try:
            return super().__call__(**kwargs)
        except BaseException as error:
            self.evidence.append(
                "diagnostic",
                diagnostic(
                    "CT-BACKEND-01",
                    "IPOPT backend",
                    "backend invocation returns a result",
                    "original solver response",
                    str(error),
                    case=self.planner.case,
                    time=self.planner.release_time,
                    packet=self.planner.pid,
                    operation="backend solve",
                    disposition="solver_failure",
                    error=error,
                ),
            )
            raise

    def _record(self, request, answer):
        wall, cpu = perf_counter(), process_time()
        try:
            self.evidence.record(
                "original_backend",
                lambda: dict(
                    plan_id=self.planner.pid,
                    request={name: np.asarray(value).tolist() for name, value in request.items()},
                    answer=None
                    if answer is None
                    else {name: np.asarray(value).tolist() for name, value in answer.items()},
                    invocation=self.last,
                ),
            )
        finally:
            self.evidence_wall_s = perf_counter() - wall
            self.evidence_cpu_s = process_time() - cpu


class Planner:
    def __init__(self, c, track, method, authority, evidence, case):
        self.c, self.case, self.evidence = c, case, evidence
        self.pid, self.clipping = 0, []
        self.capture = dict(wall_s=0.0, cpu_s=0.0)
        self.inner = (
            PredictionFreePlanner(c, track, authority, optimizer_observer=self.optimizer)
            if method in ("C", "C-JIT")
            else TrajectoryPlanner(c, track, optimizer_observer=self.optimizer)
        )
        self.adapter = None
        if method == "B":
            self.adapter = PlannerAdapter(Candidate("C", c.problem.model, track))
            self.inner.predictor = self.adapter
        self.backend = OriginalOptimizer(c.solver.backend, evidence, self)
        c.solver.backend = self.backend

    def observe(self, context, previous, first):
        self.adapter.bind(context, previous)
        self.capture = {key: first[key] + self.adapter.capture_timing[key] for key in first}

    def optimizer(self, pid, time, diagnostics):
        self.evidence.record(
            "optimizer_output",
            lambda: dict(
                plan_id=pid,
                time=time,
                diagnostics=diagnostics,
                admitted=self.c.solution if diagnostics.get("success") else None,
            ),
        )

    def check_threads(self, phase, time, packet):
        observed = psutil.Process().num_threads()
        require(
            observed == 1,
            "CT-WORKER-02",
            "native worker",
            f"observed threads {phase} solve",
            1,
            observed,
            case=self.case,
            time=time,
            packet=packet,
            operation="prepare packet",
        )

    def prepare(self, pid, state, time, estimate, buffer, tracker, *, startup=False):
        self.pid, self.release_time = pid, time
        self.backend.last = None
        self.backend.evidence_wall_s = self.backend.evidence_cpu_s = 0.0
        self.check_threads("before", time, pid)
        wall, cpu = perf_counter(), process_time()
        ew, ec = self.evidence.evidence_wall, self.evidence.evidence_cpu
        packet, event = self.inner.prepare(
            pid, state, time, estimate, buffer, tracker, startup=startup
        )
        if isinstance(packet, EligiblePacket):
            packet = ClockedPacket(**vars(packet), clipping_costs=self.clipping)
        elapsed, elapsed_cpu = perf_counter() - wall, process_time() - cpu
        self.check_threads("after", time, pid)
        capture = dict(wall_s=0.0, cpu_s=0.0) if startup else self.capture
        event.update(
            required_capture=capture,
            solution_ready_wall_s=elapsed - (self.evidence.evidence_wall - ew) + capture["wall_s"],
            solution_ready_cpu_s=elapsed_cpu - (self.evidence.evidence_cpu - ec) + capture["cpu_s"],
            original_backend_invocation=self.backend.last,
            original_backend_partition=(
                "no_backend_invocation"
                if self.backend.last is None
                else "first_invocation"
                if pid == 0
                else "recurring"
            ),
        )
        slack = event.get("max_slack")
        good = packet is not None and event.get("success") and slack is not None
        good = bool(good and np.isfinite(slack) and slack <= 1e-6)
        if not good:
            record = diagnostic(
                "CT-PREP-01",
                "optimizer/admission and packet construction",
                "successful admitted packet and finite maximum slack within limit",
                {"packet": True, "success": True, "slack_max": 1e-6},
                dict(
                    packet=packet is not None,
                    success=event.get("success"),
                    slack=slack,
                    status=event.get("status"),
                    preparation_failure=event.get("preparation_failure"),
                ),
                case=self.case,
                time=time,
                packet=pid,
                unit="m (slack)",
                operation="publish candidate",
                disposition="scientific_case_stop",
            )
            self.evidence.append("diagnostic", record)
            self.evidence.append("failed_preparation", event)
            raise ModelValidationError(json.dumps(record, default=str))
        return packet, event


class CheckedPlant(DynamicBicycleV2):
    def __init__(self, c, track, case, authority, planner, evidence):
        super().__init__(c.parameters, track, tire_physics=c.problem.model.tire_physics)
        self.case, self.authority, self.planner, self.evidence = case, authority, planner, evidence

    def diagnostics(self, state, command):
        try:
            d = super().diagnostics(state, command)
        except ModelValidationError as error:
            self.evidence.append(
                "diagnostic",
                diagnostic(
                    "CT-PHYS-01",
                    "V2 plant",
                    "actual or proposed state/input valid in V2",
                    "finite, admitted V2 domain",
                    dict(state=state, command=command),
                    case=self.case,
                    time=self.authority.time,
                    packet=self.planner.pid,
                    operation="validate plant state/command",
                    error=error,
                    disposition="scientific_case_stop",
                ),
            )
            raise
        g = self.track.sample(state[4] % self.track.length)
        utilization = max(d.front_combined_utilization, d.rear_combined_utilization)
        if not -g.right_width < state[5] < g.left_width or utilization > 1 + 1e-9:
            row = diagnostic(
                "CT-PHYS-02",
                "V2 plant",
                "strict track bounds and combined tire utilization",
                dict(
                    strict_right=-g.right_width, strict_left=g.left_width, utilization_max=1 + 1e-9
                ),
                dict(progress=state[4], ey=state[5], utilization=utilization),
                case=self.case,
                time=self.authority.time,
                packet=self.planner.pid,
                unit="m for track coordinates, ratio for utilization",
                operation="validate plant/nominal state",
                disposition="scientific_case_stop",
            )
            self.evidence.append("diagnostic", row)
            raise ModelValidationError(json.dumps(row))
        return d


def prepare_solver(c, track, method, folder, graph):
    if method != "C-JIT":
        c.solver = IpoptSolver(c.problem, {"ipopt.warm_start_init_point": "yes"})
        return None
    c.solver, init = make_solver(c.problem, folder / "native", watchdog_s=LIMITS["compile_s"])
    fixtures = ROOT / "docs/computation/a1_pi/fixtures/snapshots.json"
    snapshots = [
        row for row in json.loads(fixtures.read_bytes())["snapshots"] if row["point"] == "G2G10"
    ]
    seed = c.solution
    try:
        tests = validate_oracles(SimpleNamespace(controller=c, track=track), snapshots)
    finally:
        c.solution = seed
    valid = len(tests) == 3 and all(
        all(test["passed"] for test in row.values()) for row in tests.values()
    )
    atomic_json(folder / "oracle_parity.json", dict(graph_sha256=graph, checks=tests, passed=valid))
    if not valid:
        raise JITUnavailable(
            "CT-JIT-02: three retained G2G10 fixtures must pass compiled oracle parity"
        )
    return init


def execute(folder, claim, native):
    case, method = claim["case"], claim["method"]
    evidence = Evidence(folder, claim)
    stage = "construction"
    raw = None
    outcome, failure = "shared_integrity_failure", None
    try:
        start = perf_counter()
        c, track, initial = controller("G2G10")
        gamma = json.loads(
            (ROOT / "configs/physics_refinement_v2/gamma2_execution_plan.json").read_bytes()
        )
        expected = gamma["common_initial"]["state"]
        require(
            initial.tolist() == expected,
            "CT-INIT-01",
            "V2 initial condition",
            "common geometric initial state",
            expected,
            initial.tolist(),
            case=case,
            operation="initialize plant",
        )
        graph = graph_digest(c.problem)
        prior = claim.get("comparator_graph")
        require(
            prior is None or graph == prior,
            "CT-GRAPH-01",
            "NLP",
            "same serialized evaluator as matched frozen graph",
            prior,
            graph,
            case=case,
            operation="initialize NLP",
        )
        sim = simulation_config(claim["hz"], claim.get("disturbance"))
        start_solver = perf_counter()
        initialization = prepare_solver(c, track, method, folder, graph)
        authority = AuthoritativeState(initial)
        planner = Planner(c, track, method, authority, evidence, case)
        tracker = TrajectoryTracker(
            c.parameters,
            c.problem.lbx[c.problem.nx : c.problem.nx + 2],
            c.problem.ubx[c.problem.nx : c.problem.nx + 2],
        )
        require(
            tracker.previous.tolist() == gamma["common_initial"]["previous_control"],
            "CT-INIT-02",
            "TVLQR",
            "historical preceding input",
            gamma["common_initial"]["previous_control"],
            tracker.previous.tolist(),
            case=case,
            operation="gated startup",
        )
        plant = ObservedPlant(CheckedPlant(c, track, case, authority, planner, evidence), authority)
        identity = dict(
            graph_sha256=graph,
            simulation=asdict(sim),
            nmpc=asdict(c.config),
            tracker=asdict(tracker.config),
            initial=initial,
            preparation_time_s=perf_counter() - start,
            solver_and_tracker_initialization_s=perf_counter() - start_solver,
            native_initialization=initialization,
            native=provenance(native),
        )
        atomic_json(folder / "configuration.json", identity)

        def observe(kind, value):
            evidence.append(kind, value)
            if kind == "handoff" and not value["event"]["accepted"]:
                event = value["event"]
                evidence.append(
                    "diagnostic",
                    diagnostic(
                        "CT-HANDOFF-01",
                        "trajectory authority",
                        "candidate passes original handoff gates",
                        dict(
                            accepted=True,
                            absolute_continuity_limits=CONTINUITY_LIMITS,
                            reserve_min_s=0.05,
                        ),
                        event,
                        case=case,
                        time=event["time"],
                        packet=event["plan_id"],
                        unit="canonical SI state channels and reserve seconds",
                        operation="replace active packet",
                        disposition="scientific_case_stop",
                    ),
                )
                raise ModelValidationError("CT-HANDOFF-01: " + event["reason"])

        class NoFallback:
            def compute_control(self, *args, **kwargs):
                evidence.append(
                    "diagnostic",
                    diagnostic(
                        "CT-FALLBACK-01",
                        "runner",
                        "active nominal trajectory authority",
                        "trajectory",
                        "fallback requested",
                        case=case,
                        time=authority.time,
                        packet=planner.pid,
                        operation="calculate fallback",
                        disposition="scientific_case_stop",
                    ),
                )
                raise ModelValidationError("CT-FALLBACK-01: unexpected fallback")

        stage = "sustained run"
        with capture_meter() as first:
            runner = AsyncRunner(
                plant,
                planner,
                tracker,
                track,
                sim,
                strict_model_handoffs=True,
                release_observer=(
                    (lambda context: planner.observe(context, tracker.previous, first))
                    if method == "B"
                    else None
                ),
                execution_observer=observe,
            )
            runner.fallback = NoFallback()
            raw = runner.run(initial)
        evidence.append("clipping_costs", planner.clipping)
        stage = "evidence reconciliation"
        checked = reconcile(folder, raw)
        atomic_json(folder / "reconciliation.json", checked)
        require(
            checked["passed"],
            "CT-EVIDENCE-01",
            "evidence",
            "raw result equals checkpoint history",
            [],
            checked["mismatches"],
            case=case,
            time=raw["end_time"],
            operation="accept history",
        )
        completed = (
            raw["failure"] is None
            and raw["stop_reason"] == "target_laps"
            and len(raw["lap_times"]) == 1
            and raw["startup_packet_accepted"]
            and not raw["fallbacks"]
            and all(h["accepted"] for h in raw["handoffs"])
        )
        outcome = "lap_completed" if completed else "scientific_stop"
        if not completed:
            failure = diagnostic(
                "CT-LAP-01",
                "runner",
                "one completed lap with uninterrupted valid authority",
                "target_laps and one measured crossing without failures or fallback",
                {key: raw[key] for key in ("failure", "stop_reason", "lap_times", "fallbacks")},
                case=case,
                time=raw["end_time"],
                packet=planner.pid,
                operation="qualify lap",
                disposition=outcome,
            )
    except BaseException as error:
        outcome = (
            "jit_unavailable"
            if isinstance(error, JITUnavailable)
            else "scientific_stop"
            if isinstance(error, ModelValidationError)
            else "shared_integrity_failure"
        )
        failure = (
            error.record
            if isinstance(error, Blocked)
            else diagnostic(
                "CT-WORKER-FAIL",
                stage,
                "stage completes with observable status",
                "uninterrupted operation",
                str(error),
                case=case,
                time=authority.time if "authority" in locals() else None,
                packet=planner.pid if "planner" in locals() else None,
                operation=stage,
                disposition=outcome,
                error=error,
            )
        )
    if failure is not None:
        evidence.append("diagnostic", failure)
    status = dict(outcome=outcome, failure=failure)
    if raw is not None:
        status.update(
            {
                key: raw[key]
                for key in (
                    "lap_times",
                    "end_time",
                    "terminal_state",
                    "startup_packet_accepted",
                    "pending_at_end",
                    "pending_actuator_at_end",
                )
            }
        )
    reconciled = raw is not None and "checked" in locals() and checked["passed"]
    evidence.finish(
        "runner_returned" if reconciled else "worker_stopped",
        reconciled=reconciled,
        outcome=outcome,
    )
    atomic_json(folder / "summary.json", status)
    return {
        "lap_completed": 0,
        "scientific_stop": 2,
        "jit_unavailable": 3,
        "shared_integrity_failure": 4,
    }[outcome]
