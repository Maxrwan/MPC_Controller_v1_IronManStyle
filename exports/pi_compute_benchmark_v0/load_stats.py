"""Fixed-size streaming evidence for PI5-LOAD-01; no numerical imports."""

import hashlib
import json
import math
import os
from collections import Counter, deque
from pathlib import Path

from common import ROOT, clean, verify_sources

VERSION = "PI5-LOAD-01-v1"
IMAGE = "apex-pi-compute:pi5-load-01-v1"
REPORT_LIMIT = 4 * 1024 * 1024
FAILURE_LIMIT = 8
WINDOW_LIMIT = 8


def atomic_write(path, value):
    """Two bounded files during replacement; never append to a growing evidence log."""
    path = Path(path)
    payload = json.dumps(clean(value), separators=(",", ":"), allow_nan=False).encode()
    if len(payload) > REPORT_LIMIT:
        raise ValueError("Compact report exceeds 4 MiB ceiling")
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as stream:
        stream.write(payload)
        stream.flush()
    os.replace(temporary, path)


def verify_package(expected=None):
    source = verify_sources()
    path = ROOT / "load_identity.json"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if expected is not None and digest != expected:
        raise ValueError("Load package/image identity mismatch")
    identity = json.loads(path.read_text())
    if identity["version"] != VERSION:
        raise ValueError("Unexpected load package version")
    for name, wanted in identity["files_sha256"].items():
        member = (ROOT / name).resolve()
        if (
            not member.is_relative_to(ROOT)
            or hashlib.sha256(member.read_bytes()).hexdigest() != wanted
        ):
            raise ValueError("Changed load package member: " + name)
    return {
        "manifest_sha256": digest,
        "identity": identity,
        "scientific": source["scientific_revision"],
    }


class Histogram:
    """Nearest-rank logarithmic histogram: 2% bucket width, fixed 2048 counters.

    Positive values below 1 ns occupy an underflow bucket; zero is separate.
    Quantiles report a geometric bucket midpoint and bounds, not exact observations.
    Mean, count, maximum, sums and period exceedances remain exact sample aggregates.
    """

    SIZE = 2048
    FLOOR = 1e-9
    FACTOR = 1.02

    def __init__(self, period=None):
        self.bins = [0] * self.SIZE
        self.period = period
        self.count = self.zero = self.invalid = self.overflow = self.exceeded = 0
        self.total = 0.0
        self.maximum = 0.0
        self.minimum = None

    def add(self, value):
        if value is None or not math.isfinite(value) or value < 0:
            self.invalid += 1
            return
        value = float(value)
        self.count += 1
        self.total += value
        self.maximum = max(self.maximum, value)
        self.minimum = value if self.minimum is None else min(self.minimum, value)
        self.exceeded += self.period is not None and value > self.period
        if value == 0:
            self.zero += 1
            return
        index = max(0, int(math.floor(math.log(value / self.FLOOR) / math.log(self.FACTOR))) + 1)
        if index >= self.SIZE:
            self.overflow += 1
            index = self.SIZE - 1
        self.bins[index] += 1

    def quantile(self, fraction):
        if not self.count:
            return {"estimate_s": None, "lower_s": None, "upper_s": None}
        rank = max(1, math.ceil(self.count * fraction))
        if rank <= self.zero:
            return {"estimate_s": 0.0, "lower_s": 0.0, "upper_s": 0.0}
        running = self.zero
        for index, count in enumerate(self.bins):
            running += count
            if running >= rank:
                low = 0.0 if index == 0 else self.FLOOR * self.FACTOR ** (index - 1)
                high = self.FLOOR * self.FACTOR**index
                if index == self.SIZE - 1 and self.overflow:
                    high = self.maximum
                return {"estimate_s": math.sqrt(low * high), "lower_s": low, "upper_s": high}
        raise ValueError("Histogram count invariant failed")

    def snapshot(self):
        return {
            "count": self.count,
            "mean_s": self.total / self.count if self.count else None,
            "sum_s": self.total,
            "minimum_s": self.minimum,
            "maximum_s": self.maximum if self.count else None,
            "p50": self.quantile(0.5),
            "p95": self.quantile(0.95),
            "p99": self.quantile(0.99),
            "period_s": self.period,
            "exceeding_period_count": self.exceeded,
            "invalid_or_missing_count": self.invalid,
            "zero_count": self.zero,
            "overflow_count": self.overflow,
            "histogram": {
                "floor_s": self.FLOOR,
                "factor": self.FACTOR,
                "capacity": self.SIZE,
                "nonzero_bins": [[i, n] for i, n in enumerate(self.bins) if n],
            },
            "quantile_method": "nearest rank; geometric midpoint of 2%-wide logarithmic bucket",
        }


class Evidence:
    def __init__(self):
        self.metrics = {}
        self.counts = Counter(
            {
                name: 0
                for name in (
                    "preparations_successful",
                    "preparations_failed",
                    "preparations_censored",
                    "ipopt_success",
                    "ipopt_failed",
                    "tvlqr_updates",
                    "controller_failures",
                    "fallback_requests",
                    "windows_started",
                    "windows_finalized",
                    "planner_busy_misses_finalized",
                    "tracker_misses_finalized",
                    "fallback_entries_finalized",
                    "rejected_handoffs_finalized",
                    "accepted_recurring_trajectories_online",
                    "startup_packets_online",
                    "worker_exceptions",
                    "failure_events",
                    "terminations",
                )
            }
        )
        self.first_failures = []
        self.last_failures = deque(maxlen=FAILURE_LIMIT)
        self.windows = deque(maxlen=WINDOW_LIMIT)
        self.simulated_seconds = 0.0

    def add(self, name, value, period=None):
        if name not in self.metrics:
            if len(self.metrics) >= 48:
                raise ValueError("Metric name capacity exceeded")
            self.metrics[name] = Histogram(period)
        self.metrics[name].add(value)

    def failure(self, kind, detail):
        self.counts["failure_events"] += 1
        # Deliberately bounded diagnostics; raw numeric failure values are not replaced.
        event = {"kind": str(kind)[:128], "detail": clean(detail)}
        encoded = json.dumps(event, default=str)
        if len(encoded) > 8192:
            event = {"kind": str(kind)[:128], "detail_truncated": encoded[:7900]}
        if len(self.first_failures) < FAILURE_LIMIT:
            self.first_failures.append(event)
        self.last_failures.append(event)

    def snapshot(self):
        return {
            "counts": dict(self.counts),
            "simulated_driving_duration_s": self.simulated_seconds,
            "metrics": {key: value.snapshot() for key, value in self.metrics.items()},
            "first_failures": self.first_failures,
            "last_failures": list(self.last_failures),
            "last_windows": list(self.windows),
            "retention": {
                "window_ring": WINDOW_LIMIT,
                "first_failure_ring": FAILURE_LIMIT,
                "last_failure_ring": FAILURE_LIMIT,
                "failure_char_limit": 8192,
                "histogram_bins_per_metric": Histogram.SIZE,
                "max_metrics": 48,
                "report_bytes_ceiling": REPORT_LIMIT,
                "native_window_simulated_seconds": 2.0,
            },
        }
