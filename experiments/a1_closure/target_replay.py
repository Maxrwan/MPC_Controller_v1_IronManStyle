"""Wall-clock target replay. Retained observations drive the tracker, never a local plant."""

import json
import multiprocessing as mp
import os
import traceback
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from time import monotonic, perf_counter, process_time, sleep

import numpy as np
import psutil
from task007d.forensics import packet_from_record

from apex.control.trajectory.packet import TrajectoryBuffer
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.prediction import RollingDelay, UrgentReplan
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.coordinates.angles import wrap_angle
from apex.physics_v2.plant import DynamicBicycleV2
from experiments.a1_ct.contract import CONTINUITY_LIMITS
from experiments.a1_ext.authority import write
from experiments.a1_pi.benchmark import distribution
from experiments.a1_pi.support import environment

from .persistent import check
from .qualification import configured_controller
from .stitch import DenseGains, Timeline, dense, dense_step

PERIOD = 0.010
APPLICATION = 0.005
STITCH = 0.200
PLAN_PERIOD = 0.200


class FixedNominal:
    def predict(self, state, time, duration, buffer, tracker):
        return self.anchor


def tracker_for(c):
    physical = getattr(c.problem, "base", c.problem)
    lo = physical.lbx[physical.nx : physical.nx + 2]
    hi = physical.ubx[physical.nx : physical.nx + 2]
    return TrajectoryTracker(c.parameters, lo, hi)


def protect(plant, track, x, u):
    result = plant.diagnostics(x, u)
    side = track.sample(x[4])
    check(
        -side.right_width < x[5] < side.left_width
        and max(result.front_combined_utilization, result.rear_combined_utilization) <= 1 + 1e-9,
        "AC-PI-PHYS-01",
        "retained observation and candidate domain",
        "strict track envelope and valid combined tire demand",
        {
            "progress_m": x[4],
            "lateral_m": x[5],
            "utilization": [
                result.front_combined_utilization,
                result.rear_combined_utilization,
            ],
        },
        "continue experimental reference",
    )
    return result


