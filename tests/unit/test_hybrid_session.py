"""Optimizer-free integration checks across the Hybrid single-owner session."""

from dataclasses import replace
from json import loads

import numpy as np
import pytest
from test_m1_control import EPOCH, latch, sample, success, template  # noqa: F401

from apex.control.hybrid.interface import (
    ApplicationFeedback,
    AuthorityWithdrawal,
    ExternalAuthority,
)
from apex.control.hybrid.lite import LiteConfig, LiteEvaluation, LiteTracker
from apex.control.hybrid.session import CONTROLLER, HybridConfig, HybridSession
from apex.control.m1 import profile
from apex.control.m1.session import Selection
from apex.supervision.native import NativeLatch

TICK = profile.TRACKER_NS


@pytest.fixture
def session(template):  # noqa: F811
    stock, _ = template
    lite = LiteTracker(
        stock.reference,
        LiteConfig(0.3, 0.15, 0.65, 0.2, 0.5, 4.5, 3.9, 0.22, 0.35, 1.4, 10),
    )
    cfg = HybridConfig(
        entry_speed=2.9,
        exit_speed=2.8,
        steering_limit=0.4,
        steering_rate=1,
        effort_min=-3,
        effort_max=2,
        transition_delta=0.4,
        transition_effort=0.7,
        dwell_ns=TICK,
        coverage_ns=TICK,
        lite_progress_window_m=(0.0, 15.0),
        stopping_decel_mps2=1.5,
    )
    return HybridSession(
        stock.worker,
        stock._tracker.clone(),
        stock._eligibility,
        stock.reference,
        lite=lite,
        config=cfg,
        track_id="synthetic_grand_prix_v1",
        track_hash=profile.TRACK_HASH,
        frame="map",
        clock="fixture",
        latch_producer="fixture-actuator",
        history_capacity=64,
        now_ns=EPOCH,
    )


def initialize(session, *, selected=True):
    latch(session, EPOCH, 0)
    sample(session, EPOCH, 0)
    grant = ExternalAuthority("owner-1", EPOCH, EPOCH + 50 * TICK, selected)
    assert session.set_authority(grant, EPOCH)
    return grant


def select(session, now):
    publication = session.publication(now)
    released = session.take_publication(publication, now)
    proposal = released.proposal
    assert proposal is not None
    assert session.observe_selection(
        Selection(
            session.session_id,
            now,
            now,
            proposal.valid_until_ns,
            "nominal",
            "map",
            CONTROLLER,
            "NOMINAL",
        ),
        now,
    )
    return released


def apply(session, publication, sequence):
    now = publication.proposal.stamp_ns + TICK // 2
    permit = session.check_application(now)
    feedback = ApplicationFeedback(
        "fixture-actuator",
        "boot",
        sequence,
        "fixture",
        session.session_id,
        permit.proposal.stamp_ns,
        now,
        now + 5 * TICK,
        "APPLIED",
        *permit.native,
    )
    assert session.observe_application(feedback, now)
    assert session._io.history_for(now, now)[0] == feedback.latch()
    with pytest.raises(ValueError, match="APPLICATION_AUTHORITY_UNAVAILABLE"):
        session.check_application(now)
    assert not session.observe_application(feedback, now)


def stage_dynamic(session, *, first_native=None):
    initialize(session)
    assert session.service(EPOCH) is None
    now = EPOCH + TICK
    sample(session, now, 1)
    token = session.service(now)
    assert token.predecessor is None
    sample(session, token.stitch_ns - TICK, 2, token.anchor)
    now = token.stitch_ns - 1
    result = success(token, session)
    if first_native is not None:
        controls = result.packet.controls.copy()
        controls[0] = first_native
        result = replace(result, packet=replace(result.packet, controls=controls))
    assert session.complete(result, now, lambda: now) is None
    return token


