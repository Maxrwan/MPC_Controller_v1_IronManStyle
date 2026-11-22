"""W1 facade chronology/application tests; all preparation packets are scripted."""

import runpy
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from apex.sim_ready.module import ApplicationReport, ControlModule, Preparation
from apex.sim_ready.timing import HELD

EXAMPLE = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "examples/sim_ready/fake_endpoint.py")
)
fb = EXAMPLE["feedback"]


def ready(*, preposition=True):
    module = ControlModule(EXAMPLE["factory"], endpoint_id="test", timing_mode=HELD)
    assert module.initialize(fb(0, 0), 0, actual_input=(0, 0), actual_input_time=0).status == (
        "INITIALIZED"
    )
    pending = module.begin_preparation(fb(0, 0), 0, startup=True)
    assert module.session.buffer.active is None
    assert module.complete_preparation(pending, fb(0, 0), 0).status == "ACCEPTED"
    if preposition:
        checked = module.check_startup_preposition(fb(0, 0), 0)
        prelaunch = ApplicationReport(module.session.session_id, "test", 1, 0, 0, checked.command)
        assert (
            module.observe_startup_preposition(
                prelaunch,
                fb(0, 0),
                0,
                prelaunch_wall_seconds=0.001,
            ).status
            == "OBSERVED_BY_CALLER"
        )
    return module


def advance(module, first_step, last_step):
    for step in range(first_step, last_step + 1):
        assert module.submit_feedback(fb(step / 50, step), step / 50).status == (
            "FEEDBACK_ACCEPTED"
        )


def report(module, checked, *, app_id=2):
    return ApplicationReport(
        module.session.session_id,
        "test",
        app_id,
        checked.proposal_id,
        checked.time,
        checked.command,
    )


def test_complete_example_and_completion_before_release():
    result = EXAMPLE["run"]()
    trace = result["trace"]
    assert len(result["applications"]) == 16
    assert result["prelaunch_application"]["command"] == (0.2, 0)
    assert len([e for e in trace if e["event"] == "tvlqr"]) == 31
    assert [e["release_time"] for e in trace if e["event"] == "release"] == [0.1, 0.2, 0.3]
    for t in [0.2, 0.3]:
        complete = next(
            i for i, e in enumerate(trace) if e["event"] == "completion" and e["time"] == t
        )
        release = next(
            i for i, e in enumerate(trace) if e["event"] == "release" and e["release_time"] == t
        )
        assert complete < release
    assert result["late_pending_result_discarded"] and result["end_confirmed_by_fake_owner"]


def test_release_snapshot_delay_and_no_premature_authority():
    module = ready()
    advance(module, 1, 5)
    old = module.session.buffer.active
    ticket = module.begin_preparation(fb(0.1, 5), 0.1)
    assert isinstance(ticket, Preparation) and ticket.available_time == 0.2
    assert module.session.components.planner.last_release == fb(0.1, 5).state
    assert ticket.wall_seconds >= 0 and ticket.cpu_seconds >= 0
    advance(module, 6, 6)
    assert module.complete_preparation(ticket, fb(0.12, 6), 0.12).status == "NOT_READY"
    assert module.session.buffer.active is old
    advance(module, 7, 10)
    assert module.complete_preparation(ticket, fb(0.2, 10), 0.2).status == "ACCEPTED"
    assert module.session.buffer.active_plan_id == 1
    assert module.begin_preparation(fb(0.2, 10), 0.2).plan_id == 2


def test_busy_release_is_recorded_without_overlap():
    module = ready()
    advance(module, 1, 5)
    pending = module.begin_preparation(fb(0.1, 5), 0.1)
    advance(module, 6, 10)
    result = module.begin_preparation(fb(0.2, 10), 0.2)
    assert result.status == "MISSED_RELEASE" and not module.session.inhibited
    assert module.diagnostics()["pending"] is pending
    assert len(module.preparations) == 2


