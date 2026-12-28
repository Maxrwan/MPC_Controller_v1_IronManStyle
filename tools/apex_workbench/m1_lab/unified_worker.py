"""Additive scratch composition of the pinned M1 Workbench event driver."""

import fcntl
import json
import resource
import signal
import sys
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import monotonic

import numpy as np
from threadpoolctl import threadpool_limits

# This file is invoked with -I and with the result folder as its working directory.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from apex.physics_v2.config import identity

from tools.apex_workbench.m1_lab.inspection import SolverCapture
from tools.apex_workbench.m1_lab.sandbox import (
    ASSETS,
    LAB,
    MAX_SIM_S,
    RESULTS,
    WORKER_WALL_S,
    digest,
    verify,
)
from tools.apex_workbench.m1_lab.treatments import effective_identity
from tools.apex_workbench.m1_lab.unified_configuration import (
    GAMMA_REFERENCE,
    V2,
    initial_state,
    reference_binding,
    slipx_plant,
    v2_plant,
    validate_scenario,
)
from tools.apex_workbench.m1_lab.weights import session_for

NS = 10**9
MIN_DURATION_NS = 10_000_000


def source_binding():
    """Bind exploratory journals to the worker and actual adapter source bytes."""
    files = [
        "unified_worker.py",
        "unified_configuration.py",
        "unified_jobs.py",
        "worker.py",
        "replay.py",
        "higher_fidelity/plant.py",
        "higher_fidelity/w3/plant.py",
        "higher_fidelity/w3/runner.py",
        "higher_fidelity/wfinal/plant.py",
    ]
    return {name: digest(LAB / name) for name in files}


class NativeSolverCapture:
    """Retain native outputs and the submitted preview without re-evaluating the NLP."""

    def __init__(self, problem, backend):
        self.problem = problem
        self.backend = backend
        self.capture = None

    def solve(self, request):
        result = self.backend.solve(request)
        self.capture = request, result
        return result

    def evaluate(self, prepared, controller):
        if self.capture is None:
            return None
        request, result = self.capture
        self.capture = None
        parameters = request.parameters
        stats = result.statistics
        return dict(
            detail_level="native",
            status=result.status,
            success=result.success,
            iterations=stats.get("iterations"),
            solve_wall_s=stats.get("solve_time"),
            objective_native=stats.get("objective"),
            primal_infeasibility=stats.get("primal_infeasibility"),
            warm_start=controller.last_diagnostics.get("warm_start"),
            reference=np.reshape(parameters[8:-16], (11, 9), order="F").T.tolist(),
            reference_progress_m=controller.last_prediction["preview_progress"],
            anchor=parameters[:6].tolist(),
            previous=parameters[6:8].tolist(),
            terminal_matrix=np.reshape(parameters[-16:], (4, 4), order="F").tolist(),
            guess=[value.T.tolist() for value in self.problem.unpack(request.initial)],
            admission=controller.last_diagnostics.get("optimizer_output_admission"),
            decision_returned=result.solution is not None,
        )


def native_nominal(packet, seconds):
    if packet is None:
        return None
    try:
        return packet.sample(seconds)[0].tolist()
    except (ValueError, RuntimeError, ArithmeticError):
        return None


def full_grip(diag, plant_id):
    result = dict(
        front=diag.front_combined_utilization,
        rear=diag.rear_combined_utilization,
        front_slip_rad=diag.alpha_f,
        rear_slip_rad=diag.alpha_r,
        front_fx_n=diag.fx_front,
        rear_fx_n=diag.fx_rear,
        front_fy_n=diag.fyf,
        rear_fy_n=diag.fyr,
    )
    if plant_id == V2:
        result.update(
            front_fz_n=diag.fzf,
            rear_fz_n=diag.fzr,
            front_static_fz_n=diag.fzf_static,
            rear_static_fz_n=diag.fzr_static,
            front_budget_n=diag.front_friction_capacity,
            rear_budget_n=diag.rear_friction_capacity,
            body_fx_n=diag.fx_total,
            yaw_moment_nm=diag.yaw_moment,
            requested_body_fx_n=diag.fx_total - diag.longitudinal_balance_residual,
        )
    return result


