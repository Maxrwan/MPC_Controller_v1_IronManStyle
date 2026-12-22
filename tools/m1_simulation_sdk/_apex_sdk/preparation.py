"""RK4×8 Levine binding of the frozen M1 preparation transaction."""

from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from time import monotonic, monotonic_ns, process_time

import numpy as np

from apex.control.m1 import profile
from apex.control.m1.nominal import TOL, dense
from apex.control.m1.prepare import PreparationWorker, Prepared
from apex.optimization.solvers.ipopt import IpoptSolver

SUBSTEPS = 8
DENSE_STEP_S = profile.NODE_PERIOD / SUBSTEPS


def steering_rows(problem):
    stages = problem.transition.size2_out(1)
    if (problem.config.horizon, stages, problem.equality_count, len(problem.lbg)) != (
        8,
        32,
        54,
        642,
    ):
        raise ValueError("SDK_LEVINE_RK8_LAYOUT")
    return 58 + np.arange(8) * (9 + 2 * stages)


@contextmanager
def steering_bounds(problem, first):
    rows = steering_rows(problem)
    limits = np.full(len(rows), profile.NOMINAL_RATE * profile.NODE_PERIOD)
    if first is not None:
        if not np.isfinite(first) or not 0 < first <= limits[0] + TOL:
            raise ValueError("Invalid first steering increment")
        limits[0] = first
    old = problem.lbg[rows].copy(), problem.ubg[rows].copy()
    try:
        problem.lbg[rows], problem.ubg[rows] = -limits, limits
        yield
    finally:
        problem.lbg[rows], problem.ubg[rows] = old


def binary(value):
    values = np.asarray(value, dtype="<f8")
    return {"shape": list(values.shape), "f64le": values.tobytes().hex()}


