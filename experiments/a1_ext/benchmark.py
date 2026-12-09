"""Consolidated target-only benchmarks, using the real accepted computation path."""

import json
from time import perf_counter, process_time

import numpy as np
from task007d.forensics import packet_from_record

from apex.control.trajectory.prediction import CommittedControlPrefix
from apex.control.trajectory.tracker import TVLQR
from apex.simulation.prediction_capture import PredictionRelease
from experiments.a1.analysis import decode
from experiments.a1_ext.continuity import ContinuitySettings, augment
from experiments.a1_ext.pipeline import Evidence, Pipeline
from experiments.a1_pi.benchmark import distribution, solve
from experiments.a1_pi.handoff import AuthoritativeState, align_progress
from experiments.a1_pi.preparation import Strategies, controller, measure_preparation, request_only
from experiments.a1_pi.support import safe, write


def continuity_preparation(c, engines, snapshot, method):
    context = decode(snapshot["release"])
    buffer, tracker = context.forecast_inputs()
    tracker.previous[:] = snapshot["release"]["tracker_previous"]
    c.solution = tuple(np.asarray(v).copy() for v in snapshot["warm_seed"])
    w, cpu = perf_counter(), process_time()
    phase, pc = perf_counter(), process_time()
    binding = c.problem.bind(buffer.active, context.prefix.release_time, context.estimated_delay)
    continuity = dict(wall_s=perf_counter() - phase, cpu_s=process_time() - pc)
    phase, pc = perf_counter(), process_time()
    x, u = engines.c.predict(context.state, context.prefix.release_time, 0.0, buffer, tracker)
    current = dict(wall_s=perf_counter() - phase, cpu_s=process_time() - pc)
    capture = request_only(c, x, u)
    total = dict(wall_s=capture.wall - w, cpu_s=capture.cpu - cpu)
    return dict(
        configuration=method,
        snapshot=snapshot["id"],
        preparation=total,
        continuity_preparation=continuity,
        solve_state_or_forecast=current,
        nonpredictor_preparation={k: total[k] - current[k] for k in total},
        request_initial=capture.request.initial.tolist(),
        request_parameters=capture.request.parameters.tolist(),
        binding=binding,
        solver_invocations=0,
    )


def preparation(snapshots, out, configurations, repetitions=100, warmups=3):
    rows = []
    setup = {}
    with (out / "preparation_samples.jsonl").open("x") as stream:
        for point in ("CE5", "G2G10"):
            engines = {}
            controllers = {}
            start = perf_counter()
            for v in configurations:
                c, track, _ = controller(point)
                if v in "EFG":
                    c.problem = augment(c.problem, ContinuitySettings.variant(v))
                controllers[v] = c
                engines[v] = Strategies(c.problem.model, track)
            setup[point] = perf_counter() - start
            for s in (s for s in snapshots if s["point"] == point):
                for phase, count in [("warmup", warmups), ("steady", repetitions)]:
                    for i in range(count):
                        order = (
                            configurations[i % len(configurations) :]
                            + configurations[: i % len(configurations)]
                        )
                        for v in order:
                            try:
                                r = (
                                    continuity_preparation(controllers[v], engines[v], s, v)
                                    if v in "EFG"
                                    else measure_preparation(controllers[v], engines[v], s, v)
                                )
                                r["success"] = True
                            except (ValueError, np.linalg.LinAlgError) as error:
                                r = dict(
                                    configuration=v,
                                    snapshot=s["id"],
                                    success=False,
                                    error=repr(error),
                                )
                            r.update(phase=phase, repetition=i)
                            rows.append(r)
                            stream.write(json.dumps(safe(r), allow_nan=False) + "\n")
                            stream.flush()
                packet = packet_from_record(s["clip_solution"])
                original = packet_from_record(s["gain_solution"])
                gains = TVLQR(controllers["C"].problem.model, track)
                for phase, count in [("warmup", warmups), ("steady", repetitions)]:
                    for i in range(count):
                        for operation in ("full_original_gains", "retained_progress_clip"):
                            w, cpu = perf_counter(), process_time()
                            try:
                                if operation == "full_original_gains":
                                    gains.compute(original)
                                else:
                                    align_progress(packet, s["clip_actual_state"], s["clip_time"])
                                r = dict(success=True)
                            except (ValueError, np.linalg.LinAlgError) as error:
                                r = dict(success=False, error=repr(error))
                            r.update(
                                operation=operation,
                                snapshot=s["id"],
                                phase=phase,
                                repetition=i,
                                wall_s=perf_counter() - w,
                                cpu_s=process_time() - cpu,
                            )
                            stream.write(json.dumps(safe(r), allow_nan=False) + "\n")
                            stream.flush()
    summaries = {}
    for s in snapshots:
        for v in configurations:
            rs = [
                r
                for r in rows
                if r["snapshot"] == s["id"] and r["configuration"] == v and r["phase"] == "steady"
            ]
            summaries[s["id"] + "/" + v] = dict(
                attempted=len(rs),
                failures=sum(not r["success"] for r in rs),
                successful_preparation=distribution(
                    [r["preparation"]["wall_s"] for r in rs if r["success"]]
                ),
            )
    return dict(
        mode="preparation",
        setup_s=setup,
        summaries=summaries,
        optimizer_invocations=0,
        physical_evolution=0,
        missing_costs=(
            "Failure rows retained; successful timing distributions are explicitly conditional."
        ),
    )


