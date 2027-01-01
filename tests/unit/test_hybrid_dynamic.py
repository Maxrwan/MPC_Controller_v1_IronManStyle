"""Exercise Hybrid startup chronology with synthetic packets and no optimizer calls."""

from dataclasses import replace

import pytest
from test_m1_control import (
    EPOCH,
    core,  # noqa: F401 - compare the sibling M1 session fixture
    latch,
    sample,
    success,
    template,  # noqa: F401 - reuse the pinned M1 test fixture
)

from apex.control.hybrid.dynamic import DynamicSession
from apex.control.m1 import profile
from apex.control.m1.prepare import Prepared


class GateSession(DynamicSession):
    def startup_gate(self, assessment):
        self.assessments.append(assessment)
        return self.allow_startup

    def startup_activated(self, now):
        self.activations.append(now)


@pytest.fixture
def dynamic(template):  # noqa: F811 - pytest fixture parameter
    source, _ = template
    session = GateSession(
        source.worker,
        source._tracker.clone(),
        source._eligibility,
        source.reference,
        track_id="synthetic_grand_prix_v1",
        track_hash=profile.TRACK_HASH,
        frame="map",
        clock="fixture",
        latch_producer="fixture-actuator",
        history_capacity=64,
        now_ns=EPOCH,
    )
    session.assessments = []
    session.activations = []
    session.allow_startup = True
    return session


def release(session):
    latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    assert session.service(EPOCH) is None
    assert session.enable_startup()
    request = session.service(EPOCH)
    assert request.warm_seed is None and request.predecessor is None
    assert session.startup_stitch_ns == request.stitch_ns
    return request


def stage(session, request):
    now = request.stitch_ns - 1
    assert session.complete(success(request, session), now, lambda: now) is None
    assert session.startup_stitch_ns == request.stitch_ns
    assert session.next_service_ns() == request.stitch_ns
    assert not session.active_available(now)
    assert session._seed is None and not session._timeline.packets


def test_staged_startup_advances_seed_and_prepares_renewal_only_after_gate(dynamic):
    request = release(dynamic)
    stage(dynamic, request)
    now = request.stitch_ns
    applied = latch(dynamic, now, 1)
    sample(dynamic, now, 1, request.anchor)
    renewal = dynamic.service(now)
    assert len(dynamic.assessments) == 1
    assessment = dynamic.assessments[0]
    assert assessment.latch is applied
    assert assessment.request is request
    assert assessment.proposed == (0.0, 0.0)
    assert assessment.application_native == assessment.proposed
    assert dynamic.activations == [now] and dynamic.active_available(now)
    assert renewal.predecessor == request.plan_id
    assert renewal.warm_seed == bytes(88 * 8)
    assert dynamic.publication(now).proposal.command == assessment.proposed


def test_default_cold_release_matches_stock_request(dynamic, core):  # noqa: F811
    stock, _ = core
    latch(stock, EPOCH, 0)
    sample(stock, EPOCH, 0)
    reference = stock.service(EPOCH)
    request = release(dynamic)
    assert replace(request, epoch=reference.epoch) == reference


def test_cold_alignment_forecasts_through_aligned_stitch(dynamic, monkeypatch):
    def align(stamp):
        slots = (stamp - EPOCH + profile.TRACKER_NS - 1) // profile.TRACKER_NS
        return EPOCH + slots * profile.TRACKER_NS

    monkeypatch.setattr(dynamic, "cold_stitch_ns", align)
    request = release(dynamic)
    assert request.stitch_ns == EPOCH + 160_000_000
    estimate = dynamic._io.feedback_at(EPOCH)
    history = dynamic._io.history_for(estimate.stamp_ns, EPOCH)
    nominal = EPOCH + round(1e9 * (profile.INITIAL_DELAY + profile.MARGIN))
    nominal_anchor = dynamic.worker.startup_anchor(estimate, history, nominal)
    aligned_anchor = dynamic.worker.startup_anchor(estimate, history, request.stitch_ns)
    assert request.anchor == tuple(aligned_anchor)
    assert request.anchor[4] > nominal_anchor[4]


