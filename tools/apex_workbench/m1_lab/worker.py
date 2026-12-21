"""Bounded scratch adaptation of the protected M1 acceptance driver."""

import bisect
import fcntl
import importlib.util
import json
import math
import resource
import signal
import sys
from pathlib import Path
from time import monotonic, sleep

sys.path.append(str(Path(__file__).resolve().parent))
from sandbox import ASSETS, MAX_SIM_S, RESULTS, WORKER_WALL_S, verify

if __name__ == "__main__":
    signal.alarm(WORKER_WALL_S)

import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.control.m1.ports import ExactNativeSimulationPort
from apex.control.m1.session import Selection
from apex.control.m1.simulation_wire import SCHEMA, STATES
from apex.coordinates.angles import wrap_angle
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.supervision.native import NativeLatch

from inspection import SolverCapture, TrackerCapture
from treatments import Disturbance, availability, effective_identity, settings, timing_values, vehicle_pair
from weights import baseline, graph, session_for

NS = 10**9
TICK = 10_000_000
HALF = TICK // 2
LIMITS = (31.811606446352375, 0.048165573037023145, 0.1003029532918043, 0.4152726422529295)
CLOCK, FRAME, TRACK, PRODUCER = (
    "nominal-simulation",
    "map",
    "synthetic_grand_prix_v1",
    "ideal-latch",
)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


class Cancelled(Exception):
    pass


class RunGate:
    """Poll at native event boundaries; never advance the logical clock here."""

    def __init__(self, path):
        self.path = path
        self.last_step = None
        self.last_poll = 0.0
        self.mode = "run"

    def __call__(self):
        while True:
            now = monotonic()
            if self.mode == "run" and now - self.last_poll < 0.02:
                return
            action = self.path.read_text().split()
            self.last_poll = now
            self.mode = action[0]
            if self.mode == "cancel":
                raise Cancelled
            if self.mode == "run":
                return
            if self.mode == "step" and action[1] != self.last_step:
                self.last_step = action[1]
                return
            sleep(0.025)