def planner_service(send, recv, method, artifact, seal):
    from threadpoolctl import threadpool_limits

    from apex.control.mpc import controller as controller_module

    from .persistent import load

    original_admission = controller_module.admit_optimizer_output
    admission_wall_s = 0.0

    def measure_admission(*args, **kwargs):
        nonlocal admission_wall_s
        began = perf_counter()
        try:
            return original_admission(*args, **kwargs)
        finally:
            admission_wall_s += perf_counter() - began

    nominal = method != "A-JIT"
    preview = method == "ASAP Preview"
    timed = method == "ASAP-R-JIT"
    try:
        controller_module.admit_optimizer_output = measure_admission
        with threadpool_limits(limits=1):
            c, track, _ = configured_controller("reserve" if method == "ASAP-R-JIT" else "shared")
            c.solver = load(c.problem, artifact, seal)
            loaded = environment()
            planner = TrajectoryPlanner(c, track)
            local_tracker = tracker_for(c)
            if nominal:
                problem = c.problem
                planner.predictor = FixedNominal()
                planner.gain_builder = DenseGains(
                    planner.gain_builder,
                    dense_step(problem.model, track),
                    problem.config.dt / problem.config.substeps,
                    problem.parameters.maximum_speed,
                )
            send.send(
                {
                    "ready": True,
                    "load_s": c.solver.construction_seconds,
                    "pid": os.getpid(),
                    "hardware": loaded,
                }
            )
            if timed:
                from .prepi_parity import first_bound, reserve_row

                steering_row = reserve_row(problem)
            while True:
                req = recv.recv()
                if req is None:
                    break
                if "seed" in req:
                    c.reset()
                    c.solution = tuple(np.asarray(x).copy() for x in req["seed"])
                    send.send("seeded")
                    continue
                wall = monotonic()
                buf = TrajectoryBuffer()
                if req.get("active") is not None:
                    buf.active = packet_from_record(req["active"])
                local_tracker.previous[:] = req["applied"]
                if nominal and not req["startup"]:
                    planner.predictor.anchor = (
                        np.asarray(req["anchor"][0]),
                        np.asarray(req["anchor"][1]),
                    )
                admission_wall_s = 0.0
                bounds = nullcontext()
                if timed and not req["startup"]:
                    bounds = first_bound(problem, steering_row, req["first_steering_bound_rad"])
                if preview:
                    from .pi_profile import steering_bounds

                    bounds = steering_bounds(problem, req.get("first_steering_bound_rad"))
                cpu_start = process_time()
                with bounds:
                    packet, event = planner.prepare(
                        req["id"],
                        np.asarray(req["state"]),
                        req["time_s"],
                        req["lead_s"],
                        buf,
                        local_tracker,
                        startup=req["startup"],
                    )
                if (timed or preview) and not req["startup"] and packet is not None:
                    step_rad = abs(packet.controls[0, 0] - req["anchor"][1][0])
                    limit = req["first_steering_bound_rad"]
                    check(
                        step_rad <= limit + 1e-6,
                        "AC-PREPI-BOUND-01",
                        "native admitted first steering step",
                        limit,
                        step_rad,
                        "emit gain-ready packet",
                    )
                    event.update(
                        first_steering_bound_rad=limit, first_steering_increment_rad=step_rad
                    )

                elapsed = monotonic() - wall
                event["worker_cpu_s"] = process_time() - cpu_start
                event["optimizer_admission_wall_s"] = admission_wall_s
                send.send(
                    {
                        "event": event,
                        "original": None if packet is None else packet.as_dict(),
                        "receipt_clock": monotonic(),
                        "worker_duration_s": elapsed,
                        "memory_bytes": psutil.Process().memory_info().rss,
                    }
                )
    except Exception as error:
        send.send(
            {
                "error": getattr(error, "record", repr(error)),
                "traceback": traceback.format_exc(),
            }
        )
        raise
    finally:
        controller_module.admit_optimizer_output = original_admission
        send.close()
        recv.close()


def replay(
    case, fixture, artifact, seal, folder, span, memory_floor, departmental_processes, settings=None
):
    """Measure continuous one-in-flight planning and 100 Hz tracking with real wall time."""
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        return _replay(
            case,
            fixture,
            artifact,
            seal,
            folder,
            span,
            memory_floor,
            departmental_processes,
            settings,
        )


