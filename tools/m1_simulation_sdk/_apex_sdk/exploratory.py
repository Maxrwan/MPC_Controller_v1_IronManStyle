"""Warning-only numerical probes for the isolated Levine synthetic fixture."""

import casadi as ca
import numpy as np

from apex.control.m1.nominal import TOL
from apex.control.trajectory.prediction import ActuationPredictor

from .qualification import FAST_REAL_PER_S, STEP_S

# SI scales in canonical state and native input order.
STATE_SCALE = np.array([1.0, 0.5, 1.0, 0.1, 1.0, 0.1])
INPUT_SCALE = np.array([0.2, 1.0])
LIMITS = {
    "fast_rk4_gain": 1.0,
    "map_condition": 1e5,
    "state_gap": 0.01,
    "sensitivity_gap": 0.05,
    "fine_state_gap": 0.001,
    "fine_sensitivity_gap": 0.005,
    "plant_state_gap": 0.01,
}
PROBE_ERRORS = (ValueError, RuntimeError, ArithmeticError, np.linalg.LinAlgError)


class NumericalDiagnostics:
    def __init__(self, model, *, prediction=False):
        x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), ca.SX.sym("k")
        self.jacobian = ca.Function(
            "levine_probe_A", [x, u, k], [ca.jacobian(model.derivative(x, u, k), x)]
        )

        def map_with_sensitivities(dt, count):
            result = model.rk4(dt, count)(x, u, k)[0]
            return ca.Function(
                "levine_probe_map",
                [x, u, k],
                [result, ca.jacobian(result, x), ca.jacobian(result, u)],
            )

        self.local_step = STEP_S if prediction else 0.005
        self.local = tuple(map_with_sensitivities(self.local_step, n) for n in (1, 4, 8))
        if prediction:
            self.shooting = tuple(map_with_sensitivities(0.1, n) for n in (8, 32, 64))
            step = ActuationPredictor(model, None).step

            def dense_map(subdivisions):
                a, b, c, durations = (
                    ca.MX.sym("x", 6),
                    ca.MX.sym("u", 2),
                    ca.MX.sym("k"),
                    ca.MX.sym("h", 8),
                )
                end = a
                for length in ca.vertsplit(durations):
                    for _ in range(subdivisions):
                        end = step(end, b, c, length / subdivisions)[0]
                return ca.Function(
                    "levine_dense_probe",
                    [a, b, c, durations],
                    [end, ca.jacobian(end, a), ca.jacobian(end, b)],
                )

            self.dense_maps = tuple(dense_map(n) for n in (1, 4, 8))
        self.reset()

    def reset(self):
        self.counts = {}
        self.peak = {}
        self.warning_counts = {}
        self.vx_min = {}

    def _record(self, scope, metrics):
        maxima = self.peak.setdefault(scope, {})
        warnings = {}
        for name, value in metrics.items():
            if not np.isfinite(value):
                warnings[name] = None
            else:
                value = float(value)
                maxima[name] = max(value, maxima.get(name, value))
                if value >= LIMITS[name]:
                    warnings[name] = value
        if warnings:
            counts = self.warning_counts.setdefault(scope, {})
            for name in warnings:
                counts[name] = counts.get(name, 0) + 1
        return warnings

    def observe(self, scope, state, command, curvature, *, shooting=False, dense=None):
        self.counts[scope] = self.counts.get(scope, 0) + 1
        vx = float(state[0])
        if np.isfinite(vx):
            self.vx_min[scope] = min(vx, self.vx_min.get(scope, vx))
        mappings = self.shooting if shooting else self.local
        origin, args, actual = state, (), None
        if dense is not None:
            origin, lengths = dense
            args, actual, mappings = (lengths,), state, self.dense_maps

        def scaled(mapping):
            z, a, b = map(np.asarray, mapping(origin, command, curvature, *args))
            return z.ravel() / STATE_SCALE, np.column_stack(
                (a * STATE_SCALE, b * INPUT_SCALE)
            ) / STATE_SCALE[:, None]

        try:
            coarse, fine, finer = (scaled(mapping) for mapping in mappings)
            coarse_state = coarse[0] if actual is None else actual / STATE_SCALE
            modes = np.linalg.eigvals(np.asarray(self.jacobian(state, command, curvature)))
            z = self.local_step * modes[modes.real <= FAST_REAL_PER_S]
            metrics = {
                "fast_rk4_gain": np.max(
                    np.abs(1 + z + z**2 / 2 + z**3 / 6 + z**4 / 24), initial=0.0
                ),
                "map_condition": np.linalg.cond(coarse[1][:, :6]),
                "state_gap": np.max(np.abs(coarse_state - finer[0])),
                "sensitivity_gap": np.linalg.norm(coarse[1] - finer[1], ord=2),
                "fine_state_gap": np.max(np.abs(fine[0] - finer[0])),
                "fine_sensitivity_gap": np.linalg.norm(fine[1] - finer[1], ord=2),
            }
        except PROBE_ERRORS:
            metrics = dict.fromkeys((name for name in LIMITS if name != "plant_state_gap"), np.nan)
        return self._record(scope, metrics)

    def plant_step(self, model, before, command, dt, after):
        """Compare the actual independent plant step with eight subdivisions."""
        scope = "plant_integration"
        self.counts[scope] = self.counts.get(scope, 0) + 1
        try:
            finer = before
            for _ in range(8):
                finer = model.step(finer, command, dt / 8)
            gap = np.max(np.abs((after - finer) / STATE_SCALE))
        except PROBE_ERRORS:
            gap = np.nan
        return self._record(scope, {"plant_state_gap": gap})

    def summary(self):
        return dict(
            counts=self.counts,
            min_vx_mps=self.vx_min,
            peak=self.peak,
            warnings=self.warning_counts,
        )

    def prediction(self, problem, packet, dense_samples):
        self.reset()
        warnings = []

        def check(scope, time, state, command, curvature, *, stage_index=None, **kwargs):
            values = self.observe(scope, state, command, curvature, **kwargs)
            if values:
                warnings.append(
                    dict(
                        scope=scope,
                        time_from_origin_ns=round(time * 1e9),
                        severity="warning",
                        stage_index=stage_index,
                        vx_mps=float(state[0]),
                        progress_m=float(state[4]),
                        values=values,
                    )
                )

        stage_offsets = (np.arange(8)[:, None] + np.array([0, 0.5, 0.5, 1])).ravel() * STEP_S
        for time, state, command, curvature in zip(
            packet.timestamps[:-1], packet.states[:-1], packet.controls, packet.curvatures
        ):
            check("shooting", time, state, command, curvature, shooting=True)
            _, stages = problem.transition(state, command, curvature)
            for index, (offset, stage) in enumerate(zip(stage_offsets, np.asarray(stages).T)):
                check("stage", time + offset, stage, command, curvature, stage_index=index)
        check(
            "terminal",
            packet.timestamps[-1],
            packet.states[-1],
            packet.controls[-1],
            packet.curvatures[-1],
        )
        for time, (state, command, _) in zip(packet.gain_times, dense_samples, strict=True):
            i = min(
                int(np.searchsorted(packet.timestamps, time + TOL, side="right")) - 1,
                len(packet.controls) - 1,
            )
            check("dense_local", time, state, command, packet.curvature(time))
            remaining = time - packet.timestamps[i]
            lengths = np.zeros(8)
            for j in range(len(lengths)):
                if remaining <= TOL:
                    break
                lengths[j] = min(remaining, STEP_S)
                remaining -= lengths[j]
            check(
                "dense_interpolation",
                time,
                state,
                command,
                packet.curvature(time),
                dense=(packet.states[i], lengths),
            )
        return dict(summary=self.summary(), warnings=warnings)
