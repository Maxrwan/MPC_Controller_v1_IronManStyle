"""Deterministic asynchronous chronology: codriver events continue during planner work."""

from copy import deepcopy
from dataclasses import dataclass, replace
from inspect import signature
from time import perf_counter, process_time

import numpy as np

from apex.control.baseline import BaselineController
from apex.control.trajectory.packet import TrajectoryBuffer
from apex.control.trajectory.prediction import CommittedControlPrefix, RollingDelay, UrgentReplan
from apex.coordinates.angles import wrap_angle
from apex.models.errors import ModelValidationError
from apex.simulation.diagnostic_timing import ReplayExhausted
from apex.simulation.fixed_handoff import FixedHandoffs, on_grid
from apex.simulation.prediction_capture import PredictionRelease
from apex.state import STATE_NAMES
from apex.state import StateIndex as S


class ScientificHandoffStop(ModelValidationError):
    """Opt-in experimental stop; operational packet recovery remains the default."""


@dataclass(frozen=True)
class AsyncConfig:
    planner_dt: float = 0.1
    tracker_dt: float = 0.01
    plant_dt: float = 0.005
    duration: float = 80.0
    laps: int = 2
    latency_mode: str = "measured"
    injected_delay: float = 0.0
    spike_plan_id: int = -1
    spike_delay: float = 0.15
    failed_plan_ids: tuple = ()
    disturbance_time: float | None = None
    disturbance_ey: float = 0.08
    disturbance_heading: float = -0.04
    urgent: bool = True
    codriver_delay: float | None = 0.0
    committed_prefix_prediction: bool = False
    fixed_handoff_offset: float | None = None

    def __post_init__(self):
        if self.fixed_handoff_offset is not None:
            offset = self.fixed_handoff_offset
            if (
                isinstance(offset, (bool, np.bool_))
                or not isinstance(offset, (int, float))
                or not np.isfinite(offset)
                or not 0.01 <= offset <= 0.1
                or not on_grid(offset)
                or abs(self.tracker_dt - 0.01) > 1e-12
                or not on_grid(self.planner_dt)
                or self.planner_dt < 0.01
                or self.committed_prefix_prediction
            ):
                raise ValueError("Fixed handoff requires A, a 10 ms grid and offset in (0, 100] ms")
        if type(self.committed_prefix_prediction) is not bool:
            raise ValueError("committed_prefix_prediction must be a boolean")
        if not isinstance(self.laps, int) or self.laps < 1:
            raise ValueError("Positive integer lap count required")
        if self.codriver_delay is not None and (
            not np.isfinite(self.codriver_delay) or self.codriver_delay < 0
        ):
            raise ValueError("Invalid codriver latency")
        if self.latency_mode not in ("measured", "injected", "zero"):
            raise ValueError("Unknown planner latency mode")
        if (
            not np.isfinite(
                [
                    self.planner_dt,
                    self.tracker_dt,
                    self.plant_dt,
                    self.duration,
                    self.injected_delay,
                    self.spike_delay,
                ]
            ).all()
            or min(self.planner_dt, self.tracker_dt, self.plant_dt, self.duration) <= 0
            or min(self.injected_delay, self.spike_delay) < 0
            or self.plant_dt > 0.005
        ):
            raise ValueError("Invalid asynchronous timing")

    def delay(self, plan_id, measured):
        if plan_id == self.spike_plan_id:
            return self.spike_delay
        return (
            measured
            if self.latency_mode == "measured"
            else (self.injected_delay if self.latency_mode == "injected" else 0.0)
        )


