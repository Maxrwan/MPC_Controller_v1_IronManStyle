"""Experimental instrumentation around unchanged V2/planner/runner implementations."""

from contextlib import contextmanager
from dataclasses import asdict
from time import monotonic, perf_counter, process_time

import numpy as np
import psutil
from physics_refinement_v2.evidence import ExecutionEvidence, atomic_json, run_recorded

from apex.control.trajectory.planner import TrajectoryPlanner
from apex.models.errors import ModelValidationError
from apex.physics_v2.config import load_configuration
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.reference import load_cache, reference_state
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from apex.simulation import asynchronous
from apex.simulation.asynchronous import AsyncConfig, AsyncRunner
from apex.simulation.diagnostic_timing import DiagnosticTiming
from experiments.a1.campaign import OUTPUT, ROOT, digest
from experiments.a1.predictors import Candidate, PlannerAdapter


class Evidence(ExecutionEvidence):
    """Both clocks include evidence-only payload materialization and serialization."""

    def __init__(self, *args):
        self.evidence_wall, self.evidence_cpu = 0.0, 0.0
        super().__init__(*args)

    def record(self, kind, factory):
        wall, cpu = perf_counter(), process_time()
        try:
            super().append(kind, factory())
        finally:
            self.evidence_wall += perf_counter() - wall
            self.evidence_cpu += process_time() - cpu

    def append(self, kind, payload):
        self.record(kind, lambda: payload)


class ScientificCaseStop(ValueError):
    """Candidate/point-specific stop, including startup before runner's try block."""


class RuntimeIntegrityError(RuntimeError):
    """Shared import/backend/thread mismatch; no candidate continuation."""


def wire(value):
    array = np.asarray(value, dtype=float)
    return dict(
        shape=list(array.shape),
        values=array.tolist(),
        float64_le_hex=array.astype("<f8").tobytes().hex(),
    )


def constraint_labels(problem):
    from apex.state import STATE_NAMES

    n = problem.config.horizon
    labels = [f"initial.{k}" for k in STATE_NAMES]
    labels += [f"shooting{k}.{c}" for k in range(n) for c in STATE_NAMES]
    for k in range(n + 1):
        labels += [
            f"node{k}.{c}"
            for c in ("left_boundary", "right_boundary", "speed", "frenet_denominator")
        ]
        if k < n:
            labels += [
                f"input{k}.{c}"
                for c in (
                    "steering_increment",
                    "front_load",
                    "rear_load",
                    "front_projected_demand",
                    "rear_demand",
                )
            ]
            labels += [
                f"interval{k}.stage{j}.{c}"
                for j in range(problem.transition.size2_out(1))
                for c in ("speed", "frenet_denominator")
            ]
    if len(labels) != len(problem.lbg):
        raise RuntimeIntegrityError("Constraint label/bound shape mismatch")
    return labels


class BackendObservation:
    """Persist original backend outputs even when the unchanged adapter rejects them."""

    def __init__(self, backend, evidence, plan_id):
        self.backend, self.evidence, self.plan_id = backend, evidence, plan_id

    def __call__(self, *args, **kwargs):
        wall, cpu = perf_counter(), process_time()
        try:
            answer = self.backend(*args, **kwargs)
        except BaseException as exception:
            error_info = dict(type=type(exception).__name__, reason=str(exception))
            elapsed = dict(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)
            self.evidence.record(
                "backend_output",
                lambda: dict(
                    plan_id=self.plan_id(),
                    answer=None,
                    error=error_info,
                    call=elapsed,
                    request={k: wire(v) for k, v in kwargs.items()},
                ),
            )
            raise
        elapsed = dict(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)
        self.evidence.record(
            "backend_output",
            lambda: dict(
                plan_id=self.plan_id(),
                answer={k: wire(v) for k, v in answer.items()},
                call=elapsed,
                request={k: wire(v) for k, v in kwargs.items()},
            ),
        )
        return answer  # Same object and bits; no altered result, options or extra solve.

    def stats(self):
        return self.backend.stats()