def complete(snapshots, out, configurations, repetitions=3, source=None, hardware=None):
    """Genuine joint release cost; never a sum of independent component quantiles.

    Restored fixture/cold construction and evidence are outside the exclusive
    clock. Each invocation restores the SAME retained warm seed. This is a
    context-indexed compute-only sequence, not a physical online campaign.
    """
    records = []
    for s in snapshots:
        for v in configurations:
            context = decode(s["release"])
            authority = AuthoritativeState(context.state, context.prefix.release_time)
            folder = out / (s["id"] + "-" + v)
            folder.mkdir()
            evidence = Evidence(folder, dict(snapshot=s["id"], variant=v, source=source))
            start = perf_counter()
            pipeline = Pipeline(v, s["point"], authority, evidence)
            setup = perf_counter() - start
            for i in range(repetitions):
                buffer, tracker = context.forecast_inputs()
                tracker.previous[:] = s["release"]["tracker_previous"]
                pipeline.controller.solution = tuple(np.asarray(x).copy() for x in s["warm_seed"])
                # B's original first and private second captures are both required.
                w, cpu = perf_counter(), process_time()
                if v == "B":
                    prefix = CommittedControlPrefix(**vars(context.prefix))
                    captured = PredictionRelease.capture(
                        context.plan_id,
                        context.state,
                        context.estimated_delay,
                        prefix,
                        buffer,
                        tracker,
                    )
                    first = dict(wall_s=perf_counter() - w, cpu_s=process_time() - cpu)
                else:
                    captured = context
                    first = dict(wall_s=0.0, cpu_s=0.0)
                pipeline.observe(captured, tracker.previous, first)
                try:
                    packet, _ = pipeline.prepare(
                        i,
                        context.state,
                        context.prefix.release_time,
                        context.estimated_delay,
                        buffer,
                        tracker,
                    )
                    cost = pipeline.preparations[-1]
                    r = dict(
                        success=True,
                        cost=cost,
                        complete_latency_s=cost["solution_ready_controller"]["wall_s"],
                    )
                except (ValueError, RuntimeError, np.linalg.LinAlgError) as error:
                    r = dict(
                        success=False,
                        error=repr(error),
                        cost=(
                            pipeline.preparations[-1]
                            if pipeline.preparations and pipeline.preparations[-1]["plan_id"] == i
                            else None
                        ),
                    )
                r.update(
                    snapshot=s["id"],
                    variant=v,
                    repetition=i,
                    partition="first_invocation" if i == 0 else "same_retained_warm_seed",
                    setup_excluded_s=setup,
                    retained_source_release_id=context.plan_id,
                )
                # Tracker and progress clip are causal-runtime operations measured
                # separately on retained contexts, not added to release latency.
                phase = perf_counter()
                try:
                    tracker.update(context.state, buffer, context.prefix.release_time)
                    r["tracker_wall_s"] = perf_counter() - phase
                except ValueError as error:
                    r["tracker_error"] = repr(error)
                if r["success"] and v in "CEFG":
                    phase = perf_counter()
                    try:
                        original = packet.original()
                        _, mapping = align_progress(
                            original, s["clip_actual_state"], s["clip_time"]
                        )
                        r["retained_clip"] = dict(wall_s=perf_counter() - phase, mapping=mapping)
                    except ValueError as error:
                        r["retained_clip"] = dict(error=repr(error))
                records.append(r)
                evidence.append("complete_invocation", r)
            evidence.finish(
                "benchmark_returned",
                reconciled=False,
                scope="No plant/history exists to reconcile; compute-only calls",
            )
    write(out / "complete_samples.json", records)
    traces = []
    for v in configurations:
        rows = [r for r in records if r["variant"] == v]
        traces.append(
            dict(
                schema="apex.a1-ext.complete-timing/1",
                configuration=v,
                source_revision=source,
                hardware_identity=hardware,
                records=rows,
                complete_preparation_including_gains=True,
                sampling=(
                    "Ordered retained-context joint measurements; initialization excluded, "
                    "first and same-seed partitions identified."
                ),
                replay_eligible=False,
                replay_requirement=(
                    "A separately authorized replay must bind exact source/hardware/"
                    "context order and partition; reject failed/missing samples; no cycling, "
                    "extrapolation or summed quantiles."
                ),
            )
        )
    write(out / "complete_latency_traces.json", traces)
    return dict(
        mode="complete",
        attempts=len(records),
        failures=sum(not r["success"] for r in records),
        physical_evolution=0,
        latency_source="One real per-call exclusive preparation+solver+admission+gain span",
        replay="Prepared retained-context sequences require an explicit future replay policy.",
    )


__all__ = ["preparation", "solve", "complete"]
