import json
import sys
import slipx
mode = sys.argv[1]
assert hasattr(slipx.DriveInput, 'apex_stage_trace') == (mode == "patched")
setup = slipx.load_reference_car()
params = setup.params_for_tier(slipx.Tier.L2_DoubleTrack)
model = slipx.VehicleModel.create(slipx.Tier.L2_DoubleTrack, params)
rows = []
cases = (
    (0.001, 3.1, 0., 0., 0., 0., 1.5),
    (0.000713511, 3.7, .2, 1.5, .07, .13, 1.1),
    (0.0005, 2.8, -1., 0., .12, .12, -3.),
)
for dt, vx, vy, r, actual_delta, desired_delta, a_cmd in cases:
    state = slipx.VehicleState()
    state.vel_body = slipx.Vec3(vx, vy, 0)
    state.rates = slipx.Vec3(0, 0, r)
    state.pos = slipx.Vec3(15., 0.045, 0)
    state.yaw = .123
    state.steer = actual_delta
    state.soc = .9785
    state.omega_w = [vx / params.wheel_radius] * 4
    state.alpha_lag = [.052, .025, -.014, .027]
    control = slipx.DriveInput(desired_delta, a_cmd)
    diag = slipx.StepDiagnostics()
    if mode == "patched":
        control.apex_stage_trace = True
    model.step(state, control, dt, diag)
    if mode == "patched":
        assert len(diag.apex_stages) == 5 and diag.apex_status.name == "ok"
    rows.append([state.vx, state.vy, state.yaw_rate, state.pos.x, state.pos.y, state.yaw,
                 state.steer, state.steer_rate, state.soc, state.pack_v,
                 state.alpha_lag, state.omega_w, diag.fx, diag.fy, diag.fz,
                 diag.ax, diag.ay, diag.drive_torque, diag.pack_current])
print(json.dumps(rows, allow_nan=False))
