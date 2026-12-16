"""Small health envelope and bounded, optional engineering observations."""

import json
from collections import deque
from dataclasses import asdict, dataclass

HEALTH_SCHEMA = "apex.control.status/1"


@dataclass(frozen=True)
class Health:
    controller: str
    session: str
    sequence: int
    stamp_ns: int
    valid_until_ns: int
    eligibility: str
    nominal_ready: bool
    reasons: tuple[str, ...]
    active_plan_id: int | None
    remaining_s: float | None
    preparation: str
    handoff: str
    feedback_valid: bool
    applied_history_valid: bool
    command_stamp_ns: int | None = None
    command_frame: str | None = None

    def encode(self):
        return json.dumps({"schema": HEALTH_SCHEMA, **asdict(self)}, allow_nan=False)


@dataclass(frozen=True)
class Quantity:
    name: str
    value: object  # caller-owned immutable scalar or tuple
    units: str | tuple[str, ...]
    meaning: str  # measured, estimated, nominal, model-derived, etc.


@dataclass(frozen=True)
class Observation:
    kind: str
    source: str
    session: str
    clock: str
    stamp: int | float  # unchanged source value and unit
    time_unit: str
    plan_id: int | None
    quantities: tuple[Quantity, ...]


class Telemetry:
    """One producer and one consumer on CPython. Drop new optional rows when full."""

    def __init__(self, capacity):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError("positive telemetry capacity required")
        self._queue = deque(maxlen=capacity)
        self.dropped = 0

    def offer(self, observation):
        if len(self._queue) == self._queue.maxlen:
            self.dropped += 1
            return False
        self._queue.append(observation)
        return True

    def drain(self, limit):
        """Call from the engineering consumer. This instance has exactly one consumer."""
        return tuple(self._queue.popleft() for _ in range(min(len(self._queue), limit)))