def test_original_urgent_demand_is_exposed_and_serviced_with_genuine_release_state():
    module = ready()
    packet = module.session.buffer.active
    states = packet.states.copy()
    states[:, 5] = 0.06
    module.session.buffer.active = replace(packet, states=states)
    assert module.calculate_tvlqr(fb(0, 0), 0).command is not None
    assert not module.diagnostics()["urgent_pending"]
    assert module.calculate_tvlqr(fb(0, 0), 0.01).command is not None
    assert module.diagnostics()["urgent_pending"]
    ticket = module.begin_preparation(fb(0.02, 1), 0.02, urgent=True)
    assert isinstance(ticket, Preparation) and ticket.available_time == pytest.approx(0.12)
    assert module.session.components.planner.last_release == fb(0.02, 1).state
    assert not module.diagnostics()["urgent_pending"]


@pytest.mark.parametrize("fault", ["missing", "incomplete", "off_grid"])
def test_invalid_gain_schedule_rejected_without_replacing_old_authority(fault):
    module = ready()
    old = module.session.buffer.active
    planner = module.session.components.planner
    original = planner.prepare

    def invalid(*args, **kwargs):
        packet, diagnostics = original(*args, **kwargs)
        if fault == "missing":
            packet = replace(packet, gain_times=np.empty(0), gains=np.empty((0, 4)))
        elif fault == "incomplete":
            packet = replace(packet, gain_times=packet.gain_times[:-1], gains=packet.gains[:-1])
        else:
            packet = replace(packet, gain_times=packet.gain_times + 0.001)
        return packet, diagnostics

    planner.prepare = invalid
    advance(module, 1, 5)
    ticket = module.begin_preparation(fb(0.1, 5), 0.1)
    advance(module, 6, 10)
    result = module.complete_preparation(ticket, fb(0.2, 10), 0.2)
    assert result.status == "REJECTED" and result.reasons == ("GAINS_INVALID",)
    assert module.session.buffer.active is old and not module.session.inhibited
    assert module.calculate_tvlqr(fb(0.2, 10), 0.2).command is not None


def test_ignored_command_never_changes_actual_input_or_release_prediction_context():
    module = ready()
    packet = module.session.buffer.active
    controls = packet.controls.copy()
    controls[:, 0] = 0.4
    module.session.buffer.active = replace(packet, controls=controls)
    a = module.calculate_tvlqr(fb(0, 0), 0)
    checked = module.check_application(a, fb(0, 0), 0)
    module.observe_applied(report(module, checked), fb(0, 0), 0)
    held = module.calculate_tvlqr(fb(0, 0), 0.01)
    assert held.command[0] == pytest.approx(0.21)
    assert module.applied[0] == pytest.approx(0.2)
    np.testing.assert_array_equal(module.session.components.tracker.previous, module.applied)
    c = module.calculate_tvlqr(fb(0.02, 1), 0.02)
    assert c.command[0] == held.command[0]
    advance(module, 2, 5)
    module.begin_preparation(fb(0.1, 5), 0.1)
    np.testing.assert_array_equal(
        module.session.components.planner.previous_at_release, module.applied
    )


@pytest.mark.parametrize(
    "change",
    [
        {"session": "wrong"},
        {"endpoint_id": "wrong"},
        {"application_id": 3},
        {"proposal_id": 20},
        {"application_time": 0.02},
        {"command": (0.3, 0)},
    ],
)
def test_false_application_reports_reject(change):
    module = ready()
    checked = module.check_application(module.calculate_tvlqr(fb(0, 0), 0), fb(0, 0), 0)
    wrong = replace(report(module, checked), **change)
    assert module.observe_applied(wrong, fb(0, 0), 0).status == "INHIBITED"
    assert module.applied == (0.2, 0)


def test_missing_and_duplicate_application_reports():
    module = ready()
    checked = module.check_application(module.calculate_tvlqr(fb(0, 0), 0), fb(0, 0), 0)
    assert module.calculate_tvlqr(fb(0, 0), 0.01).status == "INHIBITED"
    module = ready()
    checked = module.check_application(module.calculate_tvlqr(fb(0, 0), 0), fb(0, 0), 0)
    actual = report(module, checked)
    assert module.observe_applied(actual, fb(0, 0), 0).status == "OBSERVED_BY_CALLER"
    assert module.observe_applied(actual, fb(0, 0), 0).status == "INHIBITED"