class AsyncRunner:
    """One pending solve; fixed mode retains each completed commitment until its deadline."""

    def __init__(
        self,
        plant,
        planner,
        tracker,
        track,
        config=AsyncConfig(),
        estimator=None,
        *,
        timing=None,
        release_observer=None,
        strict_model_handoffs=False,
        execution_observer=None,
        stop_after_laps=True,
    ):
        self.plant, self.planner, self.tracker, self.track = plant, planner, tracker, track
        self.config = config
        self.timing = timing
        self.release_observer = release_observer
        self.strict_model_handoffs = strict_model_handoffs
        self.execution_observer = execution_observer
        self.stop_after_laps = stop_after_laps
        if config.committed_prefix_prediction:
            try:
                signature(planner.prepare).bind(
                    0, None, 0.0, 0.0, None, None, committed_prefix=None
                )
            except (TypeError, ValueError) as error:
                raise TypeError(
                    "Architecture B requires planner.prepare(..., committed_prefix=...)"
                ) from error
        if not np.isclose(config.tracker_dt, tracker.config.dt, atol=1e-12, rtol=0):
            raise ValueError("Scheduler and tracker periods must match")
        self.estimator = estimator or RollingDelay()
        self.buffer = TrajectoryBuffer()
        self.urgent = UrgentReplan(config.urgent)
        self.fallback = BaselineController(
            replace(plant.parameters, maximum_steering_rate=tracker.config.steering_rate),
            track,
            dt=config.tracker_dt,
        )

    def run(self, initial):
        c, tracker, buffer = self.config, self.tracker, self.buffer
        x, t, command = np.array(initial, copy=True), 0.0, np.zeros(2)
        states, controls, events, packets, triggers, fallbacks = [], [], [], [], [], []
        handoffs, releases, misses, reserves = [], [], [], []
        mode, stop, failure = "trajectory", "duration", None
        plan_id, pending, waiting = 0, None, None
        planner_index, tracker_index = 1, 0
        disturbed = False
        actuator_pending, last_application = None, 0.0
        codriver_misses = []
        fixed = None if c.fixed_handoff_offset is None else FixedHandoffs(c.fixed_handoff_offset)
        lap_times, last_lap_time = [], 0.0
        startup_accepted = False
        next_lap = (int(x[S.S_ABS] / self.track.length) + 1) * self.track.length
        collections = dict(
            states=states,
            controls=controls,
            plans=events,
            packets=packets,
            triggers=triggers,
            fallbacks=fallbacks,
            handoffs=handoffs,
            releases=releases,
            misses=misses,
            reserves=reserves,
            codriver_misses=codriver_misses,
        )
        persisted = dict.fromkeys(collections, 0)
        last_checkpoint = -np.inf

        def notify(kind, value):
            if self.execution_observer is not None:
                self.execution_observer(kind, deepcopy(value))

        def checkpoint(force=False):
            nonlocal last_checkpoint
            if self.execution_observer is None or (
                not force and t - last_checkpoint < 0.25 - 1e-10
            ):
                return
            notify(
                "checkpoint",
                dict(
                    physical_time=t,
                    physical_state=x.tolist(),
                    applied_control=command.tolist(),
                    active_plan_id=buffer.active_plan_id,
                    lap_times=lap_times.copy(),
                    pending_preparation=(
                        None
                        if pending is None
                        else dict(completion_time=pending[0], event=pending[2])
                    ),
                    pending_actuator=(
                        None
                        if actuator_pending is None
                        else dict(
                            application_time=actuator_pending[0],
                            requested_control=actuator_pending[1],
                            request=actuator_pending[2],
                        )
                    ),
                    records={name: rows[persisted[name] :] for name, rows in collections.items()},
                    fixed_handoff_cycles=None if fixed is None else fixed.cycles,
                ),
            )
            persisted.update({name: len(rows) for name, rows in collections.items()})
            last_checkpoint = t

        def finish():
            checkpoint(force=True)
            notify(
                "termination",
                dict(
                    stop_reason=stop,
                    failure=failure,
                    physical_time=t,
                    pending_at_end=pending is not None,
                ),
            )
            return dict(
                **collections,
                **(
                    {}
                    if fixed is None
                    else dict(fixed_handoffs=fixed.cycles, urgent_demands=fixed.demands)
                ),
                failure=failure,
                stop_reason=stop,
                lap_times=lap_times,
                end_time=t,
                pending_at_end=pending is not None,
                initial_state=np.asarray(initial).tolist(),
                terminal_state=dict(time=t, state=x.tolist()),
                startup_packet_accepted=startup_accepted,
                pending_actuator_at_end=(
                    None
                    if actuator_pending is None
                    else dict(
                        application_time=actuator_pending[0],
                        requested_control=actuator_pending[1],
                        request=actuator_pending[2],
                    )
                ),
            )

        def rejected_model(packet, ref, nominal, reason):
            return dict(
                time=t,
                plan_id=packet.plan_id,
                accepted=False,
                reason=reason,
                rejection_kind="model_invalid",
                active_plan_id=buffer.active_plan_id,
                physical_state=x.tolist(),
                nominal_state=np.asarray(ref).tolist(),
                nominal_command=np.asarray(nominal).tolist(),
                applied_control=command.tolist(),
                reserve=packet.horizon_end_time - t,
            )

        checkpoint(force=True)  # Even startup exceptions leave a confirmed physical origin.
        startup, startup_event = self.planner.prepare(0, x, 0, 0, buffer, tracker, startup=True)
        startup_event.update(
            completion_time=0.0,
            startup=True,
            prediction_architecture="B" if c.committed_prefix_prediction else "A",
            release_command_pending=False,
            pending_application_time=None,
        )
        if startup is None:
            events.append(startup_event)
            failure, stop = "startup_planning_failed", "startup_failed"
            return finish()
        startup = replace(startup, actual_completion_time=0.0)
        if self.strict_model_handoffs:
            try:
                self.plant.diagnostics(startup.states[0], startup.controls[0])
            except ModelValidationError as error:
                row = rejected_model(startup, startup.states[0], startup.controls[0], str(error))
                handoffs.append(row)
                packets.append(startup.as_dict())
                events.append(startup_event)
                notify("handoff", dict(event=row, candidate=startup.as_dict()))
                failure, stop = str(error), "scientific_model_invalid_handoff"
                return finish()
        accepted, reason = buffer.insert(startup, 0)
        if not accepted:
            raise ValueError(f"Startup packet rejected: {reason}")
        startup_accepted = True
        # Steering/longitudinal command is prepositioned while launch is gated.
        # This takes unmodelled prelaunch time, never a rate jump during vehicle motion.
        command = startup.controls[0].copy()
        tracker.previous = command.copy()
        startup_event["prepositioned_control"] = command.tolist()
        packets.append(startup.as_dict())
        events.append(startup_event)
        checkpoint(force=True)

        def handoff(packet):
            nonlocal waiting
            try:
                ref, nominal, _ = packet.sample(t)
            except ValueError as exception:
                row = dict(time=t, plan_id=packet.plan_id, accepted=False, reason=str(exception))
                handoffs.append(row)
                observe_handoff(packet, "packet_invalid")
                raise
            error = x - ref
            error[S.E_PSI] = wrap_angle(error[S.E_PSI])
            # Explicit synthetic continuity envelope; reject rather than hide mismatch.
            limits = np.array([0.5, 0.5, 1.0, 0.20, 0.75, 0.15])
            model_invalid = False
            rejection_kind = "continuity"
            if np.any(abs(error) > limits):
                ok, why = False, "handoff_mismatch"
            else:
                try:
                    self.plant.diagnostics(ref, nominal)
                    ok, why = buffer.insert(packet, t)
                    rejection_kind = "accepted" if ok else "timing_reserve_or_packet"
                except ModelValidationError as exception:
                    ok, why = False, str(exception)
                    model_invalid, rejection_kind = True, "model_invalid"
            handoffs.append(
                {
                    "time": t,
                    "plan_id": packet.plan_id,
                    "accepted": ok,
                    "reason": why,
                    "reserve": packet.horizon_end_time - t,
                    **{f"error_{k}": float(v) for k, v in zip(STATE_NAMES, error)},
                    "nominal_delta_jump": float(nominal[0] - command[0]),
                    "nominal_acceleration_jump": float(nominal[1] - command[1]),
                }
            )
            observe_handoff(packet, rejection_kind, ref, nominal)
            waiting = None
            if model_invalid and self.strict_model_handoffs:
                checkpoint(force=True)
                raise ScientificHandoffStop(why)
            return ok, why

        def observe_handoff(packet, kind, ref=None, nominal=None):
            if self.strict_model_handoffs or self.execution_observer is not None:
                handoffs[-1].update(
                    rejection_kind=kind,
                    active_plan_id=buffer.active_plan_id,
                    physical_state=x.tolist(),
                    applied_control=command.tolist(),
                    nominal_state=None if ref is None else ref.tolist(),
                    nominal_command=None if nominal is None else nominal.tolist(),
                )
                notify(
                    "handoff",
                    dict(
                        event=handoffs[-1], candidate=None if packet is None else packet.as_dict()
                    ),
                )

        def release(urgent=False):
            nonlocal plan_id, pending
            if pending is not None:
                raise RuntimeError("Overlapping planner solve requested")
            plan_id += 1
            tracker.previous = command.copy()
            rolling_estimate = self.estimator.estimate()
            estimate = rolling_estimate if fixed is None else c.fixed_handoff_offset
            if fixed is not None and not on_grid(t):
                raise ValueError("Fixed release must be on the global codriver grid")
            if c.committed_prefix_prediction or self.release_observer is not None:
                # Capture after this timestamp's application/codriver processing. The
                # requested value is still pending, including new zero-latency work.
                prefix = CommittedControlPrefix(
                    release_time=t,
                    applied_control=command,
                    last_application_time=last_application,
                    pending_control=None if actuator_pending is None else actuator_pending[1],
                    pending_application_time=(
                        None if actuator_pending is None else actuator_pending[0]
                    ),
                )
            if self.release_observer is not None:
                # Diagnostic capture only: detached release-known data, before any
                # preparation or future readiness lookup. No new physical event.
                self.release_observer(
                    PredictionRelease.capture(plan_id, x, estimate, prefix, buffer, tracker)
                )
            if c.committed_prefix_prediction:
                packet, event = self.planner.prepare(
                    plan_id, x, t, estimate, buffer, tracker, committed_prefix=prefix
                )
            else:
                packet, event = self.planner.prepare(plan_id, x, t, estimate, buffer, tracker)
            delay = (
                c.delay(plan_id, event["planner_total_time"])
                if self.timing is None
                else self.timing.planner_delay(plan_id)
            )
            if plan_id in c.failed_plan_ids:
                packet = None
                event.update(success=False, status="Injected_planner_failure")
            completion = t + delay
            event.update(
                completion_time=completion,
                physical_delay=delay,
                startup=False,
                urgent=urgent,
                delay_estimation_error=delay - estimate,
                prediction_architecture="B" if c.committed_prefix_prediction else "A",
                release_command_pending=actuator_pending is not None,
                pending_application_time=None if actuator_pending is None else actuator_pending[0],
            )
            if packet is not None:
                packet = replace(packet, actual_completion_time=completion)
                if fixed is not None:
                    packet = replace(packet, valid_from=t + estimate)
                packets.append(packet.as_dict())
            if fixed is not None:
                fixed.release(plan_id, t, urgent, packet)
                event.update(
                    fixed_handoff_offset=c.fixed_handoff_offset,
                    valid_from=t + estimate,
                    rolling_delay_estimate=rolling_estimate,
                    forecast_duration=estimate,
                )
            event["completed"] = False
            events.append(event)
            pending = (completion, packet, event)
            releases.append({"time": t, "plan_id": plan_id, "urgent": urgent})
            self.urgent.consume()

        try:
            while t < c.duration - 1e-10:
                # Apply completed codriver work before coincident release events.
                if actuator_pending is not None and actuator_pending[0] <= t + 1e-10:
                    _, requested, row = actuator_pending
                    elapsed = max(0.0, t - last_application)
                    applied = requested.copy()
                    applied[0] = np.clip(
                        applied[0],
                        command[0] - tracker.config.steering_rate * elapsed,
                        command[0] + tracker.config.steering_rate * elapsed,
                    )
                    command = applied
                    tracker.previous = command.copy()
                    row.update(application_time=t, delta=float(command[0]), a_cmd=float(command[1]))
                    controls.append(row)
                    last_application, actuator_pending = t, None
                # Completion precedes coincident codriver/release events.
                if pending is not None and pending[0] <= t + 1e-10:
                    _, packet, event = pending
                    pending = None
                    prediction_error = x - np.asarray(event["predicted_state"])
                    prediction_error[S.E_PSI] = wrap_angle(prediction_error[S.E_PSI])
                    event.update(
                        actual_state=x.tolist(),
                        prediction_error=prediction_error.tolist(),
                        active_reserve_at_completion=buffer.reserve(t),
                        new_reserve_at_completion=(
                            packet.horizon_end_time - t if packet is not None else None
                        ),
                    )
                    event["completed"] = True
                    notify("preparation_completion", event)
                    self.estimator.observe(event["physical_delay"])
                    if fixed is not None:
                        fixed.complete(event["plan_id"], t, packet)
                        packet = None  # Fixed commitments resolve only in the deadline phase.
                    if packet is not None and mode != "trajectory":
                        handoffs.append(
                            {
                                "time": t,
                                "plan_id": packet.plan_id,
                                "accepted": False,
                                "reason": "fallback_latched",
                            }
                        )
                        observe_handoff(packet, "timing_or_reserve")
                        packet = None
                    if packet is not None:
                        if packet.horizon_end_time - t < buffer.minimum_handoff_reserve:
                            handoffs.append(
                                {
                                    "time": t,
                                    "plan_id": packet.plan_id,
                                    "accepted": False,
                                    "reason": "insufficient_reserve",
                                }
                            )
                            observe_handoff(packet, "timing_or_reserve")
                        elif t < packet.timestamps[0] - 1e-10:
                            waiting = packet
                        else:
                            handoff(packet)
                if waiting is not None and t >= waiting.timestamps[0] - 1e-10:
                    handoff(waiting)
                if fixed is not None:
                    for cycle in fixed.due(t):
                        packet_id = cycle["plan_id"]
                        if packet_id not in fixed.ready:
                            fixed.resolve(cycle, t, "missed")
                            continue  # The actual pending solve remains busy until completion.
                        packet = fixed.ready.pop(packet_id)
                        if packet is None or mode != "trajectory":
                            why = "preparation_failed" if packet is None else "fallback_latched"
                            handoffs.append(
                                dict(time=t, plan_id=packet_id, accepted=False, reason=why)
                            )
                            observe_handoff(packet, "preparation_or_authority")
                            fixed.resolve(cycle, t, "rejected")
                        else:
                            ok, _ = handoff(packet)
                            fixed.resolve(cycle, t, "accepted" if ok else "rejected")
                            if ok:
                                cycle["reserve_at_acceptance"] = buffer.reserve(t)
                if (
                    c.disturbance_time is not None
                    and not disturbed
                    and t >= c.disturbance_time - 1e-10
                ):
                    before_disturbance = x.copy()
                    x[S.E_Y] += c.disturbance_ey
                    x[S.E_PSI] = wrap_angle(x[S.E_PSI] + c.disturbance_heading)
                    disturbed = True
                    triggers.append({"time": t, "kind": "approved_state_perturbation"})
                    if self.strict_model_handoffs or self.execution_observer is not None:
                        triggers[-1].update(
                            delta_ey=c.disturbance_ey,
                            delta_heading=c.disturbance_heading,
                            before=before_disturbance.tolist(),
                            after=x.tolist(),
                        )
                if buffer.category(t) == "exhausted" and mode == "trajectory":
                    geometry = self.track.sample(x[S.S_ABS] % self.track.length)
                    valid = (
                        1 <= x[S.VX] <= 3
                        and -geometry.right_width <= x[S.E_Y] <= geometry.left_width
                    )
                    fallbacks.append(
                        {"time": t, "reason": "trajectory_exhausted", "valid_domain": valid}
                    )
                    if not valid:
                        stop = "exhausted_outside_baseline_domain"
                        break
                    mode = "baseline_fallback"
                    if fixed is not None:
                        for demand in fixed.demands:
                            if demand["accepted_time"] is None:
                                demand["status"] = "fallback"
                    self.fallback.previous_delta = float(command[0])
                if t >= tracker_index * c.tracker_dt - 1e-10 and actuator_pending is not None:
                    codriver_misses.append({"time": t, "reason": "codriver_busy"})
                    tracker_index += 1
                if t >= tracker_index * c.tracker_dt - 1e-10:
                    tracker.previous = command.copy()
                    start, cpu = perf_counter(), process_time()
                    if mode == "trajectory":
                        proposed, diagnostics = tracker.update(x, buffer, t)
                        if fixed is not None:
                            fixed.sample(buffer.active_plan_id, t)
                        if self.urgent.observe(diagnostics["error"]):
                            if fixed is not None:
                                fixed.trigger(t, pending is not None)
                            triggers.append(
                                {"time": t, "kind": "urgent_replan", "busy": pending is not None}
                            )
                    else:
                        geometry = self.track.sample(x[S.S_ABS] % self.track.length)
                        if not (
                            1 <= x[S.VX] <= 3
                            and -geometry.right_width <= x[S.E_Y] <= geometry.left_width
                        ):
                            stop = "fallback_outside_validity_domain"
                            break
                        requested = self.fallback.compute_control(x, {"dt": c.tracker_dt})
                        proposed = np.clip(requested, tracker.lower, tracker.upper)
                        tracker.previous = proposed.copy()
                        diagnostics = dict(
                            reference=x.copy(),
                            nominal=proposed.copy(),
                            error=np.zeros(6),
                            correction=np.zeros(2),
                            desired=requested,
                            interpolation_time=0.0,
                            feedback_time=perf_counter() - start,
                            cpu_time=process_time() - cpu,
                            total_time=perf_counter() - start,
                        )
                    validation_start = perf_counter()
                    self.plant.diagnostics(x, proposed)
                    diagnostics["command_validation_time"] = perf_counter() - validation_start
                    if mode == "trajectory" and hasattr(tracker, "finalize_update"):
                        finalized = tracker.finalize_update(x, proposed, diagnostics, start)
                        if not np.array_equal(finalized, proposed):
                            self.plant.diagnostics(x, finalized)
                        proposed = finalized
                    diagnostics["kernel_time"] = diagnostics["total_time"]
                    diagnostics["total_time"] = perf_counter() - start
                    diagnostics["cpu_time"] = process_time() - cpu
                    row = {
                        "time": t,
                        "plan_id": buffer.active_plan_id,
                        "mode": mode,
                        "requested_delta": float(proposed[0]),
                        "requested_a_cmd": float(proposed[1]),
                        "reserve": buffer.reserve(t),
                        **{
                            k: diagnostics[k]
                            for k in (
                                "interpolation_time",
                                "feedback_time",
                                "command_validation_time",
                                "kernel_time",
                                "cpu_time",
                                "total_time",
                            )
                        },
                        **{
                            f"error_{k}": float(v)
                            for k, v in zip(STATE_NAMES, diagnostics["error"])
                        },
                        **{
                            f"reference_{k}": float(v)
                            for k, v in zip(STATE_NAMES, diagnostics["reference"])
                        },
                        "nominal_delta": float(diagnostics["nominal"][0]),
                        "nominal_a_cmd": float(diagnostics["nominal"][1]),
                        "delta_correction": float(diagnostics["correction"][0]),
                        "acceleration_correction": float(diagnostics["correction"][1]),
                        "computational_deadline_exceeded": diagnostics["total_time"] > c.tracker_dt,
                    }
                    latency = (
                        diagnostics["total_time"] if c.codriver_delay is None else c.codriver_delay
                    )
                    if self.timing is not None:
                        latency = self.timing.codriver_delay(len(controls))
                    row["physical_latency"] = latency
                    actuator_pending = (t + latency, proposed, row)
                    tracker_index += 1
                nominal_release = t >= planner_index * c.planner_dt - 1e-10
                if nominal_release:
                    if pending is not None:
                        misses.append({"time": t, "reason": "planner_busy"})
                    elif mode == "trajectory":
                        release()
                    planner_index += 1
                elif (
                    self.urgent.pending
                    and pending is None
                    and mode == "trajectory"
                    and (fixed is None or on_grid(t))
                ):
                    release(urgent=True)
                # A zero-duration solve becomes visible at this same physical timestamp.
                if (pending is not None and pending[0] <= t + 1e-10) or (
                    actuator_pending is not None and actuator_pending[0] <= t + 1e-10
                ):
                    continue
                d = self.plant.diagnostics(x, command)
                geometry = self.track.sample(x[S.S_ABS] % self.track.length)
                states.append(
                    {
                        "time": t,
                        **dict(zip(STATE_NAMES, map(float, x))),
                        "delta": float(command[0]),
                        "a_cmd": float(command[1]),
                        "plan_id": buffer.active_plan_id,
                        "mode": mode,
                        "front_utilization": d.front_combined_utilization,
                        "rear_utilization": d.rear_combined_utilization,
                        "boundary_violation": not -geometry.right_width
                        <= x[S.E_Y]
                        <= geometry.left_width,
                    }
                )
                reserves.append(
                    {
                        "time": t,
                        "reserve": buffer.reserve(t),
                        "category": buffer.category(t),
                        "plan_id": buffer.active_plan_id,
                    }
                )
                candidates = [
                    t + c.plant_dt,
                    tracker_index * c.tracker_dt,
                    planner_index * c.planner_dt,
                    c.duration,
                ]
                if pending is not None:
                    candidates.append(pending[0])
                if actuator_pending is not None:
                    candidates.append(actuator_pending[0])
                if waiting is not None:
                    candidates.append(float(waiting.timestamps[0]))
                if fixed is not None:
                    candidates.extend(fixed.next_deadlines())
                if buffer.active is not None and buffer.active.horizon_end_time > t + 1e-10:
                    candidates.append(buffer.active.horizon_end_time)
                if c.disturbance_time is not None and not disturbed:
                    candidates.append(c.disturbance_time)
                next_time = min(v for v in candidates if v > t + 1e-10)
                old_progress = x[S.S_ABS]
                x = self.plant.step(x, command, next_time - t)
                if x[S.S_ABS] >= next_lap:
                    cross = t + (next_time - t) * (next_lap - old_progress) / (
                        x[S.S_ABS] - old_progress
                    )
                    lap_times.append(cross - last_lap_time)
                    last_lap_time = cross
                    next_lap += self.track.length
                    if self.stop_after_laps and len(lap_times) >= c.laps:
                        stop, t = "target_laps", next_time
                        break
                t = next_time
                checkpoint()
        except ScientificHandoffStop as exception:
            failure, stop = str(exception), "scientific_model_invalid_handoff"
        except ReplayExhausted as exception:
            failure, stop = str(exception), "diagnostic_trace_exhausted"
        except (ModelValidationError, ValueError) as exception:
            failure, stop = str(exception), "model_or_control_validity_failure"
        return finish()
