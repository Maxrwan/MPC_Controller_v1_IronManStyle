"""SDK-only optimizer-free checks on the source bundle and affine owner boundary."""

import socket
import struct
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

SDK = Path(__file__).resolve().parents[2] / "tools/m1_simulation_sdk"
sys.path.insert(0, str(SDK))
from _apex_sdk.composition import admit_reference, graph_identity, make_problem  # noqa: E402
from _apex_sdk.exploratory import NumericalDiagnostics  # noqa: E402
from _apex_sdk.integrity import digest, read_manifest  # noqa: E402
from _apex_sdk.preparation import (  # noqa: E402
    CapturedBackend,
    RecordedIpopt,
    binary,
    steering_bounds,
    steering_rows,
)
from _apex_sdk.qualification import NumericalNeighborhood, reference_screen  # noqa: E402
from _apex_sdk.session import Simulation  # noqa: E402
from apex_sdk_ipc import ProtocolError, receive, send  # noqa: E402

from apex.control.m1.ports import stamp  # noqa: E402
from apex.control.m1.prepare import steering_rows as frozen_steering_rows  # noqa: E402
from apex.control.mpc.problem import MPCProblem  # noqa: E402
from apex.optimization.base import NLPRequest, SolverResult  # noqa: E402
from apex.physics_v2.config import load_configuration  # noqa: E402

ORIGIN_NS = 10_000_000


class RejectingFixture:
    def __init__(self, problem):
        self.problem = problem

    def solve(self, request):
        return SolverResult(False, "SDK_TEST_NO_NUMERICAL_SOLVE")


def hold_report():
    return dict(time_ns=ORIGIN_NS, application_id=0, native_latched=dict(delta=0.0, a_cmd=0.0))


def ground_truth(now, *, seq=0, vx=1):
    return dict(
        schema="apex.control/2",
        sample_id=seq,
        valid_time=now / 1e9,
        arrival_time=now / 1e9,
        event_time=now / 1e9,
        clock_id="nominal-simulation",
        frame_id="map",
        track_id="levine",
        state=dict(vx=vx, vy=0, r=0.038, e_psi=0.25, s_abs=8.0, e_y=-0.11),
        health=dict(valid=True, status="healthy"),
    )


@pytest.fixture
def fresh():
    sessions = []

    def open_fixture(**kwargs):
        session = Simulation(
            now_ns=ORIGIN_NS, epoch="fixture", _solver_factory=RejectingFixture, **kwargs
        )
        sessions.append(session)
        return session

    yield open_fixture
    for session in sessions:
        session.close(1_000_000_000)


def test_protected_assets_graph_and_reference():
    manifest = read_manifest()
    assert all(digest(SDK / p) == sha for p, sha in manifest["files"].items())
    params, tire, _, _ = load_configuration(SDK / "_apex_sdk/assets/vehicle.json")
    expected = (
        3.74,
        0.04712,
        0.3302,
        0.15875,
        0.17145,
        0.074,
        94.27424262155307,
        100.94891169196731,
        1.0489,
    )
    fields = (
        "mass",
        "yaw_inertia",
        "wheelbase",
        "lf",
        "lr",
        "cg_height",
        "front_cornering_stiffness",
        "rear_cornering_stiffness",
        "tire_road_friction_coefficient",
    )
    assert tuple(getattr(params, field) for field in fields) == expected
    problem = make_problem(params, tire)
    assert graph_identity(problem) == manifest["prediction"]
    assert manifest["prediction"]["layout"] == [88, 123, 642]
    track, ref, clearance = admit_reference()
    assert clearance > 0.3 and np.all(ref.table[:, -1] == 1)
    assert ref.sample(8.0) == pytest.approx(ref.sample(8.0 + ref.length))
    assert ref.manifest["driving_approved"] is False
    assert reference_screen(problem.model, track, ref)["samples"] == 915
    assert problem.config.minimum_speed == 0.5 and params.maximum_speed == 6.0
    with pytest.raises(ValueError, match="NEIGHBORHOOD"):
        NumericalNeighborhood(problem.model).observe(
            [0.5, 0.0, 0.0, 0.0, 8.0, 0.0], [0.0, 0.0], 0.0
        )