def run(stream, plant_file, stop_ns, gate, clock, configuration):
    t = 0
    def record(event, **data):
        stream.write(json.dumps(dict(event=event, **data), allow_nan=False) + "\n")
        stream.flush()

    source = importlib.util.spec_from_file_location("independent_v2_plant", plant_file)
    module = importlib.util.module_from_spec(source)
    source.loader.exec_module(module)
    root = installed_assets()
    session = session_for(
        root,
        configuration,
        lambda problem: SolverCapture(problem, IpoptSolver(
            problem, {"ipopt.warm_start_init_point": "yes"}
        )),
        frame=FRAME,
        clock=CLOCK,
        latch_producer=PRODUCER,
        history_capacity=128,
        now_ns=0,
    )
    treatment = settings(configuration)
    disturbance = Disturbance(treatment["disturbance"])
    delay = availability(treatment["timing"])
    startup_ms, recurring_ms, timing_source = timing_values(treatment["timing"])
    controller = session.worker._controller
    observer = TrackerCapture(session._tracker)
    session._tracker.command = observer
    mapped_limits = threadpool_limits(limits=1)
    require(all(pool["num_threads"] == 1 for pool in threadpool_info()), "THREAD_POOL")
    _, p, tire = vehicle_pair(treatment["physics"])
    ref = session.reference
    plant = module.DynamicBicycleV2(p, ref.track, tire_physics=tire)
    port = ExactNativeSimulationPort(
        session,
        clock=CLOCK,
        frame=FRAME,
        track_id=TRACK,
        producer=PRODUCER,
        epoch="synthetic",
        endpoint_id="exact-native",
    )
    r = ref.sample(0)
    x = np.array([4.0, 0.0, 4.0 * r["kappa_ref_1pm"], r["e_psi_ref_rad"], 0.0, r["e_y_ref_m"]])
    u = (0.0, 0.0)
    latch_t = 0
    port.observe_external_latch(
        NativeLatch(PRODUCER, "synthetic", 0, 0, 250_000_000, CLOCK, "EXTERNAL", None, *u),
        0,
    )
    record(
        "initial",
        state=x.tolist(),
        native=u,
        startup_ms=startup_ms,
        recurring_ms=recurring_ms,
        timing_source=timing_source,
        effective_vehicles=effective_identity(treatment["physics"]),
        effective_treatments=treatment,
        planning_sha256=profile.REFERENCE_HASH,
        track_sha256=profile.TRACK_HASH,
        pools=threadpool_info(),
        configuration=configuration,
        graph_sha256=graph(controller.problem),
    )
    t = tick = 0
    pending = app = None
    active = None
    releases = activations = applied = canceled = 0
    min_clearance, min_reserve, peak_utilization = math.inf, math.inf, 0.0
    integrated = np.zeros(3)
    durations = []
    while t < stop_ns and x[4] < ref.length:
        clock[0] = t
        gate()
        now = t / NS
        x, kick = disturbance.apply(t, x, observation=False)
        if kick is not None:
            record("plant_state_kick", t=t, **kick)
        r = ref.sample(x[4])
        e = np.array(
            [x[5] - r["e_y_ref_m"], wrap_angle(x[3] - r["e_psi_ref_rad"]), x[0] - r["v_ref_mps"]]
        )
        g = ref.track.sample(x[4])
        clearance = min(g.left_width - x[5], g.right_width + x[5])
        d = plant.diagnostics(x, u)
        utilization = max(d.front_combined_utilization, d.rear_combined_utilization)
        min_clearance = min(min_clearance, clearance)
        peak_utilization = max(peak_utilization, utilization)
        record(
            "state", t=t, x=x.tolist(), u=u, clearance=clearance, utilization=utilization,
            grip=dict(front=d.front_combined_utilization, rear=d.rear_combined_utilization,
                      front_slip_rad=d.alpha_f, rear_slip_rad=d.alpha_r,
                      front_fx_n=d.fx_front, rear_fx_n=d.fx_rear,
                      front_fy_n=d.fyf, rear_fy_n=d.fyr),
        )
        require(clearance > 0 and utilization <= 1 + 1e-9, "PHYSICAL_GATE")

        if app and app[0] == t:
            _, proposal, cut = app
            if t >= proposal.valid_until_ns:
                require(cut, "UNEXPECTED_APPLICATION_EXPIRY")
                record(
                    "stitch_lease_cancellation",
                    t=t,
                    proposal=proposal.stamp_ns,
                    cut=proposal.valid_until_ns,
                )
                canceled += 1
            else:
                output = port.prepare_application(t)
                native = tuple(output["command"][k] for k in ("delta", "a_cmd"))
                require(abs(native[0] - u[0]) <= (t - latch_t) / NS + 1e-10, "SLEW")
                require(
                    all(lo <= v <= hi for v, lo, hi in zip(native, profile.LOWER, profile.UPPER)),
                    "ACTUATOR_BOX",
                )
                # The independent endpoint actually changes the plant's held input.
                u, latch_t = native, t
                receipt = {k: v for k, v in output.items() if k not in ("time", "command")}
                receipt.update(
                    application_time=now,
                    disposition="exact_native_latch",
                    native_latched=dict(zip(("delta", "a_cmd"), u)),
                )
                port.acknowledge(receipt, valid_until_ns=t + 50_000_000)
                record("application", t=t, receipt=receipt)
                applied += 1
            app = None

        sample = t == tick
        if sample:
            observed, perturbation = disturbance.apply(t, x, observation=True)
            if perturbation is not None:
                record("observation_disturbance", t=t, **perturbation)
            require(
                port.observe_feedback(
                    dict(
                        schema=SCHEMA,
                        sample_id=t // TICK,
                        valid_time=now,
                        event_time=now,
                        arrival_time=now,
                        clock_id=CLOCK,
                        frame_id=FRAME,
                        track_id=TRACK,
                        state=dict(zip(STATES, observed.tolist())),
                        health=dict(valid=True, status="healthy"),
                    ),
                    t,
                ),
                "FEEDBACK",
            )
            tick += TICK
        if pending and pending[0] == t:
            result = pending[1]
            pending = None
            record("completion", t=t, plan=result.request.plan_id, reason=result.reason)
            token = session.complete(result, t, lambda: t)
            if session._preparation != "COMMITTED" and token is None:
                record(
                    "authority_stop", t=t, preparation=session._preparation, handoff=session._handoff,
                    remaining_reserve_s=active.horizon_end_time - now if active is not None else None,
                    pending_plan_id=result.request.plan_id,
                )
                raise RuntimeError(f"COMMIT: {session._preparation}")
            record("commitment", t=t, plan=result.request.plan_id)
        else:
            token = session.service(t)
        if session._halted:
            record(
                "authority_stop", t=t, preparation=session._preparation, handoff=session._handoff,
                remaining_reserve_s=active.horizon_end_time - now if active is not None else None,
                pending_plan_id=pending[1].request.plan_id if pending else None,
            )
        require(not session._halted, f"{session._preparation}: {session._handoff}")
        if session._active is not active:
            active = session._active
            activations += 1
            nominal, _, _ = active.sample(now)
            error = x - nominal
            error[3] = wrap_angle(error[3])
            record("activation", t=t, plan=active.plan_id, actual_error=error.tolist())
        if active is not None:
            reserve = active.horizon_end_time - now
            min_reserve = min(min_reserve, reserve)
            require(reserve > 0, "AUTHORITY_EXPIRED")
            if sample:
                pub = session.publication(t)
                require(
                    pub is not None and pub.proposal is not None and pub.health.nominal_ready,
                    f"PROPOSAL_INHIBITED: {pub.health.reasons if pub else None}",
                )
                proposal = pub.proposal
                require(session.take_publication(pub, t) is not None, "STALE_PUBLICATION")
                interval = min(
                    bisect.bisect_right(active.timestamps, now + 1e-10) - 1,
                    len(active.controls) - 1,
                )
                try:
                    tracking = observer.inspect(session, now, u[0], proposal.command)
                except (ValueError, RuntimeError, ArithmeticError, TypeError, KeyError) as error:
                    tracking = {"unavailable": str(error)}
                record(
                    "proposal",
                    t=t,
                    plan=proposal.plan_id,
                    command=proposal.command,
                    lease=proposal.valid_until_ns,
                    nominal=active.controls[interval].tolist(),
                    reserve_s=reserve,
                    tracker=tracking,
                )
                require(
                    session.observe_selection(
                        Selection(
                            session.session_id,
                            t,
                            t,
                            proposal.valid_until_ns,
                            "nominal",
                            FRAME,
                            profile.PROFILE,
                            "NOMINAL",
                        ),
                        t,
                    ),
                    "SELECTION",
                )
                record("selection", t=t, plan=proposal.plan_id)
                cuts = [request.stitch_ns for request, _ in session._queued]
                if session._pending:
                    cuts.append(session._pending.stitch_ns)
                app = t + HALF, proposal, proposal.valid_until_ns in cuts
        if token:
            releases += 1
            delay_ns = delay(token.predecessor is None)
            record(
                "release",
                t=t,
                plan=token.plan_id,
                stitch=token.stitch_ns,
                availability_ns=t + delay_ns,
                availability_delay_ns=delay_ns,
                first_bound=token.first_bound,
                anchor=token.anchor,
                previous=token.previous,
            )
            start = monotonic()
            result = session.worker.prepare(token)
            duration = monotonic() - start
            durations.append(duration)
            try:
                observation = controller.solver.evaluate(result, controller)
            except (ValueError, RuntimeError, ArithmeticError, TypeError, KeyError) as error:
                observation = {"unavailable": str(error)}
            record("optimizer_inspection", plan=token.plan_id, preparation_wall_s=duration,
                   observation=observation, preparation_disposition=result.reason)
            require(result.packet is not None, f"PREPARATION: {result.reason}")
            packet = result.packet
            record(
                "prepared",
                plan=token.plan_id,
                wall_s=duration,
                states=packet.states.tolist(),
                controls=packet.controls.tolist(),
                seed=result.warm_seed.hex(),
            )
            pending = t + delay_ns, result

        candidates = [t + HALF, tick, stop_ns, session.next_service_ns(), disturbance.boundary(t)]
        candidates += [entry[0] for entry in (app, pending) if entry]
        following = min(v for v in candidates if v is not None and v > t)
        dt = (following - t) / NS
        after = plant.step(x, u, dt)
        require(after[4] >= x[4], "PROGRESS")
        if after[4] >= ref.length:
            dt *= (ref.length - x[4]) / (after[4] - x[4])
            t += round(dt * NS)
            integrated += dt * e**2
            x = after
            g = ref.track.sample(after[4])
            clearance = min(g.left_width - after[5], g.right_width + after[5])
            diag = plant.diagnostics(after, u)
            utilization = max(diag.front_combined_utilization, diag.rear_combined_utilization)
            require(clearance > 0 and utilization <= 1 + 1e-9, "TERMINAL_PHYSICAL_GATE")
            min_clearance = min(min_clearance, clearance)
            peak_utilization = max(peak_utilization, utilization)
            record(
                "finish",
                crossing_ns=t,
                endpoint_ns=following,
                endpoint_x=x.tolist(),
                clearance=clearance,
                utilization=utilization,
                pending_application=bool(app),
            )
            break
        integrated += dt * e**2
        t, x = following, after

    if x[4] < ref.length:
        g = ref.track.sample(x[4])
        d = plant.diagnostics(x, u)
        record("state", t=t, x=x.tolist(), u=u, clearance=min(g.left_width-x[5], g.right_width+x[5]),
               utilization=max(d.front_combined_utilization, d.rear_combined_utilization))
    rms = np.sqrt(integrated / (t / NS))
    summary = dict(
        simulated_s=t / NS,
        lap_s=t / NS if x[4] >= ref.length else None,
        stop_reason="Lap crossed" if x[4] >= ref.length else "Configured time reached",
        rms_tracking=rms.tolist(),
        progress_m=float(x[4]),
        activations=activations,
        releases=releases,
        applications=applied,
        stitch_lease_cancellations=canceled,
        min_clearance_m=min_clearance,
        max_utilization=peak_utilization,
        min_reserve_s=min_reserve,
        summed_preparation_wall_s=sum(durations),
        pending_at_finish=bool(pending),
        quality_limits=LIMITS,
    )
    record("summary", **summary)
    mapped_limits.restore_original_limits()
    return summary


def main(folder):
    started = monotonic()
    if folder.parent != RESULTS or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Worker must use a dedicated WB-M1 result directory")
    with (RESULTS / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        request = json.loads((folder / "request.json").read_text())
        policy = verify()
        if request["policy"] != policy:
            raise ValueError("Scratch request policy differs")
        duration_ns = request["stop_ns"]
        if type(duration_ns) is not int or not TICK <= duration_ns <= MAX_SIM_S * NS:
            raise ValueError("Experiment duration exceeds sandbox")
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 2**20, 64 * 2**20))
        clock = [0]
        with (folder / "journal.jsonl").open("x") as stream, threadpool_limits(limits=1):
            try:
                run(stream, ASSETS / "independent_v2.py", duration_ns,
                    RunGate(folder / "action"), clock, request.get("configuration", baseline()))
            except Cancelled:
                stream.write(json.dumps(dict(event="cancelled", t=clock[0])) + "\n")
            except Exception as error:
                stream.write(json.dumps(dict(event="failure", t=clock[0], reason=repr(error))) + "\n")
                raise
            finally:
                stream.write(json.dumps(dict(event="worker_exit", worker_wall_s=monotonic()-started)) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).absolute())
