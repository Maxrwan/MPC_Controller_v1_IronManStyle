"""Focused tests for Hybrid versioning, authority, coverage and applied input."""

import json
from dataclasses import asdict, replace
from types import SimpleNamespace

import pytest

from apex.control.hybrid.interface import (
    APPLICATION_SCHEMA,
    AUTHORITY_SCHEMA,
    ESTIMATE_SCHEMA_12,
    STATUS_SCHEMA,
    ApplicationFeedback,
    AuthorityWithdrawal,
    Coverage,
    EstimateWithProvenance,
    ExternalAuthority,
    HybridAdapter,
    decode_application,
    decode_authority,
    encode_status,
)
from apex.supervision.adapter import ESTIMATE_SCHEMA, Proposal, Publication
from apex.supervision.diagnostics import Health


@pytest.fixture
def adapter():
    return HybridAdapter(
        controller="control",
        session="session",
        clock="ros",
        track_id="track",
        track_hash="track_hash",
        frame="map",
        latch_producer="bridge",
        minimum_speed=0.0,
        bounds=((-0.3, -2.0), (0.3, 1.0)),
        history_capacity=8,
    )


def estimate(*, schema=ESTIMATE_SCHEMA_12, stamp=1_123_456_789, **changes):
    sec, nanosec = divmod(stamp, 1_000_000_000)
    header = SimpleNamespace(frame_id="map", stamp=SimpleNamespace(sec=sec, nanosec=nanosec))
    fields = dict(
        schema_version=schema,
        stamp_us=stamp // 1_000,
        publish_us=stamp // 1_000 + 200,
        header=header,
        sequence_id=5,
        track_id="track",
        track_hash="track_hash",
        mode=1,
        flags=16,
        valid_for_ms=50,
        vx_mps=0.65,
        vy_mps=0.01,
        r_radps=0.1,
        e_psi_rad=0.0,
        s_abs_m=28.0,
        e_y_m=0.01,
    )
    return SimpleNamespace(**(fields | changes))


@pytest.mark.parametrize("schema", [ESTIMATE_SCHEMA, ESTIMATE_SCHEMA_12])
def test_estimate_uses_original_schema_stamp_flags_and_state(adapter, schema):
    stamp = 1_123_456_789
    source = estimate(schema=schema, stamp=stamp)
    now = stamp + 300_000
    assert adapter.observe_estimate(source, now)
    converted = adapter.feedback_at(now)
    assert isinstance(converted, EstimateWithProvenance)
    assert converted.source_schema == source.schema_version == schema
    assert converted.stamp_ns == stamp
    assert converted.source_stamp_us == source.stamp_us
    assert converted.publish_us == source.publish_us
    assert converted.flags == source.flags == 16
    assert converted.state == (0.65, 0.01, 0.1, 0.0, 28.0, 0.01)
    assert not adapter.observe_estimate(source, now + 1_000)
    assert adapter.feedback_at(now + 1_000) is converted
    assert adapter.feedback_at(stamp + 50_000_000) is None


@pytest.mark.parametrize("flag", [2, 64, 1024, 4096, 8192, 16384])
def test_reported_12_fault_inhibits_and_retains_original_evidence(adapter, flag):
    stamp = 1_123_456_789
    assert not adapter.observe_estimate(estimate(stamp=stamp, flags=flag), stamp + 300_000)
    assert adapter.feedback_at(stamp + 300_000) is None
    assert adapter._estimates[-1].source_schema == ESTIMATE_SCHEMA_12
    assert adapter._estimates[-1].flags == flag
    assert adapter.observe_estimate(estimate(stamp=stamp + 1_000_000), stamp + 1_300_000)


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": "apex-state-estimate/2"},
        {"publish_us": 1123000},
        {"stamp_us": 0},
        {"track_id": "another-track"},
        {"valid_for_ms": 51},
        {"flags": 32768},
    ],
)
def test_malformed_estimate_inhibits_existing_feedback(adapter, change):
    stamp = 1_123_456_789
    assert adapter.observe_estimate(estimate(stamp=stamp), stamp + 300_000)
    assert not adapter.observe_estimate(
        estimate(stamp=stamp + 1_000_000, **change), stamp + 1_300_000
    )
    assert adapter.feedback_at(stamp + 1_300_000) is None