class Endpoint:
    """Bridge the selected plant's diagnostics and exact-native latch to M1."""

    def __init__(self, scenario, configuration, reference, record):
        self.plant_id = scenario["plant_id"]
        self.record = record
        self.matched = scenario["reference_id"] == GAMMA_REFERENCE
        self.last_state = None
        if self.plant_id == V2:
            self.plant = v2_plant(configuration, scenario["plant_overrides"], reference.track)
            self.register = dict(
                id=self.plant_id,
                mode="independent V2",
                parameters=asdict(self.plant.parameters),
                tire=asdict(self.plant.tire_physics),
                integrator="RK4",
            )
        else:
            self.plant, self.register = slipx_plant(
                self.plant_id,
                reference.track,
                scenario["plant_overrides"],
                self.plant_event,
            )

    def plant_event(self, event, **fields):
        # The sampled end stage covers live inspection. Retain the unabridged
        # original trials on rejection for diagnosis without filling the journal.
        if event == "slipx_interval_rejected" or (
            event == "slipx_latch_preflight" and fields["stage"]["status"] != "ok"
        ):
            self.record(event, **fields)

    def reset(self, state):
        if self.plant_id != V2:
            self.plant.reset(state)

    def latch(self, command, stamp):
        if self.plant_id == V2:
            if self.matched:
                self.plant.diagnostics(self.last_state, command)
            return
        self.plant.latch(command, stamp)

    def step(self, state, command, duration):
        return self.plant.step(state, command, duration)

    def diagnostics(self, state, command, stamp):
        self.last_state = state
        if self.plant_id != V2 and state[0] < 1.0:
            raise ValueError("QUALIFIED_SPEED_FLOOR")
        diag = self.plant.diagnostics(state, command)
        if self.plant_id != V2:
            self.wheel_sample(stamp, command)
        return diag

    def wheel_sample(self, stamp, command):
        stage = self.plant._diagnostic_stage
        steer = stage["steer"]
        self.record(
            "slipx_sample",
            t=stamp,
            stage=stage,
            requested_body_force_n=self.plant.parameters.mass * command[1],
            steer_rad=[steer, steer, 0.0, 0.0],
        )


def driver(scenario, source_hash):
    """Use declared, checked compositional seams; the historical driver stays immutable."""
    file = LAB / "worker.py"
    source_bytes = file.read_bytes()
    if sha256(source_bytes).hexdigest() != source_hash["worker.py"]:
        raise ValueError("Workbench source differs from the admitted event driver")
    source = source_bytes.decode("utf-8")

    def seam(before, after):
        nonlocal source
        if source.count(before) != 1:
            raise ValueError(f"Unified Workbench driver seam differs: {before.strip()}")
        source = source.replace(before, after)

    def build_session(root, configuration, solver_factory, **transport):
        session = session_for(root, configuration, solver_factory, **transport)
        if scenario["reference_id"] == GAMMA_REFERENCE:
            reference, folder, _ = reference_binding(GAMMA_REFERENCE)
            controller = session.worker._controller
            session._reference = reference
            session._reference_folder = folder
            controller.racing_reference = reference
            controller.speed_reference = reference
        return session

    seam(
        "    observer = TrackerCapture(session._tracker)\n    session._tracker.command = observer",
        '    observer = TrackerCapture(session._tracker) if scenario["diagnostics"] else None\n'
        "    if observer is not None:\n        session._tracker.command = observer",
    )
    seam(
        "                    tracking = observer.inspect(session, now, u[0], proposal.command)",
        "                    tracking = None if observer is None else "
        "observer.inspect(session, now, u[0], proposal.command)",
    )
    seam(
        "                try:\n                    tracking =",
        "                tracker_readback_start = monotonic()\n"
        "                try:\n                    tracking =",
    )
    seam(
        "                    tracker=tracking,",
        "                    tracker=tracking, "
        "tracker_diagnostic_wall_s=monotonic()-tracker_readback_start,",
    )
    seam(
        "    plant = module.DynamicBicycleV2(p, ref.track, tire_physics=tire)",
        "    plant = Endpoint(scenario, configuration, ref, record)",
    )
    seam(
        '    x = np.array([4.0, 0.0, 4.0 * r["kappa_ref_1pm"], '
        'r["e_psi_ref_rad"], 0.0, r["e_y_ref_m"]])',
        "    x = initial_state(scenario, ref)\n    plant.reset(x)",
    )
    seam(
        "                u, latch_t = native, t",
        "                plant.latch(native, t)\n                u, latch_t = native, t",
    )
    seam(
        '        effective_vehicles=effective_identity(treatment["physics"]),',
        '        effective_vehicles=actual_identities(treatment["physics"], plant.register),\n'
        '        experiment_plant_id=scenario["plant_id"], plant_register=plant.register,\n'
        "        scenario=scenario, adapter_sources=adapter_sources,",
    )
    seam(
        "        planning_sha256=profile.REFERENCE_HASH,", "        planning_sha256=reference_hash,"
    )
    seam(
        "        d = plant.diagnostics(x, u)\n        utilization",
        "        d = plant.diagnostics(x, u, t)\n        utilization",
    )
    seam(
        "            grip=dict(front=d.front_combined_utilization, "
        "rear=d.rear_combined_utilization,\n"
        "                      front_slip_rad=d.alpha_f, rear_slip_rad=d.alpha_r,\n"
        "                      front_fx_n=d.fx_front, rear_fx_n=d.fx_rear,\n"
        "                      front_fy_n=d.fyf, rear_fy_n=d.fyr),",
        '            grip=full_grip(d, scenario["plant_id"]),\n'
        "            active_plan=None if active is None else active.plan_id,\n"
        "            active_nominal=native_nominal(active, now),",
    )
    seam(
        "            diag = plant.diagnostics(after, u)",
        "            diag = plant.diagnostics(after, u, following)",
    )
    seam(
        '        d = plant.diagnostics(x, u)\n        record("state",',
        '        d = plant.diagnostics(x, u, t)\n        record("state",',
    )
    seam(
        "               utilization=max(d.front_combined_utilization, "
        "d.rear_combined_utilization))",
        "               utilization=max(d.front_combined_utilization, "
        "d.rear_combined_utilization),\n"
        '               grip=full_grip(d, scenario["plant_id"]),\n'
        "               active_plan=None if active is None else active.plan_id,\n"
        "               active_nominal=native_nominal(active, t / NS))",
    )
    seam(
        "        min_reserve_s=min_reserve,",
        "        min_reserve_s=None if activations == 0 else min_reserve,",
    )
    seam(
        "            try:\n"
        "                observation = controller.solver.evaluate(result, controller)",
        "            readback_start = monotonic()\n"
        "            try:\n"
        "                observation = controller.solver.evaluate(result, controller)",
    )
    seam(
        "                   observation=observation, preparation_disposition=result.reason)",
        "                   diagnostic_wall_s=monotonic()-readback_start,\n"
        "                   observation=observation, preparation_disposition=result.reason)",
    )

    namespace = dict(__name__="isolated_unified_workbench", __file__=str(file))
    exec(compile(source, str(file) + " (WB-W1 composition)", "exec"), namespace)
    namespace.update(
        adapter_sources=source_hash,
        scenario=scenario,
        session_for=build_session,
        Endpoint=Endpoint,
        initial_state=initial_state,
        native_nominal=native_nominal,
        full_grip=full_grip,
        reference_hash=reference_binding(scenario["reference_id"])[2],
        actual_identities=actual_identities,
        SolverCapture=SolverCapture if scenario["diagnostics"] else NativeSolverCapture,
    )
    return namespace


