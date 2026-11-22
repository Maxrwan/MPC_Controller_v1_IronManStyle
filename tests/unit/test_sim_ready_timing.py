"""Real native tracker with scripted packets; no optimizer is constructed."""

import runpy
from pathlib import Path

import numpy as np
import pytest

from apex.preintegration.records import Feedback
from apex.sim_ready.timing import HELD, SimulationSession

EXAMPLE = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "examples/sim_ready/fake_endpoint.py")
)


def ready(mode=HELD):
    session = SimulationSession(EXAMPLE["factory"], timing_mode=mode)
    fb = EXAMPLE["feedback"](0.0, 0)
    prepared, _ = session.prepare(fb, 0, 0, plan_id=0, applied=(0, 0), startup=True)
    assert session.complete(prepared, fb, 0).status == "ACCEPTED"
    return session


def test_strict_default_is_unchanged():
    session = ready("strict")
    assert session.propose(EXAMPLE["feedback"](0, 0), 0.01, (0, 0)).reasons == ("STALE_FEEDBACK",)


def test_held_sequence_capture_identity_and_actual_time_lookup():
    session = ready()
    sample = EXAMPLE["feedback"](0, 0)
    a = session.propose(sample, 0, (0, 0))
    b = session.propose(sample, 0.01, (0, 0))
    assert b.status == a.status == "VALID_NOMINAL"
    assert session.last_sample is sample and session.last_sample.time == 0
    assert a.sample_id == b.sample_id == 0
    assert a.command[1] != b.command[1]  # Native lookup at actual decision time.
    np.testing.assert_array_equal(session.components.tracker.previous, [0, 0])
    next_sample = EXAMPLE["feedback"](0.02, 1)
    assert session.propose(next_sample, 0.02, (0, 0)).status == "VALID_NOMINAL"
    assert session.propose(next_sample, 0.03, (0, 0)).status == "VALID_NOMINAL"
    np.testing.assert_array_equal(session.components.tracker.previous, [0, 0])


@pytest.mark.parametrize(
    "sample,now",
    [
        (Feedback(0, 0, (2, 0, 0, 0, 0, 0)), 0.02),
        (Feedback(0, 0.02, (2, 0, 0, 0, 0.04, 0)), 0.02),
        (Feedback(1, 0.01, (2, 0, 0, 0, 0.02, 0)), 0.01),
        (Feedback(1, 0.02, (2, 0, 0, 0, 0.04, 0)), 0.01),
        (Feedback(2, 0.02, (2, 0, 0, 0, 0.04, 0)), 0.02),
        (Feedback(0, 0, (2, 0, 0, 0, 0, 0.01)), 0.01),
        (Feedback(0, 0, (2, 0, 0, 0, 0, 0), "other"), 0.01),
        (None, 0.01),
    ],
)
def test_invalid_reuse_restamp_missing_future_and_conflict(sample, now):
    session = ready()
    output = session.propose(sample, now, (0, 0))
    assert output.command is None and session.inhibited
    assert session.propose(EXAMPLE["feedback"](0.02, 1), 0.02, (0, 0)).command is None


def test_held_sample_cannot_be_first_or_reordered():
    session = SimulationSession(EXAMPLE["factory"], timing_mode=HELD)
    assert session.submit_feedback(EXAMPLE["feedback"](0, 0), 0.01).status == "INHIBITED"
    session = ready()
    assert session.submit_feedback(EXAMPLE["feedback"](0.02, 1), 0.02).status != "INHIBITED"
    assert session.submit_feedback(EXAMPLE["feedback"](0, 0), 0.03).status == "INHIBITED"


def test_gain_lookup_uses_decision_time():
    from dataclasses import replace

    session = ready()
    packet = session.buffer.active
    gains = np.zeros_like(packet.gains)
    gains[:, 0] = np.arange(len(gains)) * 0.1
    states = packet.states.copy()
    states[:, 5] = 0.01
    session.buffer.active = replace(packet, gains=gains, states=states)
    sample = EXAMPLE["feedback"](0, 0)
    session.propose(sample, 0, (0, 0))
    first = session.last_tracker_diagnostics["correction"].copy()
    session.propose(sample, 0.01, (0, 0))
    assert first[0] != session.last_tracker_diagnostics["correction"][0]


def test_expired_authority_on_held_tick():
    session = ready()
    for step in range(1, 41):
        fb = EXAMPLE["feedback"](step * 0.02, step)
        session.submit_feedback(fb, step * 0.02)
    assert session.propose(fb, 0.81, (0, 0)).command is None
