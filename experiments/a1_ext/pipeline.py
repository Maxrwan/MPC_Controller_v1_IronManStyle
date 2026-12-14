"""Shared real controller pipeline for local screening and target computational calls."""

import json
import os
from dataclasses import dataclass, field, fields
from time import perf_counter, process_time

import numpy as np
from physics_refinement_v2.evidence import ExecutionEvidence, json_value

from apex.control.trajectory.packet import TrajectoryBuffer
from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.tracker import LATERAL, TrajectoryTracker
from apex.coordinates.angles import wrap_angle
from apex.optimization.solvers.ipopt import IpoptSolver
from experiments.a1.predictors import Candidate, PlannerAdapter
from experiments.a1.runtime import wire
from experiments.a1_ext.continuity import ContinuityProblem, ContinuitySettings, augment
from experiments.a1_pi.benchmark import BackendClock
from experiments.a1_pi.handoff import EligiblePacket, PredictionFreePlanner
from experiments.a1_pi.preparation import controller

VARIANTS = ("A", "B", "C", "E", "F", "G", "C-JIT")
STATE_Q = np.array([4.0, 4.0, 1.0, 200.0, 0.0, 200.0])
INPUT_R = np.array([25.0, 1.0])


class Evidence(ExecutionEvidence):
    """Original journal format, exact8MiB pre-write guard, explicit evidence clocks."""

    def __init__(self, folder, identity):
        self.wall_s, self.cpu_s = 0.0, 0.0
        super().__init__(folder, identity)

    def append(self, kind, payload):
        self.record(kind, lambda: payload)

    def record(self, kind, factory):
        w, cpu = perf_counter(), process_time()
        try:
            data = (
                json.dumps(
                    json_value(dict(sequence=self.sequence, kind=kind, payload=factory())),
                    allow_nan=False,
                    separators=(",", ":"),
                )
                + "\n"
            ).encode()
            if self.path.stat().st_size + len(data) > 8 * 2**20:
                raise OSError("A1-EXT per-journal cap")
            with self.path.open("ab", buffering=0) as stream:
                if stream.write(data) != len(data):
                    raise OSError("Incomplete journal write")
                os.fsync(stream.fileno())
            self.sequence += 1
        finally:
            wall, cp = perf_counter() - w, process_time() - cpu
            self.wall_s += wall
            self.cpu_s += cp
            self.write_wall_s += wall


@dataclass(frozen=True)
class ClockedPacket(EligiblePacket):
    clipping_costs: object = field(default=None, repr=False, compare=False)

    def sample(self, time):
        if self.resolution:
            return super().sample(time)
        w, cpu = perf_counter(), process_time()
        try:
            return super().sample(time)
        finally:
            self.clipping_costs.append(
                dict(
                    plan_id=self.plan_id,
                    time=time,
                    wall_s=perf_counter() - w,
                    cpu_s=process_time() - cpu,
                    scope="Actual alignment/trim including small diagnostic bookkeeping",
                )
            )


class DiagnosticBuffer(TrajectoryBuffer):
    def __init__(self):
        super().__init__()
        self.old_at_acceptance = {}

    def insert(self, packet, time):
        old = self.active
        result = super().insert(packet, time)
        if result[0]:
            self.old_at_acceptance[packet.plan_id] = old
        return result