def provenance(native):
    import importlib.metadata
    import sys
    from pathlib import Path

    from threadpoolctl import threadpool_info

    files = {}
    for name, module in list(sys.modules.items()):
        if name.startswith(
            ("apex", "experiments", "physics_refinement_v2", "task007", "threading_study")
        ) and getattr(module, "__file__", None):
            path = Path(module.__file__).resolve()
            if not path.is_relative_to(ROOT.resolve()):
                raise RuntimeIntegrityError("Repository import outside pinned worktree: " + name)
            files[name] = dict(path=str(path), sha256=digest(path))
    config = np.__config__.CONFIG
    blas = config["Build Dependencies"]["blas"]["name"]
    threads = psutil.Process().num_threads()
    if native["blas_threading_mode"] != 1 or blas != "accelerate" or threads != 1:
        raise RuntimeIntegrityError("Actual numerical backend/native SINGLE mismatch")
    return dict(
        imported_repository_modules=files,
        imported_dependency_origins={
            name: getattr(sys.modules.get(name), "__file__", None)
            for name in ("numpy", "scipy", "casadi", "pandas")
        },
        native=native,
        numpy_config=config,
        observed_threads=threads,
        threadpools=threadpool_info(),
        versions={
            p: importlib.metadata.version(p)
            for p in ("numpy", "scipy", "casadi", "pandas", "matplotlib", "psutil", "threadpoolctl")
        },
    )


class ExportBoundary:
    """Keep original run behavior; durable start lets parent charge the entire export."""

    def __init__(self, runner, folder):
        self.runner, self.folder = runner, folder

    @property
    def execution_observer(self):
        return self.runner.execution_observer

    @execution_observer.setter
    def execution_observer(self, value):
        self.runner.execution_observer = value

    def run(self, initial):
        try:
            return self.runner.run(initial)
        finally:
            atomic_json(
                self.folder / "export_boundary.json",
                dict(monotonic_start_s=monotonic(), cpu_start_s=process_time()),
            )


@contextmanager
def capture_meter():
    """Time prefix construction and first capture; return exactly original objects.

    Only module lookup aliases are scoped. No accepted source, class, scheduler,
    chronology or return value is changed. Restore aliases even after exceptions.
    """
    original_prefix, original_release = (
        asynchronous.CommittedControlPrefix,
        asynchronous.PredictionRelease,
    )
    latest = {}

    def prefix(*args, **kwargs):
        wall, cpu = perf_counter(), process_time()
        try:
            return original_prefix(*args, **kwargs)
        finally:
            latest.clear()
            latest.update(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)

    class Capture:
        @staticmethod
        def capture(*args, **kwargs):
            wall, cpu = perf_counter(), process_time()
            try:
                return original_release.capture(*args, **kwargs)
            finally:
                latest["wall_s"] += perf_counter() - wall
                latest["cpu_s"] += process_time() - cpu

    asynchronous.CommittedControlPrefix, asynchronous.PredictionRelease = prefix, Capture
    try:
        yield latest
    finally:
        asynchronous.CommittedControlPrefix, asynchronous.PredictionRelease = (
            original_prefix,
            original_release,
        )


def inputs(point, *, cache_path=None):
    p, tire, _, _ = load_configuration(ROOT / "configs/vehicles/physics_refinement_v2.json")
    folder = ROOT / (
        "configs/planning/synthetic_grand_prix_v1"
        if point == "CE5"
        else "configs/planning/task007b/gamma_2p000"
    )
    track, _, identity = load_track(folder / "track_source.json")
    source = PlanningReference(folder, track, identity, feasibility_policy="advisory")
    reference = load_cache(cache_path, source, p, tire) if point == "CE5" else source
    initial, _ = reference_state(source, p, 0.0)
    return p, tire, track, source, reference, initial