def test_authority_and_lite_coverage(session):
    grant = initialize(session, selected=False)
    assert session.service(EPOCH) is None
    publication = session.take_publication(session.publication(EPOCH), EPOCH)
    assert publication.health.nominal_ready
    status = loads(session.status(publication))
    assert status["coverage"]["kind"] == "lite_tracking"
    assert status["coverage"]["end_ns"] == EPOCH + TICK
    assert status["coverage"]["reference"] == profile.REFERENCE_HASH
    assert "active_plan_id" not in status
    with pytest.raises(ValueError, match="APPLICATION_AUTHORITY_UNAVAILABLE"):
        session.check_application(EPOCH)
    assert session.set_authority(replace(grant, selected=True, sequence=1), EPOCH)
    assert session.set_authority(None, EPOCH + 1)
    assert not session.set_authority(grant, EPOCH + 1)
    assert session.publication(EPOCH + 1).proposal is None


def test_both_handoffs_and_obsolete_worker(session):
    token = stage_dynamic(session)
    now = token.stitch_ns
    sample(session, now, 3, token.anchor)
    renewal = session.service(now)
    assert session.mode == "DYNAMIC", (session._handoff, session._preparation)
    assert renewal.predecessor == token.plan_id
    first = select(session, now)
    apply(session, first, 1)
    exit_ns = now + 2 * TICK
    state = list(token.anchor)
    state[0] = 2.75
    state[4] += 0.05
    sample(session, exit_ns, 4, state)
    session.service(exit_ns)
    assert session.mode == "LITE"
    lite = select(session, exit_ns)
    assert loads(session.status(lite))["coverage"]["kind"] == "lite_tracking"
    apply(session, lite, 2)
    done_ns = exit_ns + TICK
    obsolete = replace(success(token, session), request=renewal)
    assert session.complete(obsolete, done_ns, lambda: done_ns) is None
    assert session.mode == "LITE" and session._active is None and session._seed is None


def test_outgoing_unexpired_offer_blocks_transition(session):
    token = stage_dynamic(session)
    now = token.stitch_ns
    sample(session, now, 3, token.anchor)
    session._issue_end = now + 1
    assert session.service(now) is None
    assert session.mode == "LITE" and session._active is None
    assert session._handoff == "LITE_TO_DYNAMIC_INELIGIBLE_AT_STITCH"


def test_stale_selection_and_wrong_receipt_cannot_extend_authority(session):
    initialize(session)
    publication = select(session, EPOCH)
    wrong = NativeLatch(
        "fixture-actuator",
        "boot",
        1,
        EPOCH + 1,
        EPOCH + TICK,
        "fixture",
        "NOMINAL",
        EPOCH,
        0.4,
        2.0,
    )
    assert not session.observe_latch(wrong, EPOCH + 1)
    assert session._io.history_for(EPOCH, EPOCH + 1) == ()
    with pytest.raises(ValueError, match="APPLICATION_AUTHORITY_UNAVAILABLE"):
        session.check_application(EPOCH + 2)
    assert session.take_publication(publication, EPOCH + TICK) is None


def test_authority_update_order_and_old_epoch_application(session):
    first = initialize(session)
    output = select(session, EPOCH)
    now = EPOCH + 1
    shortened = replace(first, until_ns=EPOCH + TICK, sequence=2)
    assert session.set_authority(shortened, now)
    assert not session.set_authority(first, now)
    assert session.authority == shortened
    assert session.set_authority(
        ExternalAuthority("owner-2", now, now + TICK, True, sequence=4), now
    )
    assert not session.set_authority(AuthorityWithdrawal("owner-1", 3), now)
    assert session.authority.epoch == "owner-2"
    with pytest.raises(ValueError, match="APPLICATION_AUTHORITY_UNAVAILABLE"):
        session.check_application(now)
    late = ApplicationFeedback(
        "fixture-actuator",
        "boot",
        1,
        "fixture",
        session.session_id,
        output.proposal.stamp_ns,
        now,
        now + TICK,
        "APPLIED",
        *output.proposal.command,
    )
    assert not session.observe_application(late, now)


def test_unconfirmed_first_application_fails_closed_with_explicit_restart(session):
    token = stage_dynamic(session)
    stitch = token.stitch_ns
    sample(session, stitch, 3, token.anchor)
    session.service(stitch)
    assert session.mode == "DYNAMIC"
    select(session, stitch)
    assert session.next_service_ns() == stitch + TICK
    assert session.service(stitch + TICK) is None
    report = session.publication(stitch + TICK)
    assert report.proposal is None
    assert "FIRST_APPLICATION_CONFIRMATION_TIMEOUT" in report.health.reasons
    assert session.authority is None and not session.active_available(stitch + TICK)


