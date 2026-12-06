"""Optimizer-free public API, true100 chronology, finite reference and transport gates."""

import copy
import json
import runpy
import socket
import threading
from pathlib import Path

import numpy as np
import pytest

from apex.control.mpc.preview import make_preview
from apex.sim_ready.timing import GENUINE
from apex.sim_ready.v2.actuator import NativeLatchAdapter
from apex.sim_ready.v2.reference import ExternalReference
from apex.sim_ready.v2.transport import Client, serve_once
from apex.sim_ready.v2.wire import InterfaceError, strict_loads

ROOT = Path(__file__).resolve().parents[2]
EX = runpy.run_path(str(ROOT / "examples/sim_ready/v2/scripted_session.py"))


@pytest.fixture(autouse=True)
def no_optimizer(monkeypatch):
    import casadi

    monkeypatch.setattr(casadi, "nlpsol", lambda *a, **k: pytest.fail("OPTIMIZER_PROHIBITED"))


@pytest.fixture
def server_ready(monkeypatch):
    event = threading.Event()
    original = socket.socket.listen

    def listen(sock, *args, **kwargs):
        result = original(sock, *args, **kwargs)
        event.set()
        return result

    monkeypatch.setattr(socket.socket, "listen", listen)
    return event


@pytest.fixture
def ready(tmp_path):
    control, evidence, reference = EX["make_control"](tmp_path / "evidence")
    assert control.load_reference(reference)["status"] == "REFERENCE_LOADED"
    adapter = NativeLatchAdapter(EX["ScriptedEndpoint"]())
    sample = EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
    initialized = control.initialize(sample, {"delta": 0, "a_cmd": 0})
    assert initialized["status"] == "STARTUP_PREPOSITION_REQUIRED", initialized
    report = adapter.apply(initialized["output"], prelaunch_wall_seconds=0.001)
    assert control.report_application(report)["status"] == "APPLICATION_RECORDED"
    assert control.enable()["status"] == "ENABLED"
    yield control, evidence, reference, adapter
    evidence = control.evidence
    if not evidence.finished:
        control.close()
        evidence.finalize({"status": "SCRIPTED_TEST"})


def cycle(control, adapter, index, *, state=None):
    sample = EX["feedback"](
        state or (2, 0, 0, 0, 2 * index / 100, 0), index / 100, index, control.configuration
    )
    result = control.step(sample)
    assert result["status"] == "VALID_NOMINAL", result
    report = adapter.apply(result["output"])
    result = control.report_application(report)
    assert result["status"] == "APPLICATION_RECORDED", result
    return report


def test_complete_public_session_and_evidence(tmp_path):
    result = EX["run"](tmp_path / "full")
    assert result["status"] == "PASS"
    directory = tmp_path / "full"
    for name in (
        "manifest.json",
        "summary.json",
        "feedback.csv",
        "truth.csv",
        "commands.csv",
        "preparations.jsonl",
        "packets.npz",
        "packet_index.json",
        "handoffs.jsonl",
        "tracking.csv",
        "prediction_errors.csv",
        "timing.csv",
        "events.jsonl",
    ):
        assert (directory / name).is_file()
    summary = json.loads((directory / "summary.json").read_text())
    assert summary["feedback_records"] == 32
    assert summary["truth_records"] == 0
    assert summary["prediction_censored"] > 0
    events = [json.loads(x) for x in (directory / "events.jsonl").read_text().splitlines()]
    for now in (0.2, 0.3):
        at = [x for x in events if x.get("time") == now]
        operations = [x["operation"] for x in at]
        assert (
            operations.index("completion")
            < operations.index("propose")
            < operations.index("prepare")
        )
    with np.load(directory / "packets.npz") as packets:
        assert packets["p1_timestamps"][0] == 0.2
        assert packets["p1_source_sampled_state"][4] == 0.2