class Pipeline:
    def __init__(
        self,
        variant,
        point,
        authority,
        evidence,
        *,
        solver=True,
        continuity_settings=None,
        jit_directory=None,
        jit_options=None,
    ):
        if variant not in VARIANTS:
            raise ValueError("Unknown screening variant")
        self.variant, self.point, self.authority, self.evidence = (
            variant,
            point,
            authority,
            evidence,
        )
        self.controller, self.track, self.initial = controller(point)
        c = self.controller
        if variant in "EFG":
            c.problem = augment(
                c.problem, continuity_settings or ContinuitySettings.variant(variant)
            )
        self.initialization = None
        if solver:
            if variant == "C-JIT":
                from experiments.a1_ext.jit import make_solver

                if jit_directory is None:
                    raise ValueError("C-JIT needs an isolated artifact directory")
                c.solver, self.initialization = make_solver(
                    c.problem, jit_directory, **(jit_options or {})
                )
            else:
                c.solver = IpoptSolver(c.problem, {"ipopt.warm_start_init_point": "yes"})
        self.backend_copy_wall, self.backend_copy_cpu = 0.0, 0.0
        self.backend_calls = 0
        self.plan_id = None
        self.required_capture = dict(wall_s=0.0, cpu_s=0.0)
        self.release_packets = {}
        self.preparations = []
        self.clipping = []
        self.handoff_diagnostics = []
        self.packets = {}
        self.bindings = {}
        self.tracker = TrajectoryTracker(
            c.parameters,
            c.problem.lbx[c.problem.nx : c.problem.nx + 2],
            c.problem.ubx[c.problem.nx : c.problem.nx + 2],
        )
        self.inner = (
            PredictionFreePlanner(c, self.track, authority, optimizer_observer=self.optimizer)
            if variant in ("C", "E", "F", "G", "C-JIT")
            else TrajectoryPlanner(c, self.track, optimizer_observer=self.optimizer)
        )
        self.adapter = None
        if variant == "B":
            self.adapter = PlannerAdapter(Candidate("C", c.problem.model, self.track))
            self.inner.predictor = self.adapter
        if solver:
            owner = self

            class Backend(BackendClock):
                def __call__(self, **kwargs):
                    owner.backend_calls += 1
                    try:
                        return super().__call__(**kwargs)
                    finally:
                        owner.backend_copy_wall += getattr(self, "evidence_wall_s", 0.0)
                        owner.backend_copy_cpu += getattr(self, "evidence_cpu_s", 0.0)
                        owner.evidence.record(
                            "original_backend",
                            lambda: dict(plan_id=owner.plan_id, record=self.last),
                        )

            c.solver.backend = Backend(c.solver.backend)

    def optimizer(self, pid, time, diagnostics):
        c = self.controller
        self.evidence.record(
            "optimizer_output",
            lambda: dict(
                plan_id=pid,
                release_time=time,
                diagnostics=diagnostics,
                admitted_decision=None if c.solution is None else wire(c.problem.pack(*c.solution)),
                admitted_states_controls_slacks=None
                if c.solution is None
                else [wire(a) for a in c.solution],
            ),
        )

    def observe(self, context, previous, first):
        self.required_capture = dict(wall_s=0.0, cpu_s=0.0)
        if self.adapter is not None:
            self.adapter.bind(context, previous)
            self.required_capture = {k: first[k] + self.adapter.capture_timing[k] for k in first}
        from dataclasses import asdict

        self.evidence.record(
            "release_context",
            lambda: dict(
                context=asdict(context),
                tracker_previous=previous,
                first_capture=first,
                required=self.adapter is not None,
            ),
        )

    def prepare(self, pid, state, time, estimate, buffer, tracker, **kwargs):
        import psutil

        if psutil.Process().num_threads() != 1:
            raise RuntimeError("Observed worker violated native SINGLE")
        if pid >= 12:
            raise ValueError("A1-EXT preparation-attempt cap")
        self.plan_id = pid
        self.release_packets[pid] = buffer.active
        backend = getattr(self.controller.solver, "backend", None)
        if backend is not None:
            backend.last = None
        w, cpu = perf_counter(), process_time()
        ew, ec = self.evidence.wall_s, self.evidence.cpu_s
        bw, bc = self.backend_copy_wall, self.backend_copy_cpu
        cw, cc = 0.0, 0.0
        binding = None
        if isinstance(self.controller.problem, ContinuityProblem):
            phase, pcpu = perf_counter(), process_time()
            binding = self.controller.problem.bind(buffer.active, time, estimate)
            cw, cc = perf_counter() - phase, process_time() - pcpu
            self.bindings[pid] = binding
            self.evidence.record("continuity_binding", lambda: dict(plan_id=pid, binding=binding))
        packet, event = self.inner.prepare(pid, state, time, estimate, buffer, tracker, **kwargs)
        if packet is not None and isinstance(packet, EligiblePacket):
            packet = ClockedPacket(
                **{f.name: getattr(packet, f.name) for f in fields(EligiblePacket)},
                clipping_costs=self.clipping,
            )
        elapsed, cp = perf_counter() - w, process_time() - cpu
        evidence_wall = self.evidence.wall_s - ew + self.backend_copy_wall - bw
        evidence_cpu = self.evidence.cpu_s - ec + self.backend_copy_cpu - bc
        capture = dict(wall_s=0.0, cpu_s=0.0) if kwargs.get("startup") else self.required_capture
        ready = dict(
            wall_s=elapsed - evidence_wall + capture["wall_s"],
            cpu_s=cp - evidence_cpu + capture["cpu_s"],
        )
        if min(ready.values()) < 0:
            raise ValueError("Invalid required/evidence cost accounting")
        if self.variant == "B" and not kwargs.get("startup"):
            predictor = (self.adapter.last_timing or {}).get("wall_s", 0.0) + capture["wall_s"]
        elif self.variant == "A" and not kwargs.get("startup"):
            predictor = event["prediction_time"]
        else:
            predictor = 0.0
        row = dict(
            plan_id=pid,
            release_time=time,
            startup=bool(kwargs.get("startup")),
            required_capture=capture,
            forward_predictor_wall_s=predictor,
            current_state_copy_wall_s=event["prediction_time"]
            if self.variant in ("C", "E", "F", "G", "C-JIT")
            else 0.0,
            continuity_preparation=dict(wall_s=cw, cpu_s=cc),
            solution_ready_controller=ready,
            instrumented_ready=dict(
                wall_s=elapsed + capture["wall_s"], cpu_s=cp + capture["cpu_s"]
            ),
            evidence_only=dict(wall_s=evidence_wall, cpu_s=evidence_cpu),
            event=event,
            common_preparation=dict(
                preview_s=event.get("preview_time"),
                warm_start_s=event.get("warm_start_preparation_time"),
                parameters_s=event.get("parameter_update_time"),
            ),
            gain_construction_wall_s=event["gain_time"],
        )
        backend = getattr(self.controller.solver, "backend", None)
        row["solver_invocation"] = (
            None
            if backend is None or backend.last is None
            else {k: backend.last.get(k) for k in ("wall_s", "cpu_s", "error", "exception_type")}
        )
        row["iterations"] = event.get("iterations")
        self.preparations.append(row)
        if psutil.Process().num_threads() != 1:
            raise RuntimeError("Observed worker threads changed during preparation")
        self.packets[pid] = packet
        self.evidence.record(
            "preparation_cost",
            lambda: dict(cost=row, candidate=None if packet is None else packet.as_dict()),
        )
        slack = event.get("max_slack")
        if (
            packet is None
            or not event.get("success")
            or slack is None
            or not np.isfinite(slack)
            or slack > (1e-5 if self.point == "CE5" else 1e-6)
        ):
            raise ValueError("Unchanged optimizer/admission/slack scientific stop")
        return packet, event

    def handoff(self, event, buffer):
        pid, time = event["plan_id"], event["time"]
        old = buffer.old_at_acceptance.get(pid) if event["accepted"] else buffer.active
        if old is None:
            return
        new = buffer.active if event["accepted"] else self.packets.get(pid)
        if isinstance(new, EligiblePacket):
            new = new.resolution.get("packet")
        row = dict(plan_id=pid, time=time, accepted=event["accepted"])
        try:
            a, ua, ka = old.sample(time)
            b, ub, kb = new.sample(time)
            x = np.asarray(event["physical_state"])
            previous = np.asarray(event["applied_control"])
            ta, tb = self.tracker.clone(), self.tracker.clone()
            ta.previous[:] = previous
            tb.previous[:] = previous
            _, ea, fa, da = ta.command(x, a, ua, ka)
            _, eb, fb, db = tb.command(x, b, ub, kb)
            dx = b - a
            dx[3] = wrap_angle(dx[3])
            du = ub - ua
            state_effect = np.array(
                [-ka @ (eb - ea)[LATERAL], -self.tracker.config.speed_kp * (eb[0] - ea[0])]
            )
            gain_effect = np.array([-(kb - ka) @ eb[LATERAL], 0.0])
            np.testing.assert_allclose(db - da, du + state_effect + gain_effect, atol=1e-12, rtol=0)
            packet = self.packets[pid]
            mapping = (
                packet.resolution.get("record") if isinstance(packet, EligiblePacket) else None
            )
            expected = packet.intended_handoff_time
            tau = time if mapping is None else mapping["original_nominal_time"]
            release_old = self.release_packets[pid]
            phase_old = release_old.sample(tau)[0]
            row.update(
                old_plan_id=old.plan_id,
                release_old_plan_id=release_old.plan_id,
                actual_state=x.tolist(),
                applied_before=previous.tolist(),
                old_state=a.tolist(),
                new_state=b.tolist(),
                old_input=ua.tolist(),
                new_input=ub.tolist(),
                old_gain=ka.tolist(),
                new_gain=kb.tolist(),
                nominal_state_jump=dx.tolist(),
                nominal_input_jump=du.tolist(),
                state_reference_effect=state_effect.tolist(),
                gain_effect=gain_effect.tolist(),
                feedback_change=(fb - fa).tolist(),
                desired_command_jump=(db - da).tolist(),
                old_desired=da.tolist(),
                new_desired=db.tolist(),
                old_clipped_command=ta.previous.tolist(),
                new_clipped_command=tb.previous.tolist(),
                anticipated_handoff=expected,
                new_original_nominal_time=tau,
                actual_minus_anticipated_s=time - expected,
                clipped_nominal_minus_anticipated_s=tau - expected,
                old_reference_timewarp=(phase_old - a).tolist(),
                normalized_state_jump=float(np.sqrt(np.dot(STATE_Q * dx, dx))),
                normalized_input_jump=float(np.sqrt(np.dot(INPUT_R * du, du))),
                normalized_desired_jump=float(np.sqrt(np.dot(INPUT_R * (db - da), db - da))),
            )
        except (ValueError, AttributeError) as error:
            row["unavailable"] = str(error)
        self.handoff_diagnostics.append(row)
        self.evidence.record("handoff_diagnostics", lambda: row)