def test_exploratory_warnings_do_not_enforce_historical_speed_floor():
    params, tire, _, _ = load_configuration(SDK / "_apex_sdk/assets/vehicle.json")
    problem = make_problem(params, tire)
    probe = NumericalDiagnostics(problem.model, prediction=True)
    state = [0.5, 0.0, 0.0, 0.0, 8.0, 0.0]
    warnings = probe.observe("stage", state, [0.0, 0.0], 0.0)
    assert warnings["fast_rk4_gain"] > 1.0
    assert warnings["sensitivity_gap"] > 0.05
    assert probe.summary()["min_vx_mps"]["stage"] == 0.5
    assert probe.summary()["warnings"]["stage"]["fast_rk4_gain"] == 1


def test_refinement_preserves_common_bounds_and_steering():
    params, tire, _, _ = load_configuration(SDK / "_apex_sdk/assets/vehicle.json")
    fine = make_problem(params, tire)
    coarse = MPCProblem(params, replace(fine.config, substeps=4), prediction_model=fine.model)
    assert len(coarse.lbg) == 386
    np.testing.assert_array_equal(coarse.lbx, fine.lbx)
    np.testing.assert_array_equal(coarse.ubx, fine.ubx)
    c = np.r_[0:54, *(np.arange(54 + n * 41, 63 + n * 41) for n in range(8)), 382:386]
    f = np.r_[0:54, *(np.arange(54 + n * 73, 63 + n * 73) for n in range(8)), 638:642]
    np.testing.assert_array_equal(coarse.lbg[c], fine.lbg[f])
    np.testing.assert_array_equal(coarse.ubg[c], fine.ubg[f])
    np.testing.assert_array_equal(f[58:130:9], steering_rows(fine))
    np.testing.assert_array_equal(c[58:130:9], frozen_steering_rows(coarse))
    old = fine.ubg.copy()
    with steering_bounds(fine, 0.02295):
        assert fine.ubg[58] == 0.02295
        np.testing.assert_allclose(fine.ubg[steering_rows(fine)[1:]], 0.09)
    np.testing.assert_array_equal(fine.ubg, old)


def test_failed_backend_capture_preserves_original_result_and_inputs():
    class Failed:
        def __call__(self, **options):
            self.applied = options
            return {"f": 17.0, "g": np.full(642, 3.0), "x": np.arange(88.0)}

        def stats(self):
            return {
                "success": False,
                "return_status": "Maximum_Iterations_Exceeded",
                "iter_count": 100,
                "iterations": {"inf_pr": [3.0]},
            }

    params, tire, _, _ = load_configuration(SDK / "_apex_sdk/assets/vehicle.json")
    solver = object.__new__(RecordedIpopt)
    solver.problem = make_problem(params, tire)
    source = Failed()
    solver.backend = CapturedBackend(source)
    solver.options = {"ipopt.max_iter": 100}
    req = NLPRequest(np.ones(88), np.ones(123))
    with steering_bounds(solver.problem, 0.02295):
        result = solver.solve(req)
        assert solver.problem.ubg[58] == 0.02295
        assert solver.evidence["ubg"] == binary(solver.problem.ubg)
    assert not result.success and result.solution is None
    assert solver.evidence["native_result"]["x"] == binary(np.arange(88.0))
    assert solver.evidence["initial"] == binary(source.applied["x0"])
    assert solver.evidence["parameters"] == binary(source.applied["p"])
    assert solver.evidence["statistics"]["iterations"] == 100


def test_length_prefixed_protocol_and_duplicate_fields():
    left, right = socket.socketpair()
    with left, right:
        send(left, {"op": "tick", "seq": 1})
        assert receive(right) == {"op": "tick", "seq": 1}
        raw = b'{"seq":0,"seq":1}'
        left.sendall(struct.pack("!I", len(raw)) + raw)
        with pytest.raises(ProtocolError, match="malformed frame"):
            receive(right)


