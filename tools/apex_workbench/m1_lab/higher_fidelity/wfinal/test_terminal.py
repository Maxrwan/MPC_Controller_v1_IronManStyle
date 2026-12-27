"""Exercise terminal reporting through the generated HF-FINAL worker."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from .evidence import inspect
from .runner import driver, run_worker_journal, stages


class TerminalPlant:
    """Script only the sampled motion needed to exercise the terminal boundary."""

    def __init__(self, reject_endpoint):
        self.reject_endpoint = reject_endpoint

    def reset(self, state):
        pass

    def latch(self, native, now):
        pass

    def diagnostics(self, state, native):
        return SimpleNamespace(
            front_combined_utilization=0.25, rear_combined_utilization=0.20,
            alpha_f=0.0, alpha_r=0.0, fx_front=0.0, fx_rear=0.0, fyf=0.0, fyr=0.0,
        )

    def step(self, state, native, dt):
        endpoint = state.copy()
        endpoint[4] += state[0] * dt
        if self.reject_endpoint:
            endpoint[0] = 0.9
        return endpoint


def worker_fixture(index, *, reject_endpoint=False, authority=True):
    track = SimpleNamespace(sample=lambda _: SimpleNamespace(left_width=0.5, right_width=0.5))
    reference = SimpleNamespace(
        length=154.76345, track=track,
        sample=lambda _: dict(e_y_ref_m=0.0, e_psi_ref_rad=0.0, v_ref_mps=2.65, kappa_ref_1pm=0.0),
    )
    stage = stages(reference)[index]
    data = driver(stage, reference)
    start = 0.0 if stage.progress_m is None else stage.progress_m - 0.005
    initial_state = np.array([2.5, 0., 0., 0.03, start, 0.02])
    packet = SimpleNamespace(
        plan_id=1, horizon_end_time=10.0, timestamps=[0., 10.], controls=np.zeros((1, 2)),
        sample=lambda _: (initial_state.copy(), None, None),
    )
    session = SimpleNamespace(
        reference=reference, worker=SimpleNamespace(_controller=SimpleNamespace(problem=None)),
        _tracker=SimpleNamespace(), _active=None, _queued=[], _pending=None, _halted=False,
        _activate=lambda _: None, _preparation="fixture", _handoff="fixture", session_id="fixture",
        observe_selection=lambda *_: True, next_service_ns=lambda: None,
        take_publication=lambda *_: True,
    )

    def service(now):
        if authority:
            session._active = packet

    def publication(now):
        proposal = SimpleNamespace(plan_id=1, stamp_ns=now, valid_until_ns=now + 10_000_000,
                                   command=[0., 0.])
        return SimpleNamespace(proposal=proposal, health=SimpleNamespace(nominal_ready=True, reasons=()))

    def exact_port(*args, **kwargs):
        return SimpleNamespace(
            observe_external_latch=lambda *_: True, observe_feedback=lambda *_: True,
            prepare_application=lambda _: {"command": {"delta": 0., "a_cmd": 0.}},
            acknowledge=lambda *args, **kwargs: None,
        )

    session.service = service
    session.publication = publication
    treatment = dict(physics={}, timing={}, disturbance={})
    data.update(
        starting_state=lambda _: initial_state.copy(), installed_assets=lambda: None,
        session_for=lambda *args, **kwargs: session,
        TrackerCapture=lambda _: SimpleNamespace(inspect=lambda *_: {}),
        threadpool_info=lambda: [], threadpool_limits=lambda **kwargs:
            SimpleNamespace(restore_original_limits=lambda: None),
        settings=lambda _: treatment, graph=lambda _: "fixture",
        vehicle_pair=lambda _: (None, None, None), effective_identity=lambda _: {},
        availability=lambda _: lambda _: 0, timing_values=lambda _: (0., 0., "fixture"),
        Disturbance=lambda _: SimpleNamespace(apply=lambda state_ns, state, observation: (state, None),
                                              boundary=lambda _: None),
        ExactNativeSimulationPort=exact_port,
        experiment_plant=lambda *_: TerminalPlant(reject_endpoint),
    )
    return data, stage


def assert_native_json(value):
    """Check the serialized structure recurses through JSON scalar and container types."""
    if isinstance(value, dict):
        assert all(type(key) is str for key in value)
        for entry in value.values():
            assert_native_json(entry)
    elif isinstance(value, list):
        for entry in value:
            assert_native_json(entry)
    else:
        assert type(value) in (bool, int, float, str, type(None))


@pytest.mark.parametrize(
    ("stage_index", "stop_reason", "spatial", "lap_s"),
    [
        (1, "Configured time reached", False, None),
        (2, "Section endpoint crossed", True, None),
        (3, "Lap crossed", True, 0.002),
    ],
)
def test_generated_worker_writes_complete_terminal_summary(tmp_path, stage_index, stop_reason, spatial, lap_s):
    shape, stage = worker_fixture(stage_index)
    raw = tmp_path / "fixture.jsonl"
    returned = run_worker_journal(raw, shape, stage)
    records = [json.loads(line) for line in raw.read_text().splitlines()]
    summary = records[-1]

    assert summary["event"] == "summary"
    assert sum(record["event"] == "summary" for record in records) == 1
    assert all(record["event"] != "run_failed" for record in records)
    assert type(returned["endpoint_reached"]) is bool
    assert type(returned["pending_at_finish"]) is bool
    assert summary == {"event": "summary", **json.loads(json.dumps(returned, allow_nan=False))}
    assert_native_json(summary)
    assert summary["endpoint_reached"] is spatial
    assert summary["simulated_s"] == (0.002 if spatial else 3.0)
    assert summary["stop_reason"] == stop_reason
    assert summary["lap_s"] == lap_s
    assert summary["rms_tracking"] == pytest.approx([0.02, 0.03, 0.15])
    assert summary["activations"] == 1
    assert summary["applications"] == (0 if spatial else 300)
    assert summary["min_reserve_s"] > 0.0

    terminal = records[-2]
    assert_native_json(terminal)
    if spatial:
        assert terminal["event"] == "finish"
        assert terminal["crossing_ns"] == 2_000_000
        assert terminal["endpoint_ns"] == 5_000_000
        assert terminal["endpoint_x"][4] > terminal["target_progress_m"] == stage.progress_m
    else:
        assert terminal["event"] == "state" and terminal["t"] == 3_000_000_000
        assert summary["progress_m"] == pytest.approx(7.5)
        assert all(record["event"] != "finish" for record in records)
    with pytest.raises(FileExistsError):
        run_worker_journal(raw, shape, stage)


def test_generated_worker_retains_terminal_failure_without_summary(tmp_path):
    shape, stage = worker_fixture(2, reject_endpoint=True)
    raw = tmp_path / "failure.jsonl"

    with pytest.raises(RuntimeError, match="TERMINAL_TRACKING_QUALITY_GATE"):
        run_worker_journal(raw, shape, stage)

    records = [json.loads(line) for line in raw.read_text().splitlines()]
    assert records[-2]["event"] == "finish"
    assert records[-1] == {"event": "run_failed", "reason": "TERMINAL_TRACKING_QUALITY_GATE"}
    assert all(record["event"] != "summary" for record in records)


def test_worker_finalizes_absent_authority_but_scientific_gate_rejects(tmp_path):
    shape, stage = worker_fixture(1, authority=False)
    raw = tmp_path / "no-authority.jsonl"
    returned = run_worker_journal(raw, shape, stage)
    terminal = json.loads(raw.read_text().splitlines()[-1])

    assert returned["activations"] == 0
    assert terminal["event"] == "summary"
    assert terminal["min_reserve_s"] is None
    verdict = inspect(raw, shape["session_for"]().reference, stage)
    assert verdict["passed"] is False
    assert any("plan 2" in reason.lower() for reason in verdict["failures"])