class Planner(TrajectoryPlanner):
    def __init__(self, controller, track, evidence, method, slack):
        super().__init__(controller, track, optimizer_observer=self.observe_optimizer)
        self.evidence, self.slack, self.method = evidence, slack, method
        self.adapter = PlannerAdapter(Candidate(method, controller.problem.model, track))
        self.predictor = self.adapter
        self.capture = dict(wall_s=0.0, cpu_s=0.0)
        self.attempts = 0
        self.observed_plan_id = None

    def observe_optimizer(self, plan_id, time, diagnostics):
        self.evidence.record(
            "optimizer_output",
            lambda: dict(
                plan_id=plan_id,
                release_time=time,
                diagnostics=diagnostics,
                admitted_decision=None
                if self.controller.solution is None
                else wire(self.controller.problem.pack(*self.controller.solution)),
                admitted_states_controls_slacks=None
                if self.controller.solution is None
                else [wire(v) for v in self.controller.solution],
            ),
        )

    def observe(self, context, previous, first):
        self.adapter.bind(context, previous)
        self.capture = {k: first[k] + self.adapter.capture_timing[k] for k in first}
        self.evidence.record(
            "release_context",
            lambda: dict(
                context=asdict(context),
                tracker_previous=previous.copy(),
                first_capture=dict(first),
                second_capture=self.adapter.capture_timing.copy(),
            ),
        )

    def prepare(self, *args, **kwargs):
        if self.attempts >= 2000:
            raise ScientificCaseStop("A1 maximum preparation attempts reached")
        if psutil.Process().num_threads() != 1:
            raise RuntimeIntegrityError("Observed native worker threads changed")
        self.attempts += 1
        self.observed_plan_id = args[0]
        startup = kwargs.get("startup", False)
        capture = dict(wall_s=0.0, cpu_s=0.0) if startup else self.capture.copy()
        self.adapter.last_timing = None
        wall, cpu = perf_counter(), process_time()
        ew, ec = self.evidence.evidence_wall, self.evidence.evidence_cpu
        event, error, packet = None, None, None
        try:
            self.evidence.append(
                "preparation_started",
                dict(plan_id=args[0], physical_time=args[2], method=self.method),
            )
            packet, event = super().prepare(*args, **kwargs)
            event["a1_method"] = self.method
            if psutil.Process().num_threads() != 1:
                raise RuntimeIntegrityError("Observed native worker threads changed after prepare")
            if (
                packet is None
                or not event["success"]
                or event.get("max_slack") is None
                or event["max_slack"] > self.slack
            ):
                raise ScientificCaseStop(
                    "A1 preparation/slack scientific stop: " + str(event.get("status"))
                )
            return packet, event
        except BaseException as exception:
            error = dict(type=type(exception).__name__, reason=str(exception))
            raise
        finally:
            raw_wall, raw_cpu = perf_counter() - wall, process_time() - cpu
            evidence_wall, evidence_cpu = (
                self.evidence.evidence_wall - ew,
                self.evidence.evidence_cpu - ec,
            )
            prediction = self.adapter.last_timing or dict(wall_s=0.0, cpu_s=0.0)
            cost = dict(
                capture=capture,
                forecast=prediction,
                predictor_wall_s=capture["wall_s"] + prediction["wall_s"],
                predictor_cpu_s=capture["cpu_s"] + prediction["cpu_s"],
                complete_wall_s=raw_wall - evidence_wall + capture["wall_s"],
                complete_cpu_s=raw_cpu - evidence_cpu + capture["cpu_s"],
                raw_instrumented_wall_s=raw_wall + capture["wall_s"],
                raw_instrumented_cpu_s=raw_cpu + capture["cpu_s"],
                evidence_wall_s=evidence_wall,
                evidence_cpu_s=evidence_cpu,
            )
            self.evidence.record(
                "a1_preparation",
                lambda: dict(
                    plan_id=args[0],
                    release_time=args[2],
                    startup=startup,
                    method=self.method,
                    event=event,
                    error=error,
                    cost=cost,
                    candidate=None if packet is None else packet.as_dict(),
                    observed_threads=psutil.Process().num_threads(),
                ),
            )