def test_approved_slack_preserves_original_packet_start(dynamic, monkeypatch):
    monkeypatch.setattr(dynamic, "startup_slack_ns", lambda request: 1_000_000)
    request = release(dynamic)
    stage(dynamic, request)
    now = request.stitch_ns + 1_000_000
    sample(dynamic, now, 1, request.anchor)
    dynamic.service(now)
    assert dynamic.activations == [now]
    assert dynamic._active.timestamps[0] == dynamic._seconds(request.stitch_ns)
    assert dynamic.assessments[0].now_ns == now


def test_approved_activation_slack_does_not_extend_preparation(dynamic, monkeypatch):
    monkeypatch.setattr(dynamic, "startup_slack_ns", lambda request: 1_000_000)
    request = release(dynamic)
    now = request.stitch_ns + 1
    assert dynamic.complete(success(request, dynamic), now, lambda: now) is None
    assert dynamic.startup_stitch_ns is None
    assert dynamic.publication(now).health.preparation == "PREPARATION_OVERDUE"
    assert not dynamic.activations


@pytest.mark.parametrize(
    ("lag_ns", "reason", "gate_calls"),
    [(0, "HYBRID_STARTUP_GATE_REFUSED", 1), (1, "STARTUP_STITCH_MISSED", 0)],
)
def test_rejected_startup_never_creates_authority(dynamic, lag_ns, reason, gate_calls):
    request = release(dynamic)
    stage(dynamic, request)
    dynamic.allow_startup = False
    now = request.stitch_ns + lag_ns
    sample(dynamic, now, 1, request.anchor)
    assert dynamic.service(now) is None
    assert len(dynamic.assessments) == gate_calls and not dynamic.activations
    assert dynamic.publication(now).health.handoff == reason
    assert not dynamic.active_available(now) and dynamic._seed is None
    assert not dynamic.enable_startup()


def test_retirement_drains_old_work_and_preserves_external_session_and_history(dynamic):
    request = release(dynamic)
    identity, io = dynamic.session_id, dynamic._io
    now = request.release_ns + 1
    dynamic.retire_dynamic(now, "EXTERNAL_AUTHORITY_WITHDRAWN", reset_delay=True)
    assert dynamic.startup_stitch_ns is None
    assert dynamic.next_service_ns() is None
    assert dynamic.session_id == identity and dynamic._io is io
    assert io.history_for(request.history_start_ns, now)[0].stamp_ns == EPOCH
    assert dynamic.enable_startup()
    assert dynamic.service(now) is None
    assert dynamic.complete(Prepared(request, reason="OLD_RESULT"), now, lambda: now) is None
    following = dynamic.service(now)
    assert following is not request and following.plan_id > request.plan_id
    assert following.warm_seed is None
    assert not dynamic.activations and not dynamic.active_available(now)


def test_retirement_discards_already_staged_packet(dynamic):
    request = release(dynamic)
    stage(dynamic, request)
    now = request.stitch_ns
    dynamic.retire_dynamic(now, "REFERENCE_WITHDRAWN")
    assert dynamic.service(now) is None
    assert dynamic.startup_stitch_ns is None
    assert dynamic.publication(now).proposal is None
    assert not dynamic.assessments and not dynamic.activations


def test_internal_retirement_preserves_renewal_estimate_but_not_cold_lead(dynamic):
    request = release(dynamic)
    accepted = (0.167, 0.152, 0.146, 0.161, 0.138)
    for duration in accepted:
        dynamic._delay.observe(duration)
    now = request.release_ns + 1_000
    dynamic.retire_dynamic(now, "DYNAMIC_TO_LITE")
    assert tuple(dynamic._delay.samples) == accepted

    assert dynamic.enable_startup()
    assert dynamic.service(now) is None
    assert dynamic.complete(success(request, dynamic), now, lambda: now) is None
    assert tuple(dynamic._delay.samples) == accepted

    cold = dynamic.service(now)
    assert cold.warm_seed is None and cold.predecessor is None
    assert cold.stitch_ns == now + round(1e9 * (profile.INITIAL_DELAY + profile.MARGIN))
    stage(dynamic, cold)
    now = cold.stitch_ns
    latch(dynamic, now, 1)
    sample(dynamic, now, 1, cold.anchor)
    renewal = dynamic.service(now)
    assert renewal.predecessor == cold.plan_id
    assert renewal.stitch_ns - now == 192_000_000
    assert tuple(dynamic._delay.samples) == accepted