def test_withdrawal_received_before_its_older_grant(session):
    assert session.set_authority(AuthorityWithdrawal("owner-1", 2), EPOCH)
    older = ExternalAuthority("owner-1", EPOCH, EPOCH + TICK, True, sequence=1)
    assert not session.set_authority(older, EPOCH + 1)
    next_grant = ExternalAuthority("owner-2", EPOCH + 1, EPOCH + TICK, True, sequence=3)
    assert session.set_authority(next_grant, EPOCH + 1)


@pytest.mark.parametrize("effort_limit", [0.7, None])
def test_longitudinal_opt_out_is_explicit_in_both_handoffs(session, effort_limit, monkeypatch):
    session.config = replace(session.config, transition_effort=effort_limit)
    token = stage_dynamic(session, first_native=(0.0, 1.2))
    stitch = token.stitch_ns
    sample(session, stitch, 3, token.anchor)
    session.service(stitch)
    if effort_limit is not None:
        assert session.mode == "LITE"
        assert session._handoff == "LITE_TO_DYNAMIC_FIRST_COMMAND_INCOMPATIBLE"
        return
    assert session.mode == "DYNAMIC"
    first = select(session, stitch)
    assert first.proposal.command[1] == pytest.approx(1.2)
    apply(session, first, 1)

    exit_ns = stitch + 2 * TICK
    state = list(token.anchor)
    state[0] = 2.75
    state[4] += 0.05
    monkeypatch.setattr(
        session.lite,
        "evaluate",
        lambda state: LiteEvaluation(np.array([0.0, -1.2]), state[4] + 0.5, 2.75),
    )
    sample(session, exit_ns, 4, state)
    session.service(exit_ns)
    assert session.mode == "LITE"
    incoming = select(session, exit_ns)
    assert incoming.proposal.command[1] == pytest.approx(-1.2)
    apply(session, incoming, 2)


@pytest.mark.parametrize(
    ("first_native", "yaw_offset", "reason"),
    [
        ((0.0, 2.1), 0.0, "COMMAND_BOUNDS"),
        ((0.09, 0.0), 0.0, "LITE_TO_DYNAMIC_FIRST_COMMAND_INCOMPATIBLE"),
        ((0.0, 0.0), 1.1, "ACTIVATION_STATE_MISMATCH"),
    ],
)
def test_other_cold_gates_hold_with_effort_diagnostic_only(
    session, first_native, yaw_offset, reason
):
    session.config = replace(session.config, transition_effort=None, transition_delta=0.02)
    token = stage_dynamic(session, first_native=first_native)
    state = list(token.anchor)
    state[2] += yaw_offset
    sample(session, token.stitch_ns, 3, state)
    session.service(token.stitch_ns)
    assert session.mode == "LITE"
    assert session._active is None
    assert session._handoff == reason


def test_diagnostic_only_keeps_native_box_and_elapsed_steering_reach(session):
    session.config = replace(session.config, transition_effort=None, transition_delta=0.02)
    initialize(session)
    hold = session._io.history_for(EPOCH, EPOCH)[-1]
    assert not session._conditioned((0.0, 2.1), (0.0, 2.1), hold.native)
    assert session._reachable((0.02, 1.8), hold, EPOCH + TICK // 2, limit_effort=False) == (
        0.005,
        1.8,
    )
    with pytest.raises(ValueError, match="COMMAND_OUTSIDE_COMMON_LIMITS"):
        session._reachable((0.0, 2.1), hold, EPOCH + TICK, limit_effort=False)


@pytest.mark.parametrize("event", ("withdrawal", "replacement", "reset"))
def test_external_lifecycle_discards_worker_timing_history(session, event):
    initialize(session)
    session._delay.observe(0.152)
    now = EPOCH + 1
    if event == "withdrawal":
        assert session.set_authority(None, now)
    elif event == "replacement":
        lease = ExternalAuthority("owner-2", now, now + TICK, True, sequence=1)
        assert session.set_authority(lease, now)
    else:
        session.reset(now)
    assert not session._delay.samples
    assert session._delay.estimate() == profile.INITIAL_DELAY