def execute(name, plan, native):
    import resource
    import tarfile

    from apex.physics_v2.composition import compose
    from experiments.a1.metrics import case_summary

    folder = OUTPUT / name
    folder.mkdir(exist_ok=False)
    case = next(c for c in plan["cases"] if c["id"] == name)
    point = plan["points"][case["point"]]
    cache = None
    if case["point"] == "CE5":
        identity = point["cache"]
        if digest(ROOT / identity["archive"]) != identity["archive_sha256"]:
            raise ValueError("Retained cache archive changed")
        cache = OUTPUT / "retained_cache.json"
        if not cache.exists():
            with tarfile.open(ROOT / identity["archive"]) as stream:
                data = stream.extractfile(identity["archive_member"]).read()
            if __import__("hashlib").sha256(data).hexdigest() != identity["file_sha256"]:
                raise ValueError("Retained cache member changed")
            with cache.open("xb") as stream:
                stream.write(data)
        if digest(cache) != identity["file_sha256"]:
            raise ValueError("Selected cache differs from exact accepted cache")
    setup_wall, setup_cpu = perf_counter(), process_time()
    p, tire, track, source, reference, initial = inputs(case["point"], cache_path=cache)
    if initial.tolist() != point["initial"]["state"]:
        raise ValueError("A1 common initial identity mismatch")
    controller, _, tracker, _ = compose(p, tire, track, reference)
    evidence = Evidence(
        folder,
        dict(
            case=case,
            point=point,
            native=native,
            parameters=asdict(p),
            configuration=asdict(controller.config),
            nlp_bounds={
                k: wire(getattr(controller.problem, k)) for k in ("lbg", "ubg", "lbx", "ubx")
            },
            constraint_labels=constraint_labels(controller.problem),
        ),
    )
    planner = Planner(controller, track, evidence, case["method"], point["scientific_slack_m"])
    controller.solver.backend = BackendObservation(
        controller.solver.backend, evidence, lambda: planner.observed_plan_id
    )
    evidence.append("runtime_provenance", provenance(native))

    class CheckedPlant(DynamicBicycleV2):
        def diagnostics(self, state, control):
            d = super().diagnostics(state, control)
            g = track.sample(state[4] % track.length)
            if (
                not -g.right_width < state[5] < g.left_width
                or max(d.front_combined_utilization, d.rear_combined_utilization) > 1 + 1e-9
            ):
                raise ModelValidationError("A1 physical scientific stop")
            return d

    class NoFallback:
        def compute_control(self, *args, **kwargs):
            raise ValueError("A1 unexpected fallback")

    sim = AsyncConfig(
        planner_dt=1 / point["planner_hz"],
        duration=point["physical_ceiling_s"],
        laps=2,
        latency_mode="injected",
        injected_delay=point["delay_s"][0],
        codriver_delay=point["tracker_delay_s"],
        committed_prefix_prediction=False,
    )
    pattern = point["delay_s"]
    timing = DiagnosticTiming(
        "replay",
        tuple(pattern[i % len(pattern)] for i in range(2000)),
        (point["tracker_delay_s"],) * 16001,
    )
    with capture_meter() as first:
        runner = AsyncRunner(
            CheckedPlant(p, track, tire_physics=tire),
            planner,
            tracker,
            track,
            sim,
            timing=timing,
            release_observer=lambda context: planner.observe(context, tracker.previous, first),
            strict_model_handoffs=True,
        )
        runner.fallback = NoFallback()

        def observe(kind, payload):
            evidence.append(kind, payload)
            if kind == "handoff" and not payload["event"]["accepted"]:
                raise ValueError("A1 rejected handoff: " + payload["event"]["reason"])

        class Sink:
            append = staticmethod(observe)
            finish = evidence.finish

        sink = Sink()
        sink.folder = folder
        evidence.append(
            "cold_setup", dict(wall_s=perf_counter() - setup_wall, cpu_s=process_time() - setup_cpu)
        )
        try:
            result = run_recorded(ExportBoundary(runner, folder), initial, sink)
        except ScientificCaseStop as error:
            evidence.append(
                "startup_scientific_stop",
                dict(physical_time=0.0, known_initial_state=initial, error=str(error)),
            )
            atomic_json(
                folder / "summary.json",
                dict(
                    pass_gate=False,
                    case=name,
                    method=case["method"],
                    failure=str(error),
                    stop_reason="startup_scientific_stop",
                    native=native,
                    completion=dict(
                        complete=False,
                        reconciled_crossing_times_s=[],
                        last_confirmed_physical_time=0.0,
                    ),
                    no_returned_raw=True,
                ),
            )
            return 2
    analysis_start = perf_counter()
    summary = case_summary(result, reference, track, point, initial)
    summary.update(
        case=name,
        method=case["method"],
        native=native,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        evidence_wall_s=evidence.evidence_wall,
        evidence_cpu_s=evidence.evidence_cpu,
        case_analysis_wall_s=perf_counter() - analysis_start,
    )
    atomic_json(folder / "summary.json", summary)
    return 0 if summary["pass_gate"] else 2
