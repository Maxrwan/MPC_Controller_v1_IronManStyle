"""Target-side preparation and formulation benchmarks, never a closed-loop campaign."""

import json
import math
from collections import defaultdict
from time import perf_counter, process_time

import numpy as np
from task007d.forensics import packet_from_record

from apex.control.trajectory.tracker import TVLQR
from apex.optimization.solvers.ipopt import IpoptSolver
from experiments.a1.runtime import wire
from experiments.a1_pi.handoff import align_progress
from experiments.a1_pi.preparation import Strategies, controller, measure_preparation
from experiments.a1_pi.support import safe


def distribution(values, period=None):
    values = sorted(values)
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Invalid timing observation; never silently discard a sample")
    n = len(values)

    def quantile(q):
        i = (n - 1) * q
        low = int(i)
        high = min(n - 1, low + 1)
        return values[low] + (i - low) * (values[high] - values[low])

    return dict(
        count=n,
        mean_s=sum(values) / n if n else None,
        median_s=quantile(0.5) if n else None,
        p95_s=quantile(0.95) if n >= 20 else None,
        p99_s=quantile(0.99) if n >= 100 else None,
        maximum_s=max(values) if n else None,
        period_s=period,
        exceeding_period_count=sum(v > period for v in values) if period else None,
        quantile_rule="linear empirical; p95 requires20, p99 requires100; descriptive, not WCET",
    )


def preparation(snapshots, out, repetitions=100, warmups=3, environment=None):
    summaries, setup = {}, {}
    with (out / "preparation_samples.jsonl").open("x") as stream:
        for point in ("CE5", "G2G10"):
            start = perf_counter()
            c, track, _ = controller(point)
            engines = Strategies(c.problem.model, track)
            gains = TVLQR(c.problem.model, track)
            setup[point] = dict(controller_predictor_gain_initialization_s=perf_counter() - start)
            for snapshot in (s for s in snapshots if s["point"] == point):
                groups = defaultdict(list)
                before = environment() if environment else None
                for phase, count in (("warmup", warmups), ("steady", repetitions), ("profile", 1)):
                    for index in range(count):
                        order = "ABC"[index % 3 :] + "ABC"[: index % 3]
                        for method in order:
                            try:
                                row = measure_preparation(
                                    c, engines, snapshot, method, detailed=phase == "profile"
                                )
                                row.update(phase=phase, repetition=index, success=True)
                            except (ValueError, np.linalg.LinAlgError) as error:
                                row = dict(
                                    configuration=method,
                                    snapshot=snapshot["id"],
                                    phase=phase,
                                    repetition=index,
                                    success=False,
                                    error=str(error),
                                )
                            stream.write(json.dumps(safe(row), allow_nan=False) + "\n")
                            stream.flush()
                            if phase == "steady":
                                groups[method].append(row)
                for method, records in groups.items():
                    ok = [r for r in records if r["success"]]
                    summaries[snapshot["id"] + "/" + method] = dict(
                        attempted=len(records),
                        successful=len(ok),
                        failures=len(records) - len(ok),
                        preparation_wall=distribution(
                            [r["preparation"]["wall_s"] for r in ok], 0.2 if point == "CE5" else 0.1
                        ),
                        forecast_or_current_state_wall=distribution(
                            [r["solve_state_or_forecast"]["wall_s"] for r in ok]
                        ),
                        nonpredictor_preparation_wall=distribution(
                            [r["nonpredictor_preparation"]["wall_s"] for r in ok]
                        ),
                        interpretation=(
                            "A production nonlinear; B previous experimental C "
                            "including captures; C current state, no forward prediction"
                        ),
                    )
                # Post-solve costs use retained solutions, never optimizer or plant calls.
                packet = packet_from_record(snapshot["clip_solution"])
                gain_packet = packet_from_record(snapshot["gain_solution"])
                post = defaultdict(list)
                for phase, count in (("warmup", warmups), ("steady", repetitions)):
                    for index in range(count):
                        for operation in ("full_horizon_gains", "progress_clip"):
                            w, cpu = perf_counter(), process_time()
                            try:
                                if operation == "full_horizon_gains":
                                    gains.compute(gain_packet)
                                    detail = None
                                else:
                                    _, detail = align_progress(
                                        packet, snapshot["clip_actual_state"], snapshot["clip_time"]
                                    )
                                row = dict(success=True, detail=detail)
                            except (ValueError, np.linalg.LinAlgError) as error:
                                row = dict(success=False, error=str(error))
                            row.update(
                                operation=operation,
                                snapshot=snapshot["id"],
                                phase=phase,
                                repetition=index,
                                wall_s=perf_counter() - w,
                                cpu_s=process_time() - cpu,
                            )
                            stream.write(json.dumps(safe(row), allow_nan=False) + "\n")
                            stream.flush()
                            if phase == "steady":
                                post[operation].append(row)
                summaries[snapshot["id"] + "/post_solve"] = {
                    op: dict(
                        attempted=len(rs),
                        failures=sum(not r["success"] for r in rs),
                        wall=distribution([r["wall_s"] for r in rs if r["success"]]),
                    )
                    for op, rs in post.items()
                }
                setup[snapshot["id"]] = dict(
                    environment_before=before,
                    environment_after=environment() if environment else None,
                )
    # Timer-only overhead is reported, never subtracted from a candidate.
    overhead = []
    for _ in range(100):
        start = perf_counter()
        process_time()
        overhead.append(perf_counter() - start)
    return dict(
        mode="preparation",
        summaries=summaries,
        setup=setup,
        timer_pair_overhead=distribution(overhead),
        optimizer_invocations=0,
        actual_plant_evolution=0,
        initialization_and_warmup_excluded=True,
        stage_profiles="separate single instrumented pass; nested spans must not be summed",
        interpretation="No computational winner is established until genuine Pi execution.",
    )