def test_odd_tick_feedback_application_and_release(ready):
    control, evidence, reference, adapter = ready
    cycle(control, adapter, 0)
    cycle(control, adapter, 1)
    assert control.module.session.timing_mode == GENUINE
    assert control.module.last_application == 0.01
    # Existing urgent latch can request on an odd genuine100 event.
    control.module.session.components.urgent.pending = True
    cycle(control, adapter, 2)
    assert control.pending.release_time == 0.02
    for index in range(3, 11):
        cycle(control, adapter, index)
    assert control.pending.release_time == 0.02
    assert any(event.status == "MISSED_RELEASE" for event in control.module.session.events)
    assert control.module.session.buffer.active_plan_id == 0
    for index in range(11, 13):
        cycle(control, adapter, index)
    assert control.module.session.buffer.active_plan_id == 1


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "stale",
        "future",
        "reordered",
        "clock",
        "frame",
        "track",
        "unhealthy",
        "unknown_health",
        "nan",
        "bool",
        "conflicting",
    ],
)
def test_feedback_rejection(ready, fault):
    control, _, _, adapter = ready
    cycle(control, adapter, 0)
    sample = EX["feedback"]((2, 0, 0, 0, 0.02, 0), 0.01, 1, control.configuration)
    if fault == "missing":
        sample["valid_time"] = sample["event_time"] = sample["arrival_time"] = 0.02
        sample["sample_id"] = 2
    if fault == "stale":
        sample["valid_time"] = 0
    if fault == "future":
        sample["valid_time"] = 0.02
    if fault == "reordered":
        sample["sample_id"] = 0
    if fault in ("clock", "frame", "track"):
        sample[fault + "_id"] = "foreign"
    if fault == "unhealthy":
        sample["health"] = {"valid": False, "status": "degraded"}
    if fault == "unknown_health":
        sample["health"]["localizer_stale"] = True
    if fault == "nan":
        sample["state"]["vx"] = float("nan")
    if fault == "bool":
        sample["state"]["vx"] = True
    if fault == "conflicting":
        sample["valid_time"] = sample["event_time"] = sample["arrival_time"] = 0
        sample["sample_id"] = 0
        sample["state"]["vx"] = 3
    assert control.step(sample)["status"] == "INHIBITED"
    assert control.module.session.buffer.active is None


@pytest.mark.parametrize(
    "fault", ["duplicate", "session", "endpoint", "pair", "id", "time", "speed_only"]
)
def test_application_rejection(ready, fault):
    control, _, _, adapter = ready
    sample = EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
    result = control.step(sample)
    report = adapter.apply(result["output"])
    if fault == "duplicate":
        assert control.report_application(report)["status"] == "APPLICATION_RECORDED"
    if fault == "session":
        report["session"] = "old"
    if fault == "endpoint":
        report["endpoint_id"] = "foreign"
    if fault == "pair":
        report["native_latched"]["delta"] += 0.001
    if fault == "id":
        report["application_id"] += 1
    if fault == "time":
        report["application_time"] += 0.01
    if fault == "speed_only":
        report["disposition"] = "target_speed_latched"
    assert control.report_application(report)["status"] == "INHIBITED"


def test_missing_application_disposition(ready):
    control, _, _, _ = ready
    assert (
        control.step(EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration))["status"]
        == "VALID_NOMINAL"
    )
    assert (
        control.step(EX["feedback"]((2, 0, 0, 0, 0.02, 0), 0.01, 1, control.configuration))[
            "status"
        ]
        == "INHIBITED"
    )


def test_pending_reference_identity_and_replacement(ready):
    control, evidence, reference, adapter = ready
    for index in range(11):
        cycle(control, adapter, index)
    ticket = control.pending
    old = control.reference.sha256
    changed = copy.deepcopy(reference)
    changed["reference_id"] = "new"
    assert control.load_reference(changed)["reasons"] == ["REFERENCE_REPLACEMENT_REQUIRES_RESET"]
    assert control.pending is ticket and control.plan_references[ticket.plan_id]["sha256"] == old
    assert control.withdraw_reference(reference["reference_id"])["status"] == "INHIBITED"
    assert control.pending is None and control.module.session.buffer.active is None


