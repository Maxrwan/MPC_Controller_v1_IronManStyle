"""Exclusive preparation worker using the frozen optimizer and gain implementation."""

from contextlib import contextmanager
from dataclasses import dataclass
from threading import Lock

import numpy as np

from apex.control.m1 import profile
from apex.control.trajectory.planner import TrajectoryPlanner

from .nominal import TOL, dense


@dataclass(frozen=True)
class PreparationRequest:
    epoch: str
    plan_id: int
    origin_ns: int
    release_ns: int
    stitch_ns: int
    estimate_key: tuple
    source_state: tuple
    anchor: tuple
    previous: tuple
    history_start_ns: int
    first_bound: float | None
    predecessor: int | None
    predecessor_knot: float | None
    warm_seed: bytes | None


@dataclass(frozen=True)
class Prepared:
    request: PreparationRequest
    packet: object = None
    warm_seed: bytes | None = None
    reason: str = ""


def steering_rows(problem):
    """Select rows by the frozen per-node layout; reject a different graph layout."""
    n = problem.config.horizon
    stages = problem.transition.size2_out(1)
    if (n, stages, problem.equality_count, len(problem.lbg)) != (8, 16, 54, 386):
        raise ValueError("Shared graph layout mismatch")
    return 54 + 4 + np.arange(n) * (4 + 5 + 2 * stages)


@contextmanager
def steering_bounds(problem, first):
    rows = steering_rows(problem)
    limits = np.full(len(rows), profile.NOMINAL_RATE * profile.NODE_PERIOD)
    if first is not None:
        if not np.isfinite(first) or not 0 < first <= limits[0] + TOL:
            raise ValueError("Invalid first steering increment")
        limits[0] = first
    old = problem.lbg[rows].copy(), problem.ubg[rows].copy()
    try:
        problem.lbg[rows], problem.ubg[rows] = -limits, limits
        yield
    finally:
        problem.lbg[rows], problem.ubg[rows] = old


class NominalAnchor:
    def __init__(self, step):
        self.step = step
        self.request = None

    def predict(self, state, time, duration, buffer, tracker):
        return np.asarray(self.request.anchor), np.asarray(self.request.previous)


class DenseGainBuilder:
    def __init__(self, original, wrap):
        self.original, self.wrap = original, wrap

    def compute(self, packet):
        return self.original.compute(self.wrap(packet))


class PreparationWorker:
    """The worker borrows a seed; only a committed result changes session warm state."""

    def __init__(self, controller):
        self._controller = controller
        self._planner = TrajectoryPlanner(controller, controller.track)
        self._startup = self._planner.predictor
        self._anchor = NominalAnchor(self._startup.step)
        self._planner.predictor = self._anchor
        self._planner.gain_builder = DenseGainBuilder(self._planner.gain_builder, self._dense)
        self._lock = Lock()

    def startup_anchor(self, estimate, history, stitch_ns):
        """Replay observed holds, then forecast the last input to the first stitch.

        This prediction grants no authority and creates no latch record.
        """
        x = np.asarray(estimate.state)
        t = estimate.stamp_ns
        for i, latch in enumerate(history):
            end = history[i + 1].stamp_ns if i + 1 < len(history) else stitch_ns
            while t < end:
                dt = min(end - t, 5_000_000)
                x = self._startup._propagate(x, latch.native, dt / 1e9)
                t += dt
        return x

    def _dense(self, packet):
        return dense(
            packet, self._anchor.step, profile.NODE_PERIOD / profile.SUBSTEPS, profile.MAX_SPEED
        )

    def prepare(self, request):
        """Perform numerical work off the coordinator; never commit or publish."""
        if not self._lock.acquire(blocking=False):
            raise RuntimeError("One preparation worker invocation at a time")
        c = self._controller
        try:
            self._anchor.request = request
            c.solution = (
                c.problem.unpack(np.frombuffer(request.warm_seed, dtype="<f8"))
                if request.warm_seed is not None
                else None
            )
            # Use the same fixed-anchor path for startup, with the release-known forecast
            # and acknowledged input as its anchor. The scheduled start remains immutable.
            with steering_bounds(c.problem, request.first_bound):
                packet, diagnostics = self._planner.prepare(
                    request.plan_id,
                    np.asarray(request.source_state),
                    (request.release_ns - request.origin_ns) / 1e9,
                    (request.stitch_ns - request.release_ns) / 1e9,
                    None,
                    None,
                )
            if packet is None or not diagnostics["success"]:
                failure = diagnostics.get("preparation_failure")
                reason = (
                    f"{failure['type']}: {failure['reason']}"
                    if failure
                    else diagnostics.get("status", "PREPARATION_FAILED")
                )
                return Prepared(request, reason=reason)
            if diagnostics["max_slack"] > 1e-6:
                return Prepared(request, reason="QUALIFICATION_SLACK_EXCEEDED")
            seed = c.problem.pack(*c.solution).astype("<f8").tobytes()
            return Prepared(request, self._dense(packet), seed)
        except (ValueError, RuntimeError, ArithmeticError) as error:
            return Prepared(request, reason=f"PREPARATION_FAILED: {error}")
        finally:
            c.solution = None
            self._anchor.request = None
            self._lock.release()