class BackendClock:
    def __init__(self, backend):
        self.backend = backend
        self.last = None

    def __getattr__(self, name):
        return getattr(self.backend, name)

    def __call__(self, **kwargs):
        self.last = dict(answer=None)
        self.evidence_wall_s, self.evidence_cpu_s = 0.0, 0.0
        w, cpu = perf_counter(), process_time()
        try:
            answer = self.backend(**kwargs)
        except BaseException as error:
            self.last.update(
                wall_s=perf_counter() - w,
                cpu_s=process_time() - cpu,
                error=str(error),
                exception_type=type(error).__name__,
            )
            try:
                self._record(kwargs, None)
            except BaseException as recording_error:
                # Evidence failure must not replace the original backend exception.
                self.last["request_serialization_error"] = repr(recording_error)
            raise
        self.last.update(wall_s=perf_counter() - w, cpu_s=process_time() - cpu)
        # Evidence copying is after both invocation clocks.
        self._record(kwargs, answer)
        return answer

    def _record(self, request, answer):
        w, cpu = perf_counter(), process_time()
        try:
            self.last["request"] = {k: wire(v) for k, v in request.items()}
            if answer is not None:
                self.last["answer"] = {k: wire(v) for k, v in answer.items()}
        finally:
            self.evidence_wall_s = perf_counter() - w
            self.evidence_cpu_s = process_time() - cpu


def solve(snapshots, out, repetitions=3):
    results, setup = [], {}
    with (out / "solve_samples.jsonl").open("x") as stream:
        for scenario_index, snapshot in enumerate(s for s in snapshots if s["point"] == "G2G10"):
            order = ("V1", "V2") if scenario_index % 2 == 0 else ("V2", "V1")
            for model in order:
                start = perf_counter()
                c, _, _ = controller("G2G10", model)
                c.solver = IpoptSolver(c.problem, {"ipopt.warm_start_init_point": "yes"})
                clock = BackendClock(c.solver.backend)
                c.solver.backend = clock
                key = snapshot["id"] + "/" + model
                setup[key] = dict(
                    model_solver_initialization_s=perf_counter() - start,
                    solver_options=c.solver.options,
                    formulation_order=list(order),
                    decision_count=len(c.problem.lbx),
                    constraint_count=len(c.problem.lbg),
                )

                def run(release, phase, repetition):
                    context = release["context"]
                    c.compute_control(
                        context["state"],
                        {
                            "dt": c.config.dt,
                            "previous_control": context["prefix"]["applied_control"],
                        },
                    )
                    row = dict(
                        snapshot=snapshot["id"],
                        formulation=model,
                        phase=phase,
                        repetition=repetition,
                        invocation=clock.last,
                        diagnostics=c.diagnostics(),
                        physical_state=context["state"],
                        previous_input=context["prefix"]["applied_control"],
                    )
                    stream.write(json.dumps(safe(row), allow_nan=False) + "\n")
                    stream.flush()
                    results.append(row)
                    return bool(row["diagnostics"]["success"])

                for index in range(repetitions):
                    c.reset()
                    run(
                        snapshot["release"],
                        "cold_first_invocation" if index == 0 else "cold",
                        index,
                    )
                    c.reset()
                    seed = run(snapshot["preceding_release"], "warm_seed", index)
                    if seed:
                        run(snapshot["release"], "warm_successive_release", index)
                    else:
                        row = dict(
                            snapshot=snapshot["id"],
                            formulation=model,
                            phase="warm_not_run",
                            repetition=index,
                            reason="Own-formulation preceding solve failed; no foreign warm seed",
                        )
                        stream.write(json.dumps(row) + "\n")
                        results.append(row)
    summaries = {}
    for snapshot in snapshots:
        for model in ("V1", "V2"):
            for phase in ("cold_first_invocation", "cold", "warm_seed", "warm_successive_release"):
                rs = [
                    r
                    for r in results
                    if r["snapshot"] == snapshot["id"]
                    and r["formulation"] == model
                    and r["phase"] == phase
                ]
                if rs:
                    summaries[snapshot["id"] + "/" + model + "/" + phase] = dict(
                        attempted=len(rs),
                        successful=sum(r["diagnostics"]["success"] for r in rs),
                        invocation_wall=distribution([r["invocation"]["wall_s"] for r in rs]),
                        iterations=[r["diagnostics"]["iterations"] for r in rs],
                        statuses=[r["diagnostics"]["status"] for r in rs],
                    )
    return dict(
        mode="solve",
        setup=setup,
        summaries=summaries,
        optimizer_invocations=sum("invocation" in r for r in results),
        interpretation=(
            "Formulation-only contrast with common geometric inputs/settings; "
            "no handoff prediction or plant. First invocation, cold restarts "
            "and own-formulation successive warm seeds are separate."
        ),
    )
