"""Single-step and algebraic checks. No scripted traces or controller calls."""

import pytest
import slipx

from .cases import CASES, StraightChart
from .plant import FORCE_TOL_N, MODE_A, MODE_B, PlantFailure, SlipXPlant


def test_force_probe_finds_feasible_saturated_sample_and_preserves_state():
    case = CASES["combined"]
    plant = SlipXPlant(StraightChart(), MODE_A)
    initial = plant.reset(case.initial, steer=case.steer)
    result = plant.force_probe((case.steer, -3))
    assert result["status"] == "ok"
    assert any(result["saturated"])
    assert abs(result["body_fx"] - (-10.5)) <= FORCE_TOL_N
    assert plant.truth == initial
    assert plant.time_ns == 0


def test_rejections_preserve_state_and_have_no_accepted_diagnostic():
    for name in ("unavailable", "low_speed"):
        case = CASES[name]
        plant = SlipXPlant(StraightChart(), MODE_A)
        initial = plant.reset(case.initial, steer=case.steer)
        command = case.commands[0][1:]
        with pytest.raises(PlantFailure, match=case.expected) as failure:
            plant.advance(command, 1_000_000)
        assert failure.value.trials[-1]["stages"][-1]["status"] == case.expected
        assert plant.time_ns == 0 and plant.truth == initial
        with pytest.raises(PlantFailure, match="no_diagnostics"):
            plant.diagnostics(initial, command)


def test_stock_instrumentation_matches_raw_stock_step():
    p = SlipXPlant(StraightChart(), MODE_B)
    initial = p.reset((3.7, 0.2, 1.5, 0.01, 10, 0.085), steer=0.07)
    stock_state = p._state.copy()
    diagnostics = slipx.StepDiagnostics()
    p.model.step(stock_state, slipx.DriveInput(0.13, 1.1), 0.000713511, diagnostics)
    endpoint = p.step(initial, (0.13, 1.1), 0.000713511)
    result = p.diagnostics(endpoint, (0.13, 1.1))
    assert result["end_ns"] == 713_511
    assert result["world"] == (stock_state.pos.x, stock_state.pos.y, stock_state.yaw)
    assert endpoint[:3] == (stock_state.vx, stock_state.vy, stock_state.yaw_rate)
    assert result["algebraic_wheel_speed_radps"] == stock_state.omega_w
    assert result["substeps"][0]["drive_torque_nm"] == diagnostics.drive_torque
    assert result["substeps"][0]["stages"][-1]["fx"] == diagnostics.fx
    assert result["substeps"][0]["stages"][-1]["fy"] == diagnostics.fy
    assert result["substeps"][0]["stages"][-1]["fz"] == diagnostics.fz


def test_mode_a_substep_endpoint_reads_realized_force_and_rate():
    plant = SlipXPlant(StraightChart(), MODE_A)
    start = plant.reset((3, 0, 0, 0, 10, 0))
    command = (0.12, 1.5)
    final = plant.step(start, command, .001)
    data = plant.diagnostics(final, command)
    stages = data["substeps"][0]["stages"]
    assert [row["fraction"] for row in stages] == [0, .5, .5, 1, 1]
    assert max(abs(row["body_fx"] - 5.25) for row in stages) <= FORCE_TOL_N
    assert [row["steer"] for row in stages] == [0, .0005, .0005, .001, .001]
    assert data["substeps"][0]["drive_torque_nm"] is None
    assert data["pack_v"] is None
    with pytest.raises(PlantFailure, match="stale"):
        plant.step(start, command, .001)


def test_input_and_projection_guards():
    plant = SlipXPlant(StraightChart(), MODE_A)
    with pytest.raises(PlantFailure, match="invalid_initial_state"):
        plant.reset((float("nan"), 0, 0, 0, 10, 0))
    start = plant.reset((3, 0, 0, 0, 10, 0))
    with pytest.raises(PlantFailure, match="command_outside"):
        plant.step(start, (0.401, 1), .001)
    with pytest.raises(PlantFailure, match="off_nanosecond_grid"):
        plant.step(start, (0, 0), .0000000025)
    with pytest.raises(PlantFailure, match="invalid_event_interval"):
        plant.step(start, (0, 0), .005000001)
    assert plant.time_ns == 0
