"""L2 plant composition. Controller, scheduler and native receipts live outside this module."""

from math import atan2, cos, hypot, isfinite, sin
from pathlib import Path

import slipx

from apex.coordinates.frenet import GlobalPose, frenet_to_global, project_pose
from apex.models.frenet import frenet_rates, validated_denominator

NS = 1_000_000_000
MAX_STEP_NS = 1_000_000
EVENT_NS = 5_000_000
FORCE_TOL_N = 1e-6
MODE_A = "A_constrained_body_force"
MODE_B = "B_stock_drivetrain"
WHEELS = ("FL", "FR", "RL", "RR")
STAGE_FIELDS = (
    "fraction", "motion", "steer", "demand", "body_fx", "body_fy", "resistance",
    "yaw_moment", "dvx", "dr", "evaluations", "force_evaluated", "fx", "fy", "fz",
    "fx_max", "fy_max", "alpha", "kappa", "vx_wheel", "alpha_lag", "saturated",
)


class PlantFailure(ValueError):
    """Rejected event. The adapter retains the last committed timestamp and state."""

    def __init__(self, reason, trials=()):
        super().__init__(reason)
        self.reason = reason
        self.trials = trials


def _finite_or_none(value):
    if isinstance(value, list):
        return [_finite_or_none(item) for item in value]
    if isinstance(value, float) and not isfinite(value):
        return None
    return value


def _stage(raw):
    stage = {key: getattr(raw, key) for key in STAGE_FIELDS}
    stage["status"] = raw.status.name
    stage["unloaded"] = [fz <= 0 for fz in raw.fz] if raw.force_evaluated else None
    stage["utilization"] = [
        hypot(fx / cap_x, fy / cap_y) if cap_x > 0 and cap_y > 0 else None
        for fx, fy, cap_x, cap_y in zip(raw.fx, raw.fy, raw.fx_max, raw.fy_max, strict=True)
    ] if raw.force_evaluated else None
    return {key: _finite_or_none(value) for key, value in stage.items()}


