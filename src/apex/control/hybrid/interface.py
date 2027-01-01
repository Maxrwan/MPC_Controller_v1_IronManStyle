"""Versioned observations, authority, status and application for Hybrid Control."""

import json
from dataclasses import asdict, dataclass

from apex.control.m1.simulation_wire import fields, identity, number, strict_loads
from apex.supervision.adapter import ESTIMATE_SCHEMA, ControlAdapter, Estimate
from apex.supervision.native import NativeLatch

ESTIMATE_SCHEMA_12 = "apex-state-estimate/1.2"
STATUS_SCHEMA = "apex.control.status/2"
AUTHORITY_SCHEMA = "apex.control.authority/1"
APPLICATION_SCHEMA = "apex.embedded.application-feedback/1"
# Fault bits from the pinned StateEstimate 1.2 and standalone Lite admission.
_ESTIMATE_12_INHIBIT = 2 | 4 | 64 | 128 | 256 | 512 | 1024 | 2048 | 4096 | 8192 | 16384


@dataclass(frozen=True)
class EstimateWithProvenance(Estimate):
    source_schema: str
    source_stamp_us: int


class _CanonicalEstimateView:
    """Read-only view used only to validate the fields common to both versions."""

    schema_version = ESTIMATE_SCHEMA

    def __init__(self, source):
        self._source = source

    def __getattr__(self, name):
        return getattr(self._source, name)


class HybridAdapter(ControlAdapter):
    """Admit canonical channels while retaining the unmodified producer identity."""

    def observe_estimate(self, msg, now_ns):
        schema = getattr(msg, "schema_version", None)
        canonical = msg
        if schema == ESTIMATE_SCHEMA_12 and self._valid_estimate_12_metadata(msg):
            canonical = _CanonicalEstimateView(msg)
        admitted = super().observe_estimate(canonical, now_ns)
        if type(self._estimate) is Estimate:
            estimate = EstimateWithProvenance(
                **vars(self._estimate), source_schema=schema, source_stamp_us=msg.stamp_us
            )
            self._estimate = self._estimates[-1] = estimate
            if self._estimate_has_fault(estimate):
                self._feedback_reason = "FEEDBACK_EVENT_OR_TRANSPORT_FAULT"
        return admitted and self.feedback_at(now_ns) is not None

    @staticmethod
    def _valid_estimate_12_metadata(msg):
        try:
            return (
                type(msg.flags) is int
                and 0 <= msg.flags < 32768
                and type(msg.valid_for_ms) is int
                and 0 < msg.valid_for_ms <= 50
                and type(msg.sequence_id) is int
                and 0 <= msg.sequence_id < 2**32
                and type(msg.stamp_us) is int
                and type(msg.publish_us) is int
            )
        except AttributeError:
            return False

    @staticmethod
    def _estimate_has_fault(estimate):
        return (
            isinstance(estimate, EstimateWithProvenance)
            and estimate.source_schema == ESTIMATE_SCHEMA_12
            and bool(estimate.flags & _ESTIMATE_12_INHIBIT)
        )

    def feedback_at(self, now_ns):
        estimate = super().feedback_at(now_ns)
        return None if self._estimate_has_fault(estimate) else estimate


def _nonnegative_int(value):
    if type(value) is not int or value < 0:
        raise ValueError("NONNEGATIVE_INTEGER_REQUIRED")


def _interval(start, until):
    _nonnegative_int(start)
    _nonnegative_int(until)
    if until <= start:
        raise ValueError("INVALID_TIME_INTERVAL")


@dataclass(frozen=True)
class ExternalAuthority:
    epoch: str
    start_ns: int
    until_ns: int
    selected: bool
    sequence: int = 0

    def __post_init__(self):
        identity(self.epoch)
        _interval(self.start_ns, self.until_ns)
        _nonnegative_int(self.sequence)
        if type(self.selected) is not bool:
            raise ValueError("AUTHORITY_SELECTION_TYPE")


@dataclass(frozen=True)
class AuthorityWithdrawal:
    epoch: str
    sequence: int

    def __post_init__(self):
        identity(self.epoch)
        _nonnegative_int(self.sequence)