def test_finite_ingestion_preview_and_no_wrap(ready):
    control, _, message, _ = ready
    finite = copy.deepcopy(message)
    finite["reference_id"] = "finite-local"
    finite["samples"] = finite["samples"][:61]
    finite["coverage"] = {"kind": "finite", "start_m": 0, "end_m": finite["samples"][-1]["s_abs_m"]}
    reference = ExternalReference(finite, control.track, frame="map")
    from apex.config import load_vehicle_parameters

    p = load_vehicle_parameters(ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml")
    preview = make_preview(
        control.track, p, reference, 0, horizon=8, dt=0.1, racing_reference=reference
    )
    assert preview.values.shape == (11, 9)
    with pytest.raises(InterfaceError, match="EXHAUSTED"):
        reference.sample(reference.end + 0.001)
    with pytest.raises(InterfaceError, match="EXHAUSTED"):
        make_preview(
            control.track,
            p,
            reference,
            reference.end - 0.1,
            horizon=8,
            dt=0.1,
            racing_reference=reference,
        )


@pytest.mark.parametrize(
    "fault",
    ["scalar_speed", "missing_curvature", "reordered", "corridor", "dynamic", "reverse", "expired"],
)
def test_reference_invalid_or_expired(ready, fault):
    control, _, message, adapter = ready
    ref = copy.deepcopy(message)
    if fault == "scalar_speed":
        ref["semantics"]["velocity"] = "scalar_speed"
    if fault == "missing_curvature":
        del ref["samples"][0]["kappa_ref_1pm"]
    if fault == "reordered":
        ref["samples"][1]["s_abs_m"] = 0
    if fault == "corridor":
        ref["samples"][0]["e_y_ref_m"] = 999
    if fault == "dynamic":
        ref["samples"][0]["a_ref_mps2"] = 1
    if fault == "reverse":
        ref["samples"][0]["vx_ref_mps"] = -1
    if fault == "expired":
        ref["activation"]["valid_until"] = 0.01
        control.reference = ExternalReference(ref, control.track, frame="map")
        cycle(control, adapter, 0)
        assert (
            control.step(EX["feedback"]((2, 0, 0, 0, 0.02, 0), 0.01, 1, control.configuration))[
                "status"
            ]
            == "INHIBITED"
        )
    else:
        assert control.load_reference(ref)["status"] == "REJECTED"


def test_external_close_reset_old_session_rejected(ready):
    control, _, reference, adapter = ready
    old = control.identity()["session"]
    assert control.inhibit("EXTERNAL")["status"] == "INHIBITED"
    assert control.reset()["status"] == "RESET"
    assert control.load_reference(reference)["status"] == "REFERENCE_LOADED"
    initial = EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
    result = control.initialize(initial, {"delta": 0, "a_cmd": 0})
    assert result["status"] == "STARTUP_PREPOSITION_REQUIRED"
    assert control.identity()["session"] != old
    report = adapter.apply(result["output"], prelaunch_wall_seconds=0)
    report["session"] = old
    assert control.report_application(report)["status"] == "INHIBITED"


def test_truth_is_observation_only_and_original_prediction_censoring(ready):
    control, evidence, _, adapter = ready
    for index in range(11):
        evidence.truth(
            index / 100, (2, 0, 0, 0, 2 * index / 100, 0), provenance="SCRIPTED_TRUTH_ONLY"
        )
        cycle(control, adapter, index)
    assert control.current.state[4] == 0.2
    evidence.finalize({"status": "SCRIPTED_TEST"})
    summary = json.loads((evidence.directory / "summary.json").read_text())
    assert summary["prediction_observed"] > 0 and summary["prediction_censored"] > 0
    assert summary["metrics"]["localization_rms"]["s_abs"] == 0


def test_actuator_target_speed_is_incompatible():
    class Endpoint:
        capabilities = {"input": "target_speed", "exact_latch_observation": False}

    with pytest.raises(InterfaceError, match="INCOMPATIBLE"):
        NativeLatchAdapter(Endpoint())


def test_bounded_transport_without_numerical_imports(tmp_path, ready, server_ready):
    control, _, _, _ = ready
    import tempfile

    directory = Path(tempfile.mkdtemp(prefix="apex-v2-ipc-", dir="/private/tmp"))
    path = directory / "control.sock"
    errors = []

    def serve():
        try:
            serve_once(path, control, timeout=2, max_seconds=3)
        except Exception as error:
            errors.append(error)

    worker = threading.Thread(target=serve)
    worker.start()
    assert server_ready.wait(2), errors
    client = Client(path, timeout=2)
    assert client.call("identity")["module"] == "APEXControl"
    assert client.call("diagnostics")["enabled"]
    assert client.call("close", "TEST_END")["status"] == "CLOSED"
    client.close()
    worker.join(3)
    assert not worker.is_alive() and not errors and not path.exists()
    directory.rmdir()


@pytest.mark.parametrize("message", [b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}'])
def test_strict_json_rejects_ambiguous_wire(message):
    with pytest.raises(InterfaceError):
        strict_loads(message)


def test_public_reference_snapshots_cannot_change_bindings(ready):
    control, _, _, adapter = ready
    expected = control.reference.sha256
    control.identity()["reference"]["sha256"] = "changed"
    for index in range(11):
        sample = EX["feedback"](
            (2, 0, 0, 0, 2 * index / 100, 0), index / 100, index, control.configuration
        )
        result = control.step(sample)
        assert result["status"] == "VALID_NOMINAL"
        result["output"]["reference"]["sha256"] = "changed"
        assert (
            control.report_application(adapter.apply(result["output"]))["status"]
            == "APPLICATION_RECORDED"
        )
    control.diagnostics()["pending_reference"]["sha256"] = "changed"
    assert control.plan_references[1]["sha256"] == expected
    assert control.reference.manifest["sha256"] == expected
    with pytest.raises(AttributeError):
        control.reference.sha256 = "changed"


def test_recurring_failed_result_is_private_until_availability(ready):
    control, evidence, _, adapter = ready
    for index in range(10):
        cycle(control, adapter, index)
    control.module.session.components.planner.fail = True
    cycle(control, adapter, 10)
    assert control.pending.available_time == 0.2
    assert control.module.session.buffer.active_plan_id == 0
    assert control.last_completion is None
    for index in range(11, 20):
        cycle(control, adapter, index)
        assert control.module.session.buffer.active_plan_id == 0
    cycle(control, adapter, 20)
    assert control.last_completion["status"] == "REJECTED"
    assert control.module.session.buffer.active_plan_id == 0
    assert not control.inhibited


def test_public_finite_preparation_preserves_identity_and_rejected_packet(tmp_path):
    for count, expected in ((61, "STARTUP_PREPOSITION_REQUIRED"), (21, "INHIBITED")):
        control, evidence, message = EX["make_control"](tmp_path / str(count))
        message["reference_id"] = "finite-" + str(count)
        message["samples"] = message["samples"][:count]
        message["coverage"] = {
            "kind": "finite",
            "start_m": 0,
            "end_m": message["samples"][-1]["s_abs_m"],
        }
        assert control.load_reference(message)["status"] == "REFERENCE_LOADED"
        initial = EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
        result = control.initialize(initial, {"delta": 0, "a_cmd": 0})
        assert result["status"] == expected, result
        assert evidence.packet_index[0]["reference"]["sha256"] == control.reference.sha256
        assert len(evidence.estimates) == 1
        assert "feedback_received" in (evidence.directory / "events.jsonl").read_text()
        if expected == "INHIBITED":
            assert evidence.packet_index[0]["disposition"] == "REJECTED"
            # Startup rejects immediately because its declared availability is zero.
            assert any(event.status == "REJECTED" for event in control.module.session.events)
        control.close()
        evidence.finalize({"status": "SCRIPTED_FINITE_REFERENCE_TEST"})


def test_pending_diagnostics_is_json_serializable(ready):
    control, _, _, adapter = ready
    for index in range(11):
        cycle(control, adapter, index)
    assert (
        json.loads(json.dumps(control.diagnostics()))["execution"]["pending"]["release_time"] == 0.1
    )


def test_portable_client_has_no_native_imports():
    import ast
    import subprocess
    import sys

    for name in ("wire.py", "transport.py", "actuator.py"):
        ast.parse((ROOT / "src/apex/sim_ready/v2" / name).read_text(), feature_version=(3, 10))
    result = subprocess.run(
        [
            sys.executable,
            "-P",
            "-S",
            "-c",
            "import sys;sys.path.insert(0," + repr(str(ROOT / "src")) + ");"
            "import apex.sim_ready.v2.transport, apex.sim_ready.v2.actuator;"
            "assert not any(x in sys.modules for x in ('numpy','scipy','casadi'));"
            "print('STDLIB_ONLY')",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "STDLIB_ONLY" in result.stdout


def test_evidence_budget_fault_revokes_authority(ready):
    control, evidence, _, _ = ready
    evidence.max_bytes = evidence.bytes + 1
    result = control.step(EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration))
    assert result["status"] == "INHIBITED"
    assert control.module.session.buffer.active is None
    evidence.max_bytes = 134217728


def test_reset_rotates_truth_and_prediction_epochs(ready):
    control, evidence, _, _ = ready
    evidence.truth(0, (2, 0, 0, 0, 0, 0), provenance="SCRIPTED_FIRST")
    original = evidence.directory
    assert control.reset()["status"] == "RESET"
    assert evidence.finished
    assert control.evidence.directory.is_relative_to(original / "epochs")
    control.evidence.truth(0, (2, 0, 0, 0, 0, 0), provenance="SCRIPTED_SECOND")
    assert len(control.evidence.truth_rows) == 1


def test_spatially_varying_velocity_preserved_without_api_or_configuration_change(ready):
    control, _, message, _ = ready
    varied = copy.deepcopy(message)
    varied["reference_id"] = "SCRIPTED_VARIABLE_VX_FORMAT_TEST"
    for row in varied["samples"]:
        row["vx_ref_mps"] = float(1 + 0.05 * np.sin(row["s_abs_m"]))
    reference = ExternalReference(varied, control.track, frame="map")
    assert reference.message()["samples"] == varied["samples"]
    from apex.config import load_vehicle_parameters

    parameters = load_vehicle_parameters(
        ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
    )
    preview = make_preview(
        control.track, parameters, reference, 0, horizon=8, dt=0.1, racing_reference=reference
    )
    assert np.ptp(preview.values[3]) > 0.02
    for station, vx in zip(preview.progress, preview.values[3]):
        assert vx == reference.sample(station)["v_ref_mps"]
    assert control.configuration["configuration_id"] == "v1-levine-100hz-10hz-fixed100ms"
    assert all(row["vx_ref_mps"] == 1 for row in message["samples"])


@pytest.mark.parametrize("malformed", [False, True])
def test_full_transport_cycle_and_failure_evidence(tmp_path, malformed, server_ready):
    import tempfile

    control, evidence, reference = EX["make_control"](tmp_path / "evidence")
    directory = Path(tempfile.mkdtemp(prefix="av2-", dir="/private/tmp"))
    path = directory / "control.sock"
    errors = []

    def serve():
        try:
            serve_once(path, control, timeout=3, max_seconds=5)
        except Exception as error:
            errors.append(error)

    worker = threading.Thread(target=serve)
    worker.start()
    assert server_ready.wait(2), errors
    client = Client(path, timeout=3)
    adapter = NativeLatchAdapter(EX["ScriptedEndpoint"]())
    assert client.call("load_reference", reference)["status"] == "REFERENCE_LOADED"
    initial = EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
    startup = client.call("initialize", initial, {"delta": 0, "a_cmd": 0})
    assert (
        client.call(
            "report_application", adapter.apply(startup["output"], prelaunch_wall_seconds=0)
        )["status"]
        == "APPLICATION_RECORDED"
    )
    assert client.call("enable")["status"] == "ENABLED"
    for index in range(3):
        sample = EX["feedback"](
            (2, 0, 0, 0, 2 * index / 100, 0), index / 100, index, control.configuration
        )
        response = client.call("step", sample)
        assert response["status"] == "VALID_NOMINAL"
        assert "preparation_completion" in response
        assert (
            client.call("report_application", adapter.apply(response["output"]))["status"]
            == "APPLICATION_RECORDED"
        )
    if malformed:
        client.socket.sendall(
            b'{"schema":"apex.control/2","request_id":999,"method":"identity","args":[]}\n'
        )
    else:
        assert client.call("close", "SCRIPTED_TRANSPORT_END")["status"] == "CLOSED"
    client.close()
    worker.join(4)
    assert not worker.is_alive() and not path.exists()
    if malformed:
        assert errors and "TRANSPORT_REQUEST_IDENTITY" in str(errors[0])
        assert control.inhibited.startswith("TRANSPORT_FAILURE")
        events = (evidence.directory / "events.jsonl").read_text()
        assert "TRANSPORT_REQUEST_IDENTITY" in events
    else:
        assert not errors
    evidence.finalize({"status": "SCRIPTED_TRANSPORT_TEST"})
    directory.rmdir()


def test_configuration_rejects_unsupported_coordinate_frame(ready):
    from apex.sim_ready.v2.control import APEXControl

    control, evidence, _, _ = ready
    configuration = dict(control.configuration)
    configuration["frame_id"] = "rear_axle"
    with pytest.raises(InterfaceError, match="CONFIGURATION_DOMAIN"):
        APEXControl(configuration, track=control.track, factory=control.factory, evidence=evidence)


def test_translated_gym_report_cannot_overwrite_exact_input_history(ready):
    from apex.sim_ready.v2.gym_adapter import GymProfile, UpstreamGymAdapter

    control, evidence, _, _ = ready
    profile = GymProfile.from_message(
        json.loads(
            (ROOT / "configs/sim_ready/v2/corrective/upstream_reference_profile.json").read_text()
        )
    )
    sample = EX["feedback"]((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
    result = control.step(sample)
    previous = control.module.applied
    report = UpstreamGymAdapter(profile).apply(result["output"])
    assert report["command"] is None and "native_latched" not in report
    result = control.report_application(report)
    assert result["status"] == "INHIBITED"
    assert result["reasons"] == ["GYM_TRANSLATED_INPUT_HISTORY_NOT_AUTHORIZED"]
    assert control.module.applied == previous and control.module.session.buffer.active is None
    assert (
        "INCOMPATIBLE_TRANSLATED_INPUT_HISTORY"
        in (evidence.directory / "actuator.jsonl").read_text()
    )