class SlipXPlant:
    """Stateful plant with the Workbench step/diagnostics signature and exact ns events."""

    def __init__(self, track, mode, *, max_step_ns=MAX_STEP_NS):
        if mode not in (MODE_A, MODE_B):
            raise ValueError("Select a declared SlipX realization mode")
        if type(max_step_ns) is not int or not 0 < max_step_ns <= MAX_STEP_NS:
            raise ValueError("Invalid maximum SlipX substep")
        if not hasattr(slipx.DriveInput, "apex_force_mode"):
            raise RuntimeError("Build the pinned APEX SlipX extension with the HF-W1 build script")
        self.track = track
        self.mode = mode
        self.max_step_ns = max_step_ns
        car = slipx.load_reference_car()
        self.parameters = car.params_for_tier(slipx.Tier.L2_DoubleTrack)
        self.reference_path = Path(slipx.reference_car_path())
        self.model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, self.parameters)
        self.time_ns = 0
        self.truth = None
        self._last = None

    def reset(self, state, *, steer=0.0):
        """Start with geometric slip angles and no longitudinal slip or electrical history."""
        if len(state) != 6 or not all(map(isfinite, state)) or not isfinite(steer) or abs(steer) > 0.4:
            raise PlantFailure("invalid_initial_state")
        vx, vy, r, epsi, progress, ey = map(float, state)
        world = frenet_to_global(self.track, progress, ey, epsi)
        trial = slipx.VehicleState()
        trial.pos = slipx.Vec3(world.x, world.y, 0)
        trial.yaw = world.psi
        trial.vel_body = slipx.Vec3(vx, vy, 0)
        trial.rates = slipx.Vec3(0, 0, r)
        trial.steer = steer
        trial.soc = 1.0
        trial.pack_v = self.parameters.pack_v_full
        p = self.parameters
        wheel_x = (p.lf, p.lf, -p.lr, -p.lr)
        wheel_y = (p.track_front / 2, -p.track_front / 2, p.track_rear / 2, -p.track_rear / 2)
        wheel_vx = [vx - r * y for y in wheel_y]
        trial.alpha_lag = [
            atan2(vy + r * x, max(speed, p.v_eps)) - (steer if i < 2 else 0)
            for i, (x, speed) in enumerate(zip(wheel_x, wheel_vx, strict=True))
        ]
        trial.omega_w = [speed / p.wheel_radius for speed in wheel_vx]
        projected = self._project(trial, progress)
        if abs(projected[4] - progress) > 1e-6 or abs(projected[5] - ey) > 1e-6:
            raise PlantFailure("initial_projection")
        self._state = trial
        self.truth = projected
        self.time_ns = 0
        self._last = None
        return self.truth

    def _project(self, state, previous_s):
        try:
            pose = GlobalPose(state.pos.x, state.pos.y, state.yaw)
            projected = project_pose(self.track, pose, previous_s_abs=previous_s)
            g = self.track.sample(projected.s_abs)
            denominator = validated_denominator(g.curvature, projected.e_y, projected.s_abs)
            tangent_residual = (pose.x - g.x) * cos(g.heading) + (pose.y - g.y) * sin(g.heading)
            if abs(tangent_residual) > 1e-7 or denominator < 0.2:
                raise PlantFailure("projection_chart")
        except (ValueError, ArithmeticError) as error:
            raise PlantFailure("projection_chart") from error
        return (state.vx, state.vy, state.yaw_rate, projected.e_psi, projected.s_abs, projected.e_y)

    def _input(self, command):
        if len(command) != 2 or not all(map(isfinite, command)):
            raise PlantFailure("invalid_command")
        delta, acceleration = map(float, command)
        if abs(delta) > 0.4 or not -3.0 <= acceleration <= 2.0:
            raise PlantFailure("command_outside_m1_box")
        native = slipx.DriveInput(delta, acceleration)
        native.apex_force_mode = self.mode == MODE_A
        native.apex_stage_trace = True
        return native

    def force_probe(self, command):
        """One algebraic stage at the current steer, with no integration or clock change."""
        if self.mode != MODE_A or self.truth is None:
            raise ValueError("The algebraic force probe requires an initialized mode A plant")
        diagnostics = slipx.StepDiagnostics()
        self.model.step(self._state.copy(), self._input(command), 0.0, diagnostics)
        return _stage(diagnostics.apex_stages[0])

    def advance(self, command, duration_ns):
        if self.truth is None or type(duration_ns) is not int or not 0 < duration_ns <= EVENT_NS:
            raise PlantFailure("invalid_event_interval")
        native = self._input(command)
        trial = self._state.copy()
        request = self.parameters.mass * native.accel_cmd
        substeps = []
        start = self.time_ns
        end = start + duration_ns
        for t in range(start, end, self.max_step_ns):
            duration = min(end - t, self.max_step_ns)
            diagnostics = slipx.StepDiagnostics()
            self.model.step(trial, native, duration / NS, diagnostics)
            substeps.append(dict(
                start_ns=t, duration_ns=duration, stages=[_stage(s) for s in diagnostics.apex_stages],
                status=diagnostics.apex_status.name,
                drive_torque_nm=diagnostics.drive_torque if self.mode == MODE_B
                and diagnostics.apex_status.name == "ok" else None,
                pack_current_a=diagnostics.pack_current if self.mode == MODE_B
                and diagnostics.apex_status.name == "ok" else None,
                esc_saturated=diagnostics.esc_saturated if self.mode == MODE_B
                and diagnostics.apex_status.name == "ok" else None,
            ))
            if diagnostics.apex_status.name != "ok":
                raise PlantFailure(diagnostics.apex_status.name, substeps)
        try:
            truth = self._project(trial, self.truth[4])
            geometry = self.track.sample(self.truth[4])
            epsi, progress, ey = self.truth[3:]
            denominator = validated_denominator(geometry.curvature, ey, progress)
            _, ds, _ = frenet_rates(*self.truth[:3], epsi, geometry.curvature, denominator)
            expected_increment = ds * duration_ns / NS
            if abs(truth[4] - progress - expected_increment) > 0.00025 + 0.2 * abs(expected_increment):
                raise PlantFailure("projection_continuity")
        except PlantFailure as error:
            raise PlantFailure(error.reason, substeps) from error
        event = dict(
            start_ns=start, end_ns=end, mode=self.mode, command=[native.steer_cmd, native.accel_cmd],
            requested_body_force_n=request, substeps=substeps, truth=truth,
            world=(trial.pos.x, trial.pos.y, trial.yaw),
            steer_rad=(trial.steer, trial.steer, 0.0, 0.0),
            steer_rate_radps=max(-self.parameters.steer_rate_max,
                                 min(self.parameters.steer_rate_max, trial.steer_rate)),
            steer_rate_state_radps=trial.steer_rate,
            algebraic_wheel_speed_radps=trial.omega_w,
            pack_v=trial.pack_v if self.mode == MODE_B else None,
            soc=trial.soc if self.mode == MODE_B else None,
        )
        self._state, self.truth, self.time_ns, self._last = trial, truth, end, event
        return event

    def step(self, state, control, dt):
        """Existing Workbench plant convention. Use advance for exact integer-ns journals."""
        if self.truth is None or tuple(state) != self.truth:
            raise PlantFailure("stale_external_plant_state")
        if not isfinite(dt) or abs(dt * NS - round(dt * NS)) > 1e-8:
            raise PlantFailure("off_nanosecond_grid")
        return self.advance(control, round(dt * NS))["truth"]

    def diagnostics(self, state, control):
        if self._last is None or tuple(state) != self.truth or list(control) != self._last["command"]:
            raise PlantFailure("no_diagnostics_for_requested_state_and_command")
        return self._last