def _replay(
    case, fixture, artifact, seal, folder, span, memory_floor, departmental_processes, settings=None
):
    c, track, _ = configured_controller("reserve" if case == "ASAP-R-JIT" else "shared")
    tracker = tracker_for(c)
    dt = c.config.dt / c.config.substeps
    plant = DynamicBicycleV2(c.parameters, track, tire_physics=c.problem.model.tire_physics)
    before = environment()
    nominal = case != "A-JIT"
    live = None
    if case == "ASAP-R-JIT":
        from .prepi_timing import LiveStitch

        live = LiveStitch(c.config.dt, c.config.steering_rate * c.problem.reserve.steering_rate)
    preview = case == "ASAP Preview"
    if preview:
        from .pi_profile import LivePreview
        from .tracking_recovery import preview_limit

        live = LivePreview(settings)
    step = dense_step(c.problem.model, track) if nominal else None
    positions = np.asarray(fixture["states"])
    stamps = np.asarray(fixture["times_s"])
    check(
        len(stamps) == len(positions)
        and len(stamps) > 0
        and stamps[-1] >= span - PERIOD - 1e-8
        and not np.any(np.diff(stamps) < 0),
        "AC-PI-TRACE-01",
        "causal retained observations",
        "span covered by ordered state records",
        {"span_s": span, "last_s": float(stamps[-1])},
        "start replay",
    )
    mpctx = mp.get_context("spawn")
    replies, send = mpctx.Pipe(duplex=False)
    recv, requests = mpctx.Pipe(duplex=False)
    worker = mpctx.Process(target=planner_service, args=(send, recv, case, artifact, seal))
    worker.start()
    send.close()
    recv.close()
    records, commands, handoffs, missing_tracker, missed_release = [], [], [], [], []
    resources = []
    persisted_plans = 0
    tracker_times = []
    prefix_overhead = []
    buf = TrajectoryBuffer()
    timeline = None
    queue = []
    job = None
    pending = None
    cpu_start = None
    start = None
    stop_reason = "unavailable"
    deadline_misses = 0
    command = np.zeros(2)
    tick, index, plan = 0, 1, 0
    estimate, urgent = (
        RollingDelay(initial=settings["initial"] if settings else 0.017),
        UrgentReplan(True),
    )
    try:
        check(
            replies.poll(60),
            "AC-PI-LOAD-01",
            "planner worker",
            "compiled backend ready in 60 s",
            "no reply",
            "start target replay",
        )
        boot = replies.recv()
        write(folder / "planner_load.json", boot)
        check(
            boot.get("ready"),
            "AC-PI-LOAD-02",
            "planner worker",
            "qualified link load",
            boot,
            "start replay",
        )
        requests.send(
            {
                "id": 0,
                "state": positions[0, :],
                "time_s": 0.0,
                "lead_s": 0.0,
                "startup": True,
                "applied": command,
            }
        )
        check(
            replies.poll(20),
            "AC-PI-STARTUP-01",
            "gated initial solve",
            "original startup packet in 20 s",
            "no reply",
            "start clock",
        )
        first = replies.recv()
        accepted_packet(first)
        packet = packet_from_record(first["original"])
        if nominal:
            packet = dense(packet, step, dt, c.parameters.maximum_speed)
            timeline = Timeline((packet,))
        protect(plant, track, packet.states[0], packet.controls[0])
        ok, why = buf.insert(packet, 0.0)
        check(
            ok,
            "AC-PI-STARTUP-02",
            "trajectory buffer",
            "accepted startup packet",
            why,
            "start clock",
        )
        command = packet.controls[0].copy()
        tracker.previous = command.copy()
        records.append({"plan_id": 0, "startup": True, "outcome": first})
        cpu_start = process_time()
        start = monotonic()
        last_application = 0.0
        next_resource = 0.0
        apply_due = False
        while (now := monotonic() - start) < span:
            state = positions[max(0, int(np.searchsorted(stamps, now, side="right") - 1))]
            if pending is not None and now >= pending["due_s"]:
                applied = pending["requested"].copy()
                step_bound = tracker.config.steering_rate * (now - last_application)
                applied[0] = np.clip(applied[0], command[0] - step_bound, command[0] + step_bound)
                if live is not None or settings:
                    protect(plant, track, state, applied)
                command = applied
                applied_at = monotonic() - start
                commands.append(
                    dict(
                        **pending,
                        application_s=applied_at,
                        applied=command.tolist(),
                        latency_s=applied_at - pending["sample_s"],
                        lateness_s=applied_at - pending["due_s"],
                    )
                )
                last_application, pending = applied_at, None
            if job is not None and replies.poll(0):
                outcome = replies.recv()
                visible = monotonic() - start
                records.append(
                    {
                        "plan_id": job["id"],
                        "release_s": job["time_s"],
                        "visible_s": visible,
                        "lead_s": job["lead_s"],
                        "estimated_preparation_s": job.get("estimated_preparation_s"),
                        "prior_knot_s": job.get("prior_knot_s"),
                        "prior_knot_packet_id": job.get("prior_knot_packet_id"),
                        "first_steering_bound_rad": job.get("first_steering_bound_rad"),
                        "active_at_release": job["active_id"],
                        "outcome": outcome,
                    }
                )
                accepted_packet(outcome)
                packet = replace(
                    packet_from_record(outcome["original"]),
                    actual_completion_time=visible,
                )
                if nominal:
                    before_stitch = monotonic()
                    packet = dense(packet, step, dt, c.parameters.maximum_speed)
                    if live is not None:
                        timeline, committed = live.commit(
                            timeline, packet, job, clock=lambda: monotonic() - start
                        )
                        records[-1].update(
                            committed_s=committed,
                            release_to_commit_s=committed - job["time_s"],
                            deadline_slack_s=job["stitch_s"] - committed,
                        )
                    else:
                        timeline = timeline.commit(
                            packet, visible, job["anchor"][0], job["time_s"] + job["lead_s"]
                        )
                    records[-1]["stitch_commit_wall_s"] = monotonic() - before_stitch
                else:
                    estimate.observe(visible - job["time_s"])
                if nominal:
                    queue.append(packet)
                else:
                    queue[:] = [packet]
                    committed = monotonic() - start
                    records[-1].update(
                        committed_s=committed,
                        release_to_commit_s=committed - job["time_s"],
                        deadline_slack_s=packet.timestamps[0] - committed,
                    )
                job = None
                # Receipt, unpacking and commit consumed wall time. Service events
                # again before any activation, including commands that came due.
                continue
            if live is not None and job is not None:
                live.check_deadline(job, monotonic() - start)
            if nominal and live is None and job is not None and now > job["time_s"] + job["lead_s"]:
                check(
                    False,
                    "AC-PI-ASAP-DEADLINE-01",
                    "continuous planner authority",
                    {"deadline_s": job["time_s"] + job["lead_s"], "plan_id": job["id"]},
                    {"elapsed_s": now, "active_plan_id": buf.active_plan_id},
                    "commit candidate; preserve existing authority within reserve",
                )
            now = monotonic() - start
            state = positions[max(0, int(np.searchsorted(stamps, now, side="right") - 1))]
            if pending is not None and pending["due_s"] <= now:
                continue
            if queue and queue[0].timestamps[0] <= now + 1e-10:
                packet = queue.pop(0)
                # Wall activation happens at the next event-servicing instant.
                # Dense nominal packets keep their original timestamps.
                if now < packet.actual_completion_time:
                    raise ValueError("activation before visibility")
                ref, u, _ = packet.sample(now)
                error = state - ref
                error[3] = wrap_angle(error[3])
                check(
                    np.all(np.abs(error) <= CONTINUITY_LIMITS),
                    "AC-PI-HANDOFF-01",
                    "continuity gate",
                    CONTINUITY_LIMITS,
                    error.tolist(),
                    "activate candidate",
                )
                protect(plant, track, ref, u)
                remaining = packet.horizon_end_time - now
                if nominal:
                    check(
                        packet.valid
                        and packet.plan_id > buf.active_plan_id
                        and remaining >= buf.minimum_handoff_reserve,
                        "AC-PI-AUTH-01",
                        "nominal authority",
                        "fresh candidate and valid reserve",
                        {"plan_id": packet.plan_id, "reserve_s": remaining},
                        "activate candidate",
                    )
                    buf.active = packet
                    timeline = timeline.prune(packet.plan_id)
                else:
                    ok, why = buf.insert(packet, now)
                    check(
                        ok,
                        "AC-PI-AUTH-02",
                        "original A buffer",
                        "accepted packet",
                        why,
                        "activate candidate",
                    )
                handoffs.append(
                    {
                        "time_s": now,
                        "plan_id": packet.plan_id,
                        "reserve_s": remaining,
                        "nominal_start_s": float(packet.timestamps[0]),
                        "finished_s": monotonic() - start,
                        "visible_s": packet.actual_completion_time,
                        "pending_due_s": None if pending is None else pending["due_s"],
                        "activation_offset_s": now - packet.timestamps[0],
                    }
                )
                continue
            if live is not None or settings:
                check(
                    buf.reserve(now) > 1e-10,
                    "AC-ASAP-EXPIRED-01",
                    "active reference",
                    "strictly positive remaining horizon",
                    {"time_s": now, "reserve_s": buf.reserve(now)},
                    "sample active trajectory",
                )
            if not apply_due and now >= tick * PERIOD:
                passed = int(now / PERIOD)
                if passed > tick:
                    missing_tracker.append([tick, passed, now])
                tick = passed + 1
                if pending is None:
                    tracker.previous = command.copy()
                    diagnostics = monotonic()
                    protect(plant, track, state, command)
                    began = monotonic()
                    proposed, information = tracker.update(state, buf, now)
                    ordinary = proposed[0]
                    before_projection = monotonic()
                    if preview:
                        proposed[0] = preview_limit(
                            timeline,
                            now,
                            command[0],
                            information["desired"][0],
                            tracker,
                            APPLICATION,
                            0.2,
                        )
                        tracker.previous = proposed.copy()
                    ready = monotonic()
                    tracker_wall = ready - began
                    protect(plant, track, state, proposed)
                    checked = monotonic()

                    tracker_times.append(tracker_wall)
                    pending = {
                        "sample_s": now,
                        "scheduled_s": passed * PERIOD,
                        "ordinary": ordinary,
                        "ready_s": ready - start,
                        "checked_s": checked - start,
                        "feedback_s": before_projection - began,
                        "projection_s": ready - before_projection if preview else 0.0,
                        "diagnostics_s": began - diagnostics + checked - ready,
                        "due_s": now + APPLICATION,
                        "plan_id": buf.active_plan_id,
                        "requested": proposed,
                        "tracker_wall_s": tracker_wall,
                        "reserve_s": buf.reserve(now),
                    }
                    if not nominal:
                        urgent.observe(information["error"])
                else:
                    missing_tracker.append([passed, passed + 1, now])
            # When a tracker spans a deadline, service its latch before planning.
            # Do not starve releases if the tracker consistently runs over budget.
            if pending and monotonic() - start >= pending["due_s"]:
                apply_due = True
                continue
            apply_due = False
            regular = now >= index * PLAN_PERIOD
            if not nominal and regular:
                due = int(now / PLAN_PERIOD)
                for missed in range(index, due):
                    missed_release.append(
                        dict(time_s=now, scheduled_index=missed, occupied=job is not None)
                    )
                if job is not None:
                    missed_release.append({"time_s": now, "scheduled_index": due, "occupied": True})
                index = due + 1
            if job is None and (nominal or regular or urgent.pending):
                plan += 1
                now = monotonic() - start
                previous = positions[max(0, int(np.searchsorted(stamps, now, side="right") - 1))]
                before_anchor = monotonic()
                if live is not None:
                    proposed = live.propose(now, timeline)
                else:
                    lead = STITCH if nominal else estimate.estimate()
                    proposed = {
                        "estimated_preparation_s": lead,
                        "lead_s": lead,
                        "anchor": timeline.anchor(now + lead) if nominal else None,
                    }
                prefix_overhead.append(monotonic() - before_anchor)
                job = {
                    "id": plan,
                    "time_s": now,
                    **proposed,
                    "state": previous,
                    "applied": command,
                    "startup": False,
                    "active_id": buf.active_plan_id,
                    "active": None if nominal else buf.active.as_dict(),
                }
                requests.send(job)
                urgent.consume()
            if settings is None and now >= next_resource:
                process = psutil.Process()
                planner_process = psutil.Process(worker.pid)
                memory = psutil.virtual_memory().available
                check(
                    memory >= memory_floor,
                    "AC-PI-REPLAY-MEMORY-01",
                    "target observation",
                    memory_floor,
                    memory,
                    "continue bounded measured replay",
                )
                for approved in departmental_processes:
                    workload = psutil.Process(approved["pid"])
                    check(
                        workload.name() == approved["name"]
                        and workload.is_running()
                        and workload.create_time()
                        == approved.get("started_at", workload.create_time()),
                        "AC-PI-REPLAY-WORKLOAD-01",
                        "departmental workload",
                        approved,
                        {"pid": workload.pid, "name": workload.name()},
                        "continue measured replay with the approved workload",
                    )
                sensor = {}
                for zone in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
                    try:
                        sensor[str(zone)] = zone.read_text().strip()
                    except OSError:
                        sensor[str(zone)] = None
                resources.append(
                    {
                        "elapsed_s": now,
                        "tracker_rss_bytes": process.memory_info().rss,
                        "tracker_cpu_s": sum(process.cpu_times()[:2]),
                        "tracker_cpu": process.cpu_num(),
                        "planner_cpu": planner_process.cpu_num(),
                        "planner_cpu_s": sum(planner_process.cpu_times()[:2]),
                        "planner_rss_bytes": planner_process.memory_info().rss,
                        "planner_native_threads": planner_process.num_threads(),
                        "available_memory_bytes": memory,
                        "temperature_millidegree_c": sensor,
                    }
                )
                # Retain confirmed timing even if the outer hardware guard stops
                # this worker before its final replay.json can be written.
                with (folder / "timing_checkpoint.jsonl").open("a") as stream:
                    compact = [
                        {
                            k: r[k]
                            for k in (
                                "plan_id",
                                "release_s",
                                "visible_s",
                                "committed_s",
                                "release_to_commit_s",
                                "deadline_slack_s",
                            )
                            if k in r
                        }
                        for r in records[persisted_plans:]
                    ]
                    stream.write(
                        json.dumps(
                            {
                                "resources": resources[-1],
                                "plans": compact,
                                "active_id": buf.active_plan_id,
                                "reserve_s": buf.reserve(now),
                                "progress_m": float(state[4]),
                            }
                        )
                        + "\n"
                    )
                    stream.flush()
                persisted_plans = len(records)
                next_resource = now + 2.0
            sleep(0.0005)
        stop_reason = "window_completed"
    except Exception as error:  # noqa: BLE001 - retain the original worker fault
        failure = getattr(error, "record", {})
        deadline_misses = int(
            isinstance(failure, dict)
            and failure.get("id") in ("AC-PREPI-ASAP-DEADLINE-01", "AC-ASAP-LATE-01")
        )
        write(
            folder / "failure.json",
            {
                "error": getattr(error, "record", repr(error)),
                "traceback": traceback.format_exc(),
                "active_plan_id": buf.active_plan_id,
            },
        )
        stop_reason = "authority_or_runtime_stop"
    finally:
        elapsed = 0.0 if start is None else monotonic() - start
        coordinator_cpu = process_time() - cpu_start if cpu_start is not None else None
        if worker.is_alive():
            if job is None:
                try:
                    requests.send(None)
                    worker.join(timeout=2)
                except (BrokenPipeError, EOFError):
                    pass
            if worker.is_alive():
                worker.terminate()
                worker.join(timeout=2)
        if worker.is_alive():
            worker.kill()
            worker.join()
        requests.close()
        replies.close()
        recurring = [row for row in records if not row.get("startup")]
        valid = [row for row in recurring if row["outcome"].get("event")]
        plan_costs = {
            key: distribution(
                [
                    row["outcome"]["event"][key]
                    for row in valid
                    if row["outcome"]["event"].get(key) is not None
                ]
            )
            for key in (
                "solve_time",
                "gain_time",
                "prediction_time",
                "planner_total_time",
                "solver_adapter_time",
                "postprocessing_time",
                "optimizer_admission_wall_s",
            )
        }
        actual_inequality = []
        for row in valid:
            timings = (
                row["outcome"]["event"]
                .get("original_solver_statistics", {})
                .get("ipopt_statistics", {})
            )
            if "t_wall_nlp_g" in timings:
                actual_inequality.append(timings["t_wall_nlp_g"])
        summary = {
            "coordinator_cpu_per_s_including_checks": coordinator_cpu / elapsed
            if elapsed
            else None,
            "commit_to_activation_s": distribution(
                [
                    h["time_s"] - r["committed_s"]
                    for h in handoffs
                    for r in recurring
                    if h["plan_id"] == r["plan_id"]
                ]
            ),
            "ipc_and_service_lag_s": distribution(
                [
                    max(0.0, r["visible_s"] - r["release_s"] - r["outcome"]["worker_duration_s"])
                    for r in valid
                ]
            ),
            "pending_command": pending,
            "planner_cpu_s_per_s": sum(r["outcome"]["event"]["worker_cpu_s"] for r in valid)
            / elapsed
            if elapsed
            else None,
            "computation_over_5ms": sum(t > 0.005 for t in tracker_times),
            "ready_after_due": sum(r["ready_s"] > r["due_s"] for r in commands),
            "application_latency": distribution([r["latency_s"] for r in commands], APPLICATION),
            "application_lateness": distribution([max(0.0, r["lateness_s"]) for r in commands]),
            "feedback": distribution([r["feedback_s"] for r in commands]),
            "projection": distribution([r["projection_s"] for r in commands]),
            "diagnostics": distribution([r["diagnostics_s"] for r in commands]),
            "cold_load_s": boot.get("load_s") if "boot" in locals() else None,
            "first_backend_s": records[0]["outcome"]["event"]["solve_time"] if records else None,
            "recurring_program_costs": plan_costs,
            "complete_release_to_visibility": distribution(
                [r["visible_s"] - r["release_s"] for r in recurring]
            ),
            "complete_release_to_commit": distribution(
                [r["release_to_commit_s"] for r in recurring if "release_to_commit_s" in r]
            ),
            "stitch_deadline_misses": deadline_misses if nominal else None,
            "missed_periodic_release_slots": len(missed_release) if not nominal else None,
            "minimum_deadline_slack_s": min(
                (r["deadline_slack_s"] for r in recurring if "deadline_slack_s" in r), default=None
            ),
            "renewal_intervals_s": distribution(np.diff([r["release_s"] for r in recurring])),
            "handoff_intervals_s": distribution(np.diff([r["time_s"] for r in handoffs])),
            "nominal_reference_lookup": distribution(prefix_overhead) if nominal else None,
            "stitching_overhead": distribution(
                [r["stitch_commit_wall_s"] for r in recurring if "stitch_commit_wall_s" in r]
            ),
            "ipo_pt_constraint_callback": distribution(actual_inequality),
            "actual_tracker": distribution(tracker_times, PERIOD),
            "tracker_skip_records": len(missing_tracker),
            "complete_optimizations_per_s": len(recurring) / elapsed if elapsed > 0 else None,
            "actual_activations_per_s": len(handoffs) / elapsed if elapsed > 0 else None,
            "minimum_reference_reserve_s": min((r["reserve_s"] for r in commands), default=None),
        }
        write(
            folder / "replay.json",
            {
                "case": case,
                "stop_reason": stop_reason,
                "span_elapsed_s": elapsed,
                "summary": summary,
                "before": before,
                "after": environment(),
                "plans": records,
                "applied_commands": commands,
                "handoffs": handoffs,
                "missed_tracker": missing_tracker,
                "missed_nominal_release": missed_release,
                "resource_samples": resources,
                "pending_optimizer": None if job is None else job["id"],
                "pending_release": job if live is not None else None,
                "maximum_observed_replay_progress_m": float(state[4])
                if "state" in locals()
                else None,
                "authority": "wall-clock tracker with externally retained state observations",
            },
        )
    return stop_reason


def accepted_packet(outcome):
    event = outcome.get("event", {})
    slack = event.get("max_slack")
    check(
        outcome.get("original") is not None
        and event.get("success")
        and slack is not None
        and np.isfinite(slack)
        and slack <= 1e-6,
        "AC-PI-OPTIMIZER-01",
        "optimizer/admission and gains",
        "valid admitted gain-ready original packet and max slack <= 1e-6 m",
        event if event else outcome,
        "maintain valid authority immediately or stop",
    )
