"""Focused tests for the additive experiment observation seams."""

from types import SimpleNamespace

import numpy as np
import pytest

from .runner import driver, stages, watch_stitches


class SamplePacket:
    plan_id = 2

    def __init__(self, available):
        self.available = available

    def sample(self, now):
        if not self.available:
            raise ValueError("no packet sample")
        return np.array([2., 0., 0.4, 3.1, 1., 0.]), (0., 0.), None


class SampleSession:
    def __init__(self, packet, estimate):
        self._queued = ((SimpleNamespace(stitch_ns=12), packet),)
        self._active = None
        self._io = SimpleNamespace(feedback_at=lambda _: estimate)
        self._handoff = "queued"
        self.calls = 0

    def _seconds(self, value):
        return value / 1e9

    def _activate(self, now):
        self.calls += 1
        if now < self._queued[0][0].stitch_ns:
            return
        packet = self._queued[0][1]
        if packet.available:
            self._active = packet
            self._handoff = "ACTIVE"
        else:
            self._handoff = "fixture rejected"
        self._queued = ()


@pytest.mark.parametrize("available", [True, False])
def test_stitch_observer_records_side_by_side_without_changing_activation(available):
    packet = SamplePacket(available)
    estimate = SimpleNamespace(stamp_ns=10, state=[2., 0., 0.5, -3.1, 1., 0.])
    session = SampleSession(packet, estimate)
    rows = []
    truth = watch_stitches(session, lambda event, **row: rows.append((event, row)))
    truth.update(stamp_ns=12, state=[2., 0., 0.6, -3.1, 1., 0.])
    session._activate(11)
    assert rows == []
    session._activate(12)
    assert session.calls == 2 and len(rows) == 1
    event, row = rows[0]
    assert event == "stitch_check" and row["t"] == 12 and row["estimate_t"] == 10
    assert row["accepted"] == available
    if available:
        assert session._active is packet
        assert row["estimate_error"][2:4] == pytest.approx([.1, 2*np.pi-6.2])
        assert row["actual_error"][2:4] == pytest.approx([.2, 2*np.pi-6.2])
    else:
        assert session._active is None and row["reason"] == "fixture rejected"
        assert row["estimate_error"] is None and row["actual_error"] is None


def test_campaign_composition_preserves_prospective_endpoints():
    reference = SimpleNamespace(length=154.76345)
    definitions = stages(reference)
    assert [(trial.duration_s, trial.wall_s) for trial in definitions] == [
        (3, 225), (3, 225), (20, 600), (90, 1200), (90, 1200)
    ]
    for stage in definitions:
        namespace = driver(stage, reference)
        assert namespace["finish_progress"] == (stage.progress_m or reference.length)
        assert namespace["experiment_kind"] == stage.plant
        assert namespace["stage_lap"] is stage.lap