def json_values(value):
    """Preserve nonfinite solver scalars as strings; packed arrays retain IEEE bytes."""
    if isinstance(value, dict):
        return {key: json_values(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_values(item) for item in value]
    if isinstance(value, float) and not np.isfinite(value):
        return value.hex()
    return value


class CapturedBackend:
    """Observe the single native plugin invocation made by the frozen adapter."""

    def __init__(self, backend):
        self.backend = backend
        self.output = None
        self.wall_s = None

    def __call__(self, **kwargs):
        start = monotonic()
        try:
            result = self.backend(**kwargs)
        finally:
            self.wall_s = monotonic() - start
        self.output = {key: binary(value) for key, value in result.items()}
        return result

    def stats(self):
        return self.backend.stats()


class RecordedIpopt(IpoptSolver):
    def __init__(self, problem):
        if Path("ipopt.opt").exists():
            raise ValueError("SDK_UNEXPECTED_IPOPT_OPTIONS_FILE")
        super().__init__(problem, {"ipopt.warm_start_init_point": "yes"})
        self.backend = CapturedBackend(self.backend)
        self.evidence = None

    def solve(self, request):
        self.backend.output = None
        self.evidence = {
            name: binary(getattr(self.problem, name)) for name in ("lbx", "ubx", "lbg", "ubg")
        }
        self.evidence.update(
            initial=binary(request.initial),
            parameters=binary(request.parameters),
            options=self.options,
        )
        result = super().solve(request)
        self.evidence.update(
            native_result=self.backend.output,
            optimizer_wall_s=self.backend.wall_s,
            success=result.success,
            status=result.status,
            statistics=json_values(result.statistics),
        )
        return result


class LevinePreparation(PreparationWorker):
    """Use the original worker transaction with the Levine layout and interpolant.

    M1 1.0.1 binds its original 386-row steering guard and step size inside
    PreparationWorker.prepare. This explicit SDK binding changes those two
    discretization-dependent details and adds diagnostic evidence.
    The installed controller, startup predictor, planner and gain builder
    remain the frozen implementations.
    """

    def __init__(self, controller, log=None, exploratory_diagnostics=False):
        super().__init__(controller)
        self.log = log
        self.numerical = None
        if exploratory_diagnostics:
            from .exploratory import NumericalDiagnostics

            self.numerical = NumericalDiagnostics(controller.problem.model, prediction=True)

    def _dense(self, packet):
        return dense(packet, self._anchor.step, DENSE_STEP_S, profile.MAX_SPEED)

    def prepare(self, request):
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("One preparation worker invocation at a time")
        start, cpu = monotonic(), process_time()
        controller = self._controller
        solver = controller.solver
        if isinstance(solver, RecordedIpopt):
            solver.evidence = None
        diagnostics = {}
        screen = screen_wall_s = dense_samples = None
        result = Prepared(request, reason="PREPARATION_INCOMPLETE")
        try:
            self._anchor.request = request
            controller.solution = (
                controller.problem.unpack(np.frombuffer(request.warm_seed, dtype="<f8"))
                if request.warm_seed is not None
                else None
            )
            with steering_bounds(controller.problem, request.first_bound):
                packet, diagnostics = self._planner.prepare(
                    request.plan_id,
                    np.asarray(request.source_state),
                    (request.release_ns - request.origin_ns) / 1e9,
                    (request.stitch_ns - request.release_ns) / 1e9,
                    None,
                    None,
                )
            if packet is None or not diagnostics["success"]:
                failure = diagnostics.get("preparation_failure")
                reason = (
                    f"{failure['type']}: {failure['reason']}"
                    if failure
                    else diagnostics.get("status", "PREPARATION_FAILED")
                )
                result = Prepared(request, reason=reason)
            elif diagnostics["max_slack"] > 1e-6:
                result = Prepared(request, reason="QUALIFICATION_SLACK_EXCEEDED")
            else:
                packet = self._dense(packet)
                if self.numerical is not None:
                    # Preserve the hard frozen interpolant checks at the fixture's gain times.
                    dense_samples = [packet.sample(time) for time in packet.gain_times]
                seed = controller.problem.pack(*controller.solution).astype("<f8").tobytes()
                result = Prepared(request, packet, seed)
        except (ValueError, RuntimeError, ArithmeticError) as error:
            result = Prepared(request, reason=f"PREPARATION_FAILED: {error}")
        finally:
            try:
                if self.numerical is not None and result.packet is not None:
                    from .exploratory import PROBE_ERRORS

                    screen_start = monotonic()
                    try:
                        screen = self.numerical.prediction(
                            controller.problem, result.packet, dense_samples
                        )
                    except PROBE_ERRORS as error:
                        screen = {"severity": "warning", "unavailable": str(error)}
                    screen_wall_s = monotonic() - screen_start
            finally:
                evidence = getattr(solver, "evidence", None)
                controller.solution = None
                self._anchor.request = None
                self._lock.release()
        if self.log is not None:
            token = asdict(request)
            seed = token.pop("warm_seed")
            self.log(
                "prepare_result",
                plan_id=request.plan_id,
                release_ns=request.release_ns,
                stitch_ns=request.stitch_ns,
                completion_wall_ns=monotonic_ns(),
                wall_s=monotonic() - start,
                process_cpu_s=process_time() - cpu,
                seed_supplied=seed is not None,
                packet_valid=result.packet is not None and bool(result.packet.valid),
                reason=result.reason,
                request={**token, "warm_seed_le": None if seed is None else seed.hex()},
                optimizer=evidence,
                admission=json_values(diagnostics.get("optimizer_output_admission")),
                warm_start=diagnostics.get("warm_start"),
                timing={
                    key: diagnostics.get(key)
                    for key in (
                        "preview_time",
                        "warm_start_preparation_time",
                        "solve_time",
                        "gain_time",
                        "planner_total_time",
                    )
                },
                numerical_diagnostics=screen,
                numerical_diagnostics_wall_s=screen_wall_s,
                admitted_seed_le=None if result.warm_seed is None else result.warm_seed.hex(),
                packet_timestamps=None
                if result.packet is None
                else binary(result.packet.timestamps),
                packet_curvatures=None
                if result.packet is None
                else binary(result.packet.curvatures),
                gain_times=None if result.packet is None else binary(result.packet.gain_times),
                gain_values=None if result.packet is None else binary(result.packet.gains),
            )
        return result