def test_external_selection_keeps_readiness_separate_from_revocation():
    lineage = dict(controller="control", session="session", clock="ros")
    header = dict(schema=AUTHORITY_SCHEMA, epoch="external", sequence=0, **lineage)

    def decode(**fields):
        return decode_authority(json.dumps(header | fields), **lineage)

    assert decode(start_ns=2, until_ns=5, selected=False) == ExternalAuthority(
        "external", 2, 5, False
    )
    assert decode(start_ns=2, until_ns=6, selected=True) == ExternalAuthority(
        "external", 2, 6, True
    )
    assert decode(revoked=True) == AuthorityWithdrawal("external", 0)
    with pytest.raises(ValueError, match="AUTHORITY_IDENTITY"):
        decode(revoked=True, session="foreign")
    with pytest.raises(ValueError, match="MESSAGE_FIELDS"):
        decode(revoked=True, until_ns=5)
    with pytest.raises(ValueError, match="AUTHORITY_SELECTION_TYPE"):
        decode(start_ns=2, until_ns=5, selected=1)


def test_application_preserves_native_pair_and_exclusive_hold():
    row = ApplicationFeedback(
        "bridge", "embedded", 9, "ros", "session", 200, 215, 230, "APPLIED", 0.12, -0.21
    )
    wire = json.dumps(dict(schema=APPLICATION_SCHEMA, **asdict(row)))
    decoded = decode_application(wire)
    assert decoded == row
    latch = decoded.latch()
    assert latch.identity == ("bridge", "embedded", 9, 215)
    assert latch.valid_until_ns == 230
    assert latch.selection_stamp_ns == 200
    assert latch.source == "NOMINAL"
    assert latch.native == (0.12, -0.21)
    with pytest.raises(ValueError, match="APPLICATION_PRECEDES_PROPOSAL"):
        replace(row, proposal_id=221)
    with pytest.raises(ValueError, match="INVALID_TIME_INTERVAL"):
        replace(row, hold_until_ns=215)
    with pytest.raises(ValueError, match="FINITE_NUMBER_REQUIRED"):
        replace(row, delta_rad=True)
    with pytest.raises(ValueError, match="DUPLICATE_JSON_KEY"):
        decode_application(wire.removesuffix("}") + ', "proposal_id": 200}')


@pytest.mark.parametrize("status", ["REJECTED", "EXPIRED"])
def test_rejected_application_halves_cannot_create_native_history(status):
    row = ApplicationFeedback(
        "bridge", "embedded", 9, "ros", "session", 200, 215, None, status, None, None
    )
    assert decode_application(json.dumps(dict(schema=APPLICATION_SCHEMA, **asdict(row)))) == row
    with pytest.raises(ValueError, match="APPLICATION_NOT_CONFIRMED"):
        row.latch()
    with pytest.raises(ValueError, match="UNAPPLIED_FEEDBACK_CANNOT_ASSERT_HOLD"):
        replace(row, delta_rad=0.0)


def test_status_v2_replaces_plan_metadata_with_bounded_coverage():
    coverage = Coverage("LITE", 3, "reference", 100, 150, (2.0, 3.0))
    health = Health(
        "control",
        "session",
        1,
        120,
        145,
        "VALID",
        True,
        (),
        3,
        2.5e-8,
        "IDLE",
        "ACTIVE",
        True,
        True,
        120,
        "map",
    )
    proposal = Proposal(120, 145, 3, (5, 120), 120, ("bridge", "epoch", 9, 120), (0.1, 0.2))
    publication = Publication(health, proposal)
    wire = json.loads(encode_status(publication, coverage))
    assert wire["schema"] == STATUS_SCHEMA
    assert "active_plan_id" not in wire
    assert "remaining_s" not in wire
    assert wire["coverage"] == dict(
        kind="LITE",
        coverage_id=3,
        reference="reference",
        start_ns=100,
        end_ns=150,
        progress_m=[2.0, 3.0],
    )
    with pytest.raises(ValueError, match="VALID_STATUS_REQUIRES_MATCHING_COVERAGE"):
        encode_status(publication, replace(coverage, end_ns=140))
    with pytest.raises(ValueError, match="VALID_STATUS_REQUIRES_MATCHING_COVERAGE"):
        encode_status(publication, replace(coverage, coverage_id=4))
    with pytest.raises(ValueError, match="VALID_STATUS_REQUIRES_MATCHING_COVERAGE"):
        encode_status(publication, None)
    inhibited = replace(
        health,
        eligibility="INHIBITED",
        nominal_ready=False,
        command_stamp_ns=None,
    )
    assert json.loads(encode_status(Publication(inhibited, None), None))["coverage"] is None