@dataclass(frozen=True)
class Coverage:
    kind: str
    coverage_id: int
    reference: str
    start_ns: int
    end_ns: int
    progress_m: tuple[float, float] | None = None

    def __post_init__(self):
        identity(self.kind)
        identity(self.reference)
        _nonnegative_int(self.coverage_id)
        _interval(self.start_ns, self.end_ns)
        if self.progress_m is not None:
            if not isinstance(self.progress_m, (list, tuple)) or len(self.progress_m) != 2:
                raise ValueError("COVERAGE_PROGRESS_TYPE")
            start, end = map(number, self.progress_m)
            if not 0 <= start < end:
                raise ValueError("COVERAGE_PROGRESS_INTERVAL")
            object.__setattr__(self, "progress_m", (start, end))


@dataclass(frozen=True)
class ApplicationFeedback:
    producer: str
    epoch: str
    sequence: int
    clock: str
    session: str
    proposal_id: int
    application_ns: int
    hold_until_ns: int | None
    status: str
    delta_rad: float | None
    a_cmd_mps2: float | None

    def __post_init__(self):
        for value in (self.producer, self.epoch, self.clock, self.session):
            identity(value)
        for value in (self.sequence, self.proposal_id, self.application_ns):
            _nonnegative_int(value)
        if self.proposal_id > self.application_ns:
            raise ValueError("APPLICATION_PRECEDES_PROPOSAL")
        if self.status == "APPLIED":
            _interval(self.application_ns, self.hold_until_ns)
            number(self.delta_rad)
            number(self.a_cmd_mps2)
        elif self.status in ("REJECTED", "EXPIRED"):
            if (self.hold_until_ns, self.delta_rad, self.a_cmd_mps2) != (None, None, None):
                raise ValueError("UNAPPLIED_FEEDBACK_CANNOT_ASSERT_HOLD")
        else:
            raise ValueError("APPLICATION_STATUS")

    def latch(self) -> NativeLatch:
        if self.status != "APPLIED":
            raise ValueError("APPLICATION_NOT_CONFIRMED")
        return NativeLatch(
            self.producer,
            self.epoch,
            self.sequence,
            self.application_ns,
            self.hold_until_ns,
            self.clock,
            "NOMINAL",
            self.proposal_id,
            self.delta_rad,
            self.a_cmd_mps2,
        )


def encode_status(publication, coverage: Coverage | None) -> str:
    """Project internal plan metadata into the versioned coverage field."""
    health = publication.health
    if health.eligibility == "VALID" and (
        coverage is None
        or health.active_plan_id != coverage.coverage_id
        or not coverage.start_ns <= health.stamp_ns < health.valid_until_ns <= coverage.end_ns
        or publication.proposal is None
        or publication.proposal.plan_id != coverage.coverage_id
    ):
        raise ValueError("VALID_STATUS_REQUIRES_MATCHING_COVERAGE")
    wire = asdict(health)
    del wire["active_plan_id"], wire["remaining_s"]
    wire["coverage"] = asdict(coverage) if coverage is not None else None
    return json.dumps({"schema": STATUS_SCHEMA, **wire}, allow_nan=False)


def decode_application(data) -> ApplicationFeedback:
    row = strict_loads(data)
    fields(row, ("schema", *ApplicationFeedback.__dataclass_fields__))
    if row.pop("schema") != APPLICATION_SCHEMA:
        raise ValueError("APPLICATION_SCHEMA")
    return ApplicationFeedback(**row)


def decode_authority(data, *, controller, session, clock):
    row = strict_loads(data)
    header = ("schema", "controller", "session", "clock", "epoch", "sequence")
    if not isinstance(row, dict):
        raise ValueError("AUTHORITY_FIELDS")
    revoked = row.get("revoked", False)
    if type(revoked) is not bool:
        raise ValueError("AUTHORITY_REVOCATION_TYPE")
    if revoked:
        fields(row, (*header, "revoked"))
    else:
        fields(row, (*header, "start_ns", "until_ns", "selected"), ("revoked",))
    if row["schema"] != AUTHORITY_SCHEMA:
        raise ValueError("AUTHORITY_SCHEMA")
    if (row["controller"], row["session"], row["clock"]) != (controller, session, clock):
        raise ValueError("AUTHORITY_IDENTITY")
    identity(row["epoch"])
    if revoked:
        return AuthorityWithdrawal(row["epoch"], row["sequence"])
    return ExternalAuthority(
        row["epoch"], row["start_ns"], row["until_ns"], row["selected"], row["sequence"]
    )