def test_truth_provenance_and_no_synthetic_hold(fresh):
    session = fresh()
    with pytest.raises(ValueError, match="GROUND_TRUTH_SOURCE_UNAVAILABLE"):
        session.observe_ground_truth(ground_truth(ORIGIN_NS), ORIGIN_NS)
    with pytest.raises(ValueError, match="STARTUP_ENDPOINT_READBACK"):
        session.observe_startup_hold(dict(hold_report(), time_ns=0), ORIGIN_NS)
    session.observe_startup_hold(hold_report(), ORIGIN_NS)
    wrong = dict(ground_truth(ORIGIN_NS), valid_time=0.0)
    with pytest.raises(ValueError, match="STALE_FUTURE"):
        session.observe_ground_truth(wrong, ORIGIN_NS)
    assert session.observe_ground_truth(ground_truth(ORIGIN_NS, vx=0.49), ORIGIN_NS)
    assert session.service(ORIGIN_NS) is None
    assert session.diagnostics()["status"] == "STATE_SPEED_DOMAIN"
    assert session.next_event_ns() is None


def test_missing_fractional_service_revokes_epoch(fresh):
    session = fresh()
    session.observe_startup_hold(hold_report(), ORIGIN_NS)
    assert session.observe_ground_truth(ground_truth(ORIGIN_NS), ORIGIN_NS)
    assert session.service(ORIGIN_NS) is None
    assert session.next_event_ns() == ORIGIN_NS + 143_000_000
    with pytest.raises(ValueError, match="REQUIRED_EVENT_SKIPPED"):
        session.service(session.next_event_ns() + 1)
    assert session.next_event_ns() is None
    assert session.diagnostics()["status"] == "CLOSED"


def test_localization_typed_delay_and_reset(fresh):
    session = fresh(feedback_source="localization")
    session.observe_startup_hold(hold_report(), ORIGIN_NS)
    message = SimpleNamespace(
        header=SimpleNamespace(frame_id="map", stamp=stamp(ORIGIN_NS)),
        schema_version="apex-state-estimate/1.1",
        track_id="levine",
        track_hash="a44e46d238cf50c2",
        sequence_id=0,
        stamp_us=10_000,
        publish_us=12_000,
        valid_for_ms=8,
        mode=2,
        flags=0,
        vx_mps=1.0,
        vy_mps=0.0,
        r_radps=0.038,
        e_psi_rad=0.25,
        s_abs_m=8.0,
        e_y_m=-0.11,
    )
    now = ORIGIN_NS + 3_000_000
    with pytest.raises(ValueError, match="SOURCE_OR_CLOCK"):
        session.observe_estimate(message, now, clock_id="wall")
    assert session.observe_estimate(message, now, clock_id="nominal-simulation")
    assert session.service(now) is None
    assert session.next_event_ns() is None  # DEGRADED cannot start the controller
    assert not session.observe_estimate(message, now, clock_id="nominal-simulation")
    message.sequence_id = 1
    message.header.stamp = stamp(ORIGIN_NS + 1_000_000)
    message.stamp_us = 11_000
    assert not session.observe_estimate(
        message, ORIGIN_NS + 9_000_000, clock_id="nominal-simulation"
    )
    session.reset(ORIGIN_NS + 9_000_000)
    with pytest.raises(ValueError, match="EPOCH_CLOSED"):
        session.prepare_application(ORIGIN_NS + 15_000_000)


def test_mutated_asset_detected(tmp_path, monkeypatch):
    import shutil

    from _apex_sdk import integrity

    shutil.copytree(SDK, tmp_path / "sdk", ignore=shutil.ignore_patterns("__pycache__"))
    root = tmp_path / "sdk"
    monkeypatch.setattr(integrity, "ROOT", root)
    data = root / "_apex_sdk/assets/vehicle.json"
    data.write_text(data.read_text().replace("3.74", "3.75"))
    with pytest.raises(ValueError, match="SDK_PROTECTED_FILE_MISMATCH"):
        integrity.verify_installation(installed=False)