def test_intermediate_application_is_inhibited():
    module = ready()
    intermediate = module.calculate_tvlqr(fb(0, 0), 0.01)
    assert module.check_application(intermediate, fb(0, 0), 0.01).status == "INHIBITED"


def test_failed_replacement_old_authority_and_reset_stale_ticket():
    module = ready()
    advance(module, 1, 5)
    module.session.components.planner.fail = True
    pending = module.begin_preparation(fb(0.1, 5), 0.1)
    advance(module, 6, 10)
    assert module.complete_preparation(pending, fb(0.2, 10), 0.2).status == "REJECTED"
    assert module.calculate_tvlqr(fb(0.2, 10), 0.2).command is not None
    old_session = module.session.session_id
    module.reset()
    assert old_session != module.session.session_id and module.applied is None
    module.initialize(fb(0, 0), 0, actual_input=(0, 0), actual_input_time=0)
    assert module.complete_preparation(pending, fb(0, 0), 0).status == "INHIBITED"


def test_close_inhibits_every_operation_and_clears_authority():
    module = ready()
    module.close()
    assert module.session.buffer.active is None
    assert module.calculate_tvlqr(fb(0, 0), 0).command is None
    assert module.begin_preparation(fb(0, 0), 0, startup=True).command is None


def test_unavailable_startup_expired_and_malformed_packets():
    module = ControlModule(EXAMPLE["factory"], endpoint_id="test", timing_mode=HELD)
    module.initialize(fb(0, 0), 0, actual_input=(0, 0), actual_input_time=0)
    assert module.calculate_tvlqr(fb(0, 0), 0).status == "INHIBITED"
    module = ready()
    advance(module, 1, 5)
    ticket = module.begin_preparation(fb(0.1, 5), 0.1)
    advance(module, 6, 50)
    assert module.complete_preparation(ticket, fb(1.0, 50), 1.0).status == "REJECTED"
    assert module.calculate_tvlqr(fb(1.0, 50), 1.0).command is None


def test_steering_application_uses_actual_elapsed_time():
    from apex.sim_ready.timing import SimulationSession

    session = SimulationSession(EXAMPLE["factory"])
    sample = fb(0, 0)
    prepared, _ = session.prepare(sample, 0, 0, plan_id=0, applied=(0, 0), startup=True)
    session.complete(prepared, sample, 0)
    proposal = session.propose(fb(0.02, 1), 0.02, (0, 0))
    checked = session.check_application(proposal, fb(0.02, 1), 0.02, (0, 0), 0.019)
    assert checked.command[0] == pytest.approx(0.001)


def test_original_startup_preposition_requires_real_report_before_motion():
    module = ready(preposition=False)
    assert module.calculate_tvlqr(fb(0, 0), 0).reasons == ("STARTUP_PREPOSITION_REPORT_REQUIRED",)
    module = ready()
    proposal = module.calculate_tvlqr(fb(0, 0), 0)
    checked = module.check_application(proposal, fb(0, 0), 0)
    assert proposal.command == checked.command == (0.2, 0)
    assert module.diagnostics()["startup_preposition_observed"]
    assert any(event.operation == "startup_preposition_observed" for event in module.session.events)


@pytest.mark.parametrize("fault", ["command", "late", "wall", "duplicate"])
def test_prelaunch_does_not_bypass_moving_rate_or_report_identity(fault):
    module = ready(preposition=False)
    checked = module.check_startup_preposition(fb(0, 0), 0)
    actual = ApplicationReport(module.session.session_id, "test", 1, 0, 0, checked.command)
    if fault == "command":
        actual = replace(actual, command=(0.3, 0))
    now, duration = (0.02 if fault == "late" else 0), (-1 if fault == "wall" else 0.001)
    result = module.observe_startup_preposition(
        actual, fb(0, 0), now, prelaunch_wall_seconds=duration
    )
    if fault == "duplicate":
        assert result.status == "OBSERVED_BY_CALLER"
        result = module.observe_startup_preposition(
            actual, fb(0, 0), 0, prelaunch_wall_seconds=duration
        )
    assert result.status == "INHIBITED"