def actual_identities(physics, register):
    selected = effective_identity(physics)
    effective = (
        {key: register[key] for key in ("parameters", "tire")} if register["id"] == V2 else register
    )
    selected["plant"] = effective | dict(sha256=identity(effective))
    return selected


def main(folder):
    started = monotonic()
    if folder.parent != RESULTS or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Unified worker requires a dedicated Workbench run directory")
    with (RESULTS / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        request = json.loads((folder / "request.json").read_text())
        if request["policy"] != verify() or request["adapter_sources"] != source_binding():
            raise ValueError("Unified scratch request source binding differs")
        duration = request["stop_ns"]
        if type(duration) is not int or not MIN_DURATION_NS <= duration <= MAX_SIM_S * NS:
            raise ValueError("Experiment duration exceeds the Workbench sandbox")
        wall_s = request["wall_limit_s"]
        if type(wall_s) not in (int, float) or not 0 < wall_s <= WORKER_WALL_S:
            raise ValueError("Invalid worker wall limit")
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 2**20, 64 * 2**20))
        clock = [0]
        with (folder / "journal.jsonl").open("x") as stream, threadpool_limits(limits=1):

            def write(event, **fields):
                stream.write(json.dumps(dict(event=event, **fields), allow_nan=False) + "\n")
                stream.flush()

            def timeout(_signum, _frame):
                raise TimeoutError("Workbench worker wall limit reached")

            cancelled = ()
            signal.signal(signal.SIGALRM, timeout)
            signal.setitimer(signal.ITIMER_REAL, max(0.001, wall_s + started - monotonic()))
            try:
                configuration = request["configuration"]
                scenario = validate_scenario(request["scenario"], configuration)
                composition = driver(scenario, request["adapter_sources"])
                cancelled = (composition["Cancelled"],)
                gate = composition["RunGate"](folder / "action")

                last_boundary = None

                def gate_at_event():
                    nonlocal last_boundary
                    # The display receipt identifies where the gate was reached.
                    # The prior state sample remains at its own native time.
                    action = (folder / "action").read_text().split()
                    receipt = (clock[0], *action)
                    if action[0] in ("pause", "step") and receipt != last_boundary:
                        status = folder / "boundary.json"
                        temporary = status.with_suffix(".tmp")
                        temporary.write_text(json.dumps(dict(native_ns=clock[0], action=action)))
                        temporary.replace(status)
                        last_boundary = receipt
                    gate.last_poll = 0.0
                    gate()

                composition["run"](
                    stream,
                    ASSETS / "independent_v2.py",
                    duration,
                    gate_at_event,
                    clock,
                    configuration,
                )
            except cancelled:
                write("cancelled", t=clock[0])
            except Exception as error:
                fields = dict(t=clock[0], reason=repr(error))
                if hasattr(error, "trials"):
                    fields["trials"] = error.trials
                write("failure", **fields)
                raise
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                write("worker_exit", worker_wall_s=monotonic() - started)


if __name__ == "__main__":
    main(Path(sys.argv[1]).absolute())
